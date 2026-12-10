/**
 * El cliente del panel, del lado del navegador.
 *
 * Habla con `/api/...` del propio Next, que reenvía al backend
 * (`app/api/[...ruta]/route.ts`). Nunca con el backend directo.
 *
 * Los tipos copian `docs/02-ARQUITECTURA.md` §4.2, que es la fuente de verdad:
 * si esto y el documento no coinciden, el que está mal es esto.
 */

export type Maquina = {
  maquina: string;
  nombre: string;
  activo: boolean;
  pausada: boolean;
  /** D60: pausada sola porque Claude se quedó sin cuota, hasta esta hora. `null` si no. */
  sin_cuota_hasta: string | null;
  online: boolean;
  ultimo_latido: string | null;
  puede_enviar: boolean;
  /** Qué chequeo falló, por nombre. Es lo único accionable de un diagnóstico. */
  chequeos_fallando: string[];
  diagnostico: Record<string, string>;
  /** D66.4: qué dice la máquina de cada chequeo que falla. Un backend viejo no lo manda. */
  diagnostico_detalle?: Record<string, string>;
  version_agente: string | null;
  /** El commit que deberían correr todas (D45), y si ésta lo corre. `null` en
   * `actualizada` = no hay con qué comparar (nunca reportó un sha). */
  version_esperada: string | null;
  actualizada: boolean | null;
  /** Lo que reportó el agente al arrancar: "operativo", o "simulado" si
   * alguien lo corrió con el flag de desarrollo `--simulado` (D32). En
   * simulado todos los envíos fallan con CHAT_NO_ABRE: verlo acá evita
   * diagnosticarlo entrando a la Mac. */
  modo_agente: string | null;
  /** D63: cómo quedó la tarea del actualizador en esa máquina: "ok", "cada_hora" o "falla: …". */
  horario_actualizador: string | null;
  /** D64: hasta cuándo descansan las máquinas, si es la hora del descanso. `null` si no. */
  descansando_hasta: string | null;
  /** D64: se durmió en el descanso y todavía no la despertó el vendedor. Se ve "dormida", no "sin conexión". */
  dormida: boolean;
  /** D64: cómo le fue al agente con el descanso: "suspende" o "descansa_sin_suspender". */
  descanso_estado: string | null;
  tope_diario: number;
  /** El avance del barrido histórico (D27), si esta máquina lo arrancó.
   * En una línea a propósito: el test de contrato lee estos tipos plano. */
  // prettier-ignore
  barrido?: { hasta_dias?: number | null; ultima_tanda?: string[]; completado_en?: string | null; actualizado_en?: string | null } | null;
  /** El cursor de la ventana (D43), si esta máquina recorre del más viejo hacia hoy. */
  // prettier-ignore
  ventana?: { hasta_dias?: number | null; ultima_tanda?: string[]; completado_en?: string | null; actualizado_en?: string | null } | null;
  /** D69: las cuatro sesiones como las ve la máquina. Falta la que nunca reportó. */
  sesiones?: Partial<Record<NombreDeSesion, Sesion>>;
  /** D69: los últimos cambios de estado de las sesiones, los más nuevos primero (hasta 30). */
  sesiones_historial?: CambioDeSesion[];
  /** Los dos semáforos de la página pública (D71): lo que ve el vendedor. */
  semaforos?: { whatsapp: EstadoDeSesion; claude: EstadoDeSesion };
  /** D72: el número de WhatsApp de la máquina, en E.164. `null` = no se verifica la línea. */
  telefono_linea?: string | null;
  /** D72: el número que WhatsApp Web tiene vinculado, sólo dígitos, según el disco del perfil. */
  numero_vinculado?: string | null;
  /** D72: los dos números no coinciden. La máquina no toma trabajo. */
  linea_equivocada?: boolean;
  /** D73: si usa el token de Claude cargado en el panel. `null` sin token cargado. */
  claude_token_al_dia?: boolean | null;
  /** D74: con qué lee WhatsApp: la extensión de Chrome o el navegador dedicado. */
  motor_lectura?: MotorLectura;
  /** D74: si puede leer con el navegador dedicado: "ok", "falta: …", o `null` en un agente viejo. */
  lector_dedicado?: string | null;
};

