"""Los endpoints que consume el panel.

Contrato en `docs/02-ARQUITECTURA.md` §4.2.

Quien usa esto es una o dos personas no técnicas de una empresa que vende
materiales. El dueño entra al mediodía, mira, aprieta y se va. Eso condiciona
las respuestas: lo que devuelven ya viene masticado —"online" en vez de una
marca de tiempo para restar, "qué chequeo falló" en vez de un diccionario— para
que la pantalla no tenga que decidir nada.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, Literal

from bson import ObjectId
from bson.errors import InvalidId
from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app import db
from app.config import Configuracion, obtener_configuracion
from app.core import (
    alertas,
    auditoria,
    conexiones,
    configuracion,
    contactos,
    corridas,
    horarios,
    mantenimiento,
    mensajes,
    metricas,
    programacion,
    repesca,
    sesion,
    validacion,
    vendedores,
    versiones,
    vetados,
)
from app.logging import obtener_logger

log = obtener_logger(__name__)

router = APIRouter(prefix="/api", tags=["panel"])

# Cuánto puede pasar sin latido antes de mostrar una máquina como caída.
# El agente late cada 30 s: dos ventanas de margen para no pintar de rojo una
# Mac por un latido que se perdió.
SEGUNDOS_SIN_LATIDO = 90


# ---------------------------------------------------------------------------
# Sesión
# ---------------------------------------------------------------------------


class Estricto(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Ingreso(Estricto):
    clave: Annotated[str, Field(max_length=200)]


async def sesion_valida(
    config: Annotated[Configuracion, Depends(obtener_configuracion)],
    sesion_cookie: Annotated[str | None, Cookie(alias=sesion.NOMBRE_COOKIE)] = None,
) -> bool:
    if sesion.verificar(config.sesion_secret, sesion_cookie) is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "sesión inválida o vencida")
    return True


Autenticado = Annotated[bool, Depends(sesion_valida)]


@router.post("/sesion")
async def ingresar(
    cuerpo: Ingreso,
    respuesta: Response,
    config: Annotated[Configuracion, Depends(obtener_configuracion)],
) -> dict[str, Any]:
    """Login. Una contraseña, una cookie firmada."""
    if not sesion.clave_correcta(config.panel_password, cuerpo.clave):
        log.warning("ingreso_rechazado")
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "contraseña incorrecta")

    respuesta.set_cookie(
        sesion.NOMBRE_COOKIE,
        sesion.emitir(config.sesion_secret),
        max_age=sesion.DURACION_SEGUNDOS,
        # `httponly`: el JavaScript de la página no la puede leer, así que un
        # script inyectado no se la lleva.
        httponly=True,
        # `samesite=lax`: no viaja en peticiones que arranquen desde otro sitio.
        samesite="lax",
        # En local va por http y la cookie tiene que llegar igual.
        secure=config.entorno == "produccion",
    )
    return {"ok": True}


@router.delete("/sesion")
async def salir(respuesta: Response) -> dict[str, Any]:
    respuesta.delete_cookie(sesion.NOMBRE_COOKIE)
    return {"ok": True}


# ---------------------------------------------------------------------------
# Estado — la pantalla principal
# ---------------------------------------------------------------------------


def _resumir_maquina(
    vendedor: dict[str, Any],
    ahora: datetime,
    *,
    version_esperada: str = "",
    descanso_hasta: datetime | None = None,
    config: dict[str, Any] | None = None,
    token_hash: str | None = None,
) -> dict[str, Any]:
    """Una máquina, como la necesita la pantalla.

    El campo que importa es `chequeos_fallando`: el panel tiene que poder decir
    **qué** falta, no "error". Es la diferencia entre esto y el HTTP 502 mudo
    del MVP.

    `version_esperada` es el sha al que deberían converger todas (D45); con él
    se calcula `actualizada`, que es la respuesta a "¿cuál está atrasada?" — la
    pregunta que el 09/09 hubo que contestar leyendo logs.
    """
    latido = vendedor.get("ultimo_latido")
    online = latido is not None and (ahora - latido) < timedelta(seconds=SEGUNDOS_SIN_LATIDO)
    diagnostico = vendedor.get("diagnostico") or {}
    fallando = sorted(n for n, estado in diagnostico.items() if estado == "falla")

    return {
        "maquina": vendedor["maquina"],
        "nombre": vendedor.get("nombre", ""),
        "activo": bool(vendedor.get("activo")),
        "pausada": vendedores.esta_pausada(vendedor, ahora=ahora),
        # D60: pausada por el sistema porque Claude se quedó sin cuota. Va
        # aparte de `pausada` para que el panel diga "sin cuota hasta las 21".
        "sin_cuota_hasta": vendedores.sin_cuota_hasta(vendedor, ahora=ahora),
        "online": online,
        "ultimo_latido": latido,
        "puede_enviar": vendedores.puede_enviar(vendedor),
        "chequeos_fallando": fallando,
        "diagnostico": diagnostico,
        # D66.4: qué dice la máquina de cada chequeo que falla, cuando lo dice.
        "diagnostico_detalle": vendedor.get("diagnostico_detalle") or {},
        "version_agente": vendedor.get("version_agente"),
        # El commit que debería correr, y si lo corre. `None` cuando no hay con
        # qué comparar: una máquina que nunca reportó un sha no está
        # "desactualizada", está sin instalar con el actualizador.
        "version_esperada": version_esperada or None,
        "actualizada": versiones.coincide(vendedor.get("version_agente"), version_esperada),
        # El modo resuelto que reportó el agente al arrancar (D30). Una Mac en
        # `simulado` falla todos los envíos con CHAT_NO_ABRE: verlo acá evita
        # diagnosticarlo por ssh, como pasó el 26/08.
        "modo_agente": vendedor.get("modo_agente"),
        # Cómo quedó la tarea del actualizador en esa máquina (D63): "ok",
        # "cada_hora" o "falla: …". `None` en un agente viejo.
        "horario_actualizador": vendedor.get("horario_actualizador"),
        # D64: hasta cuándo descansa (las máquinas se duermen a la hora del
        # descanso; sin esto el panel las mostraría "sin conexión"), si sigue
        # dormida desde el descanso esperando al vendedor, y cómo le fue al
        # agente: "suspende" o "descansa_sin_suspender".
        "descansando_hasta": descanso_hasta,
        "dormida": not online
        and descanso_hasta is None
        and horarios.dormida_desde_el_descanso(config or {}, latido, ahora),
        "descanso_estado": vendedor.get("descanso_estado"),
        "tope_diario": vendedor.get("tope_diario", 20),
        # El avance del barrido histórico de esta máquina (D27), si arrancó.
        "barrido": vendedor.get("barrido"),
        # El cursor de la ventana (D43), si recorre del más viejo hacia hoy.
        "ventana": vendedor.get("ventana"),
        # D69: las cuatro sesiones como las ve la máquina, y sus últimos cambios
        # (los más nuevos primero). Los dos semáforos son los de la página pública.
        "sesiones": vendedor.get("sesiones") or {},
        "sesiones_historial": list(reversed(vendedor.get("sesiones_historial") or []))[:30],
        "semaforos": {
            "whatsapp": conexiones.semaforo_whatsapp(vendedor, config or {}),
            "claude": conexiones.semaforo_claude(vendedor),
        },
        # D72: la línea de la máquina y la que WhatsApp tiene vinculada.
        "telefono_linea": vendedor.get("telefono_linea"),
        "numero_vinculado": vendedor.get("numero_vinculado"),
        "linea_equivocada": conexiones.linea_equivocada(vendedor),
        # D73: si usa el token del panel. `None` sin token cargado.
        "claude_token_al_dia": (
            vendedor.get("claude_token_hash") == token_hash if token_hash else None
        ),
        # D74: con qué lee WhatsApp, y si puede leer con el navegador dedicado
        # ("ok", "falta: …", o `None` en un agente viejo).
        "motor_lectura": conexiones.motor_lectura(vendedor),
        "lector_dedicado": vendedor.get("lector_dedicado"),
    }


@router.get("/estado")
async def estado(
    _: Autenticado,
    ajustes: Annotated[Configuracion, Depends(obtener_configuracion)],
) -> dict[str, Any]:
    """Todo lo que la pantalla principal necesita, en una sola llamada."""
    base = db.obtener_base()
    ahora = datetime.now(UTC)
    config = await configuracion.obtener(base)

    # Una sola resolución para todas las máquinas (D45): con caché, así que
    # pintar el panel no le pega a GitHub cada vez.
    esperada = await versiones.esperada(
        config, repo=ajustes.repo_github, rama=ajustes.rama_agente, token=ajustes.github_token
    )
    token = await conexiones.leer_token(base)
    maquinas = [
        _resumir_maquina(
            v,
            ahora,
            version_esperada=esperada.sha,
            descanso_hasta=horarios.descanso_hasta(config, ahora),
            config=config,
            token_hash=token["hash"] if token else None,
        )
        for v in await base["vendedores"].find({}).sort("maquina", 1).to_list(None)
    ]

    #  El día del vendedor, no el de UTC (D51): una corrida de las 17 cruza la
    #  medianoche UTC a las 21 y el contador se reiniciaba a mitad de tarde.
    desde_medianoche = mensajes.inicio_del_dia(ahora)
    enviados_hoy = await auditoria.contar(
        base, que=auditoria.Que.MENSAJE_ENVIADO, desde=desde_medianoche
    )

    permitidos = config.get("destinos_permitidos") or []
    proxima = programacion.proxima(config.get("programacion") or {}, ahora=ahora)
    return {
        "maquinas": maquinas,
        "corrida_en_curso": await corridas.en_curso(base),
        # La corrida programada (D51), si está prendida: la pantalla dice cuándo.
        "proxima_corrida": proxima,
        # La repesca (D61): cuándo es la próxima, y qué encontró la de hoy.
        "proxima_repesca": programacion.proxima(config.get("repesca") or {}, ahora=ahora),
        "revision_del_dia": await repesca.ultima_revision(base, ahora=ahora),
        # El envío automático (D52): la banda de arriba lo tiene que gritar.
        "envio_automatico": bool(config.get("envio_automatico")),
        # También la terminada: cuando la generación acaba, la pantalla tiene
        # que ofrecer revisar los borradores en vez de quedarse como si nada
        # hubiera pasado.
        "ultima_corrida": await corridas.ultima_corrida(base),
        "pausa_global": bool(config.get("pausa_global")),
        "enviados_hoy": enviados_hoy,
        # Lo que decide si el sistema puede alcanzar a alguien real (R4). La
        # pantalla lo usa para la banda de "modo prueba": mientras la lista no
        # esté abierta, esto NO es producción por más que el servidor lo sea.
        "destinos_abiertos": configuracion.TODOS in permitidos,
        "destinos_permitidos": len(permitidos),
    }


# ---------------------------------------------------------------------------
# Máquinas
# ---------------------------------------------------------------------------


class AltaMaquina(Estricto):
    maquina: Annotated[str, Field(min_length=2, max_length=40, pattern=r"^[a-z0-9][a-z0-9-]*$")]
    nombre: Annotated[str, Field(min_length=1, max_length=80)]
    telefono_linea: Annotated[str | None, Field(max_length=25)] = None
    tope_diario: Annotated[int, Field(ge=1, le=100)] = 20


class CambioMaquina(Estricto):
    activo: bool | None = None
    tope_diario: Annotated[int | None, Field(ge=1, le=100)] = None
    pausado_hasta: datetime | None = None
    acepto_condiciones: bool | None = None
    # Borra el cursor del barrido (D27): la próxima corrida en modo barrido
    # arranca del fondo del historial otra vez. No toca el anti-duplicado, así
    # que los ya contactados siguen sin recontactarse.
    reiniciar_barrido: bool | None = None
    # Lo mismo para el cursor de la ventana (D43): la próxima corrida del más
    # viejo hacia hoy vuelve al extremo viejo de la ventana.
    reiniciar_ventana: bool | None = None
    # D60: suelta la pausa por cuota antes de tiempo (por ejemplo, porque se
    # cambió la cuenta de Claude de esa máquina).
    quitar_pausa_cuota: bool | None = None
    # D72: el número de WhatsApp de la máquina, con el que se compara el
    # vinculado. Vacío lo borra (y apaga la verificación).
    telefono_linea: Annotated[str | None, Field(max_length=25)] = None
    # D74: con qué lee WhatsApp esta máquina. "dedicado" sólo si la máquina
    # reporta que tiene el lector instalado.
    motor_lectura: Literal["extension", "dedicado"] | None = None

    @field_validator("telefono_linea")
    @classmethod
    def _linea_a_e164(cls, numero: str | None) -> str | None:
        if numero is None or not numero.strip():
            return numero
        try:
            return contactos.normalizar(numero)
        except contactos.NumeroInvalido as error:
            raise ValueError(f"{numero!r}: {error}") from error


@router.post("/vendedores", status_code=status.HTTP_201_CREATED)
async def alta_maquina(cuerpo: AltaMaquina, _: Autenticado) -> dict[str, Any]:
    """Da de alta una máquina y devuelve su token **una sola vez**.

    Después de esto el token no se puede recuperar de ningún lado: se guarda
    hasheado. Si se pierde, se rota.
    """
    base = db.obtener_base()
    try:
        alta = await vendedores.dar_de_alta(
            base,
            maquina=cuerpo.maquina,
            nombre=cuerpo.nombre,
            telefono_linea=cuerpo.telefono_linea,
            tope_diario=cuerpo.tope_diario,
        )
    except vendedores.MaquinaDuplicada as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error

    await auditoria.registrar(
        base, que=auditoria.Que.MAQUINA_ALTA, quien="panel", detalle={"maquina": cuerpo.maquina}
    )
    return {
        "maquina": alta.maquina,
        "token": alta.token,
        "aviso": "Guardalo ahora: no se va a volver a mostrar.",
    }


@router.post("/vendedores/{maquina}/token")
async def rotar_token(maquina: str, _: Autenticado) -> dict[str, Any]:
    try:
        alta = await vendedores.rotar_token(db.obtener_base(), maquina)
    except vendedores.MaquinaDesconocida as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    return {"maquina": alta.maquina, "token": alta.token, "aviso": "El anterior dejó de servir."}


@router.patch("/vendedores/{maquina}")
async def editar_maquina(maquina: str, cuerpo: CambioMaquina, _: Autenticado) -> dict[str, Any]:
    base = db.obtener_base()
    cambios: dict[str, Any] = {}

    if cuerpo.activo is not None:
        cambios["activo"] = cuerpo.activo
    if cuerpo.tope_diario is not None:
        cambios["tope_diario"] = cuerpo.tope_diario
    if cuerpo.pausado_hasta is not None:
        cambios["pausado_hasta"] = cuerpo.pausado_hasta
    if cuerpo.quitar_pausa_cuota:
        cambios["pausa_cuota_hasta"] = None
    if cuerpo.telefono_linea is not None:
        cambios["telefono_linea"] = cuerpo.telefono_linea.strip() or None
    if cuerpo.motor_lectura is not None:
        if cuerpo.motor_lectura == conexiones.LECTURA_DEDICADO:
            actual = await base["vendedores"].find_one({"maquina": maquina}, {"lector_dedicado": 1})
            if actual is not None and not conexiones.lector_disponible(actual):
                raise HTTPException(
                    status.HTTP_409_CONFLICT,
                    "esta máquina todavía no tiene el lector dedicado listo: "
                    f"{(actual or {}).get('lector_dedicado') or 'no lo reportó'}",
                )
        cambios["motor_lectura"] = cuerpo.motor_lectura
        log.info("motor_lectura_cambiado", maquina=maquina, motor=cuerpo.motor_lectura)

    if cuerpo.acepto_condiciones is not None:
        # Se registra cuándo, no un booleano: el día que alguien pregunte "¿desde
        # cuándo sabe?", la respuesta tiene que ser una fecha.
        cambios["acepto_condiciones_en"] = datetime.now(UTC) if cuerpo.acepto_condiciones else None

    if not cambios and not cuerpo.reiniciar_barrido and not cuerpo.reiniciar_ventana:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "no hay nada que cambiar")

    operacion: dict[str, Any] = {}
    if cambios:
        operacion["$set"] = cambios
    if cuerpo.reiniciar_barrido:
        # Sin cursor, la próxima corrida en modo barrido vuelve al fondo del
        # historial. Los ya contactados siguen protegidos por el anti-duplicado.
        operacion.setdefault("$unset", {})["barrido"] = ""
        cambios["reiniciar_barrido"] = True
    if cuerpo.reiniciar_ventana:
        operacion.setdefault("$unset", {})["ventana"] = ""
        cambios["reiniciar_ventana"] = True

    resultado = await base["vendedores"].update_one({"maquina": maquina}, operacion)
    if resultado.matched_count == 0:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"no existe la máquina '{maquina}'")

    if cuerpo.reiniciar_barrido:
        log.info("barrido_reiniciado", maquina=maquina)
    if cuerpo.reiniciar_ventana:
        log.info("ventana_reiniciada", maquina=maquina)

    if cuerpo.acepto_condiciones:
        await auditoria.registrar(
            base,
            que=auditoria.Que.CONSENTIMIENTO_REGISTRADO,
            quien="panel",
            detalle={"maquina": maquina},
        )
    return {"ok": True, "cambios": sorted(cambios)}


_ACCION_DE = {"whatsapp": "abrir_whatsapp", "claude": "abrir_claude", "verificar": "verificar"}


@router.post("/vendedores/{maquina}/reconectar/{tipo}", status_code=status.HTTP_202_ACCEPTED)
async def reconectar_maquina(
    maquina: str, tipo: Literal["whatsapp", "claude", "verificar"], _: Autenticado
) -> dict[str, Any]:
    """Lo mismo que el botón de la página pública, apretado por el dueño (D70)."""
    base = db.obtener_base()
    vendedor = await base["vendedores"].find_one({"maquina": maquina})
    if vendedor is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"no existe la máquina '{maquina}'")
    accion = _ACCION_DE[tipo]
    config = await configuracion.obtener(base)
    datos = (
        {"mail": str(config.get("cuenta_claude_mail") or "")} if accion == "abrir_claude" else {}
    )
    try:
        await conexiones.pedir(base, vendedor, accion, datos=datos, quien="panel")
    except conexiones.DemasiadoPronto as error:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, str(error)) from error
    await auditoria.registrar(
        base,
        que=auditoria.Que.RECONEXION_PEDIDA,
        quien="panel",
        detalle={"maquina": maquina, "tipo": tipo},
    )
    return {"ok": True}


class TokenClaude(Estricto):
    token: Annotated[str, Field(min_length=1, max_length=400)]


async def _resumen_token(base) -> dict[str, Any]:
    maquinas = await base["vendedores"].find({}).to_list(None)
    return conexiones.resumen_token(await conexiones.leer_token(base), maquinas)


@router.get("/sistema/token-claude")
async def ver_token_claude(_: Autenticado) -> dict[str, Any]:
    """Si hay token, desde cuándo y cuántas máquinas lo usan. **Nunca el valor** (D73)."""
    return await _resumen_token(db.obtener_base())


@router.post("/sistema/token-claude")
async def cargar_token_claude(cuerpo: TokenClaude, _: Autenticado) -> dict[str, Any]:
    """Guarda el token de `claude setup-token`; llega a las máquinas en su próximo latido."""
    base = db.obtener_base()
    try:
        cargado = await conexiones.cargar_token(base, cuerpo.token)
    except ValueError as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    await auditoria.registrar(
        base,
        que=auditoria.Que.TOKEN_CLAUDE_CAMBIADO,
        quien="panel",
        detalle={"accion": "cargado", "hash": cargado["hash"]},
    )
    return await _resumen_token(base)


@router.delete("/sistema/token-claude")
async def borrar_token_claude(_: Autenticado) -> dict[str, Any]:
    """Saca el token del panel. Las máquinas que ya lo tienen lo siguen usando."""
    base = db.obtener_base()
    await conexiones.borrar_token(base)
    await auditoria.registrar(
        base,
        que=auditoria.Que.TOKEN_CLAUDE_CAMBIADO,
        quien="panel",
        detalle={"accion": "borrado"},
    )
    return await _resumen_token(base)


@router.delete("/vendedores/{maquina}")
async def baja_maquina(maquina: str, _: Autenticado) -> dict[str, Any]:
    """Borra la máquina. Es también cómo se revoca su token."""
    base = db.obtener_base()
    try:
        await vendedores.dar_de_baja(base, maquina)
    except vendedores.MaquinaDesconocida as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error

    await auditoria.registrar(
        base, que=auditoria.Que.MAQUINA_BAJA, quien="panel", detalle={"maquina": maquina}
    )
    return {"ok": True}


# ---------------------------------------------------------------------------
# El botón
# ---------------------------------------------------------------------------


class NuevaCorrida(Estricto):
    tipo: corridas.TipoCorrida = corridas.TipoCorrida.DIAGNOSTICO
    n_chats: Annotated[int | None, Field(ge=1, le=50)] = None


@router.post("/corridas", status_code=status.HTTP_202_ACCEPTED)
async def disparar_corrida(cuerpo: NuevaCorrida, _: Autenticado) -> dict[str, Any]:
    """El botón. Devuelve al instante y encola."""
    base = db.obtener_base()
    try:
        disparo = await corridas.disparar(
            base, quien="panel", tipo=cuerpo.tipo, n_chats=cuerpo.n_chats
        )
    except (corridas.NoHayMaquinas, corridas.CorridaEnCurso) as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    except corridas.Pausado as error:
        raise HTTPException(status.HTTP_423_LOCKED, str(error)) from error

    return {"id": str(disparo.corrida_id), "maquinas": disparo.maquinas, "jobs": disparo.jobs}


@router.post("/corridas/{corrida_id}/cancelar")
async def cancelar_corrida(corrida_id: str, _: Autenticado) -> dict[str, Any]:
    """Corta la corrida: lo pendiente se marca fallido y el botón se libera.

    Lo ya hecho queda hecho; los borradores generados siguen en revisión.
    """
    try:
        cortados = await corridas.cancelar(db.obtener_base(), _a_id(corrida_id), quien="panel")
    except corridas.CorridaDesconocida as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    return {"ok": True, "jobs_cortados": cortados}


@router.post("/corridas/{corrida_id}/reanudar")
async def reanudar_corrida(corrida_id: str, _: Autenticado) -> dict[str, Any]:
    """El "ya lo miré, continuar" de una corrida que el canario frenó (D31).

    Vuelve la corrida a `enviando` y suelta el kill switch: los agentes retoman
    los envíos que quedaron encolados. Sólo funciona sobre una corrida frenada.
    """
    try:
        await corridas.reanudar(db.obtener_base(), _a_id(corrida_id), quien="panel")
    except corridas.CorridaDesconocida as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except corridas.NoEstaFrenada as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    return {"ok": True}


@router.get("/corridas")
async def listar_corridas(_: Autenticado, limite: int = 50) -> dict[str, Any]:
    """Las últimas corridas, para la pantalla que las lista.

    Es lo único que el panel necesitaba y no existía. `GET /estado` trae la
    última y nada más, así que "¿qué corridas hubo esta semana?" no tenía
    respuesta — y es la primera pregunta que va a hacer el dueño cuando el
    sistema lleve un mes andando.

    El tope duro es 200: el panel las muestra en una tabla que alguien recorre
    con la vista, y un límite que el cliente elige sin techo es una consulta que
    algún día trae la colección entera.
    """
    return {"corridas": await corridas.recientes(db.obtener_base(), limite=min(limite, 200))}


@router.get("/corridas/{corrida_id}")
async def ver_corrida(corrida_id: str, _: Autenticado) -> dict[str, Any]:
    try:
        identificador = ObjectId(corrida_id)
    except InvalidId:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no existe esa corrida") from None

    detalle = await corridas.progreso(db.obtener_base(), identificador)
    if detalle is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no existe esa corrida")
    return detalle


# ---------------------------------------------------------------------------
# Revisar los borradores, y el segundo botón
# ---------------------------------------------------------------------------


@router.post("/corridas/{corrida_id}/validar")
async def validar_corrida(corrida_id: str, _: Autenticado) -> dict[str, Any]:
    """Retoma el encadenado de los borradores que quedaron sin procesar (D36).

    Lo normal es que no haya nada: cada redacción se encadena sola al volver.
    Este botón es la red para lo que quedó en `BORRADOR` — el kill switch
    estaba puesto, el encadenado se cayó en el medio. Cada uno pasa por los
    mismos guardrails y termina encolado para dejarse como borrador, o
    descartado, o esperando de nuevo si la pausa sigue.
    """
    base = db.obtener_base()
    identificador = _a_id(corrida_id)
    from app.core.estados import Estado

    pendientes = [
        m
        for m in await mensajes.de_la_corrida(base, identificador)
        if m["estado"] == str(Estado.BORRADOR)
    ]

    encolados = 0
    descartados = 0
    en_pausa = 0
    for mensaje in pendientes:
        job = await corridas.encadenar_borrador(base, mensaje["_id"], quien="panel")
        if job is not None:
            encolados += 1
        elif (await base["mensajes"].find_one({"_id": mensaje["_id"]}))["estado"] == str(
            Estado.BORRADOR
        ):
            en_pausa += 1
        else:
            descartados += 1

    return {"encolados": encolados, "descartados": descartados, "en_pausa": en_pausa}


@router.get("/corridas/{corrida_id}/mensajes")
async def mensajes_de_la_corrida(corrida_id: str, _: Autenticado) -> dict[str, Any]:
    """Los borradores, para la pantalla de revisión.

    Los retenidos van primero: son los que requieren una decisión. Y cada uno
    lleva sus señales, porque el panel tiene que decir POR QUÉ se retuvo, no
    sólo que se retuvo.
    """
    base = db.obtener_base()
    todos = await mensajes.de_la_corrida(base, _a_id(corrida_id))

    orden = {"RETENIDO": 0, "EN_ESPERA": 1, "BORRADOR": 2, "ENVIANDO": 3, "ENVIADO": 4}
    todos.sort(key=lambda m: (orden.get(m["estado"], 9), m["creado_en"]))

    return {
        "mensajes": [
            {
                "id": str(m["_id"]),
                "maquina": m["maquina"],
                "contacto_nombre": m.get("contacto_nombre", ""),
                "contacto_id": m["contacto_id"],
                "resumen": m.get("resumen_ultimo", ""),
                "texto": m["texto"],
                "estado": m["estado"],
                "motivo": m.get("motivo"),
                "senales": m.get("senales", []),
                "editado_por": m.get("editado_por"),
                "post_venta": bool(m.get("post_venta")),
                # La etiqueta del nombre (D50), si la tenía.
                "etiqueta": m.get("etiqueta"),
            }
            for m in todos
        ],
        "conteo": await mensajes.contar_por_estado(base, _a_id(corrida_id)),
    }


class TextoEditado(Estricto):
    texto: Annotated[str, Field(min_length=1, max_length=1000)]


@router.patch("/mensajes/{mensaje_id}")
async def editar_mensaje(mensaje_id: str, cuerpo: TextoEditado, _: Autenticado) -> dict[str, Any]:
    """Edita el texto de un borrador, y lo **revalida**.

    Un humano también puede empeorar un mensaje: si escribe `{nombre}` a mano se
    rechaza igual que si lo hubiera escrito el modelo. El sistema no tiene forma
    de saber cuál de los dos lo escribió, ni debería.

    Si el texto editado viola algo, se devuelve `422` con el detalle y **no se
    guarda**: lo que corresponde es que la persona lo corrija, no perder lo que
    acaba de escribir.
    """
    base = db.obtener_base()
    identificador = _a_id(mensaje_id)

    try:
        await mensajes.editar_texto(base, identificador, cuerpo.texto, quien="panel")
    except mensajes.MensajeDesconocido as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except mensajes.NoSePuedeEditar as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error

    violaciones = await validacion.revalidar_editado(base, identificador)
    if violaciones:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            {"problemas": [str(v) for v in violaciones]},
        )
    return {"ok": True}


@router.post("/mensajes/{mensaje_id}/veto")
async def vetar(mensaje_id: str, _: Autenticado) -> dict[str, Any]:
    """Frena un mensaje. Terminal: no se resucita, se genera uno nuevo."""
    from app.core.estados import Estado, Motivo

    await _mover(mensaje_id, Estado.DESCARTADO, motivo=Motivo.VETADO)
    return {"ok": True}


@router.post("/mensajes/{mensaje_id}/liberar")
async def liberar(mensaje_id: str, _: Autenticado) -> dict[str, Any]:
    """Libera un retenido: alguien lo miró y decidió que sale."""
    from app.core.estados import Estado

    await _mover(mensaje_id, Estado.EN_ESPERA)
    await auditoria.registrar(
        db.obtener_base(),
        que=auditoria.Que.MENSAJE_LIBERADO,
        quien="panel",
        mensaje_id=_a_id(mensaje_id),
    )
    return {"ok": True}


class Envio(Estricto):
    # `prueba` por defecto: para que algo salga de verdad hay que decirlo.
    modo: Literal["prueba", "real"] = "prueba"


@router.post("/corridas/{corrida_id}/enviar", status_code=status.HTTP_202_ACCEPTED)
async def enviar(corrida_id: str, cuerpo: Envio, _: Autenticado) -> dict[str, Any]:
    """**El segundo botón.** Encola los envíos de lo que quedó listo.

    Nada llega acá por inacción: la corrida generó borradores y se detuvo, y
    esto es lo que pasa cuando una persona mira y decide.
    """
    try:
        encolado = await corridas.preparar_envios(
            db.obtener_base(), _a_id(corrida_id), quien="panel", modo=cuerpo.modo
        )
    except corridas.Pausado as error:
        raise HTTPException(status.HTTP_423_LOCKED, str(error)) from error
    except corridas.FueraDeVentana as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error

    return {"mensajes": encolado.mensajes, "jobs": len(encolado.jobs), "modo": cuerpo.modo}


async def _mover(mensaje_id: str, estado, *, motivo=None) -> None:
    from app.core.estados import TransicionInvalida

    try:
        await mensajes.mover(
            db.obtener_base(), _a_id(mensaje_id), estado, motivo=motivo, quien="panel"
        )
    except mensajes.MensajeDesconocido as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(error)) from error
    except (TransicionInvalida, mensajes.CarreraDeEstados) as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error


def _a_id(crudo: str) -> ObjectId:
    try:
        return ObjectId(crudo)
    except InvalidId:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no existe") from None


# ---------------------------------------------------------------------------
# Kill switch
# ---------------------------------------------------------------------------


class Pausa(Estricto):
    pausado: bool


@router.post("/sistema/pausa")
async def kill_switch(cuerpo: Pausa, _: Autenticado) -> dict[str, Any]:
    """Frena o suelta todo el sistema.

    El efecto es inmediato sin empujar nada: los agentes preguntan cada diez
    segundos y a partir del próximo reciben `423`.
    """
    base = db.obtener_base()
    await configuracion.pausar(base, pausado=cuerpo.pausado, quien="panel")
    await auditoria.registrar(
        base, que=auditoria.Que.KILL_SWITCH, quien="panel", detalle={"pausado": cuerpo.pausado}
    )
    return {"pausado": cuerpo.pausado}


@router.post("/sistema/actualizar-ahora")
async def actualizar_ahora(_: Autenticado) -> dict[str, Any]:
    """Que todas las máquinas se actualicen ya, sin esperar su hora (D63).

    Abre la entrega de la versión nueva por un rato y cada agente vivo se
    entera en su próximo latido: dispara su actualizador en ese momento.
    """
    base = db.obtener_base()
    hasta = datetime.now(UTC) + timedelta(minutes=horarios.MINUTOS_ACTUALIZAR_YA)
    await configuracion.abrir_actualizacion(base, hasta=hasta)
    await auditoria.registrar(
        base,
        que=auditoria.Que.CONFIGURACION_CAMBIADA,
        quien="panel",
        detalle={"actualizar_ya_hasta": hasta.isoformat()},
    )
    return {"hasta": hasta}


# ---------------------------------------------------------------------------
# Entregar el sistema: vaciarlo
# ---------------------------------------------------------------------------


class EmpezarDeCero(Estricto):
    """Lo que hay que escribir para vaciar el sistema.

    La palabra no es un formalismo: es el mismo criterio que abrir los destinos
    a todos (R4). Un `confirm()` se acepta sin leer; escribir BORRAR obliga a
    haber leído qué se lleva puesto.
    """

    confirmacion: Annotated[str, Field(max_length=20)]
    restablecer_configuracion: bool = True
    borrar_maquinas: bool = False


@router.post("/sistema/empezar-de-cero")
async def empezar_de_cero(cuerpo: EmpezarDeCero, _: Autenticado) -> dict[str, Any]:
    """Borra corridas, borradores, mensajes y la memoria de teléfonos (D28).

    La auditoría **no** se borra: el rol de Mongo del backend ni siquiera lo
    permite. Queda un evento `DATOS_BORRADOS` que marca dónde empieza la
    historia del cliente.
    """
    if cuerpo.confirmacion.strip().upper() != "BORRAR":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "hay que escribir BORRAR para confirmar")

    return await mantenimiento.empezar_de_cero(
        db.obtener_base(),
        quien="panel",
        restablecer_configuracion=cuerpo.restablecer_configuracion,
        borrar_maquinas=cuerpo.borrar_maquinas,
    )


# ---------------------------------------------------------------------------
# Vetados (D42): a quién no se le vuelve a escribir
# ---------------------------------------------------------------------------


@router.get("/vetados")
async def ver_vetados(_: Autenticado, maquina: str | None = None) -> dict[str, Any]:
    """La memoria de vetos, vencidos incluidos. Sin pantalla por ahora: se
    consulta por API hasta que haya datos de qué tan ruidosa es la lista."""
    return {"vetados": await vetados.listar(db.obtener_base(), maquina=maquina)}


@router.delete("/vetados/{veto_id}")
async def levantar_veto(veto_id: str, _: Autenticado) -> dict[str, Any]:
    """Saca a alguien de la lista a mano. Lo único que hace: la próxima tanda
    puede volver a abrir ese chat, y si sigue disconforme se lo veta de nuevo."""
    if not await vetados.levantar(db.obtener_base(), _a_id(veto_id), quien="panel"):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "no existe ese veto")
    return {"levantado": True}


# ---------------------------------------------------------------------------
# Configuración
# ---------------------------------------------------------------------------


@router.get("/configuracion")
async def ver_configuracion(_: Autenticado) -> dict[str, Any]:
    config = await configuracion.obtener(db.obtener_base())
    config.pop("_id", None)
    return config


class VentanaCambio(Estricto):
    """El horario en que puede salir un mensaje (G6), ahora del dueño (D26).

    Quien no quiera restricción pone `00:00` a `24:00` y los siete días: la
    ventana sigue existiendo como mecanismo —y como registro en la auditoría—
    pero deja de frenar nada. `24:00` es fin de día inclusive; un `fin` de
    `23:59` dejaría ese último minuto afuera.
    """

    inicio: Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]
    fin: Annotated[str, Field(pattern=r"^(([01]\d|2[0-3]):[0-5]\d|24:00)$")]
    dias: Annotated[list[Annotated[int, Field(ge=1, le=7)]], Field(min_length=1, max_length=7)]

    @field_validator("dias")
    @classmethod
    def _ordenados_y_sin_repetir(cls, dias: list[int]) -> list[int]:
        return sorted(set(dias))

    @model_validator(mode="after")
    def _al_derecho(self) -> VentanaCambio:
        inicio = int(self.inicio[:2]) * 60 + int(self.inicio[3:])
        fin = int(self.fin[:2]) * 60 + int(self.fin[3:])
        if inicio >= fin:
            raise ValueError(
                f"la ventana quedaría al revés: {self.inicio} no es antes de {self.fin}"
            )
        return self


class EtiquetaCambio(Estricto):
    """Una etiqueta de contacto (D50): la palabra, qué es, si se contacta y cómo se le habla."""

    etiqueta: Annotated[str, Field(min_length=1, max_length=8)]
    significado: Annotated[str, Field(max_length=80)] = ""
    contactar: bool = True
    enfoque: Annotated[str, Field(max_length=300)] = ""

    @field_validator("etiqueta")
    @classmethod
    def _en_mayusculas(cls, valor: str) -> str:
        """Se guarda como se detecta: mayúsculas, letras solas."""
        limpio = valor.strip().upper()
        if not limpio.isalpha() or not limpio.isascii():
            raise ValueError(f"{valor!r}: una etiqueta son letras solas, sin espacios ni tildes")
        return limpio


class ProgramacionCambio(Estricto):
    """La corrida programada (D51): a qué hora y qué días, en hora argentina."""

    activa: bool
    hora: Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]
    dias: Annotated[list[Annotated[int, Field(ge=1, le=7)]], Field(min_length=1, max_length=7)]

    @field_validator("dias")
    @classmethod
    def _ordenados_y_sin_repetir(cls, dias: list[int]) -> list[int]:
        return sorted(set(dias))


class ActualizacionCambio(Estricto):
    """La actualización programada (D63): prendida o no, y a qué hora argentina."""

    activa: bool
    hora: Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]


class DescansoCambio(Estricto):
    """El descanso (D64): las noches de `dias` de `desde` a `hasta`, y los días libres."""

    activa: bool
    desde: Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]
    hasta: Annotated[str, Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")]
    dias: Annotated[list[Annotated[int, Field(ge=1, le=7)]], Field(max_length=7)]
    dia_libre: Annotated[list[Annotated[int, Field(ge=1, le=7)]], Field(max_length=7)]
    suspender: bool

    @field_validator("dias", "dia_libre")
    @classmethod
    def _ordenados_y_sin_repetir(cls, dias: list[int]) -> list[int]:
        return sorted(set(dias))

    @model_validator(mode="after")
    def _que_tenga_sentido(self) -> DescansoCambio:
        if self.desde == self.hasta:
            raise ValueError("el descanso tiene que empezar y terminar a horas distintas")
        if len(self.dia_libre) >= 7:
            raise ValueError("con los siete días libres las máquinas no trabajarían nunca")
        return self


class CambioConfiguracion(Estricto):
    n_chats_por_defecto: Annotated[int | None, Field(ge=1, le=50)] = None
    # Las etiquetas del nombre del contacto (D50). Se reemplaza la lista entera.
    etiquetas_contacto: Annotated[list[EtiquetaCambio] | None, Field(max_length=20)] = None
    # La corrida programada (D51).
    programacion: ProgramacionCambio | None = None
    # El techo de una corrida (D59). Menos de dos horas cortaría corridas sanas.
    horas_max_corrida: Annotated[int | None, Field(ge=2, le=24)] = None
    # Cuánto se pausa una máquina sin cuota cuando Claude no dice cuándo vuelve (D60).
    horas_pausa_cuota: Annotated[int | None, Field(ge=1, le=24)] = None
    # La repesca (D61): misma forma que la corrida programada.
    repesca: ProgramacionCambio | None = None
    # La actualización programada (D63).
    actualizacion: ActualizacionCambio | None = None
    # El descanso (D64).
    descanso: DescansoCambio | None = None
    # El envío automático del pase único (D52). Se audita con antes/después.
    envio_automatico: bool | None = None
    # El horario de envío. Era fijo en el código; lo maneja el responsable.
    ventana: VentanaCambio | None = None
    # Cómo elige chats la generación (D27): los recientes de la ventana, o el
    # barrido del historial del más viejo a hoy.
    modo_lectura: Literal["recientes", "barrido"] | None = None
    # En qué dirección se recorre la ventana en "recientes" (D43): de arriba
    # hacia abajo como siempre, o del extremo viejo hacia hoy con cursor.
    orden_recorrido: Literal["mas_nuevos_primero", "mas_viejos_primero"] | None = None
    # Cómo se dejan los borradores (el pase único, 01/09): el circuito de
    # siempre con Playwright, la extensión en una sola pasada, o la extensión
    # con el circuito de siempre como respaldo por máquina.
    modo_borrador: Literal["playwright", "extension", "extension_con_respaldo"] | None = None
    # Cuántos borradores deja cada tanda del pase único antes de reportar.
    chats_por_tanda: Annotated[int | None, Field(ge=1, le=12)] = None
    # El volumen del pase único (D39): cuántos borradores puede dejar una
    # máquina en un día, sumando todas las corridas. Es el número que el dueño
    # piensa, y el que manda sobre los otros dos topes.
    #
    # El techo de 100 no es una opinión sobre qué conviene: es lo que hace falta
    # para que un cero de más en el panel no se convierta en una tarde de
    # borradores. Lo que conviene lo dice la tasa de descarte.
    tope_diario_borradores: Annotated[int | None, Field(ge=1, le=100)] = None
    # Cuántas tandas encadena una máquina en una corrida. Es el tope de tiempo:
    # a 20 minutos por tanda, doce son cuatro horas.
    max_tandas_por_maquina: Annotated[int | None, Field(ge=1, le=12)] = None
    # Cuántos chats puede abrir una tanda antes de devolver lo que tenga (D44).
    # El techo de 60 es el del payload; más que eso no entra en el timeout.
    max_visitas_por_tanda: Annotated[int | None, Field(ge=1, le=60)] = None
    # La venta cerrada (D41): post-venta, o nada.
    mensaje_post_compra: bool | None = None
    # Qué ofrecer en el post-venta, en palabras del dueño. Vacío = nada cambia.
    post_venta_ofrecer: Annotated[str | None, Field(max_length=500)] = None
    # Las reglas de redacción del dueño (D40, D41). Editables por API; el panel
    # las muestra cuando haya datos de qué tan seguido se encienden.
    frases_prohibidas: list[Annotated[str, Field(min_length=1, max_length=60)]] | None = None
    palabras_veto_chat: list[Annotated[str, Field(min_length=1, max_length=60)]] | None = None
    # Cuánto dura un veto (D42), por motivo. Hasta dos años: más que eso es
    # una lista negra, y para eso no hay perilla.
    dias_veto_disconforme: Annotated[int | None, Field(ge=1, le=730)] = None
    dias_veto_ya_compro: Annotated[int | None, Field(ge=1, le=730)] = None
    # Qué commit del agente corren las máquinas (D45): un sha, o vacío para
    # "lo último de la rama". Es el rollback desde el panel.
    version_agente_esperada: Annotated[str | None, Field(max_length=40)] = None
    # Cuánto recuerda cada máquina qué chats ya abrió (D43).
    dias_memoria_visitados: Annotated[int | None, Field(ge=1, le=180)] = None
    # Las indicaciones del dueño sobre su empresa (D33), que viajan al REDACTAR
    # y mandan sobre el contenido y el tono del borrador.
    contexto_empresa: Annotated[
        str | None, Field(max_length=configuracion.LARGO_CONTEXTO_EMPRESA)
    ] = None
    # La ventana de antigüedad: desde y hasta cuántos días de silencio vale la
    # pena un seguimiento. Que min <= max se verifica en el endpoint, contra lo
    # que va a quedar guardado: acá puede venir un solo extremo.
    antiguedad_min_dias: Annotated[int | None, Field(ge=0, le=3650)] = None
    antiguedad_max_dias: Annotated[int | None, Field(ge=1, le=3650)] = None
    # La cuenta compartida de Claude (D71): el mail con que se entra (viaja a la
    # máquina, nunca a la página pública) y a quién pedirle el código.
    cuenta_claude_mail: Annotated[
        str | None, Field(max_length=120, pattern=r"^$|^[^@\s]+@[^@\s]+\.[^@\s]+$")
    ] = None
    cuenta_claude_codigo_quien: Annotated[str | None, Field(max_length=60)] = None
    tope_diario_maquina: Annotated[int | None, Field(ge=1, le=100)] = None
    tope_por_corrida: Annotated[int | None, Field(ge=1, le=200)] = None
    largo_maximo: Annotated[int | None, Field(ge=50, le=1000)] = None
    dias_anti_duplicado: Annotated[int | None, Field(ge=1, le=90)] = None
    # Sigue editable por API aunque el panel ya no la muestre (D29): la señal
    # PALABRA_CONFLICTO protege del seguimiento sobre un reclamo abierto.
    palabras_conflicto: list[Annotated[str, Field(max_length=60)]] | None = None
    destinos_permitidos: list[Annotated[str, Field(max_length=25)]] | None = None

    @field_validator("version_agente_esperada")
    @classmethod
    def _un_sha_o_nada(cls, valor: str | None) -> str | None:
        """Vacío es "la rama"; cualquier otra cosa tiene que ser un sha de git.

        Un texto que no es un sha no se guarda: el actualizador lo pediría a
        GitHub como commit y fallaría en todas las máquinas a la vez.
        """
        if valor is None:
            return None
        if not valor.strip():
            return ""
        normalizado = versiones.normalizar(valor)
        if not normalizado:
            raise ValueError(f"{valor!r} no es un sha de git (7 a 40 dígitos hexadecimales)")
        return normalizado

    @field_validator("destinos_permitidos")
    @classmethod
    def _a_e164(cls, numeros: list[str] | None) -> list[str] | None:
        """Guarda los destinos en E.164, que es como los compara R4.

        `destino_permitido()` hace `contacto_id in permitidos`: una comparacion
        de cadenas, exacta. El agente trae el numero ya normalizado, asi que un
        `+54 9 11 2323-1151` guardado tal como lo escribio una persona **no
        coincide con nada**, y ese contacto no recibe nunca un mensaje.

        Falla del lado seguro, pero calladita: la pantalla muestra tres numeros
        habilitados y el sistema entiende uno. Normalizar al guardar hace que lo
        que se ve sea lo que se compara.

        `*` pasa derecho: no es un numero, es la marca de lista abierta (R4).
        """
        if numeros is None:
            return None

        limpios: list[str] = []
        for crudo in numeros:
            if crudo.strip() == configuracion.TODOS:
                limpios.append(configuracion.TODOS)
                continue
            try:
                limpios.append(contactos.normalizar(crudo))
            except contactos.NumeroInvalido as error:
                raise ValueError(f"{crudo!r}: {error}") from error

        # Sin repetidos: dos formas del mismo numero colapsan al normalizar, y
        # una lista con duplicados hace dudar de cuantos destinos hay de verdad.
        return list(dict.fromkeys(limpios))


@router.patch("/configuracion")
async def cambiar_configuracion(cuerpo: CambioConfiguracion, _: Autenticado) -> dict[str, Any]:
    """Cambia topes, palabras o destinos permitidos.

    **Cambiar `destinos_permitidos` se audita aparte**, con la lista vieja y la
    nueva. Es la regla R4: es lo que decide si el sistema puede alcanzar a un
    cliente real, y abrirla tiene que dejar rastro de quién y cuándo.
    """
    base = db.obtener_base()
    cambios = cuerpo.model_dump(exclude_none=True)
    if not cambios:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "no hay nada que cambiar")

    antes = await configuracion.obtener(base)

    # La ventana se valida contra lo que va a QUEDAR, no contra lo que vino: un
    # PATCH puede traer un solo extremo y el otro ya estar guardado.
    minimo = cambios.get("antiguedad_min_dias", antes.get("antiguedad_min_dias", 0))
    maximo = cambios.get("antiguedad_max_dias", antes.get("antiguedad_max_dias", 3650))
    if minimo > maximo:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"la ventana de antigüedad quedaría al revés: mínimo {minimo} > máximo {maximo}",
        )

    config = await configuracion.actualizar(base, cambios)

    if "destinos_permitidos" in cambios:
        await auditoria.registrar(
            base,
            que=auditoria.Que.DESTINOS_CAMBIADOS,
            quien="panel",
            detalle={
                "antes": antes.get("destinos_permitidos", []),
                "despues": cambios["destinos_permitidos"],
                "abierto_a_todos": configuracion.TODOS in cambios["destinos_permitidos"],
            },
        )
        log.warning("destinos_cambiados", cantidad=len(cambios["destinos_permitidos"]))
    elif "envio_automatico" in cambios:
        # El switch que hace que el pase único apriete enviar (D52): con la
        # misma trazabilidad que abrir los destinos, porque decide lo mismo —si
        # un cliente real recibe algo sin que una persona lo haya mirado.
        await auditoria.registrar(
            base,
            que=auditoria.Que.CONFIGURACION_CAMBIADA,
            quien="panel",
            detalle={
                "campos": sorted(cambios),
                "envio_automatico": {
                    "antes": bool(antes.get("envio_automatico")),
                    "despues": bool(cambios["envio_automatico"]),
                },
            },
        )
        log.warning("envio_automatico_cambiado", activo=bool(cambios["envio_automatico"]))
    else:
        await auditoria.registrar(
            base,
            que=auditoria.Que.CONFIGURACION_CAMBIADA,
            quien="panel",
            detalle={"campos": sorted(cambios)},
        )

    config.pop("_id", None)
    return config


# ---------------------------------------------------------------------------
# Alertas y métricas
# ---------------------------------------------------------------------------


@router.get("/alertas")
async def ver_alertas(
    _: Autenticado,
    ajustes: Annotated[Configuracion, Depends(obtener_configuracion)],
) -> dict[str, Any]:
    """Lo que está mal ahora mismo. No se guarda: se calcula al preguntar.

    Una alerta guardada hay que acordarse de borrarla cuando el problema se
    resuelve, y la que nadie borró es la que enseña a ignorarlas todas.
    """
    base = db.obtener_base()
    esperada = await versiones.esperada(
        await configuracion.obtener(base),
        repo=ajustes.repo_github,
        rama=ajustes.rama_agente,
        token=ajustes.github_token,
    )
    encontradas = await alertas.revisar(base, version_esperada=esperada.sha)
    return {
        "alertas": [a.a_dict() for a in encontradas],
        "urgentes": sum(1 for a in encontradas if a.nivel is alertas.Nivel.URGENTE),
    }


@router.get("/metricas")
async def ver_metricas(_: Autenticado, dias: int = 30) -> dict[str, Any]:
    """Los números del período. El que importa es la tasa de edición."""
    return await metricas.del_periodo(db.obtener_base(), dias=min(dias, 365))


@router.get("/corridas/{corrida_id}/metricas")
async def metricas_de_la_corrida(corrida_id: str, _: Autenticado) -> dict[str, Any]:
    base = db.obtener_base()
    identificador = _a_id(corrida_id)
    await metricas.sincronizar_costo(base, identificador)
    return await metricas.de_la_corrida(base, identificador)


# ---------------------------------------------------------------------------
# Historial
# ---------------------------------------------------------------------------


@router.get("/historial")
async def historial(_: Autenticado, limite: int = 100) -> dict[str, Any]:
    """Lo último que pasó. Es la pantalla que se abre cuando alguien se queja."""
    eventos = await auditoria.recientes(db.obtener_base(), limite=min(limite, 500))
    for evento in eventos:
        evento["_id"] = str(evento["_id"])
        for campo in ("mensaje_id", "corrida_id"):
            if evento.get(campo) is not None:
                evento[campo] = str(evento[campo])
    return {"eventos": eventos}
