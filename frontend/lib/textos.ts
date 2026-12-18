/**
 * Todos los textos de la interfaz, en un solo archivo (08 §3).
 *
 * El cliente va a querer cambiar palabras, y cuando lo pida no queremos salir a
 * buscarlas por veinte componentes. Regla: si un texto lo lee una persona, vive
 * acá. Los mensajes de error técnicos que sólo van al log, no.
 *
 * `as const` para que los tipos sean los literales y no `string`: si alguien
 * borra una clave que está en uso, lo dice el typecheck y no el navegador.
 */
export const textos = {
  app: {
    titulo: "Seguimiento Comercial",
    descripcion: "Panel de seguimiento comercial.",
  },

  login: {
    // El único lugar de todo el panel donde aparece la marca. Adentro, el
    // encabezado dice qué es la herramienta, no de quién es.
    marca: "centonara",
    marcaBajada: "pietra e porfido",
    titulo: "Seguimiento Comercial",
    subtitulo: "Ingresá la contraseña del panel.",
    clave: "Contraseña",
    entrar: "Entrar",
    entrando: "Entrando…",
    incorrecta: "Contraseña incorrecta.",
    sinBackend:
      "No se pudo hablar con el servidor. Probá de nuevo en un momento.",
  },

  // Las dos pantallas que aparecen cuando algo sale mal. Escritas para quien
  // vende materiales, no para quien programó: nada de "excepción" ni "cliente".
  error: {
    titulo: "Esta pantalla se rompió",
    detalle:
      "No es algo que hayas hecho mal. Probá de nuevo; si vuelve a pasar, avisale al equipo técnico con el código de abajo.",
    reintentar: "Probar de nuevo",
    codigo: "Código",
  },

  noEncontrado: {
    titulo: "Esta dirección no existe",
    detalle:
      "Puede ser un enlace viejo, o una corrida que ya no está. Desde el panel llegás a todo lo que hay.",
    volver: "Ir al panel",
  },

  // El backend caído no es un error del panel: es un dato que la pantalla tiene
  // que poder mostrar. El proxy ya lo distingue con su propio código.
  sinBackend: {
    titulo: "El servidor no responde",
    detalle:
      "El panel está bien; el que no contesta es el servidor. Suele durar menos de un minuto. No hace falta que toques nada más.",
    reintentar: "Volver a intentar",
  },

  panel: {
    titulo: "Panel",
    salir: "Salir",
    maquinas: "Máquinas",
    sinMaquinas: "Todavía no hay ninguna máquina dada de alta.",
    enviadosHoy: "Mensajes enviados hoy",
    proximaCorrida: "Próxima corrida",
    proximaCorridaApagada: "Corrida automática apagada",
    corridas: "Corridas",
    configuracion: "Configuración",
    historial: "Historial",
    comandos: "Comandos",
  },

  killSwitch: {
    frenar: "Frenar todo",
    reanudar: "Reanudar",
    frenado: "Sistema frenado",
    frenadoDetalle: "Ninguna máquina está recibiendo trabajo.",
    confirmarTitulo: "Frenar todo el sistema",
    confirmar:
      "Las máquinas van a dejar de recibir trabajo en menos de 10 segundos.",
    // Que frenar es reversible tiene que estar escrito: si alguien duda de eso,
    // duda justo cuando no hay tiempo para dudar.
    confirmarNota: "Se puede reanudar en cualquier momento, con un solo click.",
    avisoFrenado: "Sistema frenado. Las máquinas dejan de recibir trabajo.",
    avisoReanudado: "Sistema reanudado.",
    avisoFallo: "No se pudo cambiar el estado del sistema. Probá de nuevo.",
  },

  boton: {
    disparar: "Generar seguimientos",
    disparando: "Arrancando…",
    diagnostico: "Correr diagnóstico",
    diagnosticoAyuda:
      "Revisa que las máquinas estén listas. No lee ningún chat ni cuesta nada.",
    sinMaquinas: "No hay ninguna máquina activa y sin pausar.",
    enCurso: "Corrida en curso",
    progreso: (hechos: number, total: number) => `${hechos} de ${total} listos`,
    cancelar: "Cancelar corrida",
    confirmarCancelarTitulo: "Cancelar la corrida en curso",
    confirmarCancelar:
      "Lo que todavía no se hizo se descarta. Lo que ya se generó queda en revisión y no se pierde.",

    // Generar cuesta dinero y abre el navegador en la máquina de cada
    // vendedor: la confirmación dice cuánto trabajo se está pidiendo, porque
    // "¿confirmás?" a secas no deja decidir nada.
    generarConfirmarTitulo: "Vas a generar seguimientos",
    generarConfirmarDetalle: (maquinas: number, chats: number) =>
      `${maquinas === 1 ? "1 máquina va" : `${maquinas} máquinas van`} a abrir WhatsApp y leer ` +
      `hasta ${chats} chats ${maquinas === 1 ? "" : "cada una"}`.trim() +
      ". Tarda unos minutos y tiene costo por chat leído.",
    generarConfirmarNota:
      "Sólo se redactan borradores de los números que estén en destinos permitidos, y los que pasan las reglas quedan directamente como borradores en el WhatsApp de cada vendedor. Nada se envía: los manda cada vendedor.",
    generarConfirmarNotaAutomatica:
      "El envío automático está activo: dentro del horario de envío, los seguimientos salen solos de la línea de cada vendedor, sin que nadie los revise antes.",
    generarConfirmar: "Generar",
    revisarBorradores: "Revisar borradores",
  },

  // D64, en Ajustes → Automático y en cada máquina.
  descanso: {
    titulo: "Descanso",
    prendido: (desde: string, hasta: string, noches: string, libres: string) =>
      `Las máquinas descansan de ${desde} a ${hasta}, ${noches}${libres ? `, y ${libres} todo el día` : ""}.`,
    apagado: "Apagado: las máquinas quedan prendidas y trabajando las 24 horas.",
    queHace:
      "Durante el descanso nada trabaja ni gasta tokens. Con «Suspender», cada computadora además se duerme; a la mañana la despierta el vendedor cuando llega (con mover el mouse o tocar una tecla). Si a una hora de la corrida sigue dormida, el panel avisa.",
    noches: "Noches",
    diaLibre: "Día libre (todo el día)",
    suspender: "Suspender las computadoras",
    guardar: "Guardar descanso",
    choca: (que: string) => `La ${que} cae dentro del descanso: ese día no va a salir.`,
    descansandoHasta: (hora: string) => `Descansando hasta ${hora}`,
    dormida: "Dormida: la despierta el vendedor",
    estadoEnMaquina: {
      suspende: "Se duerme en el descanso; la despierta el vendedor",
      descansa_sin_suspender: "Descansa sin dormirse (la suspensión está apagada)",
    } as Record<string, string>,
  },

  // D63, en Ajustes → Sistema → Versión del agente.
  actualizacion: {
    titulo: "Actualización programada",
    prendida: (hora: string) =>
      `Las computadoras se actualizan una vez por día, a las ${hora}. Además revisan que el agente esté andando 15 minutos antes de la corrida y de la repesca.`,
    apagada: "Apagada: las computadoras buscan versión nueva al iniciar sesión y cada hora.",
    queHace:
      "Cada computadora toma este horario sola, en menos de un minuto: no hay que tocar ninguna. Si alguna no puede cambiar su horario, sigue buscando cada hora y lo dice en su detalle.",
    ahoraTitulo: "Actualizar ahora",
    ahoraAyuda: "Para un arreglo urgente: las computadoras prendidas se actualizan en el próximo minuto, sin esperar su hora.",
    ahoraBoton: "Actualizar ahora",
    avisoAhora: "Listo: las computadoras prendidas se actualizan en el próximo minuto.",
    avisoFallo: "No se pudo pedir la actualización. Probá de nuevo.",
    estadoEnMaquina: {
      ok: "Se actualiza a horario",
      cada_hora: "Busca versión nueva cada hora",
    } as Record<string, string>,
    estadoFalla: "No pudo cambiar su horario: sigue buscando cada hora",
  },

  // D61 y D60, en Ajustes → Automático.
  repesca: {
    titulo: "Repesca",
    prendida: (hora: string, dias: string) =>
      `A las ${hora}, ${dias}, revisa qué hizo cada máquina hoy y completa lo que faltó.`,
    apagada: "Apagada: nadie revisa si cada máquina llegó a sus borradores del día.",
    queHace:
      "Mira cuántos borradores dejó cada máquina contra el tope del día. A la que le faltó y está prendida le larga una corrida sólo a ella, por lo que le falta. Las que pararon porque no quedaban chats, las que siguen sin cuota de Claude y las apagadas quedan anotadas, sin corrida.",
    soloBorradoresTitulo: (hora: string) => `A las ${hora} la repesca sólo deja borradores`,
    soloBorradores: (inicio: string, fin: string) =>
      `El envío automático sólo envía dentro del horario de envío (${inicio} a ${fin}, en los días marcados). Para que la repesca también envíe, adelantala o extendé el horario de envío más abajo.`,
    pausaCuotaTitulo: "Pausa sin cuota de Claude",
    pausaCuotaAyuda:
      "Si Claude se queda sin cuota, se pausan todas las máquinas, porque comparten la cuenta. Si el aviso dice a qué hora vuelve, se usa esa hora.",
    pausaCuotaQueHace:
      "Esto es lo que dura la pausa cuando el aviso no dice la hora. Mientras tanto no se gasta nada, y cuando vuelve la cuota se completa solo lo que faltó, salvo que ya sea de noche.",
    hoyTitulo: "Cómo terminó el día",
    hoyResultado: {
      completa: "completa",
      sin_chats: "no quedaban chats",
      sin_cuota: "sin cuota de Claude",
      pausada: "pausada",
      ausente: "apagada",
      repescada: "repescada",
    } as Record<string, string>,
    hoySinDisparo: {
      completo: "Todas completaron: no hizo falta repescar.",
      pausa_global: "El sistema estaba frenado: revisó pero no largó nada.",
      circuito_viejo: "Con el circuito de siempre no se repesca: revisó pero no largó nada.",
      sin_maquinas: "Ninguna de las que faltaban estaba disponible.",
    } as Record<string, string>,
    hoyCorrida: "Ver la corrida de la repesca",
    proxima: (cuando: string) => `Próxima repesca: ${cuando}`,
  },

  maquina: {
    online: "Conectada",
    offline: "Sin conexión",
    pausada: "Pausada",
    // D60: Claude se quedó sin cuota en esa máquina y se pausó sola.
    sinCuota: (hora: string) => `Sin cuota hasta ${hora}`,
    quitarPausaCuota: "Quitar la pausa por cuota",
    avisoCuotaQuitada: "Listo: la máquina vuelve a tomar trabajo.",
    degradada: "Degradada",
    inactiva: "Inactiva",
    sinConsentimiento: "Sin consentimiento registrado",
    sinConsentimientoDetalle:
      "No se le van a encolar envíos hasta que conste que sabe que el sistema escribe en su nombre.",
    registrarConsentimiento: "Registrar consentimiento",
    confirmarConsentimientoTitulo: "Registrar el consentimiento",
    confirmarConsentimiento: (nombre: string) =>
      `¿${nombre} ya tuvo la conversación y aceptó que el sistema escriba desde su línea, con su nombre?`,
    confirmarConsentimientoNota:
      "Queda registrado con fecha en la auditoría. Es lo único que habilita a esta máquina a enviar.",

    activar: "Activar",
    desactivar: "Desactivar",
    // Pausar por hoy es del vendedor sobre su propia máquina; activar es del
    // dueño. Son dos decisiones de dos personas, por eso son dos botones.
    pausarPorHoy: "Pausar por hoy",
    reanudarHoy: "Quitar la pausa",
    rotarToken: "Rotar token",
    darDeBaja: "Dar de baja",
    confirmarBajaTitulo: (nombre: string) => `Dar de baja ${nombre}`,
    confirmarBaja:
      "Se borra la máquina y se revoca su token. Para volver a usarla hay que darla de alta de nuevo e instalarla otra vez.",

    ultimoLatido: "Último latido",
    nunca: "nunca",
    version: "Versión",
    // El commit que corre, contra el que fija el panel (D45). "Sin instalar"
    // es una máquina que reporta 0.1.0: nunca pasó por el actualizador, y
    // hasta que pase no se puede saber si está al día.
    versionAlDia: "al día",
    versionAtrasada: "atrasada",
    versionSinActualizador: "sin actualizador",
    versionEsperada: (sha: string) => `el panel fija ${sha.slice(0, 7)}`,
    modo: "Modo",
    topeDiario: "Tope de mensajes por día",
    topeDiarioAyuda: "Lo que protege la línea de este vendedor en particular.",

    fallando: "Hay algo que resolver en esta máquina",
    verChequeos: "Ver el detalle",
    chequeosDe: "Estado de",
    chequeoOk: "Bien",
    chequeoFalla: "Hay que resolverlo",
    chequeoNoAplica: "No aplica",

    avisoActivada: "Máquina activada.",
    avisoDesactivada: "Máquina desactivada. Deja de recibir trabajo.",
    avisoPausada: "Pausada hasta mañana.",
    avisoDespausada:
      "Pausa quitada. Si sigue pausada, la frenó el sistema (fallaron sus primeros envíos): se suelta reanudando o cancelando la corrida.",
    avisoTope: "Tope diario actualizado.",
    avisoConsentimiento: "Consentimiento registrado.",
    avisoBaja: (nombre: string) =>
      `${nombre} se dio de baja y su token quedó revocado.`,
    avisoFallo: "No se pudo guardar el cambio. Probá de nuevo.",
  },

  revision: {
    titulo: "Revisar borradores",
    volver: "Volver al panel",
    cargando: "Cargando…",
    validando: "Pasando por las reglas…",
    sinMensajes: "Esta corrida todavía no generó borradores.",

    retenidos: "Necesitan tu decisión",
    retenidosAyuda:
      "Algo llamó la atención en estos chats. Miralos antes de que salgan.",
    // D36: los borradores se dejan solos en los chats al generar. Este grupo
    // es informativo — lo hecho, no lo pendiente.
    dejados: "Ya están en los chats",
    dejadosAyuda:
      "El sistema los escribió como borradores en el WhatsApp de cada vendedor. Los manda cada vendedor, chat por chat; las señales que veas son información, no un freno.",
    listos: "Listos para el envío real",
    listosAyuda:
      "Liberados o pendientes de envío. Salen recién cuando aprietes Envío.",
    descartados: "No van a salir",
    descartadosAyuda: "El sistema los frenó. No hay nada que decidir.",

    editar: "Editar",
    guardar: "Guardar",
    cancelar: "Cancelar",
    vetar: "Frenar",
    liberar: "Liberar",
    vetado: "Frenado",
    enElChat: "En el chat",
    enviadoSolo: "Enviado",
    // Escrito sobre una venta cerrada (D41): pregunta cómo le fue, no vende.
    postVenta: "Post-venta",
    escribiendose: "Escribiéndose…",

    // El botón dice el número: "enviar" a secas no deja claro cuántos salen.
    enviar: (cuantos: number) =>
      cuantos === 1 ? "Enviar 1 mensaje" : `Enviar ${cuantos} mensajes`,
    enviando: "Encolando…",
    nadaQueEnviar: "No hay ningún mensaje listo para salir.",
    enviarAyuda:
      "Salen espaciados, en orden aleatorio. Los primeros tres salen y el sistema espera diez minutos antes de soltar el resto.",

    // --- El envío real (D36 dejó un solo botón) ---------------------------
    //
    // "Dejar borradores" ya no es un botón: los borradores se dejan solos en
    // los chats al terminar cada redacción. Lo único que sigue pidiendo una
    // decisión es el envío REAL, y su fricción no se toca.
    modoReal: "Envío",
    modoRealDetalle:
      "Los mensajes salen de la línea de cada vendedor y llegan a los contactos. No se puede deshacer.",
    modoRealSinDestinos:
      "No se puede enviar: la lista de destinos permitidos está vacía, y vacía significa a nadie. Se abre desde Configuración.",

    // Misma fricción que liberar retenidos en lote: escribir el número obliga
    // a leerlo, que es todo lo que hace falta.
    enviarRealConfirmar: (cuantos: number) =>
      `Van a salir ${cuantos} ${cuantos === 1 ? "mensaje" : "mensajes"} de verdad, ` +
      `desde la línea de cada vendedor. Escribí ${cuantos} para confirmar.`,
    enviarRealBoton: (cuantos: number) =>
      cuantos === 1 ? "Enviar 1 mensaje" : `Enviar ${cuantos} mensajes`,

    // El resultado dice que fue DE VERDAD: "se encolaron 3 mensajes" sin más
    // deja al operador sin saber qué acaba de hacer.
    enviadoReal: (cuantos: number) =>
      `Se encolaron ${cuantos} ${cuantos === 1 ? "mensaje" : "mensajes"} para salir de verdad.`,

    // Liberar de a muchos pide escribir el número. Vetar de a uno, no: frenar
    // de más no le hace daño a nadie.
    liberarTodos: (cuantos: number) => `Liberar los ${cuantos}`,
    liberarTodosConfirmar: (cuantos: number) =>
      `Van a salir ${cuantos} mensajes que el sistema apartó. Escribí ${cuantos} para confirmar.`,
  },

  /**
   * Los diez chequeos que el agente corre sobre su propia máquina.
   *
   * ⚠️ **Esto es la diferencia entre este sistema y el "502 mudo" del MVP.** El
   * panel ya recibía qué chequeo falló, pero mostraba el nombre técnico tal
   * cual: la tarjeta de una máquina decía `claude_bin`, `permiso_mcp`,
   * `device_id`. Para el dueño de una empresa de materiales eso es exactamente
   * tan útil como no decir nada.
   *
   * Cada uno tiene qué es y —lo que importa— **qué hacer**. Siete de los diez
   * vienen de problemas que ya ocurrieron durante la instalación del MVP y van
   * a volver a ocurrir en cada Mac nueva, así que la instrucción tiene que
   * poder seguirse por teléfono.
   */
  chequeos: {
    claude_bin: {
      nombre: "Claude Code",
      detalle:
        "El programa que lee los chats no está donde el agente lo busca.",
      queHacer:
        "Correr el instalador de nuevo en esa Mac (paso 2.2 del instructivo).",
    },
    permiso_mcp: {
      nombre: "Permiso del navegador",
      detalle: "Claude no tiene permiso para manejar Chrome en esta máquina.",
      queHacer:
        "Lo deja listo el instalador. Si sigue en rojo, correrlo de nuevo.",
    },
    permiso_sitio: {
      nombre: "Permiso de WhatsApp Web",
      detalle:
        "La extensión de Chrome necesita permiso para entrar a WhatsApp Web.",
      queHacer:
        "Se concede a mano en Chrome, una sola vez (paso 2.1 del instructivo).",
    },
    device_id: {
      nombre: "Chrome de esta máquina",
      detalle:
        "El agente no sabe cuál de los Chrome abiertos es el de esta computadora.",
      queHacer: "Correr el instalador de nuevo: lo averigua solo.",
    },
    perfiles: {
      nombre: "Perfil de Chrome",
      detalle:
        "Ningún perfil de Chrome tiene la extensión de Claude y WhatsApp juntos, y la máquina no lo puede arreglar sola.",
      queHacer:
        "Hacer lo que dice la máquina, abajo, en esa computadora.",
    },
    chrome: {
      nombre: "Chrome responde",
      detalle: "Chrome no contestó cuando el agente le habló.",
      queHacer:
        "Reiniciar la Mac suele alcanzar. Si no, avisar al equipo técnico.",
    },
    navegador_envio: {
      nombre: "Navegador de envío",
      detalle:
        "La ventana propia que usa para escribir todavía no se vinculó con WhatsApp.",
      queHacer:
        "Escanear el QR desde el teléfono del vendedor (paso 2.4 del instructivo).",
    },
    whatsapp_sesion: {
      nombre: "Sesión de WhatsApp",
      detalle:
        "WhatsApp Web cerró la sesión. Pasa cada tantos días y no es una falla.",
      queHacer: "Escanear el QR de nuevo desde el teléfono del vendedor.",
    },
    claude_md: {
      nombre: "Instrucciones de la máquina",
      detalle:
        "Falta el archivo que le explica al modelo qué hace este sistema.",
      queHacer: "Correr el instalador de nuevo.",
    },
    permisos_macos: {
      nombre: "Permisos de macOS",
      detalle:
        "macOS no le dio permiso al agente para manejar otros programas.",
      queHacer:
        "Ajustes del Sistema → Privacidad y seguridad → Automatización.",
    },
    selectores: {
      nombre: "Lectura de WhatsApp",
      detalle:
        "WhatsApp Web cambió por dentro y el sistema dejó de reconocer la pantalla.",
      queHacer:
        "Es para el equipo técnico: hay que recalibrar antes de la próxima corrida.",
    },
  } as Record<string, { nombre: string; detalle: string; queHacer: string }>,

  historial: {
    titulo: "Historial",
    filtrar: "Filtrar por tipo",
    grupos: {
      todo: "Todo",
      mensajes: "Mensajes",
      corridas: "Corridas",
      cambios: "Cambios y frenos",
    } as Record<string, string>,
    vacio: "Todavía no pasó nada.",
    vacioFiltrado: "No hay eventos de este tipo.",
    verCorrida: "Ver la corrida",
    anteriores: "Más recientes",
    siguientes: "Más viejos",
    pagina: (actual: number, total: number) => `Página ${actual} de ${total}`,
  },

  metricas: {
    titulo: "Cómo viene",
    periodo: "Período",
    dias: (cuantos: number) => `${cuantos} días`,
    enviados: "Mensajes entregados",
    enviadosAyuda: (corridas: number, mensajes: number) =>
      `${corridas} ${corridas === 1 ? "corrida" : "corridas"}, ${mensajes} ${mensajes === 1 ? "borrador" : "borradores"}`,
    costoPorMensaje: "Costo por mensaje",
    costoTotal: (total: number) => `US$ ${total.toFixed(2)} en total`,
    reescritos: "Reescritos por vos",
    reescritosAyuda: "Si es alto, los borradores no están sirviendo",
    apartados: "Apartados para revisar",
    apartadosAyuda: "Lo esperable es entre 10% y 20%",
    fallidos: (cuantos: number) =>
      cuantos === 1 ? "1 envío no salió" : `${cuantos} envíos no salieron`,
  },

  corrida: {
    tituloGeneracion: "Generación de seguimientos",
    tituloDiagnostico: "Diagnóstico de las máquinas",
    modoReal: "Envío real",
    modoPrueba: "Borradores",
    terminada: "Terminada",
    enCurso: "En curso",
    // Los dos estados que antes eran invisibles (D31): una corrida frenada se
    // veía "casi terminada" y nadie entendía por qué no avanzaba.
    frenada: "Frenada por el sistema",
    cancelada: "Cancelada",
    // D59: quién no entró o se cortó, para que "faltó una máquina" tenga motivo.
    afueraTitulo: (n: number) =>
      n === 1 ? "Una máquina no trabajó en esta corrida" : `${n} máquinas no trabajaron en esta corrida`,
    afueraMotivo: {
      sin_latido: "no daba señales cuando se largó la corrida",
      pausada: "estaba pausada",
      frenada: "estaba frenada por el canario",
      sin_cuota: "estaba sin cuota de Claude",
      // D72, D69.4: lo que dijo la máquina de sus sesiones.
      linea_equivocada: "tiene vinculado un WhatsApp que no es el de su línea",
      sin_whatsapp: "tenía WhatsApp desconectado",
      // Desde D76 ya no se usa; queda para las corridas viejas.
      sin_claude: "tenía Claude desconectado en Chrome",
    } as Record<string, string>,
    afueraAusente: (hora: string) => `dejó de dar señales a mitad de la corrida (${hora}) y se le cortó el trabajo`,
    afueraAccion:
      "La corrida siguió con las demás. Cuando la computadora vuelva a estar prendida, entra sola en la próxima.",
    verTodas: "Ver todas",
    resumen: "Resumen de la corrida",
    avance: "Avance",
    avanceAyuda: "Trabajos hechos de los que se encolaron",
    maquinas: "Máquinas",
    borradores: "Borradores",
    editados: (cuantos: number) => `${cuantos} reescritos a mano`,
    costo: "Costo",
    costoPorBorrador: (valor: number) => `US$ ${valor.toFixed(3)} por borrador`,
    irARevision: "Revisar los borradores",

    envio: "Qué pasó con cada mensaje",
    envioAyuda:
      "Se actualiza sola mientras haya algo saliendo. Los mensajes salen espaciados, así que esto tarda.",
    sinEnvios: "Todavía no se envió ninguno.",
    reparto: "Cómo quedaron los borradores",
    tandas: "Las tandas del pase único",
    tandasAyuda:
      "Cada tanda es una pasada del modelo por el navegador. Lo que importa es el desglose: distingue «el prompt se puso estricto» de «el recorrido se rompió».",
    tandasResumen: (visitados: number, dejados: number) =>
      `Se abrieron ${visitados} chats y quedaron ${dejados} borradores.`,
    salteadosPorQue: "Salteados, y por qué",
    comoTermino: "Cómo terminó",
    dejadosDePedidos: (dejados: number, pedidos: number) =>
      `${dejados} de ${pedidos}`,
    // Los nombres técnicos de los motivos de salteo, en castellano.
    motivosDeSalteo: {
      campo_ocupado: "con el campo ocupado",
      sin_tema: "sin tema",
      fuera_de_lista: "fuera de la lista",
      disconforme: "disconformes",
      ya_compro: "con la venta ya cerrada",
      numero_repetido: "con el número repetido",
      reporte_sin_texto: "reportados sin texto",
      otro: "por otro motivo",
    } as Record<string, string>,
    // Por qué no hubo tanda siguiente.
    finDeTanda: {
      fin_de_ventana: "No quedan chats en la ventana",
      tope_de_tandas: "Se llegó al tope de tandas",
      tope_diario_borradores: "Se llegó al tope del día",
      tope_por_corrida: "Se llegó al tope de la corrida",
      tanda_vacia: "No visitó ningún chat",
      tanda_fallida: "La tanda falló",
      tanda_viva_o_sin_destinos: "Ya había otra tanda en curso",
    } as Record<string, string>,
    // Por qué falló, en palabras del agente. Antes sólo se podía leer en Mongo.
    porQueFallo: (codigo: string | null, motivo: string | null) =>
      [codigo, motivo].filter(Boolean).join(": "),
    estado: "Estado",
    cuantos: "Cuántos",
    contacto: "Contacto",
    maquina: "Máquina",
    quePaso: "Qué pasó",
  },

  corridas: {
    titulo: "Corridas",
    cuando: "Cuándo",
    que: "Qué",
    comoTermino: "Cómo terminó",
    maquinas: "Máquinas",
    costo: "Costo",
    generacion: "Generación",
    diagnostico: "Diagnóstico",
    ninguna: "Todavía no se disparó ninguna corrida.",
    conFallas: (cuantas: number) =>
      cuantas === 1
        ? "Terminada, 1 con falla"
        : `Terminada, ${cuantas} con fallas`,
    costoTotal: (total: number, cuantas: number) =>
      `${cuantas} ${cuantas === 1 ? "corrida" : "corridas"}, US$ ${total.toFixed(2)} en total.`,
  },

  // Los botones que resuelven una alerta, cuando la alerta tiene uno (D31).
  alertas: {
    verCorrida: "Ver la corrida",
    reanudar: "Ya lo miré, continuar",
    reanudando: "Reanudando…",
    avisoReanudada: "La corrida sigue. Los envíos pendientes se retoman.",
    avisoFalloReanudar: "No se pudo reanudar. Probá de nuevo.",
  },

  /** Los siete estados de un mensaje, dichos como los diría una persona. */
  estados: {
    BORRADOR: "Sin revisar por el sistema",
    RETENIDO: "Apartado para que lo mires",
    EN_ESPERA: "Listo para salir",
    ENVIANDO: "Saliendo",
    ENVIADO: "Entregado",
    BORRADOR_DEJADO: "Borrador dejado en WhatsApp",
    DESCARTADO: "No sale",
  } as Record<string, string>,

  /**
   * Por qué falló un envío.
   *
   * Llegan del backend y hasta ahora no se mostraban en ningún lado: el panel
   * dejaba de hablar del tema apenas se apretaba enviar. Son la diferencia
   * entre "algo salió mal" y saber si hay que llamar al vendedor, esperar, o
   * frenar todo.
   *
   * ⚠️ `SIN_CONFIRMAR` es el único que pide una acción de verdad: significa
   * que se apretó enviar y no se pudo confirmar en el chat. **El mensaje puede
   * haber salido.** Por eso no se reintenta —mandarlo dos veces sería peor— y
   * por eso el texto dice que hay que mirar el teléfono.
   */
  motivos: {
    CONTACTO_NO_COINCIDE:
      "El chat no era el de esa persona. El sistema abortó antes de escribir nada.",
    NUMERO_NO_RESOLUBLE:
      "No se pudo leer el número del contacto con certeza. No se escribió nada.",
    DESTINO_NO_PERMITIDO:
      "El número no está en la lista de destinos permitidos.",
    SIN_CONFIRMAR:
      "Se apretó enviar y no se pudo confirmar. Puede haber salido: conviene mirar el teléfono del vendedor antes de hacer nada.",
    SELECTOR_ROTO:
      "WhatsApp Web cambió por dentro. La corrida se frenó a propósito.",
    CAMPO_NO_VACIO:
      "Había algo escrito en el chat. No se tocó para no pisar lo del vendedor.",
    CHAT_NO_ABRE:
      "No se pudo abrir el chat. Si les pasa a todos los de una máquina, mirá su tarjeta: puede estar corriendo en simulado (sólo pasa en desarrollo).",
    SESION_CAIDA:
      "La sesión de WhatsApp de esa máquina venció. Hay que escanear el QR de nuevo.",
    TIMEOUT: "WhatsApp tardó demasiado en responder.",
    ERROR_INESPERADO:
      "Algo falló y no está clasificado. El detalle está en el log de la máquina.",
    rechazado: "Una regla lo frenó.",
    vetado: "Lo frenaste vos.",
    vencido: "Quedó viejo antes de salir.",
    fallido: "El envío falló.",
    sin_confirmar: "Se apretó enviar y no se pudo confirmar.",
    cancelado: "Se canceló la corrida antes de que saliera.",
    CANCELADO: "Se canceló la corrida antes de que saliera.",
    LIMITE_USO:
      "Claude se quedó sin cuota. Como la cuenta es una sola, se pausaron todas las máquinas hasta que vuelva, y ahí se completa solo lo que faltó.",
    MAQUINA_AUSENTE:
      "La computadora dejó de dar señales a mitad de la corrida y su trabajo se cortó para que la corrida termine.",
    VENCIDO: "La corrida pasó su límite de horas y se cerró lo que quedaba.",
    NAVEGADOR_AUSENTE:
      "El Chrome de esa máquina no estaba conectado a Claude: cerrado, en otro perfil o sin la extensión. No se reintentó para no gastar de más.",
    // D69.3: un 401 de Claude Code. Se arregla cargando el token en Ajustes → Sistema (D73).
    CLAUDE_SIN_SESION: "Claude Code no tiene sesión en esa computadora",
  } as Record<string, string>,

  // Los nombres técnicos no se le muestran a nadie.
  senales: {
    PALABRA_CONFLICTO: "El chat tiene un reclamo abierto",
    SIN_RESPUESTA_PREVIA: "Ya le escribimos y no contestó",
    IDENTIDAD_AMBIGUA: "No está claro a quién se le escribiría",
    COMPROMISO_CONCRETO:
      "El mensaje promete un precio, una fecha o una cantidad",
    CHAT_NO_COMERCIAL: "No parece una conversación de trabajo",
    SIN_CONTEXTO: "No había con qué escribir: hay que redactarlo a mano",
    G1_IDENTIDAD: "El contacto del chat no coincide",
    G2_DESTINO_NO_PERMITIDO: "El número no está en los destinos permitidos",
    G3_TEXTO_INVALIDO: "El texto quedó mal armado",
    G4_TOPE: "Se llegó al tope de mensajes",
    G5_DUPLICADO: "Ya le escribimos hace poco",
    G6_FUERA_DE_VENTANA: "Fuera del horario",
    G7_PAUSA: "La máquina está pausada o sin consentimiento",
    G8_CAMPO_NO_VACIO: "Había algo escrito en el chat",
    // Las de redacción del pase único (D40): informativas, el borrador ya está en el chat.
    CHAT_DISCONFORME:
      "El chat tenía un reclamo y se le escribió igual: revisar antes de mandar",
    SIN_ANCLAJE:
      "Dice de qué habla pero no cita el chat: puede no haberlo leído",
    TONO_FORMAL: "Usa una frase de oficina de las prohibidas",
    ETIQUETA_NO_CONTACTAR:
      "El contacto está marcado XX (no contactar) y se le escribió igual",
    EXCESO_DE_SIGNOS:
      "Tiene signos de más (exclamaciones, dobles preguntas, emojis)",
    NUMERO_REPETIDO:
      "Esta persona ya tiene otro borrador en esta corrida, con otro nombre de chat",
  } as Record<string, string>,

  alta: {
    titulo: "Dar de alta una máquina",
    identificador: "Identificador",
    identificadorAyuda: "Minúsculas, números y guiones. Ej.: mac-rocio",
    nombre: "Nombre del vendedor",
    linea: "Línea de WhatsApp (opcional)",
    tope: "Tope de mensajes por día",
    topeAyuda:
      "Se puede cambiar después. Con una línea nueva conviene empezar bajo: es lo que la protege.",
    crear: "Dar de alta",
    creando: "Creando…",
    duplicada: "Ya existe una máquina con ese identificador.",
    identificadorInvalido:
      "El identificador sólo admite minúsculas, números y guiones. «PC Principal» no sirve; «pc-principal» sí. El nombre con mayúsculas va en el campo de abajo.",
    errorDesconocido:
      "No se pudo dar de alta la máquina. Revisá la conexión y probá de nuevo.",
    tokenTitulo: "Token de la máquina",
    tokenAviso: "Copialo ahora: no se va a volver a mostrar.",
    tokenListo: "Ya lo copié",
    naceInactiva: "La máquina nace inactiva. Instalar no es activar.",
  },

  // La guía de instalación y reparación. El contenido —pasos y comandos—
  // vive en `lib/guia.ts`, y ahí está escrito por qué.
  comandos: {
    titulo: "Instalar y reparar",
    intro:
      "Cómo poner a andar una computadora nueva, comprobar que quedó bien, y qué hacer cuando algo se rompe: incluido tirar el agente y traer uno nuevo desde cero. Los comandos se copian de acá y se pegan tal cual; tipearlos a mano es donde aparecen los errores que después no se encuentran.",
    aviso:
      "Ninguno de estos comandos envía mensajes. Para frenar el sistema está el botón «Frenar todo» de la barra, que es inmediato y queda registrado.",
    sistema: "Computadora",
    pasos: "Pasos",
    indice: "Ir a",
    copiar: "Copiar",
    copiado: "Copiado",
    noSePudoCopiar:
      "No se pudo copiar solo. Seleccioná el texto y copialo con el mouse.",
    reemplazar: "Reemplazar",
    cuando: "Cuándo",
    problemas: "Si algo no anda",
    sintoma: "Lo que se ve",
    queEs: "Qué es",
    queHacer: "Qué hacer",
    pie: "La misma guía, para imprimir o mandar: docs/SOP-instalar-mac.md y docs/SOP-instalar-windows.md en el repositorio.",
  },
  // La barra de arriba (D54). Tres grupos y nada que grite: el modo es un chip,
  // los errores un número chico.
  navegacion: {
    marca: "Seguimientos",
    operacion: "Operación",
    analisis: "Análisis",
    ajustes: "Ajustes",
    inicio: "Inicio",
    inicioAyuda: "El botón, las máquinas y lo de hoy",
    maquinas: "Máquinas",
    maquinasAyuda: "Cada computadora, su estado y su actividad",
    corridas: "Corridas",
    corridasAyuda: "Lo que se hizo en los últimos días",
    corrida: "Corrida",
    revision: "Revisar la última corrida",
    revisionAyuda: "Los borradores de la corrida más reciente",
    estadisticas: "Estadísticas",
    estadisticasAyuda: "Cómo viene, por día y por máquina",
    errores: "Errores y avisos",
    erroresAyuda: "Lo que hay que mirar, en un solo lugar",
    historial: "Historial",
    historialAyuda: "Quién hizo qué y cuándo",
    // D71: la página pública que se les pasa a los vendedores.
    conexiones: "Página de conexiones",
    conexionesAyuda: "La que abren los vendedores para reconectarse (se abre aparte)",
    comandos: "Instalar y reparar",
    comandosAyuda: "Instalar, comprobar, reinstalar desde cero",
    menu: "Menú",
    cerrarMenu: "Cerrar el menú",
    cuenta: "Cuenta",
    salir: "Salir",
    pendientes: (cuantos: number) =>
      cuantos === 1 ? "1 para revisar" : `${cuantos} para revisar`,
  },

  // El chip de modo que reemplaza a la banda de todo el ancho (D54).
  chipModo: {
    prueba: "Prueba",
    pruebaDetalle: (cuantos: number) =>
      cuantos === 0
        ? "El sistema no le puede escribir a nadie: la lista de destinos permitidos está vacía."
        : `El sistema sólo le puede escribir a ${cuantos === 1 ? "el número" : `los ${cuantos} números`} de la lista de destinos permitidos.`,
    real: "Envío real",
    realDetalle: "La lista de destinos está abierta: el sistema le puede escribir a cualquier contacto de los chats leídos.",
    automatico: "Envío automático",
    automaticoDetalle:
      "El pase único envía los seguimientos sin que nadie los revise, dentro del horario de envío.",
    automaticoAcotado: "Sólo a los números de la lista de destinos permitidos.",
    cambiar: "Cambiarlo",
    etiqueta: "Modo del sistema",
  },

  // La línea que queda en el inicio cuando hay algo urgente. Nada más.
  inicio: {
    titulo: "Inicio",
    urgentes: (cuantos: number) =>
      cuantos === 1 ? "Hay 1 cosa urgente para revisar" : `Hay ${cuantos} cosas urgentes para revisar`,
    verErrores: "Ver errores",
    enviadosHoy: "Enviados hoy",
    dejadosHoy: "Borradores hoy",
    proxima: "Próxima corrida",
    apagada: "Apagada",
    enLinea: "Máquinas conectadas",
    abiertos: "Errores abiertos",
    ninguno: "Ninguno",
    verTodas: "Ver todas",
  },

  errores: {
    titulo: "Errores y avisos",
    bajada:
      "Todo lo que el sistema detectó que está mal ahora mismo. Cada cosa desaparece sola cuando se resuelve la causa.",
    urgentes: "Urgente",
    urgentesAyuda: "Pide una acción ahora.",
    avisos: "Para mirar",
    avisosAyuda: "Se puede mirar después, pero no hay que olvidarlo.",
    vistos: "Ya vistos",
    vistosAyuda: "Siguen pasando: sólo los sacaste de la vista. Vuelven si cambia el detalle.",
    todas: "Todas",
    sistema: "Sistema",
    filtroMaquina: "Filtrar por máquina",
    nada: "No hay nada para revisar.",
    nadaDetalle: "El sistema no detectó ningún problema. Esta pantalla se actualiza sola.",
    nadaFiltrado: "Nada para esta máquina.",
    queHacer: "Qué hacer",
    yaLoVi: "Ya lo vi",
    volverAMostrar: "Volver a mostrar",
    verMaquina: "Ver la máquina",
    frenado: "El sistema está frenado",
    frenadoDetalle: "Ninguna máquina está recibiendo trabajo hasta que alguien lo reanude.",
    frenadoAccion: "Se reanuda desde el botón «Reanudar» de la barra de arriba.",
    // Los problemas que el backend no convierte en alerta pero la tarjeta de la
    // máquina mostraba en grande.
    sinConsentimiento: (nombre: string) => `${nombre} no tiene consentimiento registrado`,
    sinConsentimientoDetalle:
      "No se le encolan envíos hasta que conste que sabe que el sistema escribe en su nombre.",
    sinConsentimientoAccion: "Registrarlo desde el detalle de la máquina.",
    simulado: (nombre: string) => `${nombre} corre en modo simulado`,
    simuladoDetalle: "En simulado todos los envíos fallan con CHAT_NO_ABRE. Es un modo de desarrollo.",
    simuladoAccion: "Reiniciar el agente en esa computadora sin --simulado.",
  },

  maquinas: {
    titulo: "Máquinas",
    bajada: "Cada computadora de vendedor con el agente instalado.",
    conectadas: (online: number, total: number) => `${online} de ${total} conectadas`,
    verDetalle: "Ver detalle",
    acciones: "Acciones",
    hoy: "Hoy",
    borradores: "borradores",
    tope: (cuantos: number) => `tope ${cuantos}`,
    problemas: (cuantos: number) => (cuantos === 1 ? "1 cosa para resolver" : `${cuantos} cosas para resolver`),
    chequeosFallando: (cuantos: number) => (cuantos === 1 ? "1 chequeo fallando" : `${cuantos} chequeos fallando`),
    sinConsentimiento: "Sin consentimiento",
    atrasada: "Desactualizada",
    simulado: "Simulado",
    noEncontrada: "No hay ninguna máquina con ese identificador.",
    noEncontradaDetalle: "Puede haberse dado de baja. La lista de máquinas tiene las que existen hoy.",
    volverALista: "Ver todas las máquinas",
    pestanas: {
      resumen: "Resumen",
      sesiones: "Sesiones",
      chequeos: "Chequeos",
      actividad: "Actividad",
      mensajes: "Mensajes",
      errores: "Errores",
      historial: "Historial",
    },
    estado: "Estado",
    puedeEnviar: "Puede enviar",
    si: "Sí",
    no: "No",
    usoHoy: "Borradores hoy",
    barrido: "Barrido del historial",
    ventana: "Recorrido de la ventana",
    barridoAlDia: "al día",
    vaPor: (dias: number) => `va por ~${dias} días atrás`,
    arrancando: "arrancando",
    ventanaCompleta: "llegó al mínimo: la próxima vuelve a empezar",
    reiniciar: "Reiniciar",
    reiniciarBarridoTitulo: "Reiniciar el barrido",
    reiniciarBarrido:
      "La próxima corrida vuelve al fondo del historial. No se le vuelve a escribir a nadie ya contactado.",
    reiniciarVentanaTitulo: "Reiniciar el recorrido",
    reiniciarVentana:
      "La próxima corrida vuelve al extremo viejo de la ventana. No se le vuelve a escribir a nadie ya contactado.",
    avisoReiniciado: "Listo. La próxima corrida arranca de nuevo.",
    chequeosBajada:
      "Lo que reportó la máquina en su último latido. Se actualiza solo cada treinta segundos, mientras esté conectada.",
    chequeoDiceLaMaquina: "La máquina dice:",
    sinChequeos: "Todavía no reportó ningún chequeo.",
    sinActividad: "No participó de ninguna de las últimas corridas.",
    actividadBajada: (cuantas: number) => `Sus tandas en las últimas ${cuantas} corridas.`,
    pedidos: "Pedidos",
    dejados: "Dejados",
    salteados: "Salteados",
    vetados: "Vetados",
    corte: "Corte",
    error: "Error",
    cuando: "Cuándo",
    porQueSalteo: "Por qué se salteó",
    sinMensajes: "No tiene mensajes en las últimas corridas.",
    mensajesBajada: (cuantas: number) => `Sus mensajes en las últimas ${cuantas} corridas.`,
    contacto: "Contacto",
    estadoMensaje: "Estado",
    etiqueta: "Etiqueta",
    verRevision: "Ver en la revisión",
    sinHistorial: "No hay eventos de esta máquina entre los últimos 500 del historial.",
    historialBajada: "Los eventos del historial que hizo o que mencionan a esta máquina.",
    sinLatidosGuardados:
      "El servidor guarda sólo el último latido de cada máquina, no un historial: por eso no hay gráfico de conexión.",
  },

  /**
   * Las sesiones de la máquina en el panel (D69-D73). Acá sí se puede hablar
   * de fuentes y de Claude Code: lo lee el dueño, no el vendedor.
   */
  sesiones: {
    titulo: "Sesiones",
    bajada:
      "Lo que reporta la máquina en cada latido. «Un trabajo», «la sonda» y «la vigía» saben; «el disco» es una lectura rápida que puede equivocarse, y por eso no saca a la máquina de una corrida.",
    whatsapp: "WhatsApp",
    claude: "Claude",
    semaforos: "Lo que ve el vendedor",
    semaforosAyuda: "Los mismos dos renglones de la página de conexiones.",
    nombres: {
      whatsapp: "WhatsApp en el Chrome del vendedor",
      claude_extension: "Claude en Chrome (la extensión)",
      claude_cli: "Claude Code",
      whatsapp_motor: "WhatsApp del navegador dedicado",
    } as Record<string, string>,
    estados: { ok: "Conectado", caida: "Desconectado", desconocido: "No se sabe" } as Record<string, string>,
    fuentes: {
      job: "un trabajo",
      sonda: "la sonda",
      vigia: "la vigía",
      disco: "el disco",
    } as Record<string, string>,
    segun: (fuente: string) => `según ${fuente}`,
    caida: (cual: string) => `${cual} desconectado`,
    desde: (cuando: string) => `desde ${cuando}`,
    sinReporte: "Todavía no reportó",
    historial: "Cambios recientes",
    historialAyuda: "Los últimos cambios de estado, los más nuevos arriba.",
    sinHistorial: "Sin cambios registrados todavía.",
    reconectar: "Reconectar",
    reconectarAyuda:
      "Abre la ventana en la pantalla de la computadora, igual que el botón de la página de conexiones. Verificar le pide a la máquina que pruebe de verdad (gasta una llamada a Claude).",
    reconectarWhatsapp: "Abrir WhatsApp (QR)",
    reconectarClaude: "Abrir Claude",
    verificar: "Verificar",
    avisoPedido: "Pedido. La máquina lo toma en su próximo latido (hasta 30 s).",
    avisoFallo: "No se pudo pedir. Probá de nuevo.",
    // D72
    linea: "Número de la línea",
    lineaAyuda:
      "El WhatsApp de este vendedor. Si el vinculado no coincide, la máquina no toma trabajo. Vacío: no se verifica.",
    lineaGuardar: "Guardar",
    lineaGuardada: "Número guardado.",
    lineaBorrada: "Número borrado: ya no se verifica la línea.",
    vinculado: "Vinculado ahora",
    vinculadoNoSe: "no se sabe",
    lineaEquivocadaTitulo: "Tiene vinculado otro WhatsApp",
    lineaEquivocada: (vinculado: string, linea: string) =>
      `WhatsApp Web está vinculado a +${vinculado}, y la línea de esta máquina es ${linea}. No toma trabajo hasta que se vincule la línea correcta.`,
    lineaEquivocadaAccion:
      "Desvinculá ese teléfono desde la computadora y escaneá el QR con el celular del vendedor. Si el número cargado es el que está mal, corregilo acá.",
    // D73
    token: "Token de Claude",
    tokenAlDia: "usa el del panel",
    tokenOtro: "todavía no recibió el del panel",
    tokenSinCargar: "no hay token cargado en el panel",
    // D74
    lector: "Cómo lee WhatsApp",
    lectorAyuda:
      "Con la extensión, Claude lee el WhatsApp del Chrome del vendedor y necesita la sesión de claude.ai de esa extensión, que vence. Con el navegador dedicado lee el WhatsApp del navegador propio del sistema y sólo necesita el token de Claude: no hay sesión de claude.ai que se corte.",
    lectorExtension: "Extensión de Chrome",
    lectorDedicado: "Navegador dedicado (prueba)",
    lectorCambiado: (dedicado: boolean) =>
      dedicado
        ? "Listo: los próximos trabajos de lectura usan el navegador dedicado."
        : "Listo: los próximos trabajos de lectura usan la extensión.",
    lectorNoDisponible: (motivo: string | null | undefined) =>
      motivo
        ? `Esta máquina todavía no puede usar el navegador dedicado: ${motivo.replace(/^falta: /, "")}.`
        : "Esta máquina no reportó el lector dedicado: falta actualizar el agente.",
    lectorSinExtension: "Esta máquina lee con el navegador dedicado: la sesión de Claude del navegador no se usa.",
    lectorChip: "lector dedicado",
  },

  tokenClaude: {
    titulo: "Token de Claude",
    ayuda:
      "En una computadora con Claude Code corré `claude setup-token` una vez y pegá acá lo que devuelve. Llega solo a todas las máquinas.",
    queHace:
      "Reemplaza el inicio de sesión de Claude Code en cada computadora, que vence cada tanto. El token dura un año y se avisa un mes antes. Una vez guardado no se vuelve a mostrar: si lo perdés, generá otro.",
    cargado: (cuando: string) => `Cargado el ${cuando}`,
    vence: (cuando: string) => `vence aprox. el ${cuando}`,
    maquinas: (alDia: number, activas: number) => `${alDia} de ${activas} máquinas al día`,
    sinCargar: "No hay token cargado: cada computadora usa su propio inicio de sesión.",
    campo: "Token",
    campoAyuda: "Empieza con sk-ant-. No se muestra después de guardarlo.",
    guardar: "Guardar",
    noParece: "Eso no parece un token de Claude: empieza con sk-ant-.",
    guardado: "Token guardado. Llega a cada máquina en su próximo latido.",
    borrar: "Borrar",
    borrarTitulo: "Borrar el token de Claude",
    borrarTexto:
      "Se saca del panel. Las máquinas que ya lo recibieron lo siguen usando; para cortarlo del todo hay que revocarlo en la cuenta de Claude.",
    borrado: "Token borrado del panel.",
    fallo: "No se pudo. Probá de nuevo.",
  },

  cuentaClaude: {
    tarjeta: "Claude",
    titulo: "Cuenta de Claude",
    ayuda: "La cuenta compartida con la que entra Claude en Chrome en cada computadora.",
    mail: "Mail de la cuenta",
    mailAyuda:
      "Aparece sólo en el aviso de la pantalla de la computadora, cuando se reconecta. Nunca en la página pública.",
    mailInvalido: "Eso no parece un mail.",
    quien: "A quién pedirle el código",
    quienAyuda:
      "El nombre que ve el vendedor en la página de conexiones. Sólo el nombre: el código lo pasa esa persona.",
    quienPlaceholder: "ej. Martina, de administración",
    guardar: "Guardar",
  },

  /**
   * La página pública de conexiones (D71). La lee un vendedor desde el
   * celular, sin saber de tecnología: frases cortas, nada de códigos, nada de
   * nombres de piezas del sistema. "Claude" sí, porque es el ícono que ve en
   * Chrome.
   */
  conectar: {
    titulo: "Conexiones",
    marca: "Centonara",
    bajada: "Si algo está en rojo, tocá el botón y seguí los pasos.",
    cargando: "Cargando…",
    sinComputadoras: "No hay computadoras para mostrar.",
    sinRed: "No se pudo actualizar. Revisá que el celular tenga internet: se vuelve a intentar solo.",
    falloPedido: "No se pudo pedir. Revisá que el celular tenga internet y probá de nuevo.",
    whatsapp: "WhatsApp",
    claude: "Claude",
    conectado: "Conectado",
    desconectado: "Desconectado",
    noSeSabe: "No se sabe todavía",
    volverAConectar: "Volver a conectar",
    // D74: con el lector dedicado, Claude es Claude Code y lo arregla el dueño desde el panel.
    claudeLoResuelveElDueno: "No tenés que hacer nada: avisale al dueño del sistema.",
    dormida: "La computadora está dormida: mové el mouse",
    apagada: "La computadora está apagada o sin internet",
    volver: "Volver a la lista",
    pidiendo: "Pidiendo…",
    listo: "¡Listo! Ya está conectado",
    vencida: "La computadora no respondió: fijate que esté prendida",
    noSeCompleto: "No se completó. Probá de nuevo",
    probarDeNuevo: "Probar de nuevo",
    revisando: "Revisando…",
    revisandoDetalle: "La computadora se está fijando. Tarda unos segundos.",
    todaviaNo: "Todavía no aparece conectado. Revisá los pasos y tocá el botón otra vez.",
    whatsappTitulo: (nombre: string) => `WhatsApp de ${nombre}`,
    whatsappPasos: [
      "Mirá la pantalla de la computadora: se abrió WhatsApp con un cuadrado.",
      "En tu celular abrí WhatsApp → Dispositivos vinculados (en Android está en ⋮ arriba a la derecha; en iPhone en Configuración, abajo a la derecha).",
      "Tocá Vincular un dispositivo y apuntá al cuadrado.",
    ],
    whatsappMaximo: "Si WhatsApp te dice que llegaste al máximo de dispositivos, borrá uno que no uses.",
    yaEscanee: "Ya escaneé",
    claudeTitulo: (nombre: string) => `Claude de ${nombre}`,
    claudePasos: (quien: string) => [
      "Mirá la computadora: se abrió Claude.",
      "Escribí el mail que aparece en el aviso de la computadora y tocá Continuar.",
      `Pedile el código a ${quien || "el encargado"} y escribilo.`,
      "Arriba a la derecha de Chrome tocá el ícono de Claude y, si te lo pide, iniciá sesión.",
    ],
    yaTermine: "Ya terminé",
  },

  estadisticas: {
    titulo: "Estadísticas",
    bajada: "Cómo viene el sistema. Los números del período salen del servidor; los gráficos, de las últimas corridas.",
    basadoEn: (corridas: number) =>
      `Gráficos basados en ${corridas === 1 ? "la última corrida" : `las últimas ${corridas} corridas`} del período.`,
    limite: "El servidor devuelve hasta 50 corridas: si el período tiene más, los gráficos muestran sólo las 50 más recientes.",
    porDia: "Borradores por día",
    porDiaAyuda: "Lo que dejaron todas las máquinas juntas, cada día.",
    porMaquina: "Por máquina",
    porMaquinaAyuda: "Dejados, salteados y tandas con error en el período.",
    porQueSalteo: "Por qué se salteó un chat",
    porQueSalteoAyuda: "Responde «¿por qué dejó tan pocos?».",
    porQueFallo: "Por qué no salió un envío",
    porQueFalloAyuda: "Distingue «WhatsApp cambió» de «el contacto no estaba en la lista».",
    costo: "Costo por corrida",
    costoAyuda: "Lo que costó cada corrida, en dólares.",
    sinDatos: "Sin datos en este período.",
    maquina: "Máquina",
    dejados: "Dejados",
    salteados: "Salteados",
    conError: "Con error",
    tasaRetencion: "Apartados para revisar",
    corridas: "Corridas",
  },

  // La configuración partida en secciones (D56).
  config: {
    titulo: "Ajustes",
    secciones: {
      envio: { titulo: "Envío y horarios", ayuda: "Envío automático, corrida programada y horario" },
      lectura: { titulo: "Qué chats y cuántos", ayuda: "Qué se lee, en qué orden y cuánto por tanda" },
      mensajes: { titulo: "Mensajes", ayuda: "Cómo se dejan y qué dicen" },
      seguridad: { titulo: "Seguridad", ayuda: "A quién se le puede escribir y qué lo frena" },
      sistema: { titulo: "Sistema", ayuda: "Versión del agente, Claude y empezar de cero" },
    },
    guardado: "Guardado.",
    deshacer: "Deshacer",
    deshecho: "Cambio deshecho.",
    falloGuardar: "No se pudo guardar. Probá de nuevo.",
    queHace: "¿Qué hace esto?",
    acciones: "Acciones rápidas",
    pausarTodo: "Frenar todo",
    reanudarTodo: "Reanudar",
    correrAhora: "Correr ahora",
    probarMaquinas: "Probar las máquinas",
    avisoCorriendo: "Corrida disparada. El avance se ve en el inicio.",
    avisoProbando: "Diagnóstico enviado a las máquinas activas.",
    falloAccion: "No se pudo. Probá de nuevo.",
    envioAutomatico: "Envío automático",
    envioAutomaticoAyuda: (inicio: string, fin: string, dias: string) =>
      `El pase único envía el mensaje en vez de dejarlo como borrador. Sólo de ${inicio} a ${fin}, ${dias}.`,
    envioAutomaticoConfirmarTitulo: "Prender el envío automático",
    envioAutomaticoConfirmar:
      "Los mensajes van a salir sin que nadie los revise antes, dentro del horario de envío.",
    envioAutomaticoAcotado: "Los destinos están acotados: sólo sale a los números de la lista.",
    envioAutomaticoAbierto: "Los destinos están abiertos: le puede escribir a cualquier contacto.",
    prender: "Prender",
    avisoPrendido: "Envío automático prendido. Los seguimientos salen solos.",
    avisoApagado: "Envío automático apagado. Se vuelven a dejar borradores.",
  },
  // La guía de las conexiones en el inicio (D69-D73). Para el dueño: los dos
  // Claude se manejan distinto y eso tiene que estar escrito donde se mira.
  guiaConexiones: {
    titulo: "Cómo manejar las conexiones de WhatsApp y Claude",
    faltaConfigurar: "Falta configurar algo",
    caidas: (n: number) => (n === 1 ? "Hay 1 computadora desconectada" : `Hay ${n} computadoras desconectadas`),
    todoListo: "Todo configurado",
    hecho: "Hecho",
    pendiente: "Pendiente",
    configurarTitulo: "Lo que se hace una sola vez",
    paso1: "1. Cargar el token de Claude Code",
    paso1Falta:
      "En una computadora con Claude Code abrí una terminal y corré `claude setup-token`. Pegá lo que devuelve en Ajustes → Sistema → Claude. Llega solo a todas las máquinas y dura un año.",
    paso1Hecho: (alDia: number, activas: number) =>
      `Cargado. ${alDia} de ${activas} computadoras ya lo están usando.`,
    paso1Repartiendo:
      "Las que faltan lo reciben en su próximo latido (medio minuto) si están prendidas.",
    paso2: "2. Cargar la cuenta de Claude",
    paso2Falta:
      "En Ajustes → Sistema → Claude: el mail de la cuenta compartida (sólo aparece en la pantalla de la computadora) y a quién le pide el código el vendedor (ese nombre sí lo ve en la página).",
    paso2Hecho: (quien: string) => `Cargada. La página les dice que le pidan el código a ${quien}.`,
    irASistema: "Ir a Ajustes → Sistema",
    paso3: "3. Mandarles el link a los vendedores",
    paso3Detalle:
      "Es la página de conexiones: no pide contraseña y no muestra nada más que si están conectados. Desde el celular la pueden agregar a la pantalla de inicio.",
    copiar: "Copiar",
    copiado: "Copiado",
    abrir: "Abrir",
    dosClaudeTitulo: "Hay dos Claude, y se arreglan distinto",
    extensionTitulo: "La extensión de Claude en Chrome",
    extension: [
      "Es la que lee los chats y deja los borradores en WhatsApp.",
      "Se cierra cada tanto. La arregla el vendedor desde la página, con un código que llega al mail de la cuenta.",
      "Es el renglón «Claude» de la página de conexiones.",
    ],
    claudeCodeTitulo: "Claude Code",
    claudeCode: [
      "Es el programa que corre por detrás en cada computadora. El vendedor no lo ve.",
      "Es lo que antes se cerraba cada 15 días. Con el token del paso 1 no se cierra más.",
      "No tiene botón en la página: si falla, te aparece una alerta acá y se arregla desde el panel.",
      "El token dura un año: un mes antes te avisa para renovarlo (otra vez `claude setup-token`).",
    ],
    cuandoSeCaeTitulo: "Cuando se cae una conexión",
    whatsappTitulo: "WhatsApp",
    whatsapp: [
      "La computadora abre sola la ventana con el código QR, si está prendida y en horario.",
      "El vendedor escanea con su celular: WhatsApp → Dispositivos vinculados → Vincular un dispositivo.",
      "Si la ventana no se abrió, aprieta «Volver a conectar» en la página y se abre.",
      "No tenés que hacer nada. Si WhatsApp le dice que llegó al máximo de dispositivos, que borre uno viejo.",
    ],
    claudeCaeTitulo: "La extensión de Claude",
    claudeCae: [
      "El vendedor aprieta «Volver a conectar» en el renglón Claude.",
      "En la computadora se abre Claude con un aviso que dice con qué mail entrar.",
      "A vos te aparece una alerta urgente: «X está entrando a Claude». Te llega un código al mail de la cuenta: pasáselo.",
      "Cuando termina, aprieta «Ya terminé» y la página le dice si quedó.",
    ],
    alertas:
      "Mientras una computadora tenga WhatsApp o Claude caídos, queda afuera de las corridas y lo que no hizo lo completa la repesca cuando vuelve. Las alertas están en Errores y avisos. Desde Máquinas → la computadora → Sesiones podés ver el historial y reconectarla vos.",
  },
} as const;