/** D74: los dos navegadores con los que una máquina puede leer WhatsApp. */
export type MotorLectura = "extension" | "dedicado";

/** Las cuatro sesiones de una máquina (D69). */
export type NombreDeSesion = "whatsapp" | "claude_extension" | "claude_cli" | "whatsapp_motor";

export type EstadoDeSesion = "ok" | "caida" | "desconocido";

export type Sesion = {
  estado: EstadoDeSesion;
  /** Quién lo dijo: "job", "sonda" y "vigia" saben; "disco" es una heurística. */
  fuente: string;
  detalle: string;
  /** Desde cuándo está en este estado, no cuándo se reportó por última vez. */
  desde: string;
};

export type CambioDeSesion = {
  sesion: NombreDeSesion;
  antes: EstadoDeSesion | null;
  estado: EstadoDeSesion;
  fuente: string;
  detalle: string;
  cuando: string;
};

/** Lo que el panel sabe del token de Claude (D73). **Nunca el valor.** */
export type TokenClaude = {
  cargado: boolean;
  cargado_en: string | null;
  vence_aprox: string | null;
  maquinas_al_dia: number;
  maquinas_activas: number;
};

export type Corrida = {
  id: string;
  tipo: string;
  modo: string;
  estado: string;
  maquinas: string[];
  /** D59: las que no entraron al largar (sin señal de vida, pausadas o frenadas). Sólo en el detalle. */
  // prettier-ignore
  maquinas_excluidas?: { maquina: string; motivo: "sin_latido" | "pausada" | "frenada" | "sin_cuota" | "linea_equivocada" | "sin_whatsapp" | "sin_claude" }[];
  /** D59: las que dejaron de dar señales a mitad de corrida y se les cortó el trabajo. Sólo en el detalle. */
  maquinas_ausentes?: { maquina: string; en: string }[];
  /** D61: "repesca" en la corrida que largó la repesca. Sólo en el detalle. */
  motivo?: string | null;
  /** D61: lo que revisó la repesca antes de largar esta corrida. Sólo en el detalle. */
  revision_del_dia?: RevisionDelDia["maquinas"] | null;
  creada_en: string;
  jobs: { total: number; pendientes: number } & Record<string, number>;
  terminada: boolean;
  costo_usd: number;
  /** Las tandas del pase único (D39, D44), con el desglose de por qué se salteó cada chat.
   * En una línea a propósito: el test de contrato lee estos tipos plano. */
  // prettier-ignore
  tandas: { maquina: string; pedidos: number; dejados: number; salteados: number; motivos?: Record<string, number>; vetados?: number; corte?: string | null; fin: string | null; error?: { codigo: string | null; motivo: string | null } | null }[];
};

export type Estado = {
  maquinas: Maquina[];
  corrida_en_curso: Corrida | null;
  /** La más reciente, haya terminado o no. Es el enlace a "revisar borradores". */
  ultima_corrida: Corrida | null;
  /** Cuándo arranca sola la próxima corrida (D51), o `null` si está apagada. */
  proxima_corrida: string | null;
  /** Cuándo es la próxima repesca (D61), o `null` si está apagada. */
  proxima_repesca: string | null;
  /** Lo que encontró la repesca de hoy (D61), o `null` si hoy no corrió. */
  revision_del_dia: RevisionDelDia | null;
  /** Si el pase único además aprieta enviar (D52). La banda lo grita. */
  envio_automatico: boolean;
  pausa_global: boolean;
  enviados_hoy: number;
  /**
   * Si el sistema puede escribirle a cualquiera (regla R4).
   *
   * ⚠️ Es esto y no `ENTORNO` lo que decide si la pantalla se ve en modo
   * prueba. Mientras la lista de destinos no esté abierta, el sistema no puede
   * alcanzar a un cliente real por más que el servidor sea el de producción.
   */
  destinos_abiertos: boolean;
  destinos_permitidos: number;
};

/** Cómo terminó el día cada máquina, según la repesca (D61). */
export type ResultadoDelDia = "completa" | "sin_chats" | "sin_cuota" | "pausada" | "ausente" | "repescada";

export type RevisionDelDia = {
  cuando: string;
  /** La corrida que largó para completar, si largó una. */
  corrida_id: string | null;
  /** Por qué no largó nada, cuando no largó: "completo", "pausa_global", "circuito_viejo", … */
  sin_disparo: string | null;
  // prettier-ignore
  maquinas: { maquina: string; nombre: string; dejados: number; tope: number; resultado: ResultadoDelDia }[];
};

