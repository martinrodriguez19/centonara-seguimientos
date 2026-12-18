"""Las alertas: lo que el panel tiene que gritar.

**No se guardan.** Se calculan del estado actual cada vez que alguien pregunta.
Una alerta guardada hay que acordarse de borrarla cuando el problema se
resuelve, y la que nadie borró es la que enseña a ignorarlas todas.

Dos niveles, y la diferencia es qué se espera de quien las lee:

    URGENTE   algo está mal AHORA y alguien tiene que hacer algo
    AVISO     conviene mirarlo, pero el sistema sigue funcionando

Nada de "informativo". Una alerta que no pide nada no es una alerta: es un
número, y los números van en las métricas.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum

from app.core import cola, conexiones, vendedores, versiones
from app.core.estados import Estado, Motivo
from app.core.huso import HUSO_COMERCIAL
from app.logging import obtener_logger

log = obtener_logger(__name__)

# Cuánto tiene que llevar caída una máquina para que valga la pena avisar.
# Más largo que el corte del panel (90 s): que una Mac parpadee no es noticia,
# que lleve diez minutos caída con trabajo encolado sí.
MINUTOS_CAIDA = 10

# Cuántos jobs seguidos tiene que fallar una máquina para que sea "falla
# siempre". Tres es lo que la cola reintenta un job: una máquina que perdió
# tres seguidos perdió una tanda entera, y las que siguen van a ir igual.
JOBS_SEGUIDOS_FALLIDOS = 3

# Cuánto se le da a una máquina para ponerse al día antes de avisar que está
# atrasada. El actualizador corre al iniciar sesión y cada hora: si pasaron dos
# y sigue con otro commit, no es que no le tocó — es que no pudo.
HORAS_PARA_ACTUALIZARSE = 2

# Cuánto puede llevar el backend sin poder resolver la rama antes de avisar
# (D53). Un tropiezo de GitHub se tolera; una hora es más que el cupo de la API
# sin token (60 por hora por IP), así que a esta altura ya no es un hipo: las
# máquinas van a seguir con lo que tienen y un push no llega a ninguna.
HORAS_SIN_RESOLVER_VERSION = 1


# Códigos que cierran un job sin que la máquina haya fallado en lo que hizo.
_NO_SON_FALLAS = frozenset(
    {str(cola.Codigo.CANCELADO), str(cola.Codigo.MAQUINA_AUSENTE), str(cola.Codigo.VENCIDO)}
)


class Nivel(StrEnum):
    URGENTE = "urgente"
    AVISO = "aviso"


@dataclass(frozen=True)
class Alerta:
    nivel: Nivel
    codigo: str
    titulo: str
    detalle: str
    #  Qué hacer. Una alerta sin acción es una queja.
    accion: str = ""
    #  La corrida involucrada, cuando la acción es sobre una en particular:
    #  el panel puede ofrecer el botón que la resuelve (D31).
    corrida_id: str | None = None
    #  La máquina de la que habla, cuando habla de una. El panel la usa para
    #  filtrar los errores por máquina sin leer el nombre dentro del título.
    maquina: str | None = None

    def a_dict(self) -> dict[str, str | None]:
        return {
            "nivel": str(self.nivel),
            "codigo": self.codigo,
            "titulo": self.titulo,
            "detalle": self.detalle,
            "accion": self.accion,
            "corrida_id": self.corrida_id,
            "maquina": self.maquina,
        }


async def revisar(
    base,
    *,
    ahora: datetime | None = None,
    version_esperada: str = "",
    reloj: Callable[[], float] | None = None,
) -> list[Alerta]:
    """Todo lo que está mal ahora mismo, de lo más urgente a lo menos.

    La pausa global ya no genera alerta: el kill switch del panel muestra su
    propio cartel, y con los dos a la vez el freno aparecía duplicado (D31).

    `version_esperada` es el sha al que deberían converger las máquinas (D45);
    vacío, no se revisa quién está atrasado — no hay con qué comparar, y en
    cambio se revisa si es que el backend no puede saberlo (D53). `reloj` es
    el monotonic que se compara con lo que anota `versiones`; los tests pasan
    uno propio.
    """
    momento = ahora or datetime.now(UTC)

    alertas: list[Alerta] = []
    alertas += await _selector_roto(base, momento)
    alertas += await _sin_confirmar(base, momento)
    alertas += await _enviado_a_no_contactar(base, momento)
    alertas += await _canario(base)
    alertas += await _maquinas(base, momento)
    alertas += await _sesiones(base, momento)
    alertas += await _no_volvieron_del_descanso(base, momento)
    alertas += await _fuera_de_corrida(base, momento)
    alertas += await _repesca_incompleta(base, momento)
    alertas += await _maquinas_que_fallan_siempre(base)
    alertas += await _maquinas_desactualizadas(base, momento, version_esperada)
    alertas += _version_esperada_desconocida(version_esperada, reloj or time.monotonic)

    urgentes = sum(1 for a in alertas if a.nivel is Nivel.URGENTE)
    if urgentes:
        log.warning("alertas_urgentes", cantidad=urgentes)

    orden = {Nivel.URGENTE: 0, Nivel.AVISO: 1}
    return sorted(alertas, key=lambda a: orden[a.nivel])


async def _selector_roto(base, ahora: datetime) -> list[Alerta]:
    """El DOM de WhatsApp cambió. Es cuestión de cuándo, no de si.

    Urgente porque frena la corrida entera: todos los envíos siguientes tienen
    exactamente el mismo problema, y hasta que alguien toque `selectores.py` no
    sale nada.
    """
    reciente = ahora - timedelta(hours=24)
    cuantos = await base["jobs"].count_documents(
        {"codigo": str(cola.Codigo.SELECTOR_ROTO), "terminado_en": {"$gte": reciente}}
    )
    if not cuantos:
        return []
    return [
        Alerta(
            Nivel.URGENTE,
            "selector_roto",
            "WhatsApp Web cambió",
            f"{cuantos} envíos fallaron porque la página ya no es la que el sistema conoce.",
            "Hay que actualizar los selectores. Hasta entonces no va a salir ningún mensaje.",
        )
    ]


async def _sin_confirmar(base, ahora: datetime) -> list[Alerta]:
    """⚠️ La peor de todas: puede haber salido y puede que no.

    Se apretó enviar y el mensaje no apareció en el hilo. No es "no salió": es
    "no sabemos". Por eso no se reintenta —mandarlo dos veces sería peor— y por
    eso alguien tiene que abrir ese chat y mirar con los ojos.
    """
    reciente = ahora - timedelta(hours=24)
    mensajes = (
        await base["mensajes"]
        .find(
            {
                "estado": str(Estado.DESCARTADO),
                "motivo": str(Motivo.SIN_CONFIRMAR),
                "creado_en": {"$gte": reciente},
            }
        )
        .to_list(None)
    )

    if not mensajes:
        return []

    contactos = ", ".join(m["contacto_nombre"] or m["contacto_id"] for m in mensajes[:3])
    return [
        Alerta(
            Nivel.URGENTE,
            "sin_confirmar",
            "Hay mensajes que no se pudieron confirmar",
            f"{len(mensajes)} mensajes se enviaron sin que el sistema pudiera ver "
            f"que llegaron: {contactos}.",
            "Abrí esos chats y fijate si el mensaje está. Puede haber salido, y puede que no.",
        )
    ]


async def _enviado_a_no_contactar(base, ahora: datetime) -> list[Alerta]:
    """Salió un mensaje a un contacto marcado `XX` (D50) con el envío automático (D52).

    Es la falla que el switch existe para no cometer: la familia o el equipo
    del vendedor recibió un seguimiento comercial. La etiqueta la detecta el
    backend en código, así que esto no depende de que el modelo la haya visto.
    """
    reciente = ahora - timedelta(hours=24)
    enviados = (
        await base["mensajes"]
        .find(
            {
                "estado": str(Estado.ENVIADO),
                "senales": "ETIQUETA_NO_CONTACTAR",
                "creado_en": {"$gte": reciente},
            }
        )
        .to_list(None)
    )
    if not enviados:
        return []
    contactos = ", ".join(m.get("contacto_nombre") or m["contacto_id"] for m in enviados[:3])
    return [
        Alerta(
            Nivel.URGENTE,
            "enviado_a_no_contactar",
            "Salió un mensaje a un contacto marcado XX",
            f"{len(enviados)} mensajes se enviaron a contactos que el vendedor marcó como "
            f"no contactar: {contactos}.",
            "Apagá el envío automático en Configuración hasta entender por qué, y avisale "
            "al vendedor de esa máquina.",
        )
    ]


async def _canario(base) -> list[Alerta]:
    """Los tres primeros fallaron y el sistema se frenó solo.

    Lleva la corrida (D31): la alerta trae al lado el botón que la resuelve
    —"ya lo miré, continuar"— en vez de quedar encendida sin salida, que es
    lo que pasó el 26/08.
    """
    frenadas = await base["corridas"].find({"estado": "frenada"}).to_list(None)
    return [
        Alerta(
            Nivel.URGENTE,
            "canario_fallido",
            "Una corrida se frenó sola",
            "Los primeros tres envíos fallaron, así que el sistema no soltó el resto.",
            "Mirá por qué fallaron antes de reanudar. Frenar costó menos que enterarse al final.",
            corrida_id=str(corrida["_id"]),
        )
        for corrida in frenadas
    ]


async def _maquinas(base, ahora: datetime) -> list[Alerta]:
    """Máquinas caídas con trabajo esperando, y máquinas degradadas.

    Una Mac apagada no es noticia: por eso el agente consulta en vez de recibir,
    y el job la espera. Se avisa cuando **hay trabajo encolado** para ella: ahí
    sí hay alguien esperando algo que no está pasando.
    """
    alertas: list[Alerta] = []
    corte = ahora - timedelta(minutes=MINUTOS_CAIDA)

    for vendedor in await base["vendedores"].find({}).to_list(None):
        maquina = vendedor["maquina"]

        # El freno del canario va ANTES del filtro de pausadas: una máquina
        # frenada cuenta como pausada, y sin esto su alerta no existiría — la
        # Mac quedaría muda justo cuando el sistema la frenó solo (D35).
        if vendedor.get("frenado_por_canario_en") is not None:
            alertas.append(
                Alerta(
                    Nivel.URGENTE,
                    "maquina_frenada_por_canario",
                    f"{vendedor.get('nombre') or maquina} se frenó sola",
                    "Sus primeros envíos de la corrida fallaron, así que sus envíos "
                    "pendientes no salen. Las demás máquinas siguen.",
                    "Mirá por qué fallaron. Reanudar o cancelar la corrida suelta el freno.",
                    maquina=maquina,
                )
            )
            continue

        # Sin cuota (D60): también antes del filtro de pausadas, por lo mismo.
        # Aviso y no urgente: vuelve sola, y no hay nada que hacer.
        sin_cuota = vendedores.sin_cuota_hasta(vendedor, ahora=ahora)
        if sin_cuota is not None and vendedor.get("activo"):
            vuelve = sin_cuota.astimezone(HUSO_COMERCIAL).strftime("%H:%M")
            alertas.append(
                Alerta(
                    Nivel.AVISO,
                    "maquina_sin_cuota",
                    f"{vendedor.get('nombre') or maquina} se quedó sin cuota de Claude",
                    f"Se pausó sola para no gastar de más. Vuelve a las {vuelve}; lo que le "
                    "faltó lo completa la repesca.",
                    "No hace falta hacer nada. Si se cambió la cuenta de Claude de esa "
                    "computadora, se puede quitar la pausa desde su tarjeta.",
                    maquina=maquina,
                )
            )
            continue

        if vendedores.esta_pausada(vendedor, ahora=ahora):
            continue

        latido = vendedor.get("ultimo_latido")
        caida = latido is None or latido < corte

        if caida:
            pendientes = await base["jobs"].count_documents(
                {"maquina": maquina, "estado": str(cola.EstadoJob.PENDIENTE)}
            )
            if pendientes:
                alertas.append(
                    Alerta(
                        Nivel.URGENTE,
                        "maquina_caida",
                        f"{vendedor.get('nombre') or maquina} no responde",
                        f"Tiene {pendientes} trabajos esperando y no da señales "
                        f"hace más de {MINUTOS_CAIDA} minutos.",
                        "Fijate si la computadora está prendida y con sesión iniciada.",
                        maquina=maquina,
                    )
                )
            continue

        fallando = sorted(
            n for n, estado in (vendedor.get("diagnostico") or {}).items() if estado == "falla"
        )

        # La sesión dedicada vencida tiene alerta propia (D24): es la falla que
        # nadie ve venir —una segunda sesión que el vendedor no mira— y tiene
        # una acción concreta. Metida en la lista genérica de chequeos se
        # perdería justo cuando más sirve: antes de encolar la corrida.
        if "whatsapp_sesion" in fallando:
            fallando.remove("whatsapp_sesion")
            alertas.append(
                Alerta(
                    Nivel.URGENTE,
                    "sesion_dedicada_vencida",
                    f"Venció la sesión del motor de {vendedor.get('nombre') or maquina}",
                    "El navegador que deja los borradores perdió su sesión: cualquier envío "
                    "va a fallar con SESION_CAIDA hasta re-vincular.",
                    "En esa Mac: correr el agente con --vincular y escanear el QR "
                    "desde el teléfono del vendedor.",
                    maquina=maquina,
                )
            )

        # D66.4: el Chrome de la máquina no tiene la extensión y WhatsApp en el
        # mismo perfil. El agente ya probó abrir el bueno; lo que queda lo tiene
        # que hacer una persona, y la máquina sabe decir qué.
        if "perfiles" in fallando:
            fallando.remove("perfiles")
            que_dice = (vendedor.get("diagnostico_detalle") or {}).get("perfiles")
            alertas.append(
                Alerta(
                    Nivel.AVISO,
                    "chrome_sin_perfil",
                    f"El Chrome de {vendedor.get('nombre') or maquina} no está listo",
                    que_dice
                    or "Ningún perfil de Chrome tiene la extensión de Claude y WhatsApp juntos.",
                    "Lo tiene que arreglar alguien en esa computadora: la máquina ya "
                    "probó abrir sola el perfil correcto.",
                    maquina=maquina,
                )
            )

        if fallando:
            alertas.append(
                Alerta(
                    Nivel.AVISO,
                    "maquina_degradada",
                    f"{vendedor.get('nombre') or maquina} está a medias",
                    f"No pasa estos chequeos: {', '.join(fallando)}.",
                    "No va a tomar envíos hasta que se resuelvan.",
                    maquina=maquina,
                )
            )

    return alertas


# Cuánto antes de la corrida programada se avisa que una máquina sigue dormida
# desde el descanso (D64). La despierta el vendedor cuando llega; antes de esto,
# que esté dormida es lo esperado.
MINUTOS_ANTES_DE_LA_CORRIDA = 60


async def _no_volvieron_del_descanso(base, ahora: datetime) -> list[Alerta]:
    """Falta una hora para la corrida y una máquina sigue dormida desde el descanso (D64).

    Urgente: si nadie la despierta, queda afuera de la corrida (D59). Sólo en
    la hora previa a una corrida programada de hoy: antes, que esté dormida es
    lo esperado —la despierta el vendedor cuando llega al negocio—.
    """
    from app.core import configuracion, horarios
    from app.core.programacion import minutos_desde_la_hora

    config = await configuracion.obtener(base)
    programa = config.get("programacion") or {}
    if not programa.get("activa"):
        return []
    if ahora.astimezone(HUSO_COMERCIAL).isoweekday() not in (programa.get("dias") or []):
        return []
    if not -MINUTOS_ANTES_DE_LA_CORRIDA <= minutos_desde_la_hora(programa, ahora) < 0:
        return []

    alertas: list[Alerta] = []
    for vendedor in await base["vendedores"].find({"activo": True}).to_list(None):
        if not horarios.dormida_desde_el_descanso(config, vendedor.get("ultimo_latido"), ahora):
            continue
        maquina = vendedor["maquina"]
        alertas.append(
            Alerta(
                Nivel.URGENTE,
                "maquina_dormida_antes_de_la_corrida",
                f"{vendedor.get('nombre') or maquina} sigue dormida",
                f"La corrida es a las {programa.get('hora')} y la computadora sigue suspendida "
                "desde el descanso. Si nadie la despierta, queda afuera.",
                "Que el vendedor la despierte: con mover el mouse o tocar una tecla alcanza.",
                maquina=maquina,
            )
        )
    return alertas


def _ultimos(vendedor: dict, campo: str) -> str:
    """Los últimos cuatro dígitos: alcanzan para reconocer el número sin escribirlo entero."""
    return str(vendedor.get(campo) or "")[-4:]


async def _sesiones(base, ahora: datetime) -> list[Alerta]:
    """Las sesiones de cada máquina activa (D69-D73).

    Urgente lo que frena trabajo o pide al dueño: la línea equivocada, Claude
    Code sin sesión, un vendedor esperando el código de Claude, y WhatsApp caído
    según un job (la máquina queda afuera de la corrida). Aviso lo que no la saca
    de la corrida: la extensión caída (D76) y lo que dijo la lectura del disco.
    """
    from app.core import configuracion

    config = await configuracion.obtener(base)
    token = await conexiones.leer_token(base)
    alertas: list[Alerta] = []

    if token is not None:
        cargado = conexiones._utc(token.get("cargado_en"))
        if cargado is not None:
            vence = cargado + timedelta(days=conexiones.DIAS_TOKEN)
            if vence - ahora <= timedelta(days=conexiones.DIAS_AVISO_TOKEN):
                alertas.append(
                    Alerta(
                        Nivel.AVISO,
                        "token_claude_por_vencer",
                        "El token de Claude está por vencer",
                        f"Se cargó el {cargado.astimezone(HUSO_COMERCIAL):%d/%m/%Y} y dura un "
                        "año. Cuando venza, ninguna máquina va a poder usar Claude Code.",
                        "En una computadora con Claude Code: `claude setup-token`, y pegá el "
                        "resultado en Ajustes → Sistema → Token de Claude.",
                    )
                )

    for vendedor in await base["vendedores"].find({"activo": True}).to_list(None):
        maquina = vendedor["maquina"]
        nombre = vendedor.get("nombre") or maquina
        sesiones = vendedor.get("sesiones") or {}

        if conexiones.linea_equivocada(vendedor):
            alertas.append(
                Alerta(
                    Nivel.URGENTE,
                    "linea_equivocada",
                    f"El WhatsApp de {nombre} no es su línea",
                    f"La computadora tiene vinculado el …{_ultimos(vendedor, 'numero_vinculado')} "
                    f"y la máquina es del …{_ultimos(vendedor, 'telefono_linea')}. "
                    "Está frenada: no toma trabajo hasta que coincidan.",
                    "Que el vendedor cierre esa sesión desde su teléfono y vuelva a conectar "
                    "con el suyo. Si el número de la máquina está mal, corregilo en su tarjeta.",
                    maquina=maquina,
                )
            )

        pedido = conexiones.ultima_accion(
            vendedor,
            ("abrir_claude",),
            desde=ahora - timedelta(minutes=conexiones.MINUTOS_RECONEXION_CLAUDE),
        )
        extension = sesiones.get("claude_extension") or {}
        resuelta = (
            pedido is not None
            and extension.get("estado") == conexiones.OK
            and (conexiones._utc(extension.get("desde")) or ahora)
            >= conexiones._utc(pedido["pedida_en"])
        )
        if pedido is not None and not resuelta:
            alertas.append(
                Alerta(
                    Nivel.URGENTE,
                    "reconexion_claude",
                    f"{nombre} está entrando a Claude",
                    "Va a llegar un código por mail a la cuenta compartida de Claude. "
                    "El vendedor lo está esperando frente a la computadora.",
                    "Pasale el código que llegue al mail de la cuenta.",
                    maquina=maquina,
                )
            )

        if conexiones.estado_de(vendedor, "claude_cli") == conexiones.CAIDA:
            alertas.append(
                Alerta(
                    Nivel.URGENTE,
                    "claude_code_sin_sesion",
                    f"Claude Code no tiene sesión en {nombre}",
                    "Ningún trabajo de esa computadora puede usar Claude hasta resolverlo.",
                    (
                        "El token del panel le llega en el próximo latido; si sigue, "
                        "renovalo en Ajustes → Sistema."
                        if token is not None
                        else "Cargá el token de Claude en Ajustes → Sistema: llega solo a "
                        "todas las máquinas."
                    ),
                    maquina=maquina,
                )
            )

        dedicado = conexiones.lee_con_dedicado(vendedor)
        for sesion, codigo, que in (
            ("whatsapp", "whatsapp_desconectado", "WhatsApp"),
            ("claude_extension", "claude_desconectado", "la extensión de Claude"),
        ):
            if dedicado:
                break  # D74: lee con el navegador dedicado; éstas no se usan
            observacion = sesiones.get(sesion) or {}
            if observacion.get("estado") != conexiones.CAIDA:
                continue
            if sesion == "claude_extension" and pedido is not None and not resuelta:
                continue  # ya la cubre "está entrando a Claude"
            es_extension = sesion == "claude_extension"
            #  D76: la extensión caída no saca a la máquina de las corridas.
            frena = not es_extension and observacion.get("fuente") in conexiones.CON_AUTORIDAD
            alertas.append(
                Alerta(
                    Nivel.URGENTE if frena else Nivel.AVISO,
                    codigo,
                    f"Se desconectó {que} de {nombre}",
                    (
                        "Queda afuera de las corridas hasta que se reconecte."
                        if frena
                        else "Entra igual a las corridas y se intenta usarla. Si la "
                        "reconectaste, se corrige con el próximo trabajo que salga bien."
                        if es_extension
                        else "La computadora lo detectó; sigue trabajando hasta confirmarlo."
                    )
                    + (f" ({observacion.get('detalle')})" if observacion.get("detalle") else ""),
                    "Que el vendedor abra la página de Conexiones y apriete «Volver a conectar».",
                    maquina=maquina,
                )
            )

        if (
            ((config.get("modo_borrador") or "playwright") != "extension" or dedicado)
            and conexiones.estado_de(vendedor, "whatsapp_motor") == conexiones.CAIDA
            and "whatsapp_sesion" not in (vendedor.get("diagnostico") or {})
        ):
            #  Con el chequeo `whatsapp_sesion` en el diagnóstico, la alerta
            #  `sesion_dedicada_vencida` de `_maquinas` ya lo dice.
            alertas.append(
                Alerta(
                    Nivel.AVISO,
                    "whatsapp_motor_desconectado",
                    f"Se desconectó el WhatsApp del motor de {nombre}",
                    "El navegador dedicado perdió su sesión.",
                    "Que el vendedor apriete «Volver a conectar» en la página de Conexiones.",
                    maquina=maquina,
                )
            )

    return alertas


async def _fuera_de_corrida(base, ahora: datetime) -> list[Alerta]:
    """La última corrida dejó afuera a una máquina por falta de señales (D59).

    Sólo mientras la máquina siga callada: cuando vuelve, entra en la próxima
    corrida y la alerta ya no pide nada. El registro de quién quedó afuera
    sigue en el detalle de la corrida.
    """
    from app.core import configuracion, horarios

    if horarios.en_descanso(await configuracion.obtener(base), ahora):
        return []  # D64: de noche todas están calladas a propósito
    corrida = await base["corridas"].find_one(sort=[("creada_en", -1)])
    if corrida is None or corrida["creada_en"] < ahora - timedelta(hours=24):
        return []
    afuera = [
        (e["maquina"], "no daba señales cuando se largó")
        for e in corrida.get("maquinas_excluidas") or []
        if e.get("motivo") == "sin_latido"
    ] + [
        (a["maquina"], "dejó de dar señales a mitad de la corrida")
        for a in corrida.get("maquinas_ausentes") or []
    ]
    if not afuera:
        return []

    corte = ahora - timedelta(minutes=MINUTOS_CAIDA)
    alertas: list[Alerta] = []
    vistos: set[str] = set()
    for maquina, por_que in afuera:
        if maquina in vistos:
            continue
        vistos.add(maquina)
        vendedor = await base["vendedores"].find_one({"maquina": maquina})
        if vendedor is None or not vendedor.get("activo"):
            continue
        latido = vendedor.get("ultimo_latido")
        if latido is not None and latido >= corte:
            continue
        alertas.append(
            Alerta(
                Nivel.AVISO,
                "maquina_fuera_de_corrida",
                f"{vendedor.get('nombre') or maquina} quedó afuera de la corrida",
                f"La computadora {por_que}. La corrida siguió y terminó con las demás.",
                "Fijate si está prendida y con sesión iniciada. Cuando vuelva, entra sola "
                "en la próxima corrida.",
                corrida_id=str(corrida["_id"]),
                maquina=maquina,
            )
        )
    return alertas


async def _repesca_incompleta(base, ahora: datetime) -> list[Alerta]:
    """La repesca de hoy terminó y una máquina sigue corta sin que se sepa por qué (D61).

    "Por qué" es la última tanda de esa máquina en la repesca: si terminó en
    "no quedaban chats", hizo todo lo que había; si se quedó sin cuota, ya
    tiene su propio aviso. Lo que queda es lo que alguien tiene que mirar.
    """
    from app.core import mensajes, repesca

    revision = await repesca.ultima_revision(base, ahora=ahora)
    if revision is None or not revision.get("corrida_id"):
        return []
    from bson import ObjectId

    corrida_id = ObjectId(revision["corrida_id"])
    if await base["jobs"].count_documents(
        {"corrida_id": corrida_id, "estado": {"$in": ["pendiente", "tomado"]}}, limit=1
    ):
        return []
    corrida = await base["corridas"].find_one({"_id": corrida_id}) or {}
    finales = {
        t["maquina"]: t.get("fin")
        for t in corrida.get("tandas") or []
        if isinstance(t, dict) and t.get("maquina")
    }

    alertas: list[Alerta] = []
    for item in revision["maquinas"]:
        if item.get("resultado") != "repescada":
            continue
        maquina = item["maquina"]
        if finales.get(maquina) in repesca.SIN_CHATS:
            continue
        vendedor = await base["vendedores"].find_one({"maquina": maquina}) or {}
        if vendedores.sin_cuota_hasta(vendedor, ahora=ahora) is not None:
            continue
        dejados = await mensajes.borradores_dejados_hoy(base, maquina, ahora=ahora)
        if dejados >= int(item.get("tope") or 0):
            continue
        alertas.append(
            Alerta(
                Nivel.AVISO,
                "repesca_incompleta",
                f"{item.get('nombre') or maquina} no completó el día",
                f"Dejó {dejados} de {item.get('tope')} borradores, también después de la repesca.",
                "Mirá en la corrida cómo terminó su última tanda.",
                corrida_id=str(corrida_id),
                maquina=maquina,
            )
        )
    return alertas


async def _maquinas_que_fallan_siempre(base) -> list[Alerta]:
    """Una máquina cuyos últimos jobs fallaron todos, con el motivo del último.

    Existe por el 09/09: dos de tres máquinas fallaron cada tanda de la tarde
    con `ERROR_INESPERADO` y el panel no dijo nada — la corrida terminó en
    verde con lo que dejó la tercera. El motivo lo había mandado el agente en
    cada reporte; nadie lo miraba.
    """
    alertas: list[Alerta] = []
    for vendedor in await base["vendedores"].find({}).to_list(None):
        maquina = vendedor["maquina"]
        ultimos = (
            await base["jobs"]
            .find(
                {
                    "maquina": maquina,
                    "estado": {"$in": [str(cola.EstadoJob.LISTO), str(cola.EstadoJob.FALLIDO)]},
                },
                {"estado": 1, "codigo": 1, "detalle.motivo": 1, "tipo": 1},
            )
            .sort("terminado_en", -1)
            .limit(JOBS_SEGUIDOS_FALLIDOS)
            .to_list(None)
        )
        if len(ultimos) < JOBS_SEGUIDOS_FALLIDOS:
            continue
        if any(j.get("estado") != str(cola.EstadoJob.FALLIDO) for j in ultimos):
            continue
        #  Cancelados a mano no cuentan: eso lo decidió una persona. Tampoco los
        #  que cerró el mantenimiento por ausencia o por el techo (D59): no son
        #  fallas de lo que la máquina hizo, y la ausencia tiene su alerta.
        if all(j.get("codigo") in _NO_SON_FALLAS for j in ultimos):
            continue

        ultimo = ultimos[0]
        motivo = str((ultimo.get("detalle") or {}).get("motivo") or "").strip()
        codigo = str(ultimo.get("codigo") or "sin código")
        alertas.append(
            Alerta(
                Nivel.URGENTE,
                "maquina_falla_siempre",
                f"{vendedor.get('nombre') or maquina} falla todo lo que toma",
                f"Sus últimos {len(ultimos)} trabajos terminaron en {codigo}"
                + (f": {motivo[:160]}" if motivo else ".")
                + " Las corridas siguen sin ella y nadie lo nota hasta contar los borradores.",
                "Mirá el motivo en la corrida y los chequeos de la máquina. Si habla de "
                "Chrome o del deviceId, es esa computadora; si no, avisá.",
                maquina=maquina,
            )
        )
    return alertas


async def _maquinas_desactualizadas(base, ahora: datetime, version_esperada: str) -> list[Alerta]:
    """Máquinas que corren otro commit que el que fija el panel (D45).

    Sólo las que reportaron un sha y están vivas: una apagada se va a poner al
    día cuando la prendan, y una que dice `0.1.0` nunca se instaló con el
    actualizador — eso lo dice la tarjeta, no una alerta. Y se les da
    `HORAS_PARA_ACTUALIZARSE` desde su último arranque: el actualizador corre
    cada hora, no al instante.
    """
    if not version_esperada:
        return []
    from app.core import configuracion, horarios

    #  D63: con la actualización programada, la máquina se pone al día en la
    #  ventana del día. Sólo está atrasada si esa versión ya se conocía cuando
    #  empezó la última ventana y la ventana ya terminó.
    config = await configuracion.obtener(base)
    if horarios.programada(config) and not horarios.actualizar_ya(config, ahora):
        inicio, fin = horarios.ultima_ventana(config, ahora)
        vista = versiones.vista_desde(version_esperada)
        if ahora < fin or vista is None or vista > inicio:
            return []
    alertas: list[Alerta] = []
    corte = ahora - timedelta(hours=HORAS_PARA_ACTUALIZARSE)
    for vendedor in await base["vendedores"].find({}).to_list(None):
        latido = vendedor.get("ultimo_latido")
        if latido is None or latido < ahora - timedelta(minutes=MINUTOS_CAIDA):
            continue
        reportada = vendedor.get("version_agente")
        if versiones.coincide(reportada, version_esperada) is not False:
            continue
        #  Cuándo reportó esa versión: el registro es al arrancar, y arranca
        #  cuando el actualizador lo reinicia. Si fue hace poco, todavía puede
        #  estar bajando la nueva.
        registrada_en = vendedor.get("version_registrada_en")
        if registrada_en is not None and registrada_en > corte:
            continue
        maquina = vendedor["maquina"]
        alertas.append(
            Alerta(
                Nivel.AVISO,
                "maquina_desactualizada",
                f"{vendedor.get('nombre') or maquina} corre otra versión",
                f"Reporta {str(reportada)[:20]} y el panel fija {version_esperada[:7]}. "
                f"Lleva más de {HORAS_PARA_ACTUALIZARSE} horas sin ponerse al día.",
                "En esa computadora, mirá el log del actualizador "
                "(~/Library/Logs/centonara/actualizador.log en Mac): ahí dice por qué no pudo.",
                maquina=maquina,
            )
        )
    return alertas


def _version_esperada_desconocida(
    version_esperada: str, reloj: Callable[[], float]
) -> list[Alerta]:
    """El backend lleva más de una hora sin poder resolver `main` (D53).

    Es la falla silenciosa del actualizador: las máquinas preguntan qué versión
    toca, el backend contesta "no sé", y ellas —correctamente— no se mueven. La
    tarjeta de cada máquina dice `al día` porque no hay con qué compararla, y
    un push queda en GitHub sin llegar a ninguna Mac. Sólo aplica cuando el
    panel no fijó un sha: con uno fijado, GitHub no hace falta.
    """
    if version_esperada:
        return []
    desde = versiones.desconocida_desde()
    if desde is None:
        return []
    horas = (reloj() - desde) / 3600
    if horas < HORAS_SIN_RESOLVER_VERSION:
        return []
    return [
        Alerta(
            Nivel.AVISO,
            "version_esperada_desconocida",
            "No se sabe qué versión del agente toca",
            f"Hace {horas:.0f} h que GitHub no le contesta al servidor qué commit hay en la "
            "rama. Las máquinas siguen con lo que tienen y ninguna actualización les llega.",
            "En Render, cargar un GITHUB_TOKEN de sólo lectura en el backend (la API sin "
            "token tiene 60 consultas por hora por IP compartida). Si ya está, revisar la red.",
        )
    ]