export type EtiquetaContacto = {
  etiqueta: string;
  significado: string;
  contactar: boolean;
  enfoque: string;
};

export type Configuracion = {
  pausa_global: boolean;
  destinos_permitidos: string[];
  n_chats_por_defecto: number;
  /**
   * La ventana de antigüedad: desde y hasta cuántos días de silencio vale la
   * pena un seguimiento. El caso de uso son los clientes fríos, no el que
   * escribió hoy.
   */
  antiguedad_min_dias: number;
  antiguedad_max_dias: number;
  /**
   * Cómo elige chats la generación (D27): "recientes" mira los de arriba de la
   * lista dentro de la ventana; "barrido" recorre el historial del más viejo a
   * hoy, con cursor por máquina y sin repetir contactados.
   */
  modo_lectura: "recientes" | "barrido";
  /**
   * En qué dirección se recorre la ventana en "recientes" (D43): de arriba
   * hacia abajo como siempre, o del extremo viejo hacia hoy con cursor por
   * máquina. Lo segundo es lo que el dueño pidió para el pase único.
   */
  orden_recorrido: "mas_nuevos_primero" | "mas_viejos_primero";
  /**
   * Cómo se dejan los borradores (el pase único, 01/09): "playwright" es el
   * circuito de siempre; "extension" lee cada chat y deja el borrador ahí
   * mismo en una sola pasada; "extension_con_respaldo" cae al circuito de
   * siempre si a una máquina se le agotan los reintentos.
   */
  modo_borrador: "playwright" | "extension" | "extension_con_respaldo";
  /** Cuántos borradores deja cada tanda del pase único antes de reportar. */
  chats_por_tanda: number;
  /**
   * El volumen del pase único (D39): cuántos borradores puede dejar una
   * máquina en un día, sumando todas las corridas. Es el número que manda —
   * los otros dos topes acotan una corrida y el tiempo, no el día.
   */
  tope_diario_borradores: number;
  /** Cuántas tandas encadena una máquina en una corrida. Es el tope de tiempo. */
  max_tandas_por_maquina: number;
  /**
   * Cuántos chats puede abrir una tanda antes de devolver lo que tenga (D44).
   * Es el freno normal: `chats_por_tanda` cuenta borradores dejados, y con las
   * reglas de redacción una tanda abre más de los que llena.
   */
  max_visitas_por_tanda: number;
  /**
   * La venta cerrada (D41): con `true`, si el chat es claro se deja un mensaje
   * de post-venta ("te faltó algo?"); con `false`, nada. Nunca un seguimiento.
   */
  mensaje_post_compra: boolean;
  /** Qué ofrecer en el post-venta, en palabras del dueño. Vacío = nada cambia. */
  post_venta_ofrecer: string;
  /**
   * Las etiquetas que los vendedores ponen al final del nombre del contacto
   * (D50): qué es cada una, si se le escribe y cómo se le habla.
   */
  etiquetas_contacto: EtiquetaContacto[];
  /** La corrida programada (D51): apagada de fábrica, en hora argentina. */
  programacion: { activa: boolean; hora: string; dias: number[] };
  /** El techo de una corrida en horas (D59): lo que siga vivo después se cierra y la corrida termina. */
  horas_max_corrida: number;
  /** Cuánto se pausa una máquina sin cuota de Claude cuando el aviso no dice cuándo vuelve (D60). */
  horas_pausa_cuota: number;
  /** La repesca (D61): a esta hora revisa el día y completa lo que faltó. */
  repesca: { activa: boolean; hora: string; dias: number[] };
  /** La actualización programada (D63): las máquinas se actualizan sólo a esta hora. */
  actualizacion: { activa: boolean; hora: string };
  /** Hasta cuándo vale el "Actualizar ahora" (D63). */
  actualizar_ya_hasta: string | null;
  /** El descanso (D64): las noches de `dias` de `desde` a `hasta`, y los días libres enteros. */
  // prettier-ignore
  descanso: { activa: boolean; desde: string; hasta: string; dias: number[]; dia_libre: number[]; suspender: boolean };
  /**
   * El envío automático del pase único (D52): con el switch prendido, y sólo
   * dentro de la ventana horaria, la tanda además aprieta enviar.
   */
  envio_automatico: boolean;
  /** Las frases de oficina que el borrador no puede usar (D40). Editables por API. */
  frases_prohibidas: string[];
  /**
   * Lo que convierte un chat en disconforme para el pase único (D41): si
   * aparece, no se deja borrador y el contacto queda vetado. Editables por API.
   */
  palabras_veto_chat: string[];
  /** Cuánto dura un veto (D42), por motivo. Con vencimiento, no perpetuo. */
  dias_veto_disconforme: number;
  dias_veto_ya_compro: number;
  /** Qué commit del agente corren las máquinas (D45): un sha, o vacío para
   * "lo último de la rama". Es el rollback desde el panel. */
  version_agente_esperada: string;
  /** Cuánto recuerda cada máquina qué chats ya abrió (D43), para no reabrirlos. */
  dias_memoria_visitados: number;
  /**
   * Lo que el redactor sabe de la empresa: qué vende, qué ofrece, tono. Lo
   * escribe el dueño y viaja a cada redacción como referencia.
   */
  contexto_empresa: string;
  tope_diario_maquina: number;
  tope_por_corrida: number;
  largo_maximo: number;
  dias_anti_duplicado: number;
  /**
   * Las palabras que apartan un mensaje (señal PALABRA_CONFLICTO). El panel ya
   * no las muestra (D29), pero siguen activas en el backend y editables por
   * API: protegen del seguimiento sobre un reclamo abierto.
   */
  palabras_conflicto: string[];
  /** El horario de envío. Editable desde el panel (D26): lo maneja el
   * responsable. `24:00` como `fin` significa hasta el final del día. */
  ventana: { inicio: string; fin: string; dias: number[] };
  /** Sólo lectura, en segundos: [mínimo, máximo] entre dos envíos. */
  pausa_entre_envios_s: [number, number];
  /** La cuenta compartida de Claude (D71): el mail viaja a la pantalla de la máquina, nunca a la página pública. */
  cuenta_claude_mail: string;
  /** A quién le pide el código el vendedor. Es lo único de la cuenta que ve la página pública. */
  cuenta_claude_codigo_quien: string;
  actualizado_en?: string;
};

export type Evento = {
  _id: string;
  cuando: string;
  que: string;
  quien: string;
  mensaje_id: string | null;
  corrida_id: string | null;
  detalle: Record<string, unknown>;
};

/** Un borrador, como lo necesita la pantalla de revisión. */
export type Mensaje = {
  id: string;
  maquina: string;
  contacto_nombre: string;
  contacto_id: string;
  resumen: string;
  texto: string;
  estado:
    | "BORRADOR"
    | "RETENIDO"
    | "EN_ESPERA"
    | "ENVIANDO"
    | "ENVIADO"
    | "BORRADOR_DEJADO"
    | "DESCARTADO";
  motivo: string | null;
  /** Por qué se apartó, o qué guardrail lo rechazó. Nunca vacío si no está limpio. */
  senales: string[];
  editado_por: string | null;
  /** Escrito sobre una venta cerrada (D41): pregunta cómo le fue, no vende. */
  post_venta: boolean;
  /** La etiqueta del nombre del contacto (D50): ARQ, XX... o `null`. */
  etiqueta: string | null;
};

export type Revision = {
  mensajes: Mensaje[];
  conteo: Record<string, number>;
};

export type Alerta = {
  /** `urgente` pide una acción ahora; `aviso` se puede mirar después. */
  nivel: "urgente" | "aviso";
  codigo: string;
  titulo: string;
  detalle: string;
  /** Qué hacer. Nunca vacío: una alerta sin acción es una queja. */
  accion: string;
  /** La corrida involucrada, cuando la acción es sobre una en particular
   * (D31): permite mostrar el botón que la resuelve al lado de la alerta. */
  corrida_id: string | null;
  /** La máquina de la que habla, o `null` si es de todo el sistema. Es lo que
   * usa la página de errores para filtrar por máquina. */
  maquina: string | null;
};

/** Cómo salió una corrida. Lo que devuelve `GET /corridas/{id}/metricas`. */
export type MetricasDeCorrida = {
  mensajes: number;
  /** Cuántos quedaron en cada estado. Las claves son los seis de la máquina. */
  por_estado: Record<string, number>;
  enviados: number;
  descartados: number;
  costo_usd: number;
  /**
   * Sobre lo que una persona pudo mirar. Un rechazado por guardrail nunca
   * estuvo sobre la mesa, así que no dice nada de la calidad del borrador.
   */
  tasa_edicion: number;
  editados: number;
};

export type Metricas = {
  dias: number;
  corridas: number;
  mensajes: number;
  enviados: number;
  costo_usd: number;
  /** Lo que cuesta cada mensaje que llegó. Con esto se decide si es viable. */
  costo_por_enviado: number;
  /** El número que importa. Si el dueño reescribe el 80%, esto no sirve. */
  tasa_edicion: number;
  /** El objetivo es 10 a 20%. Fuera de ahí hay que calibrar el triage. */
  tasa_retencion: number;
  fallidos: Record<string, number>;
};

/** Un token recién generado. Se muestra una vez y no se puede recuperar. */
export type TokenNuevo = { maquina: string; token: string; aviso: string };

/**
 * Un error del backend, con su código.
 *
 * Lleva `status` porque hay dos que la pantalla trata distinto: `401` manda al
 * login, y `423` significa "el kill switch está puesto", que no es una falla
 * sino el sistema haciendo lo que le pidieron.
 */
export class ErrorDeApi extends Error {
  constructor(
    readonly status: number,
    readonly codigo: string,
    mensaje: string,
  ) {
    super(mensaje);
    this.name = "ErrorDeApi";
  }

  get esSesionVencida(): boolean {
    return this.status === 401;
  }

  get esPausa(): boolean {
    return this.status === 423;
  }

  /**
   * El backend no contestó.
   *
   * Lo emite el proxy de Next (`app/api/[...ruta]/route.ts`) con su propio
   * código cuando el `fetch` al backend falla o expira. Se distingue del resto
   * porque **no hay nada que arreglar del lado de quien mira**: no es un dato
   * mal cargado ni una sesión vencida, es un servidor que se está despertando.
   * Decirle "revisá los datos" a alguien cuyo problema es que Render tardó en
   * levantar la instancia es hacerle perder el tiempo.
   */
  get esBackendCaido(): boolean {
    return this.codigo === "BACKEND_NO_DISPONIBLE" || this.status === 502;
  }
}

/**
 * El `detail` de un error, en texto legible.
 *
 * FastAPI usa el mismo campo para dos formas distintas, y el panel las recibe
 * las dos. En un error nuestro es una cadena —`"no hay nada que cambiar"`—
 * pero en un **error de validación (422) es un array de objetos**, uno por
 * campo que no pasó:
 *
 *     { "detail": [ { "loc": ["body", "maquina"], "msg": "String should ..." } ] }
 *
 * Estaba tipado como `string` a secas, así que ese array terminaba en
 * `ErrorDeApi.message` y cualquier pantalla que lo mostrara renderizaba
 * `[object Object]`. Es el mismo problema que los tipos escritos contra el
 * contrato en vez de contra la respuesta, pero en el camino de error.
 */
function leerDetalle(detail: unknown): string | null {
  if (typeof detail === "string") return detail;
  if (!Array.isArray(detail)) return null;

  const partes = detail
    .map((item) => {
      if (typeof item !== "object" || item === null) return null;
      const { loc, msg } = item as { loc?: unknown[]; msg?: string };
      if (!msg) return null;
      // `loc` es ["body", "campo"]; lo útil es el último tramo.
      const campo = Array.isArray(loc) ? loc[loc.length - 1] : undefined;
      return campo ? `${String(campo)}: ${msg}` : msg;
    })
    .filter((parte): parte is string => parte !== null);

  return partes.length ? partes.join(" · ") : null;
}

async function pedir<T>(ruta: string, opciones: RequestInit = {}): Promise<T> {
  const respuesta = await fetch(`/api${ruta}`, {
    ...opciones,
    headers: { "content-type": "application/json", ...opciones.headers },
    cache: "no-store",
  });

  if (respuesta.status === 204) return undefined as T;

  const cuerpo: unknown = await respuesta.json().catch(() => null);

  if (!respuesta.ok) {
    const detalle = cuerpo as { detail?: unknown; error?: string } | null;
    throw new ErrorDeApi(
      respuesta.status,
      detalle?.error ?? String(respuesta.status),
      leerDetalle(detalle?.detail) ??
        detalle?.error ??
        `El servidor contest\u00f3 ${respuesta.status}`,
    );
  }
  return cuerpo as T;
}

const conCuerpo = (metodo: string, datos?: unknown): RequestInit => ({
  method: metodo,
  body: datos === undefined ? undefined : JSON.stringify(datos),
});

// --- Sesión ----------------------------------------------------------------

export const ingresar = (clave: string) =>
  pedir<{ ok: boolean }>("/sesion", conCuerpo("POST", { clave }));

export const salir = () =>
  pedir<{ ok: boolean }>("/sesion", { method: "DELETE" });

// --- Estado ----------------------------------------------------------------

export const traerEstado = () => pedir<Estado>("/estado");

// --- Máquinas --------------------------------------------------------------

export const altaMaquina = (datos: {
  maquina: string;
  nombre: string;
  telefono_linea?: string | null;
  tope_diario?: number;
}) => pedir<TokenNuevo>("/vendedores", conCuerpo("POST", datos));

export const rotarToken = (maquina: string) =>
  pedir<TokenNuevo>(`/vendedores/${maquina}/token`, conCuerpo("POST"));

export const editarMaquina = (
  maquina: string,
  cambios: {
    activo?: boolean;
    tope_diario?: number;
    pausado_hasta?: string | null;
    acepto_condiciones?: boolean;
    /** Borra el cursor del barrido: la próxima corrida vuelve al fondo. */
    reiniciar_barrido?: boolean;
    /** Borra el cursor de la ventana (D43): la próxima corrida vuelve al extremo viejo. */
    reiniciar_ventana?: boolean;
    quitar_pausa_cuota?: boolean;
    /** D72: el número de la línea. "" lo borra; el backend lo pasa a E.164 o contesta 422. */
    telefono_linea?: string;
    /** D74: "dedicado" sólo si la máquina reporta el lector listo; si no, 409. */
    motor_lectura?: MotorLectura;
  },
) =>
  pedir<{ ok: boolean }>(`/vendedores/${maquina}`, conCuerpo("PATCH", cambios));

/**
 * Vaciar el sistema para entregarlo (D28).
 *
 * `confirmacion` tiene que ser exactamente "BORRAR": el backend lo verifica,
 * así que la pantalla no puede aflojarlo por su cuenta.
 */
export const empezarDeCero = (opciones: {
  confirmacion: string;
  restablecer_configuracion?: boolean;
  borrar_maquinas?: boolean;
}) =>
  pedir<{
    borrados: Record<string, number>;
    configuracion_restablecida: boolean;
    maquinas_borradas: boolean;
  }>("/sistema/empezar-de-cero", conCuerpo("POST", opciones));

/**
 * Lo mismo que el botón de la página pública (D70), apretado por el dueño:
 * abre la ventana en la computadora o le pide que verifique. 429 si ya se
 * pidió hace menos de dos minutos.
 */
export const reconectarMaquina = (maquina: string, tipo: "whatsapp" | "claude" | "verificar") =>
  pedir<{ ok: boolean }>(`/vendedores/${maquina}/reconectar/${tipo}`, conCuerpo("POST"));

export const bajaMaquina = (maquina: string) =>
  pedir<{ ok: boolean }>(`/vendedores/${maquina}`, { method: "DELETE" });

// --- El botón --------------------------------------------------------------

export const dispararCorrida = (
  tipo: "diagnostico" | "generacion" = "diagnostico",
) =>
  pedir<{ id: string; maquinas: string[]; jobs: number }>(
    "/corridas",
    conCuerpo("POST", { tipo }),
  );

export const traerCorrida = (id: string) => pedir<Corrida>(`/corridas/${id}`);

/**
 * Las últimas corridas.
 *
 * Distinto del historial, que es el registro de auditoría y sirve para
 * reconstruir qué pasó con **un mensaje**. Esto es para mirar el trabajo de los
 * últimos días.
 */
export const traerCorridas = (limite = 50) =>
  pedir<{ corridas: Corrida[] }>(`/corridas?limite=${limite}`);

/**
 * Cómo salió una corrida.
 *
 * ⚠️ Esta ruta existía en el backend desde hacía tiempo y **no estaba en este
 * archivo**: era la única de las del panel que el front no llamaba nunca. Es
 * justo lo que necesita la pantalla de detalle — cómo se repartieron los
 * mensajes, cuántos salieron, cuánto costó y qué proporción reescribió un
 * humano.
 */
export const traerMetricasDeCorrida = (id: string) =>
  pedir<MetricasDeCorrida>(`/corridas/${id}/metricas`);

export const cancelarCorrida = (id: string) =>
  pedir<{ ok: boolean; jobs_cortados: number }>(
    `/corridas/${id}/cancelar`,
    conCuerpo("POST"),
  );

/** El "ya lo miré, continuar" de una corrida que el canario frenó (D31).
 * Vuelve la corrida a `enviando` y suelta el kill switch. */
export const reanudarCorrida = (id: string) =>
  pedir<{ ok: boolean }>(`/corridas/${id}/reanudar`, conCuerpo("POST"));

// --- Revisión de borradores ------------------------------------------------

/** Retoma el encadenado de lo que quedó en BORRADOR (D36): lo normal es que
 * no haya nada — cada redacción se encadena sola al volver. */
export const validarCorrida = (id: string) =>
  pedir<{
    encolados: number;
    descartados: number;
    en_pausa: number;
  }>(`/corridas/${id}/validar`, conCuerpo("POST"));

export const traerMensajes = (id: string) =>
  pedir<Revision>(`/corridas/${id}/mensajes`);

export const editarMensaje = (id: string, texto: string) =>
  pedir<{ ok: boolean }>(`/mensajes/${id}`, conCuerpo("PATCH", { texto }));

export const vetarMensaje = (id: string) =>
  pedir<{ ok: boolean }>(`/mensajes/${id}/veto`, conCuerpo("POST"));

export const liberarMensaje = (id: string) =>
  pedir<{ ok: boolean }>(`/mensajes/${id}/liberar`, conCuerpo("POST"));

/**
 * El botón del envío REAL. Nada sale por inacción: esto es lo que pasa cuando
 * una persona miró y decidió. Los borradores ya no pasan por acá (D36): se
 * dejan solos en los chats al generar.
 *
 * `modo` es "prueba" por defecto en el backend también: para que algo salga de
 * verdad hay que decirlo en los dos lados.
 */
export const enviarCorrida = (id: string, modo: "prueba" | "real" = "prueba") =>
  pedir<{ mensajes: number; jobs: number; modo: string }>(
    `/corridas/${id}/enviar`,
    conCuerpo("POST", { modo }),
  );

// --- Alertas y métricas ----------------------------------------------------

export const traerAlertas = () =>
  pedir<{ alertas: Alerta[]; urgentes: number }>("/alertas");

export const traerMetricas = (dias = 30) =>
  pedir<Metricas>(`/metricas?dias=${dias}`);

// --- Kill switch -----------------------------------------------------------

export const pausarSistema = (pausado: boolean) =>
  pedir<{ pausado: boolean }>("/sistema/pausa", conCuerpo("POST", { pausado }));

/** D63: que todas las máquinas se actualicen ya, sin esperar su hora. */
export const actualizarAhora = () =>
  pedir<{ hasta: string }>("/sistema/actualizar-ahora", conCuerpo("POST", {}));

/** D73: el token de `claude setup-token`. Las tres devuelven sólo el resumen, nunca el valor. */
export const traerTokenClaude = () => pedir<TokenClaude>("/sistema/token-claude");

export const cargarTokenClaude = (token: string) =>
  pedir<TokenClaude>("/sistema/token-claude", conCuerpo("POST", { token }));

export const borrarTokenClaude = () =>
  pedir<TokenClaude>("/sistema/token-claude", { method: "DELETE" });

// --- Configuración e historial ---------------------------------------------

export const traerConfiguracion = () => pedir<Configuracion>("/configuracion");

export const guardarConfiguracion = (cambios: Partial<Configuracion>) =>
  pedir<Configuracion>("/configuracion", conCuerpo("PATCH", cambios));

export const traerHistorial = (limite = 100) =>
  pedir<{ eventos: Evento[] }>(`/historial?limite=${limite}`);
