# 06 — Decisiones

> Si algo del sistema te parece raro, buscalo acá antes de cambiarlo. Probablemente hay una razón.
>
> Toda decisión nueva se agrega **antes** de implementarse. Cada una tiene: contexto, opciones,
> qué se eligió y qué la revertiría.

---

## Vigentes

### D1 — Sólo se guarda un resumen de una línea de las conversaciones

**Contexto.** El MVP no guardaba nada. Con base de datos sí se puede. Los clientes del cliente son
terceros que no participaron de esta decisión.

**Opciones.** (a) La conversación completa. (b) Los últimos N mensajes. (c) Un resumen de una línea.

**Decisión: (c), y el resumen se borra a los 90 días.** El texto que **nosotros** enviamos se
guarda indefinidamente: es dato propio y es la defensa ante un reclamo.

**Cómo se implementa, porque el camino obvio está mal.** No con un índice TTL: un TTL de Mongo
borra el documento entero, así que se llevaría puesto el mensaje enviado junto con el resumen. Es
una tarea diaria que hace `$unset` del campo (`core/esquema.purgar_resumenes`).

**Por qué.** El resumen alcanza para redactar y para el triage. Guardar más aumenta mucho la
exposición sin mejorar el producto.

**Qué la revertiría.** Que la calidad de los borradores resulte insuficiente sin más contexto. Ahí
se evalúa (b) con TTL corto, nunca (a).

---

### D2 — Una cuenta de Claude por máquina, sobre el Enterprise del cliente

**Contexto.** El sistema usa `claude -p` con sesión iniciada, no API key. Una API key **desactiva**
la integración con Chrome, así que no es alternativa.

**Decisión: cada Mac inicia sesión con su propia cuenta, dentro del Claude Enterprise que el
cliente ya tiene.** No se compran suscripciones individuales.

**Por qué no una cuenta compartida entre las máquinas.** Dos problemas: los términos de servicio, y
los límites de uso — varias máquinas compitiendo por la misma cuota se frenan entre ellas justo
cuando corren todas juntas, que es siempre, porque las dispara un botón.

**Lo que hay que verificar antes de la fase 2**, porque no lo sabemos y cambia el plan si sale mal:

1. Que el administrador del Enterprise pueda asignar un asiento a cada vendedor. Probablemente no
   sean miembros de la organización hoy.
2. **Que la extensión Claude in Chrome esté habilitada por la política de la organización.** Un
   administrador de Enterprise puede restringir funciones, y si ésta está apagada el sistema no
   funciona en ninguna máquina. Es una llamada al administrador, no una tarea técnica.
3. Que el límite de uso por asiento aguante una corrida diaria de 20 chats con el navegador
   abierto. Es lo que mide F3.8.

**Qué cambia respecto de la versión anterior.** Antes esto era una compra que bloqueaba la fase 2 y
era la línea de gasto más grande del proyecto. Con Enterprise deja de ser una compra y pasa a ser
una tarea de administración — más barato y más rápido, pero con una dependencia nueva: la política
de la organización.

---

### D3 — Un borrador vence a las 24 h

**Contexto.** Entre que se genera y que se envía puede pasar tiempo, y una Mac puede estar apagada.

**Decisión: a las 24 h el borrador se descarta.** Aparece en el historial por si se quiere
recuperar a mano.

**Por qué.** Un mensaje que sale con contexto de anteayer es peor que uno que no sale. Acumular
genera una avalancha al día siguiente, que es exactamente el patrón que dispara bloqueos.

---

### D4 — Revisión antes de enviar, no aprobación mensaje por mensaje

**Contexto.** El dueño no quiere aprobar de a uno. Hay días en que no va a poder mirar.

**Decisión: la corrida genera, el dueño revisa si quiere, y aprieta enviar.** El envío es un
segundo acto explícito, no un temporizador.

**Por qué.** El plan anterior tenía una ventana de veto donde la inacción enviaba sola. Eso
requería que el dueño entendiera que no hacer nada equivale a aprobar — la confusión más probable
de toda la interfaz. Con el envío detrás de un segundo botón, la inacción no manda nada, y el
dueño no tiene que aprobar de a uno: aprueba la tanda.

Lo que esto no resuelve es el riesgo de contenido: el modelo redacta y puede que nadie lea. De ahí
el triage, que aparta los casos donde un error cuesta caro.

**Qué la revertiría.** Que el dueño pida que salga solo. Se implementa con un temporizador
configurable, pero apagado por defecto.

**Revisada por D36 (28/08):** para *dejar borradores* ya no hay segundo acto — la generación los
deja sola en los chats, a pedido del cliente. El segundo acto explícito queda sólo para el Envío
real, que no cambia.

---

### D5 — El envío es determinístico, no conducido por el modelo

**Contexto.** El MVP hacía todo con `claude -p --chrome`. El riesgo número uno es escribir en el
chat equivocado.

**Opciones.** (a) El modelo abre el chat, verifica y envía. (b) Código con selectores (Playwright).

**Decisión: (b).** El modelo se queda en leer y redactar, donde es insustituible.

**Por qué.**
- **Precisión.** `assert header == esperado` es más confiable que un modelo interpretando una
  captura. El riesgo más caro se mitiga mejor con una aserción que con una instrucción.
- **Costo.** El MVP midió USD 0,086 una consulta trivial y USD 0,258 abrir una pestaña. Un envío
  son 6 a 10 interacciones con la página. El envío conducido por modelo era el mayor riesgo
  económico del proyecto.
- **Reproducibilidad.** Un fallo determinístico se depura; uno del modelo, no.

**Contrapartida aceptada.** Los selectores cambian sin aviso. Mitigado con: un solo archivo, falla
cerrada, y chequeo antes de cada corrida.

---

### D6 — Backend en Render, agentes que consultan

**Contexto.** El MVP tenía n8n empujando a una IP fija de la LAN. Requiere IP fija y regla de
firewall por máquina.

**Decisión de topología: los agentes consultan por HTTPS saliente.** Elimina firewall, IP fija y
VPN. Permite trabajo remoto. Si la Mac está apagada, el job espera. La consulta es el latido. La
Mac no abre ningún puerto.

**Decisión de hosting: Render**, con MongoDB Atlas. Un VPS de USD 5 estaría sobrado, pero alguien
tiene que parchear el sistema operativo, mantener Docker y vigilar el disco — trabajo que no
aporta al producto y que con un equipo chico es lo primero que se descuida.

El argumento que decide: el hosting es la línea de gasto más chica del proyecto, y con el Claude
Enterprise ya pagado por el cliente (D2), es directamente la única. Discutir entre USD 5 y USD 20
de infraestructura mientras se gasta tiempo de equipo en mantenerla es optimizar el lugar
equivocado.

---

### D7 — La cola es MongoDB, no Redis

**Decisión.** `findOneAndUpdate` con `sort` da exclusión mutua sin condiciones de carrera, y
`disponible_desde` implementa el jitter sin más infraestructura. Menos piezas que mantener.

**Qué la revertiría.** Superar unos miles de jobs diarios.

---

### D9 — El agente es un LaunchAgent, no un LaunchDaemon

**Decisión.** `~/Library/LaunchAgents/`, con trigger al iniciar sesión.

**Por qué.** Chrome, la extensión y el native messaging viven en la sesión interactiva del usuario.
Un LaunchDaemon corre fuera de esa sesión y no ve ese Chrome. No es configurable: es cómo funciona
el aislamiento de sesiones. (Reemplaza a la decisión equivalente sobre Task Scheduler de Windows.)

---

### D12 — Nombres de dominio en español

**Decisión.** `mensajes`, `vendedores`, `corridas`, `guardrails`. Estructura técnica en inglés.

**Por qué.** Suena raro la primera vez. Es mucho peor traducir mentalmente entre lo que dice el
cliente en una reunión y lo que dice el código.

---

### D13 — Cloudflare adelante de Render

**Decisión: DNS y proxy, plan gratuito.** Ya está configurado y no cuesta nada mantenerlo.

⚠️ **Límite a tener presente.** Cloudflare corta las peticiones de más de **100 segundos** en los
planes Free, Pro y Business. Nuestra consulta del agente es instantánea, así que no toca ese
límite — pero está anotado para que nadie lo descubra por las malas si algún día se agrega un
endpoint largo.

---

### D16 — El parque es macOS *(nueva)*

**Contexto.** Toda la documentación anterior asumía Windows 11: Task Scheduler, `%PROGRAMDATA%`,
PyInstaller, Inno Setup, "Windows nativo, no WSL". El parque real es Mac.

**Decisión: se reescribe todo lo del agente para macOS.** LaunchAgent, `/opt/centonara`, permisos
de Automatización, sin empaquetado firmado por ahora.

**Consecuencias.** Dos de los siete problemas del MVP desaparecen (el corte de `cmd.exe` en el
salto de línea, y `cp1252` rompiendo acentos). Aparece una lista nueva —Gatekeeper, permisos de
privacidad— que **todavía no conoce nadie**, porque el MVP nunca corrió en Mac.

Por eso todo lo de macOS quedó junto y al final (fase 5). Es plomería —cómo arranca el programa,
qué permisos pide el sistema, cómo se instala— y no cambia lo que el producto hace. Las fases 1 a
4 se construyen desde Windows, donde el MVP ya está validado, y el código que sale de ahí sirve
igual en la Mac: Python es Python, y Playwright contra una página web es el mismo Playwright.

---

### D17 — Un solo entorno: producción *(nueva)*

**Contexto.** El plan anterior tenía staging y producción completos: ocho servicios en Render,
dos proyectos de Atlas, dos crons de backup, dos instancias de n8n, y un despliegue disparado por
CI para que un push con los tests rotos no llegara a staging.

**Decisión: se elimina staging. Se prueba en producción.**

**Por qué.** No hay usuarios del panel todavía y no hay mensajes reales saliendo: el riesgo de
probar en producción es aproximadamente cero, y el costo de mantener el espejo ya se pagó — cinco
de los primeros dieciséis commits del proyecto se fueron en infraestructura duplicada.

Lo que protege en su lugar es `destinos_permitidos` (R4): mientras la lista tenga sólo números de
prueba, ninguna corrida en producción puede alcanzar a un cliente real.

**Qué la revertiría.** El día que haya vendedores activos mandando mensajes reales todos los días,
volver a tener un lugar donde ensayar cambios pasa a valer lo que cuesta.

---

### D18 — Se elimina n8n *(nueva)*

**Contexto.** n8n hacía tres cosas: un cron de disparo, un aviso de retenidos y unas alertas. A
cambio costaba dos servicios, dos discos, dos claves de cifrado, un runbook, tres commits de
depuración (puerto, heap, autenticación) y un problema de seguridad real — desde la versión 1.0
n8n no tiene autenticación básica y la cuenta de dueño se la queda quien llegue primero a la URL.

**Decisión: se elimina.** Los horarios los maneja APScheduler dentro del proceso de FastAPI. El
disparo lo hace el botón.

**Por qué se había puesto.** Porque es visible y el cliente puede tocarlo. Pero la regla del
proyecto era que n8n no puede tener lógica de negocio — con lo cual lo que el cliente podía tocar
ahí no cambiaba nada. Se pagaba el costo de la pieza sin cobrar su beneficio.

**Qué la revertiría.** Que el cliente pida integraciones con herramientas suyas (un CRM, una
planilla). Ahí n8n vuelve a tener sentido, y vuelve como integrador, no como cerebro.

---

### D19 — Sin plazos, sin ventana de despliegue *(nueva)*

**Contexto.** El plan anterior comprometía 14 semanas (18 "realistas"), sprints con duración fija,
y una regla de no desplegar a producción después de las 12:00 ni un viernes, implementada como
guarda en el CI.

**Decisión: las fases terminan por criterio verificable, no por fecha. Se despliega cuando está
listo.**

**Por qué.** El sistema no corre solo: si un despliegue rompe algo, no sale ningún mensaje hasta
que alguien apriete el botón. La ventana horaria protegía contra una corrida automática de las
13:00 que ya no existe.

Y sobre los plazos: la parte más incierta del proyecto depende de WhatsApp Web y de una
integración con el navegador, ninguna de las dos bajo nuestro control. Un plazo ahí no informa,
sólo obliga a apurar.

---

### D20 — Ocho guardrails, no veinte *(nueva)*

**Contexto.** El plan anterior especificaba 20 guardrails, casi todos implementados dos veces
—backend y agente— con el argumento de que "el agente no confía en el backend", y 100% de
cobertura exigida sobre los 20.

**Decisión: ocho.** Los que cubren un modo de falla que cuesta caro. El resto se agrega el día que
aparezca el caso.

**Por qué.** Los dos lados los escribe el mismo equipo. La duplicación no agregaba una barrera
independiente: agregaba dos lugares donde el mismo `if` puede quedar desincronizado, que es una
forma nueva de fallar. La duplicación que **sí** se conserva —topes, ventana, pausa, destinos—
tiene otro motivo, mejor: un job puede quedar encolado y ejecutarse minutos después, y en el medio
el tope o la pausa pueden haber cambiado. Esa segunda verificación es contra el paso del tiempo.

---

### D21 — La lista de destinos permitidos reemplaza a "el código de envío no existe" *(nueva)*

**Contexto.** La regla anterior prohibía que el código de envío existiera en el repositorio hasta
el sprint 4, con un job de CI que lo verificaba. La intención era buena: que fuera técnicamente
imposible que saliera un mensaje. El efecto colateral era que **prohibía explorar la parte más
incierta del sistema durante seis semanas**.

**Decisión: el código de envío puede existir desde el primer día, y lo que garantiza que no llegue
a un cliente real es `configuracion.destinos_permitidos`.**

**Por qué es mejor.** La regla vieja dejaba de aplicar el día que el código se escribía, y a partir
de ahí no quedaba ninguna garantía estructural. La lista sigue siendo útil después: es lo que
acota el piloto, y es lo que se usa el día que haya que restringir el sistema de nuevo.

---

### D22 — Login con contraseña única *(nueva)*

**Contexto.** El plan anterior usaba Auth.js con magic links por correo, lo que requiere una cuenta
de correo saliente, un proveedor SMTP y una dependencia externa más.

**Decisión: una contraseña en variable de entorno y una cookie de sesión firmada.**

**Por qué.** Entran una o dos personas. El magic link resuelve el problema de administrar muchos
usuarios, que no tenemos.

**Qué la revertiría.** Que entren los vendedores al panel, y no sólo el dueño.

---

### D23 — El token de máquina se hashea con SHA-256, no con Argon2id *(nueva)*

**Contexto.** El plan anterior pedía Argon2id para los tokens de las máquinas, copiando lo que se
hace con contraseñas.

**Decisión: SHA-256.**

**Por qué.** Argon2 y bcrypt existen para secretos que elige un humano: tienen poca entropía y se
pueden adivinar probando, así que conviene que cada intento sea lento. Este token son 32 bytes de
`secrets.token_urlsafe` — nadie lo va a encontrar por fuerza bruta, y un KDF lento sólo agregaría
una dependencia y latencia a una consulta que corre cada diez segundos por máquina.

SHA-256 además es determinístico, lo que permite **buscar la máquina por el hash con un índice**.
Con Argon2 (salt por registro) habría que recorrer todas las máquinas comparando una por una.

**Lo que sí se conserva, que es lo que importaba:** el token en claro no se guarda en ningún lado.
Se muestra una vez al dar de alta la máquina y después no se puede recuperar.

**Qué la revertiría.** Que alguna vez el token lo elija una persona en vez de generarse. Ahí vuelve
a ser un secreto de baja entropía y Argon2 vuelve a ser lo correcto.

---

### D24 — El envío usa un navegador dedicado, no el Chrome del vendedor *(revisa F4.2)*

**Contexto.** F4.2 había elegido CDP sobre el Chrome del vendedor, apoyada en una medición del
24/8/2026 en Chrome 151: pasar `--user-data-dir` explícito —aunque apuntara al directorio de
siempre— bastaba para que el puerto de depuración abriera. **Chrome 152 cerró esa puerta**, y se
verificó en la primera Mac real ese mismo día: con la ruta explícita del directorio por defecto,
Chrome rechaza el puerto con `DevTools remote debugging requires a non-default data directory`.
No es un bug nuestro ni una configuración: es Google blindando las cookies del perfil real contra
CDP, y va a seguir en esa dirección.

**Opciones.** (a) CDP sobre el perfil del vendedor — muerta en Chrome 152. (b) Un directorio de
datos dedicado lanzado por LaunchAgent con el puerto, y CDP contra ese. (c) Un contexto
persistente de Playwright sobre un directorio dedicado, que el agente abre sólo cuando envía.
(d) Enviar por la extensión, como `LISTAR` — descartada: el envío tiene que ser determinístico y
barato, y un modelo apretando "enviar" no es ninguna de las dos cosas.

**Decisión: (c).** `ENVIAR` corre sobre `launch_persistent_context` con el Chrome real del
sistema y una carpeta propia (`~/Library/Application Support/Centonara/Chrome`). La sesión de
WhatsApp de esa carpeta se vincula una vez, al instalar (`--vincular`), y usa uno de los cuatro
dispositivos que WhatsApp permite. `LISTAR` no cambia: sigue por la extensión, en el Chrome del
vendedor.

**Por qué (c) y no (b).** Hacen lo mismo, pero (b) arrastra todo lo que esta semana demostró ser
frágil: el LaunchAgent con flags, el puerto que hay que verificar, el "Chrome tiene que estar
cerrado del todo", y la carrera con la instancia del Dock. (c) no tiene puerto, no tiene launchctl
para el navegador del motor, y no pelea con la instancia del vendedor porque es otro proceso con
otra carpeta. Menos piezas móviles en la máquina de un vendedor gana.

**Costo asumido.** Una segunda sesión de WhatsApp que también expira y hay que re-vincular
(escaneando el QR en la ventana que abre `--vincular`). Y una ventana de Chrome visible durante
los envíos — que además es deseable: lo que el sistema hace en la máquina del vendedor se ve.

**Qué la revertiría.** Que WhatsApp trate distinto a la sesión del dispositivo vinculado extra
(bloqueos, verificaciones), o que el cliente no acepte el dispositivo adicional. Ahí se evalúa (d)
con guardas determinísticas alrededor, nunca (a), que ya no existe.

---

### D25 — Los chats sin teléfono se resuelven, no se descartan; y la lectura apunta a los fríos

**Contexto.** Especificación del dueño (25/8/2026), y dos realidades que la primera Mac confirmó:
los contactos reales están agendados por **nombre** —el número no está a la vista en la lista, y
en WhatsApp Business está más escondido—, y el caso de uso del sistema son los **clientes fríos**
del historial, no los chats de arriba de la lista.

**Decisión, en dos partes.**

1. **Job `RESOLVER`**: los chats que `LISTAR` trae con `contacto_telefono: null` ya no se
   descartan. Van en lote a un job determinístico que corre en el navegador dedicado —los mismos
   selectores verificados del motor, sin modelo y sin costo por token—, abre cada chat por nombre
   y lee el número real del panel de contacto. Recién con el número se decide R4 y se redacta.
   Lo que no se puede leer con certeza vuelve `null` con motivo: deducir un número sigue prohibido.
   En identidad no se ahorra: es regla del dueño, no optimización pendiente.
2. **Ventana de antigüedad** (`antiguedad_min_dias` / `antiguedad_max_dias`, en la configuración
   del panel): el `LISTAR` recorre la lista hacia atrás buscando chats cuyo silencio caiga en la
   ventana, y el backend la revalida al encolar. Fuera de la ventana no se redacta ni se resuelve.

**Qué la revertiría.** Que abrir N chats por corrida en el navegador dedicado resulte demasiado
lento o demasiado visible en la máquina del vendedor. Ahí se evalúa resolver en tandas más chicas
o cachear números ya resueltos en `contactos`.

---

### D26 — La ventana horaria de envío la maneja el dueño desde el panel

**Contexto.** G6 (ventana 09:00–19:00, lunes a viernes) estaba fija en la configuración sin forma
de editarla, y frenó el primer envío de prueba a las 19:14. El dueño fue explícito: "va a estar
manejado por alguien responsable, no necesita ventanas".

**Decisión: la ventana pasa a ser editable desde Configuración** (horario y días, con `24:00`
como fin-de-día inclusive y un atajo "sin restricción 24/7"). El mecanismo no se borra: sigue
existiendo, con su valor por defecto conservador para instalaciones nuevas, y cada cambio queda
en la auditoría como el resto de la configuración. El sistema no decide por el dueño; deja
registro de lo que el dueño decidió.

**Qué la revertiría.** Un bloqueo de línea o reporte de spam atribuible a horarios no humanos.
Ahí la conversación es sobre el valor configurado, no sobre el mecanismo — que para eso quedó.

---

### D27 — Contexto de empresa en cada redacción, y barrido del historial con cursor

**Contexto.** Dos pedidos del dueño para cerrar el producto (25/8/2026). Uno: su cliente tiene
toda la información de la empresa —productos, promociones, tono— y quiere que el redactor escriba
con eso, no a ciegas. Dos: el caso de negocio real es recuperar a los clientes viejos: recorrer el
historial de WhatsApp del más antiguo hacia hoy, de a tandas diarias, sin recontactar a nadie.

**Decisión, en tres partes.**

1. **`contexto_empresa`**: un texto libre del dueño en Configuración (tope 6000 caracteres;
   **D33 lo subió a 20.000 y lo convirtió en indicaciones que mandan**) que viaja en el payload
   de cada `REDACTAR`. No viola la regla "el prompt no viaja por la red": lo que viaja es una
   **variable acotada** —como ya lo eran los resúmenes— que el prompt fijo de la máquina
   interpola entre marcas explícitas. Reusar el sistema para otro rubro es cambiar ese texto,
   sin deploy.
2. **Barrido del historial** (`modo_lectura: "barrido"`): la posición en la lista de WhatsApp no
   sirve de cursor —se reordena con cada mensaje—, así que el cursor es **la antigüedad**: cada
   máquina guarda en su documento hasta qué antigüedad llegó (`barrido.hasta_dias`) y los nombres
   de la última tanda para desempatar la frontera. La primera corrida va al fondo; cada una pide
   "los N más viejos con antigüedad ≤ cursor, salteando los ya vistos". Una tanda corta = llegó al
   presente, y queda marcado. La ventana de antigüedad del modo "recientes" no aplica: el barrido
   es su propia estrategia.
3. **No repetir ni pagar de más**: el anti-duplicado corre **antes** de redactar (un mensaje no
   descartado en los últimos `dias_anti_duplicado` bloquea la redacción — antes se pagaba y el
   triage lo tiraba después), y los números que el `RESOLVER` averigua quedan en la colección
   `telefonos` (máquina + nombre → número), así el barrido no reabre chats ya resueltos.

**Qué la revertiría.** Que la antigüedad que reporta el modelo sea demasiado imprecisa como cursor
(tandas que se pisan o se saltean chats). Ahí se evalúa un cursor híbrido con más nombres
recordados, o pedir al modelo la fecha del último mensaje en vez de días.

---

### D28 — "Empezar de cero" borra los datos, nunca la auditoría

**Contexto.** El sistema se probó durante días contra los números y los chats de quien lo
desarrolló. Entregárselo a un cliente así lo obliga a mirar datos ajenos y —lo grave— deja
cargados en `destinos_permitidos` los números de prueba de otra persona.

**Decisión: un borrado explícito desde el panel** (Configuración → Empezar de cero, con la
palabra `BORRAR` escrita a mano, igual que abrir los destinos a todos). Borra `corridas`,
`jobs`, `mensajes` y `telefonos`, limpia el cursor del barrido y el último diagnóstico de cada
máquina, y —marcado por defecto— restablece la configuración de fábrica, que es lo que devuelve
`destinos_permitidos` a vacío. Las máquinas se conservan salvo que se pida lo contrario: darlas
de baja revoca sus tokens y obliga a reinstalar cada Mac.

**La auditoría no se borra, y no es una omisión.** El rol de Mongo del backend no tiene `remove`
sobre esa colección (`core/permisos.py`), así que la inmutabilidad no depende de que este código
se porte bien. Lo que queda es un evento `DATOS_BORRADOS` con los conteos: la marca de dónde
empieza la historia del cliente.

**De paso salió a la luz** que la colección `telefonos` (D27) nunca se declaró en `esquema.py` ni
en el rol: Mongo la creaba sola al primer insert, sin índice y sin permisos. Andaba en Atlas —cuyo
usuario tiene permisos más amplios— y habría fallado en una instalación local nueva.

**Qué la revertiría.** Que alguna vez haga falta entregar el sistema conservando el historial de
mensajes de otra empresa, que es exactamente lo que esto existe para evitar.

---

### D29 — Todos los chats se consideran comerciales

**Contexto.** El triage tenía una señal `CHAT_NO_COMERCIAL` que apartaba los chats cuyo resumen no
contenía ninguna palabra de una lista de "palabras comerciales". El cliente fue claro después de la
primera entrega: los vendedores usan esas líneas sólo para trabajo. La división comercial/personal
por palabras aparta chats legítimos y no protege de nada.

**Decisión: se elimina la señal, la lista `palabras_comerciales`, y las tarjetas de palabras del
panel.** A todos los chats se les redacta un seguimiento. El prompt de redacción deja de apartar
"conversaciones personales": `sin_contexto` queda sólo para cuando no hay literalmente nada que
retomar.

**Lo que NO se elimina: `palabras_conflicto` sigue funcionando en el backend.** Esa señal no
clasifica comercial/personal — aparta el seguimiento sobre un reclamo abierto, el peor error
posible del sistema (§7.3 de 03-REGLAS). Desaparece su tarjeta del panel, pero la lista por
defecto sigue activa y editable por API. Eliminarla del todo sería una decisión aparte, no un
efecto colateral de ésta.

El miembro del enum `Senal.CHAT_NO_COMERCIAL` y su traducción en el panel se conservan: hay
mensajes históricos con esa señal guardada y tienen que seguir siendo legibles.

**Qué la revertiría.** Que el cliente sume vendedores que mezclan lo personal con lo laboral en la
misma línea. Ahí se restaura la señal desde el historial de git — la perilla (lista vacía = señal
apagada) ya existía y volvería con ella.

---

### D30 — "Dejar borradores" reemplaza al ensayo

**Contexto.** El modo prueba escribía el mensaje y lo borraba: servía para verificar el mecanismo,
no para el cliente. Lo que el cliente necesita es que el sistema deje el mensaje **escrito y sin
enviar** en el WhatsApp de cada vendedor, para que él lo revise y lo mande con un click.

**Decisión: el modo prueba pasa a dejar el texto como borrador de WhatsApp.** Mismos doce pasos
del envío (identidad, destino permitido, campo vacío — todo idéntico), pero al final no se aprieta
enviar y **no se limpia el campo**: se cierra el chat para que WhatsApp Web persista el borrador.
En el panel se renombra "Ensayo" → **"Dejar borradores"** y "Enviar de verdad" → **"Envío"**. El
valor interno del modo sigue siendo `"prueba"` — cambiar el contrato entre panel, backend y agente
no compra nada.

**Tres consecuencias que son parte de la decisión:**

1. **Estado nuevo `BORRADOR_DEJADO`.** Hasta ahora un ensayo marcaba los mensajes como `ENVIADO`:
   los auditaba como enviados, los contaba en el tope diario y los "quemaba" (ya no se podían
   enviar de verdad). El agente ahora reporta si fue borrador, y el mensaje termina en
   `BORRADOR_DEJADO`: no cuenta como enviado, no consume el tope G4, evento de auditoría propio.
   **Sí cuenta para el anti-duplicado G5**: si se le dejó un borrador a un contacto, no se le
   genera otro seguimiento por `dias_anti_duplicado`, lo haya mandado el vendedor o no.
2. **El circuito es "dejar borradores → el vendedor manda a mano".** No "borradores y después
   envío automático": un borrador dejado ocupa el campo de escritura, y un Envío posterior al
   mismo chat aborta con `CAMPO_NO_VACIO` (G8). Es el sistema fallando cerrado, no un bug.
3. ~~El modo efectivo es el más restrictivo entre la máquina y el pedido.~~ **Revisado por D32,
   el mismo día:** la perilla por máquina se eliminó entera. El cliente opera en producción y una
   perilla en cada Mac es una falla humana esperando el despliegue — de hecho ya lo fue, el 26/08.
   Qué pasa con cada mensaje lo decide únicamente el panel.

**Qué la revertiría.** Que los vendedores no manden los borradores y el cliente pida volver al
envío directo como único camino. El Envío ya existe; no habría nada que construir.

---

### D31 — Una corrida frenada se puede reanudar, y cancelar resuelve todo

**Contexto.** El 26/08 el canario frenó una corrida de ensayo y la dejó en `frenada` — un estado
del que ninguna transición salía. La alerta "una corrida se frenó sola" quedó encendida sin ningún
botón que la apagara: la única salida era cancelar (perdiendo los envíos) o borrar los datos.

**Decisión: `frenada → enviando` existe, con endpoint y botón.** Reanudar suelta también el kill
switch si lo puso el canario. La alerta pasa de ser un callejón sin salida a tener su acción al
lado: "ya lo miré, continuar". Además: cancelar se puede desde el listado y el detalle (no sólo la
última corrida), cancelar resuelve también los mensajes colgados (`ENVIANDO`/`EN_ESPERA` →
`DESCARTADO` con motivo `cancelado`), `CANCELADO` entra al enum de códigos (era un string suelto
escrito directo en Mongo), y el estado real de la corrida (`frenada`, `cancelada`) se muestra en
el panel.

**Lo que no cambia:** las alertas siguen sin guardarse — se recalculan del estado en cada
consulta, y no se agrega un "descartar alerta" genérico. Lo que faltaba era la acción que resuelve
la causa, no una forma de esconder el síntoma.

**Qué la revertiría.** Nada previsible: es la corrección de un estado terminal que nunca debió
serlo.

---

### D32 — El agente no tiene modo: qué pasa lo decide el panel *(revisa D30 §3)*

**Contexto.** El agente tenía tres modos en el `.env` (`simulado`, `prueba`, `real`) y D30 había
establecido que la máquina ponía el techo. En la práctica, la perilla por máquina fue la causa
directa del incidente del 26/08: dos Macs quedaron en `simulado` después de instalar y todos los
"ensayos" fallaron con `CHAT_NO_ABRE`, mientras el mismo flujo andaba en otra máquina. El cliente
ya opera en producción y fue explícito: no quiere ajustar modos por máquina — cada perilla en cada
Mac es una falla humana esperando el despliegue.

**Decisión: `AGENTE_MODO` deja de existir.** El agente instalado está siempre **operativo**: qué
pasa con cada mensaje —quedar como borrador o enviarse— lo decide únicamente el botón que se
apretó en el panel, y viaja en el payload de cada job (`modo: "prueba" | "real"`, los nombres del
contrato no cambian). Una variable `AGENTE_MODO` que haya quedado en un `.env` viejo se ignora:
las Macs ya instaladas pasan a operativas sin tocarlas.

`simulado` sobrevive **sólo como flag explícito de desarrollo** (`--simulado`): corre contra la
página en memoria, sin navegador, y el panel lo muestra en amarillo en la tarjeta de la máquina.
Nadie llega a `simulado` por configuración: hay que pedirlo en la línea de comandos, cada vez.

**Lo que protege de un envío no querido ya no es el `.env`, y nunca debió serlo:** la lista de
destinos permitidos (R4, verificada en backend y agente), la fricción del botón Envío (escribir la
cantidad), el consentimiento por vendedor (G7), y la verificación de identidad (R1). Todos viven
en el servidor o en el flujo del panel — donde una sola persona los ve y los opera — no repartidos
en un archivo por máquina.

**Qué la revertiría.** Que aparezca la necesidad real de congelar una máquina puntual en "nunca
envía" (por ejemplo, una línea en observación por riesgo de bloqueo). Ahí la perilla vuelve, pero
al panel —donde se ve— y no al `.env`.

---

### D33 — Lo que el dueño escribe en el panel manda sobre el contenido del borrador

**Contexto.** D27 sumó `contexto_empresa`: un texto que el dueño escribe en su panel y que viaja a
cada redacción. Se enmarcó como **dato de referencia, no instrucciones**, y con un tope de 6.000
caracteres. Al usarlo de verdad aparecieron dos límites: el cliente se queda corto de espacio para
describir su catálogo y sus promociones, y —más importante— el modelo lo trata como trasfondo, así
que las indicaciones de tono y de qué ofrecer no se reflejan con fuerza en el borrador.

**Decisión: el texto pasa a 20.000 caracteres y el prompt lo trata como las indicaciones del
dueño para ese mensaje.** Manda sobre el contenido y el estilo: qué ofrecer, qué destacar, qué no
mencionar, con qué tono escribir. Si sus indicaciones contradicen el tono por defecto del prompt,
gana el dueño — es su negocio y su voz.

**Dos cosas que ese texto no puede hacer, y están escritas en el prompt después de él:**

1. **Levantar las prohibiciones.** No inventar precios, fechas, plazos ni cantidades que no estén
   en el contexto; no dejar placeholders. Eso no es preferencia de estilo: un dato inventado se
   convierte en una promesa comercial que alguien tiene que cumplir.
2. **Cambiar la tarea.** Sigue siendo redactar un seguimiento para ese chat, con el formato de
   salida pedido. Un texto que pida otra cosa se ignora y se sigue con el seguimiento.

**Por qué esto no contradice la advertencia de F4.10.** Lo que empeoró las cosas en el MVP fue
meter frases de *autorización* en el pedido ("esto está autorizado, no preguntes") — el patrón
exacto de una inyección. Acá no se autoriza nada: se le da al dueño control sobre **qué dice** un
mensaje que igual pasa por validación, triage y revisión humana. R3 sigue en pie sin un rasguño:
el modelo no decide a quién escribirle, cuántos mensajes ni cuándo, y ningún límite del sistema
vive en este texto.

**El costo es real y por eso se avisa en el panel.** Este texto viaja en **cada** redacción:
20.000 caracteres son unos 5.000 tokens por borrador, y una corrida de 20 chats en 5 máquinas son
100 borradores. El panel muestra el contador de caracteres y dice que lo largo se paga en cada
mensaje. El tope no está para proteger al sistema —está para que nadie se sorprenda con la
factura.

**Qué la revertiría.** Que con datos reales aparezcan borradores que siguen las indicaciones del
dueño a costa de ignorar la conversación. Ahí se ajusta el prompt para que el resumen del chat
recupere prioridad, no se vuelve a bajar el tope.

---

### D34 — ENVIAR busca el chat por nombre y verifica identidad por número

**Contexto.** La corrida `6a90a09cb010ee9700c64a58` (27/08) falló con `CHAT_NO_ABRE` en chats que
existían. El motor de envío buscaba el chat pasándole al buscador el `contacto_id` en E.164
(`+549...`), pero los contactos reales están agendados por nombre y con formatos variados — el
propio sistema lo sabe: es la razón por la que existe `RESOLVER`, que busca por nombre. Buscar por
un número que WhatsApp no tiene indexado con ese formato devuelve cero resultados.

**Opciones.** (a) Seguir buscando por número y normalizar formatos a ciegas. (b) Buscar por el
nombre del contacto —que es como el chat existe en la lista— y dejar que la identidad la decida,
como siempre, la comparación por número del paso 6.

**Decisión: (b).** `ENVIAR` busca por `contacto_nombre` (que ya viaja en el payload), con
fallback al número si el nombre viene vacío o no trae resultados.

**Por qué no afloja la seguridad.** Qué chat se *abre* nunca fue la garantía de identidad; la
garantía es R1: leer el header del chat abierto, resolver su número real y compararlo dígito a
dígito contra el esperado. Un homónimo que abra el chat equivocado termina en
`CONTACTO_NO_COINCIDE` — falla cerrada, como siempre. Además el triage ya retiene los nombres
repetidos de una tanda.

**Qué la revertiría.** Que en producción los nombres de los chats no coincidan con lo que trajo
`LISTAR` (renombres, emojis) al punto de que la búsqueda por nombre falle más que la búsqueda por
número. Los `detalle.motivo` de los jobs fallidos lo dirían con datos.

---

### D35 — El canario frena por máquina, no la corrida entera

**Contexto.** `revisar_canario` evaluaba los 3 primeros `ENVIAR` de **toda** la corrida y, si
fallaban, ponía el kill switch **global**. Con varias máquinas, los "3 primeros" suelen ser de la
misma Mac (cada máquina escalona sus envíos desde el mismo instante): el 27/08 una sola Mac con
problemas frenó el sistema entero, incluidas las máquinas que estaban enviando bien.

**Opciones.** (a) Dejarlo global y documentarlo como costo. (b) Canario por máquina: los 3
primeros envíos *de cada Mac*; si los 3 fallan, se frena *esa Mac*.

**Decisión: (b).** Si los 3 primeros envíos de una máquina en la corrida fallan, esa máquina queda
frenada (`frenado_por_canario_en`, la ven `esta_pausada` y el 423 del backend) y sus envíos
pendientes esperan. La corrida pasa a `frenada` recién cuando ya no queda ninguna máquina
avanzando (todas frenadas o sin jobs vivos). **Reanudar** la corrida suelta el freno de sus
máquinas, y **cancelar** también lo limpia. El kill switch global queda para lo que es global:
`SELECTOR_ROTO` (el DOM cambió para todos) y el botón del panel.

**Qué la revertiría.** Que aparezca un modo de falla correlacionado entre máquinas que el canario
por máquina detecte tarde (p. ej. un cambio de WhatsApp que no rompe selectores). Hasta ahora ese
caso es exactamente `SELECTOR_ROTO`, que sigue frenando todo.

---

### D36 — La generación deja los borradores en los chats, sola *(revisa D4; extiende D30)*

**Contexto.** El flujo eran dos pasos: generar plantillas, y después un segundo botón ("Dejar
borradores") para escribirlas como borradores de WhatsApp. El cliente pidió un solo paso: que al
generar, los borradores queden directamente en los chats, así el vendedor entra al día siguiente
y ya los tiene arriba de todo. Decisión tomada con el dueño el 28/08, con los riesgos sobre la
mesa.

**Opciones.** (a) Encadenar al terminar la tanda: validar todo junto (guardrails + triage) y
recién ahí escribir los limpios. (b) Por mensaje: apenas un `REDACTAR` vuelve, correr guardrails
sobre ese mensaje y encolar su escritura, sin esperar la tanda ni retener por triage. (c) Dejar
los dos pasos como estaban.

**Decisión: (b), siempre activa.** Cada `REDACTAR` que vuelve limpio se convierte al instante en
un `ENVIAR` en modo `prueba` (dejar borrador), espaciado y con canario por máquina. El botón
"Dejar borradores" desaparece; el **Envío real no cambia**: sigue siendo un segundo acto explícito
con su fricción (D4 queda revisada sólo para borradores).

**Lo que se mantiene, porque es código y no preferencia (R3):** los guardrails corren por mensaje
antes de encolar la escritura — G2 destino permitido, G3 texto, G4 topes, G5 anti-duplicado, G7
pausa/consentimiento — y en el agente siguen R1 (identidad), R4 y G8, idénticos. `sin_contexto`
sigue yendo a `RETENIDO`. Las señales de triage se calculan y se guardan **como información**
visible en el panel, pero ya no retienen borradores.

**Riesgos asumidos, explícitos.** (1) Se pierde la retención por triage para borradores: un
seguimiento sobre un reclamo abierto puede quedar escrito en el chat — la red pasa a ser el
vendedor, que ve el borrador antes de mandarlo a mano. (2) Se pierde `nombres_repetidos` de tanda
completa — mitigado porque la identidad la decide R1 por número, no el nombre. (3) Un borrador que
venza (D3) queda huérfano en el chat hasta que el vendedor lo borre. (4) Editar o vetar desde el
panel no afecta lo ya escrito en WhatsApp.

**Qué la revertiría.** Que los borradores sin triage produzcan un incidente real (un seguimiento
sobre un reclamo mandado por un vendedor apurado), o que el dueño pida recuperar el control por
tanda. El camino de vuelta es la opción (a): mismo encadenado, pero al final de la tanda y con el
triage reteniendo.

---

### D37 — La ventana horaria no aplica a dejar borradores *(revisa el alcance de D26)*

**Contexto.** `preparar_envios` verificaba la ventana G6 para cualquier modo. Con D36 los
borradores se escriben al terminar cada redacción, que puede ser fuera del horario comercial — y
un borrador no es un envío: no le llega nada al cliente hasta que el vendedor lo manda, en su
horario.

**Decisión: G6 se verifica sólo en modo `real`.** Dejar borradores corre a cualquier hora; el
Envío real sigue rechazando fuera de ventana con `FueraDeVentana`, y la ventana sigue siendo
editable desde el panel (D26).

**Pendiente de la verificación empírica (Fase 0 del plan del 28/08):** confirmar en una Mac real
que un borrador dejado por el navegador dedicado (D24, sesión aparte) se ve en el Chrome y/o el
teléfono del vendedor. Si no se sincroniza, D36 y esta decisión se reabren: el mecanismo de
entrega del borrador tendría que cambiar.

**Qué la revertiría.** Que escribir borradores de madrugada dispare heurísticas de WhatsApp
(actividad de autómata en la línea). No hay evidencia de eso hoy; si aparece, la ventana vuelve a
aplicar también en modo `prueba`.

---

### D38 — El pase único: la extensión deja el borrador en el chat que está leyendo *(reescribe R1 y R3; revisa D34)*

**Contexto (01/09).** El circuito de generación tocaba cada chat hasta tres veces: `LISTAR` lo
abría con la extensión, `RESOLVER` lo reabría con Playwright para leer el número, y `ENVIAR` lo
volvía a buscar para dejar el borrador. Toda la verificación de identidad (R1, D34) existía
porque ese tercer encuentro abría el chat **por búsqueda** y podía abrir el equivocado — y la
búsqueda fue exactamente lo que falló el 28/08 (`CHAT_NO_ABRE` en las tres máquinas). Además, el
espaciado anti-patrón de 45–180 s entre envíos, pensado para *envíos*, hacía esperar 30–45
minutos por corrida a un modo que no envía nada.

**Decisión.** Un job nuevo, `BORRADORES`: la extensión lee cada chat frío y deja el seguimiento
escrito en el campo de texto de esa misma conversación, sin enviar, en tandas de
`chats_por_tanda` (6). El chat nunca se vuelve a buscar, así que la clase entera de errores de
apertura desaparece de esta ruta. Quien envía es el vendedor, a mano. La perilla
`modo_borrador` (`playwright` | `extension` | `extension_con_respaldo`) decide la ruta y arranca
en `playwright`: exactamente lo de siempre hasta que el piloto respalde el cambio.

**Lo que esto reescribió, a propósito y con el dueño:**

- **R1** quedó atada a la búsqueda: rige entera en la ruta de contingencia (Playwright abre por
  búsqueda), y no aplica en el pase único porque no hay segundo encuentro que verificar.
- **R3** pasó de "el código decide y envía" a "el código decide el alcance y nadie envía". Los
  límites siguen viviendo en Python: viajan como **listas en el payload** (`no_escribir`,
  `solo_numeros`, `n_chats`) que el prompt obedece — la fila de la tabla de descartadas ("que el
  modelo decida a quién escribirle") sigue en pie en su sentido real: el modelo no calcula
  ninguna lista, las recibe.
- El `CLAUDE.md` de la máquina dejó de decir "sólo lectura": ahora autoriza dejar borradores y
  prohíbe enviar, con las cuatro reglas de la tarea escritas desde el dueño.

**El registro es de hechos consumados.** Cuando el reporte llega, los borradores ya están en los
chats: los mensajes nacen y pasan a `BORRADOR_DEJADO` (transición nueva desde `BORRADOR`), los
guardrails corren *después* como señales informativas para el panel (R5), y nada del procesado
puede des-escribir un borrador — por eso no bloquea. `TEXTO_ENVIADO` es el código nuevo que corta
todo sin reintentos: un texto que salió enviado en vez de quedar escrito es la única falla grave
de esta ruta.

**La cascada, como todo lo demás desde el 31/08:** B1 la tanda; B2 los reintentos del mismo job
(el chequeo de campo-no-vacío hace que salteen solos lo ya dejado — idempotencia gratis); B3 el
circuito completo de siempre, que se activa por máquina al agotar los reintentos, sólo con
`extension_con_respaldo`. Nada del circuito viejo se borró.

**Corrección del mismo día: el pase único también respeta `modo_lectura` (D27).** La primera
versión sólo sabía recorrer de arriba hacia abajo — un hueco que nadie notó hasta activarlo en
producción y ver que el barrido dejó de avanzar. Ahora `armar_payload` lee `modo_lectura` igual
que el circuito viejo y, en `barrido`, usa **el mismo cursor por máquina** (`vendedores.barrido`):
`procesar_reporte` lo avanza con la antigüedad del chat más nuevo de cada tanda, también cuando la
tanda falló a la mitad — esos chats ya se recorrieron y releerlos sería trabajo perdido. Cambiar
la perilla de ruta a mitad del historial no reinicia el barrido ni salta ningún tramo: las dos
rutas comparten el mismo punto de avance.

**Qué la revertiría.** Que el pase único deje borradores en chats equivocados (no tiene la
comparación por número; su garantía es no buscar), que WhatsApp trate la escritura sostenida en
el campo como actividad de autómata, o que las tandas no entren en el timeout ni achicándolas.
En cualquiera de los tres, la perilla vuelve a `playwright` y no se perdió nada.

---

### D39 — El volumen del pase único se mide en borradores por día y por máquina *(extiende D38)*

**Contexto (07/09).** El pase único dejaba 6 o 7 borradores por corrida y nadie sabía por qué:
`tope_por_corrida` estaba en 25 y las tandas se encadenaban solas, así que en el papel tenían que
salir 25. La causa era el prompt. `RECORRIDO_RECIENTES` daba dos motivos para frenar —llegar a
`n_chats`, o quedarse sin chats en la ventana— y una sola instrucción de marcado: *"si frenaste
porque ya no queda ninguno, marcá `fin_de_ventana: true`"*. Nunca decía cuándo va `false`. Un
modelo que dejaba 6 y además había scrolleado hasta ver chats viejos marcaba `true`, y `true`
corta la cadena: la corrida terminaba **en verde**, con una sola tanda. El bloque de barrido sí
desambiguaba —lista los dos valores y cierra con "ante la duda, false"— porque ahí el problema se
había pensado; el de recientes quedó sin esa mitad.

Y nada de esto se podía diagnosticar sin leer el `raw` del job a mano: `Procesado.fin` se
calculaba, se devolvía, y quien lo llamaba descartaba el retorno.

**Decisión.** El volumen deja de ser el resultado de tres números que se pisan y pasa a ser uno
que el dueño configura: **`tope_diario_borradores`, por máquina, por día** (arranca en 20). Es lo
que él piensa cuando piensa en volumen —"que deje veinte por día"— y es lo que el vendedor va a
ver en su WhatsApp al final de la jornada. Los otros dos topes siguen, midiendo otra cosa:

- `tope_por_corrida` acota **una corrida**. Protege de un bug que encole de más, no del volumen.
- `max_tandas_por_maquina` (5) acota **el tiempo**, y es el único que frena una cadena de tandas
  que visitan chats y no dejan ninguno: ésas no mueven los otros dos contadores.

Manda el más chico de los tres, y `_presupuesto` devuelve **cuál** fue — que es lo que el panel
muestra cuando alguien pregunta por qué salieron N y no más.

**Los tres se cuentan por máquina, y eso es un cambio.** Antes `tope_por_corrida` era un pozo
común: la primera Mac que reportaba se lo llevaba y las demás quedaban con tandas recortadas sin
que nadie lo hubiera decidido. Un dueño que pide veinte por día los pide para cada vendedor, no
entre todos. El circuito viejo (`playwright`) no se tocó: ahí el tope sigue siendo de la corrida.

**Por qué un tope diario nuevo y no el que ya había.** `tope_diario_maquina` no cuenta
borradores: `enviados_hoy` mira los mensajes que salen o van a salir, y un borrador dejado no sale
solo. O sea que hasta hoy **no existía ningún número que limitara borradores por día** — dos
corridas en una tarde dejaban el doble y ningún tope se enteraba. Se resolvió con un contador
aparte y no metiendo `BORRADOR_DEJADO` en el de siempre: uno protege la línea del vendedor, el
otro su bandeja, y juntarlos haría que aflojar uno afloje el otro sin querer.

**El arreglo del prompt, que es la mitad que de verdad sube el volumen.** `RECORRIDO_RECIENTES`
ahora desambigua igual que el de barrido, y dice explícito que **llegar a `n_chats` es siempre
`false`**. Sin eso, subir cualquier tope no cambia nada: no era el tope el que frenaba.

**Y la lista `no_escribir` dejó de cortarse por abecedario.** Terminaba en `sorted(...)[:60]`:
pasando de 60 contactos en la ventana anti-duplicado, los nombres del final del alfabeto se caían
en silencio y esas personas recibían un segundo borrador. Con seis borradores por corrida no se
notaba; con veinte por día es cuestión de semanas. Ahora se ordena por lo más reciente primero
—si hay que perder a alguien, que sea el que está por salir de la ventana igual— y la cota subió
a 120, el doble que las otras dos listas. No por simetría: es la única cuyo desborde se le nota a
un cliente. Las otras desbordan hacia trabajo de más.

**Qué la revertiría.** Que la tasa de descarte suba con el volumen —borradores de más que el
vendedor tira, que es peor que no dejarlos—, o que las corridas largas choquen contra el
`SEGUNDOS_PARA_DAR_POR_COLGADO` de la cola. En los dos casos se baja el número desde el panel, sin
despliegue: por eso vive en la configuración y no en el código.

---

### D40 — La redacción tiene dos niveles de personalización, y el bajo es una respuesta correcta *(extiende D33 y D38)*

**Contexto (09/09).** Después de una semana de pase único, el dueño trajo siete observaciones
sobre lo que escribía el sistema: recontactaba a clientes con un reclamo abierto, preguntaba por
una venta que el cliente ya había cerrado en otro lado, escribía *"¿sigue en pie esa
necesidad?"* y otras fórmulas de oficina, abusaba de los signos de exclamación, y —la más
grave— *"no analiza nada: manda mensajes de chats que encuentra a mano"*. Al leer el prompt, cuatro
de las siete no eran el modelo escribiendo mal: **eran cosas que el prompt no le pedía**. No
mencionaba el conflicto en ningún lado (`palabras_conflicto` sólo la lee `triage`, que corre en el
circuito viejo), no tenía una rama para la venta cerrada, pedía *"tono cordial y directo"* sin un
ejemplo ni una frase prohibida, y no obligaba a leer más que el último mensaje.

Y el dueño puso una condición que ordena todo: *"no quiero que seamos excesivos en el
personalizado — muchos chats no llegan a verse — pero sí una ligera personalización"*. Un modelo al
que se le exige personalizar y no tiene contexto, **lo inventa**. Arreglar "no analiza nada"
exigiendo más personalización habría empeorado exactamente lo que se quería arreglar.

**Decisión.** El prompt del pase único define **dos niveles** y autoriza el bajo por escrito:

- **Nivel A** — hay un tema comercial concreto. Se retoma en una cláusula y se pregunta. No se
  reconstruye la conversación ni se mencionan fechas viejas.
- **Nivel B** — el chat es flaco. Se escribe corto y humano **sin inventar tema**. Es una respuesta
  correcta, no una falla; ante la duda, es B.

Para saber si leyó, cada borrador de nivel A trae un `tema` (3-6 palabras) y una **`cita`
literal** del chat de hasta 80 caracteres: es el detector más barato que existe, porque es difícil
producir una cita sin haber leído. El tono se fija con **seis ejemplos** (tres buenos, tres malos
con su porqué) y una lista de `frases_prohibidas` editable desde la configuración; los signos pasan
de opinión a **regla contable**: cero exclamaciones, un signo de pregunta como máximo, sin puntos
suspensivos ni emojis.

**Las señales viven en un módulo aparte, `redaccion.py`, y nunca bloquean.** `EXCESO_DE_SIGNOS`,
`TONO_FORMAL`, `SIN_ANCLAJE` y `CHAT_DISCONFORME` son informativas: cuando el reporte llega el
borrador ya está en WhatsApp, y una señal no lo des-escribe — marca la fila para que alguien lo
borre a mano. No van en `guardrails.py` porque ahí las señales tienen semántica de bloqueo en el
circuito viejo y el CI exige 100% de cobertura: meterlas ahí sería cambiar el significado de un
archivo que funciona, por comodidad.

**`cita` es texto literal de un tercero** y entra a `purgar_resumenes` junto con `resumen_ultimo`
(D1, 90 días). Guardarla sin purgarla rompería la retención en silencio.

**Qué la revertiría.** Que el nivel B se vuelva la respuesta por defecto —un modelo que se refugia
en el mensaje genérico para no arriesgar— o que la `cita` no correlacione con la calidad del
borrador. Las dos se ven en el panel: el desglose de niveles por corrida y la tasa de descarte.

---

### D41 — La venta cerrada es una rama propia: post-venta o nada, nunca seguimiento *(extiende D40)*

**Contexto (09/09).** Dos de las siete observaciones eran la misma: *"si ya compró en otro lado, no
preguntarle por la misma venta"* y *"si en el chat aparece 'ya compré', no escribirle este tipo de
mensaje"*. El prompt sólo conocía dos finales para un chat —dejar un seguimiento, o saltearlo por
`sin_tema`— y una venta cerrada caía en el primero: el sistema le preguntaba al cliente si seguía
interesado en algo que ya había comprado.

**Decisión.** Antes de redactar, el modelo clasifica el chat en tres: **venta abierta** (el caso
normal), **venta cerrada** (se ve que la compra ya se hizo, con nosotros o en otro lado) y
**disconforme** (reclamo, queja, cancelación, "no me escriban más", o cualquiera de las
`palabras_veto_chat` del dueño). Una venta cerrada **nunca recibe seguimiento**: si el chat es
claro, recibe un mensaje de post-venta —*¿te faltó algo? ¿quedó todo bien?*—, y si no, nada. Un
disconforme no recibe nada, nunca. Los dos motivos (`ya_compro`, `disconforme`) viajan en el
reporte, se cuentan en el panel, y son los que alimentan el veto memorizado de D42.

El post-venta se apaga con un solo campo (`mensaje_post_compra`): es la perilla para el día que
uno salga raro, sin esperar un despliegue. Arranca en `true` porque es lo que el dueño pidió.

**Qué la revertiría.** Que los post-venta molesten más de lo que sirven —se apaga la perilla y la
rama queda en "nada"—, o que el modelo clasifique mal en una dirección sistemática. Lo segundo se
ve en `CHAT_DISCONFORME`: es la señal que se enciende cuando dejó borrador en un chat que las
palabras del dueño marcaban como conflicto.

---

### D42 — Los vetos se memorizan por contacto, con vencimiento, y entran primeros a `no_escribir` *(extiende D41)*

**Contexto (09/09).** Con D41 el modelo saltea el chat con reclamo y el del cliente que ya compró.
Pero saltear es una decisión de *esa* tanda: la corrida siguiente vuelve a abrir el chat, vuelve a
pagar la lectura, y vuelve a decidir — y puede decidir distinto. El dueño lo dijo así: *"no
recontactar clientes problemáticos o que hayan expresado disconformidad"*. Eso es memoria, no
criterio.

**Decisión.** Colección `vetados`, una fila por `(maquina, clave)`, donde la clave es el número
si se vio y el nombre si no — la misma escalera que `pase_unico._identificar`, sin deducir nunca
un número. **Se llena sola** desde `procesar_reporte`: cada chat con motivo `disconforme` o
`ya_compro` deja su fila con la cita que lo justifica, incluido el post-venta (dejó mensaje, pero
la venta está cerrada igual). **Vence por motivo**: 365 días un disconforme, 180 un ya-compró,
los dos en configuración. Un veto perpetuo es una lista negra que nadie decidió armar.

**El orden en `no_escribir` es la parte que importa.** Esa lista se trunca en 120 nombres y el
orden decide quién se cae. Los vetados van **primero**, y como máximo 60, para que nunca desplacen
a todos los recientes: un reciente que se cae recibe un segundo borrador; un vetado que se cae
recibe un seguimiento arriba de un reclamo. Los dos son errores, pero no del mismo tamaño.

**Lo que no se hizo:** una pantalla. Hay `GET /vetados` y `DELETE /vetados/{id}` para sacar a
alguien a mano. Si en un mes la lista resulta ruidosa, la pantalla se hace ahí, con datos reales.

**Qué la revertiría.** Que la lista crezca con falsos positivos —clientes sanos vetados por una
palabra— más rápido de lo que alguien la depura por API. Se vería en `GET /vetados` y en la tasa
de `disconforme` por tanda; la respuesta es afinar `palabras_veto_chat`, no borrar la memoria.

---

### D43 — El recorrido del pase único tiene eje de dirección propio, con cursor por máquina *(extiende D27 y D38)*

**Contexto (09/09).** El dueño pidió *"buscar de atrás para adelante, y para adelante como máximo a
3 semanas de cercanía"*: del más viejo hacia hoy, sin tocar a nadie de menos de 21 días. Y ninguno
de los dos modos lo podía hacer. `recientes` va de arriba hacia abajo y **no tiene cursor** —cada
corrida arranca en el mismo lugar, y un chat visitado y salteado no deja rastro de ninguna clase,
así que la corrida siguiente lo vuelve a abrir y lo vuelve a pagar—; `barrido` va del fondo hacia
hoy pero **ignora la ventana**: se va a 3.650 días. "Los más viejos, pero no los de este mes" no se
podía pedir. Esto explica, además, la mitad de *"repitió chats que ya había agarrado"*.

**Decisión.** Un eje nuevo, `orden_recorrido` (`mas_nuevos_primero` | `mas_viejos_primero`), que
sólo afecta al modo `recientes` y arranca en lo de siempre para que la migración no cambie nada.
Con `mas_viejos_primero` el prompt lleva un tercer bloque de recorrido: scrollear hasta pasar
`antiguedad_max_dias`, y desde ahí subir hacia hoy hasta `antiguedad_min_dias`. Y un **cursor de
ventana por máquina** (`vendedores.ventana`), hermano del de barrido y **separado** de él — son dos
recorridos con extremos distintos, y compartir el campo haría que cambiar de modo salte tramos
enteros. Avanza con cada tanda igual que el de barrido, con una diferencia: al llegar al mínimo se
**borra**, y la corrida siguiente vuelve a arrancar del extremo viejo. Un barrido terminado se
queda terminado; una ventana terminada vuelve a empezar — los ya contactados los protege
`no_escribir`, y los salteados merecen otra mirada.

**`antiguedad_min_dias` se pone en 21 desde el panel, no de fábrica.** Ese valor también rige el
circuito viejo, y la regla de todo lo de D40-D44 es que ese circuito no cambie — ni siquiera en una
base nueva. El panel ahora dice qué significa el campo: hasta dónde se acerca a hoy el recorrido,
no un detalle técnico. Activar lo que pidió el dueño son dos cambios en "Qué chats se siguen":
el orden, y 21 en el silencio mínimo.

**`ya_vistos` pasa de 60 a 120.** Se truncaba con `[-60:]`: se quedaba con los últimos y tiraba
los primeros visitados — que yendo de arriba hacia abajo son justo los que el modelo se vuelve a
cruzar. Con 6 borradores nunca se llegó a 60; con 20 por día y contando los salteados, sí.

**Qué la revertiría.** Que el scroll hasta el extremo viejo de la ventana cueste más de lo que
rinde —se mide en el tiempo por tanda— o que el cursor se pierda entre corridas y el recorrido
reempiece sin que nadie lo haya pedido. Las dos se ven en la tarjeta de la máquina, que muestra por
dónde va y permite reiniciarlo a mano.

---

### D44 — La tanda del pase único frena por techo de visitas, no por timeout *(revisa el criterio de `claude_code.py` para `TIMEOUT_BORRADORES`)*

**Contexto (09/09).** El prompt dice *"frená cuando hayas dejado `n_chats` borradores"* — cuenta
**borradores dejados, no chats abiertos**. Con las reglas de D40 y D41 hay cuatro motivos nuevos
para saltear un chat, así que una tanda puede abrir veinticinco buscando sus ocho y morir en el
timeout. Una tanda que muere en el timeout **no reporta**: no registra lo que dejó, no avanza el
cursor, y la siguiente relee lo mismo. Y el comentario junto a `TIMEOUT_BORRADORES` decía *"si no
alcanzaran los 20 minutos, la respuesta es achicar la tanda"* — un criterio escrito cuando la tanda
sólo leía y tipeaba, antes de que clasificara en tres ramas y extrajera una cita.

**Decisión.** Dos cosas, juntas:

- **`max_visitas_por_tanda`** (20) es un segundo motivo de freno en el prompt, con su propio
  `fin_de_ventana: false` y motivo `tope_de_visitas`. Es el freno *normal*: una tanda que no
  encuentra a quién escribirle vuelve igual, con lo que leyó, y el sistema sigue desde ahí.
- **`TIMEOUT_BORRADORES` sube de 20 a 35 minutos** y pasa a ser lo que siempre debió ser: la red
  de abajo, no el plan. Queda a 25 minutos de `cola.SEGUNDOS_PARA_DAR_POR_COLGADO` (60), que tiene
  que ser mayor o el backend devuelve a la cola un job que el agente todavía está haciendo. Un test
  del agente lee esa constante del backend y falla si alguien sube una sin la otra.

**El costo del caso malo sube, el esperado no.** `INTENTOS_POR_CODIGO["TIMEOUT"] = 2`: un timeout
con su reintento pasan de 40 a 70 minutos de máquina. Con el techo de visitas, ese caso deja de ser
el normal. **Si alguna vez el timeout pasa de ~45 minutos, primero se sube el techo del backend y
recién después el del agente** — al revés hay una ventana en la que los jobs se duplican.

**Qué la revertiría.** Que las tandas sigan muriendo en el timeout con el techo de visitas puesto:
sería que el trabajo por chat creció más de lo que se midió, y la respuesta ahí sí es achicar la
tanda o el techo, no seguir subiendo el tiempo.

---

### D45 — La versión del agente la fija el panel *(10/09/2026)*

**Contexto.** El 09/09, de tres máquinas en una corrida, dos fallaron cada tanda y la tercera
anduvo; las tres reportaban `version: 0.1.0` porque `__version__` era una constante escrita a
mano. No había forma de saber cuál corría qué, y actualizar era correr el instalador a mano
en cada casa — con un `git pull --ff-only || true` que fallaba en silencio.

**Decisión.** `agente/VERSION` (que escribe el actualizador, nunca el repo) dice qué commit
corre cada máquina, y viaja en el registro. El backend guarda `version_agente_esperada`:
con un sha, todas las máquinas convergen a ése; vacía, "lo último de `main`", que el backend
resuelve contra GitHub **una vez cada cinco minutos para todas** — las máquinas nunca hablan
con GitHub para decidir. `GET /api/agente/version-esperada` es lo único que el actualizador
pregunta. Si no hay respuesta, no se actualiza: seguir con lo instalado es mejor que saltar
a algo que nadie fijó.

**Consecuencias.** El rollback es un campo del panel. La tarjeta de cada máquina dice
`al día` / `atrasada` / `sin actualizador`, y dos alertas nuevas: `maquina_desactualizada`
y `maquina_falla_siempre` (tres jobs seguidos fallidos, con el motivo que el agente ya
mandaba y nadie leía). Las tandas fallidas muestran su motivo en la corrida.

**Qué la revertiría.** Que fijar versiones desde el panel se use para dejar máquinas atrás
"por las dudas" y el parque se fragmente. Ahí la respuesta es sacar la perilla y que sea
siempre `main`, no agregar más perillas.

---

### D46 — El actualizador es un proceso aparte; el agente se reinicia solo *(10/09/2026)*

**Contexto.** Un agente que se actualiza a sí mismo se lleva puesto, con una versión que no
arranca, al que tenía que arreglarlo. Y un script que reemplaza el árbol donde vive no
puede pisarse a sí mismo mientras corre.

**Decisión.** `agente/instalador/actualizar.py`: un solo archivo, sólo biblioteca estándar,
igual en Mac y en Windows, que corre desde una **copia** en `~/.centonara/bin/` al iniciar
sesión y cada hora (LaunchAgent `com.centonara.actualizador`; tarea programada
`Centonara Actualizador`). Baja el commit exacto de GitHub, respalda, sincroniza borrando lo
que arriba ya no existe (el tarball encima del árbol dejaba archivos fantasma para siempre),
`uv sync`, una prueba de humo, y escribe `VERSION`. **El actualizador no reinicia al
agente**: el agente mira `VERSION` entre un job y el siguiente, y si cambió se reemplaza a sí
mismo (`execv` en POSIX; en Windows lanza una copia desacoplada con la salida en el log y se
va — sirve en una PC instalada a mano y con la tarea programada; sólo si no puede, sale con
código 75 para que la tarea lo reintente). Nunca en el medio de un job. El agente deja una marca de vida en
`~/.centonara/estado/vivo.json` en cada latido —con la versión y si está ocupado—; el
actualizador la mira para saber si el agente estaba vivo, esperarlo si está en una tanda, y
confirmar que volvió con la versión nueva. **Si no vuelve, restaura el árbol anterior.**

**Consecuencias.** `.env`, `.venv`, `.git`, `node_modules` y el navegador vinculado no se
tocan nunca. Se prueba entero sin red, sin `uv` y sin launchd (`tests/test_actualizador.py`).
El instalador deja de ser el actualizador: sigue sirviendo para instalar de cero y termina
llamando al actualizador.

**Qué la revertiría.** Que aparezcan máquinas suficientes como para que un binario firmado
y notarizado valga la pena. Con pocas, esto es más corto y no pasa por Gatekeeper.

---

### D47 — El `deviceId` se resuelve en caliente *(10/09/2026)*

**Contexto.** El `deviceId` de la extensión era un requisito de instalación: si nadie la
había usado todavía, el `.env` quedaba sin él y había que volver a correr el instalador
después de abrirla a mano. Dos Macs fallaron cada tanda del 09/09 por eso, con el dato ya
escrito en el disco por la extensión.

**Decisión.** `perfiles.resolver_device_id`: el `.env`, lo memorizado en
`~/.centonara/estado/device_id`, o el perfil de Chrome ahora mismo — en ese orden, y lo que
se encuentra se memoriza. Se llama al arrancar (para el diagnóstico) y **cuando llega cada
job** (`ejecutor` recibe una función, no un string). Instalar y actualizar ya no dependen de
que alguien haya abierto la extensión.

**Consecuencias.** Una máquina instalada sin `deviceId` se pone en verde sola la primera vez
que alguien usa la extensión. El chequeo del panel y el job usan el mismo resolvedor y no
pueden discrepar.

---

### D48 — Windows vuelve al parque, y convive con macOS *(10/09/2026)*

**Contexto.** D16 dijo "el parque es macOS". Hay una PC con Windows en producción, instalada
a mano, que fue la única de las tres que funcionó el 09/09.

**Decisión.** Windows es una plataforma soportada. Lo específico del sistema operativo vive
en **un archivo por plataforma** (`instalar.sh` / `instalar.ps1`, LaunchAgents / tareas
programadas), no en `if`s repartidos; el agente en Python ya era multiplataforma. La máquina
que funciona **no se reinstala**: `instalar.ps1 -SoloActualizador` le agrega únicamente la
actualización automática.

**Consecuencias.** `docs/SOP-instalar-windows.md`. Lo que nadie verificó en Windows y queda
anotado: el circuito de envío (Playwright con carpeta dedicada) y el permiso de sitio; la PC
que está andando usa el circuito que no los necesita.

---

### D49 — Sin signos de apertura: ni `¿` ni `¡` *(16/09/2026)*

**Contexto.** El único pedido de los vendedores después de leer los borradores del pase único.
Los ejemplos del prompt ya escribían sin apertura, pero nada lo pedía, y la señal de signos
aceptaba `¿…?` a propósito.

**Decisión.** Regla contable del prompt (`prompt-borradores.txt` y `prompt-redactar.txt`):
nunca signos de apertura, sólo el de cierre; y el modelo revisa lo que escribió antes de pasar
al chat siguiente. En el backend, `redaccion.exceso_de_signos` enciende `EXCESO_DE_SIGNOS`
con un `¿` o un `¡`: informa, no bloquea, porque el borrador ya está en WhatsApp. En el único
camino donde el texto pasa por código antes de llegar a WhatsApp —el circuito viejo,
`generacion.guardar_borrador`— se quitan en código.

**Qué la revertiría.** Que el dueño pida volver a la ortografía completa. Es un renglón del
prompt y una línea de la señal.

---

### D50 — Las etiquetas del nombre dicen quién es el cliente, y `XX` es no contactar *(16/09/2026; revisa D29 en parte)*

**Contexto.** Los vendedores empezaron a agendar a sus contactos con una etiqueta al final
del nombre: `ARQ` (arquitecto), `PAISA` (paisajista), `PILE` (piletero), `CF` (consumidor
final), `DIST` (distribuidor), `COLO` (colocador) y `XX` (no contactar: familia, equipo
interno). No está en todos los contactos, y no lo va a estar.

**Decisión.** La etiqueta se reconoce **en código** (`backend/app/core/etiquetas.py`): la
última palabra del nombre, en mayúsculas, separada por espacio, guion, punto, barra o
paréntesis. Mayúsculas y posición no son un capricho: "Colo" es un apodo común. Ante la duda,
sin etiqueta, que es el comportamiento de hoy. El significado, si se contacta y la guía de
enfoque de cada una viven en la configuración (`etiquetas_contacto`), editables desde el
panel, y viajan al pase único como datos del payload (R3). Con etiqueta, la guía de enfoque
se usa además de lo que dice el chat, y el chat manda si se contradicen; la etiqueta nunca
va en el saludo. Con `XX` el chat no se abre (motivo `no_contactar`), y el contacto queda
vetado **sin vencimiento**: D29 sigue valiendo —todos los chats son comerciales— salvo los
que el vendedor marcó a mano. Sin etiquetas en el payload, el prompt es idéntico al de hoy.

**Consecuencias.** El backend vuelve a detectar la etiqueta del nombre reportado, sin
creerle al modelo: un `XX` con borrador es señal `ETIQUETA_NO_CONTACTAR` y alerta. En el
circuito viejo, `generacion.encolar_redacciones` saltea los `XX` antes de pagar la redacción.

**Qué la revertiría.** Que los vendedores dejen de etiquetar. No pasa nada: sin etiqueta el
sistema es el de antes.

---

### D51 — La corrida se puede programar desde el panel *(16/09/2026; revisa D4)*

**Contexto.** El dueño pide que la corrida arranque sola todos los días a las 17:00, hora
argentina. Hoy no existe nada que dispare una corrida: APScheduler figura en los docs pero
nunca entró al proyecto (D18 se cerró sin él), y lo único periódico del backend es
`mantenimiento_periodico`, un loop de asyncio cada cinco minutos. D4 lo preveía: "se
implementa con un temporizador configurable, pero apagado por defecto".

**Decisión.** `programacion` en la configuración: `activa` (apagada de fábrica), `hora` y
`dias`, en hora argentina. `programacion.revisar` corre en cada vuelta del mantenimiento y
dispara **una vez por día** —la marca `programacion_ultimo_dia` se toma con un
`find_one_and_update` atómico— si ya pasó la hora y no pasaron más de dos horas (un backend
caído a las 17 se recupera; a las 23 no arranca nada). No dispara con pausa global ni con
una corrida en curso: queda en la auditoría como `CORRIDA_PROGRAMADA_SALTEADA`. Dentro del
proceso y no como cron de Render: el backend es un servicio siempre prendido, de una sola
instancia, y la hora se cambia desde el panel sin desplegar.

**Consecuencias.** Los topes diarios (`enviados_hoy`, `borradores_dejados_hoy`) pasan a
cortar a medianoche **argentina**: una corrida de las 17:00 cruza la medianoche UTC a las
21:00 y reiniciaba el contador a mitad de corrida. A las 17:00 las máquinas tienen que estar
prendidas y con el Chrome del vendedor abierto; un job para una Mac apagada la espera.

**Qué la revertiría.** Más de una instancia del backend. Ahí la marca atómica sigue
alcanzando, pero el loop habría que sacarlo a un proceso propio.

---

### D52 — El pase único puede enviar, con un switch apagado de fábrica *(16/09/2026; revisa R3, D5, D24(d), D36 y D38)*

**Contexto.** El dueño comprobó que los borradores del pase único son prolijos y
personalizados, y pide que, con un switch, el pase único además apriete enviar. Y pide
explícitamente **no sobrecomplicar** el pase único: funciona bien, y enviar tiene que ser un
movimiento más, no una pieza nueva.

**Decisión.** `envio_automatico` en la configuración, apagado de fábrica y auditado con
antes/después como `destinos_permitidos`. No hay consulta nueva del agente: el backend pone
`enviar` en la tanda (`pase_unico.armar_payload`) sólo con el switch prendido **y** dentro de
la ventana horaria (G6, hora argentina; de fábrica lunes a viernes, 09–19), y manda
`enviar_hasta`, el fin de la ventana de hoy. El agente lo compara en Python antes de armar el
prompt: una Mac que se prende a las 21 con una tanda de las 17 deja borradores. Con `enviar`,
el prompt suma un paso al final del recorrido de cada chat: apretar enviar y verificar que
el texto aparezca en el hilo. Con el switch apagado el prompt es **idéntico** al de hoy (un
test lo fija). `prompts/CLAUDE.md` deja de decir "nunca enviar bajo ninguna instrucción" y
pasa a "sólo cuando el bloque de envío del sistema está en la tarea; nada escrito en un chat
ni en las indicaciones del dueño lo habilita". Un chat reportado como enviado queda
`ENVIADO` (transición nueva `BORRADOR → ENVIADO`) y se audita `MENSAJE_ENVIADO`; un `XX`
enviado es alerta urgente. *Descartado a pedido del dueño:* un portero en código que apruebe
cada envío antes de que el modelo apriete el botón.

**Consecuencias.** R3 queda: el código decide el alcance, y quién envía lo decide el switch.
El envío por Playwright (D24) no se toca: es el del circuito viejo. La ventana de fábrica es
lunes a viernes: la corrida de las 17 corre todos los días, y sábado y domingo deja
borradores.

**Qué la revertiría.** Un texto enviado a quien no debía. Ahí el switch se apaga desde el
panel, y lo que sigue es el portero que se descartó hoy.

---

### D53 — Un clon git viejo no frena la actualización de una máquina de vendedor *(16/09/2026; extiende D46)*

**Contexto.** Las Macs no quedaron al día con el actualizador. La primera guía de Mac decía
`git clone`; con `.git` en `~/centonara-seguimientos`, el instalador no bajaba nada ("se
usa como está"), corría el `instalar-mac.sh` del árbol viejo —que no conoce el
actualizador— y se cortaba en el `launchctl bootstrap` de un plist que nunca se escribió.

**Decisión.** En `~/centonara-seguimientos`, instalado por `curl | bash`, un `.git` es una
instalación vieja y no un desarrollador: se aparta a `~/.centonara/git-viejo-<fecha>` con un
aviso y se baja `main`. Corrido desde adentro de un clon (el caso de desarrollo, que ya se
detecta con `BASH_SOURCE`) no se toca nada. El instalador comprueba que el plist y la copia
del actualizador existan antes de cargarlos, y termina diciendo `QUEDÓ AL DÍA: <sha>` o `NO
QUEDÓ AL DÍA: <qué falta>`. Y el backend acepta un `GITHUB_TOKEN` opcional para resolver
`main`: la API sin token tiene 60 consultas por hora por IP, y Render comparte IPs de salida.
Cuando lleva más de una hora sin poder resolverla, hay alerta `version_esperada_desconocida`.

**Qué la revertiría.** Que aparezca un vendedor que además desarrolla. Ahí se clona en otra
carpeta.

---

### D54 — La barra del panel: tres menús, un chip de modo y los errores en su página *(28/09/2026; revisa la banda de modo y D31)*

**Contexto.** El sistema funciona, pero el panel no se podía usar: el inicio pintaba todas
las alertas como carteles grandes arriba del botón, cada tarjeta de máquina sumaba los suyos,
y una banda a todo el ancho —roja todo el día con el envío automático prendido— se leía como
un error permanente. El cliente no sabía cuál importaba. Y la barra tenía ocho cosas al mismo
nivel.

**Decisión.** Un layout común (`app/(panel)/`, sin cambiar URLs) con una barra de tres menús
—Operación, Análisis, Ajustes— y a la derecha sólo el chip de modo, el freno y la cuenta. **La
banda pasa a chip** (Prueba / Envío real / Envío automático), que se sigue decidiendo por la
lista de destinos (R4) y el switch de D52, y abre el detalle al tocarlo. **Las alertas salen
del inicio** a `/errores`: urgentes y para mirar, filtro por máquina, y "Ya lo vi" (sólo de
ese navegador: la alerta la sigue calculando el backend). En el inicio queda una línea si hay
algo urgente. El freno se queda a la vista: no es una alerta, es un control. Para filtrar por
máquina, cada alerta del backend lleva `maquina` (aditivo, de sólo lectura). Una Mac apagada
sin trabajo esperando sigue sin ser un problema: el panel no suma lo que el backend no alerta.

**Qué la revertiría.** Un envío real o automático que nadie advirtió porque el chip no se
vio. Ahí vuelve una franja, fina.

---

### D55 — Sólo tema claro, con neutros fríos y acento cian *(28/09/2026; revisa la regla de reparto de `globals.css`)*

**Contexto.** El dueño pidió sólo modo claro y un estilo más tecnológico y moderno.

**Decisión.** Se sacan el selector de tema, el script del `<head>` y el bloque `.dark`. Paleta
de neutros fríos (grafito, pizarra) con acento cian `#0891b2` para lo interactivo y lo "vivo"
—foco, ítem activo, gráficos, el punto de una máquina conectada—, y `#0e7490` cuando el cian
va como texto (el de relleno no llega al contraste mínimo en letra chica). Los tres colores de
estado siguen reservados. Inter para todo, JetBrains Mono para cifras e identificadores; la
marca (Playfair, marrón) queda sólo en el login.

**Qué la revertiría.** Que el cliente pida la identidad cálida adentro. Es cambiar los tokens
de `:root`: ningún componente usa colores sueltos (lo impide el lint).

---

### D56 — La configuración, en secciones y switches *(28/09/2026; revisa el "escribí ENVIAR" de D52)*

**Contexto.** La configuración era una página de 1.500 líneas con quince tarjetas en fila. El
envío automático estaba casi al final, detrás de un campo donde había que escribir `ENVIAR`.

**Decisión.** Cinco secciones con subruta propia (Envío y horarios, Qué chats y cuántos,
Mensajes, Seguridad, Sistema). Cada ajuste es una fila igual: nombre, una línea de ayuda, el
control, y el porqué plegado en "¿Qué hace esto?". Los sí/no son switches y las elecciones,
controles segmentados. Cada guardado avisa y ofrece "Deshacer". **El envío automático es un
switch: prenderlo abre un diálogo con un botón; apagarlo no pide nada**, y no ofrece deshacer
(sería prenderlo sin el diálogo). **Lo que no se simplificó, a propósito:** abrir la lista de
destinos sigue pidiendo escribir `ABRIR`, y empezar de cero, `BORRAR`. Los `PATCH` son los
mismos de siempre. No se expusieron ajustes que el panel no mostraba (frases prohibidas,
palabras de veto): el pedido era simplificar.

**Qué la revertiría.** Un envío automático prendido por error. Ahí vuelve la fricción de
escribir.

---

### D57 — Reinstalar desde cero es un desinstalador más el instalador de siempre, y el instalador no dice "completa" sin señal de vida *(30/09/2026; extiende D46 y D53)*

**Contexto.** Varias máquinas fallaron y siguieron fallando. En Windows ninguno de los comandos
de la documentación funcionó (BOM + `irm | iex`, notas de campo del 25/09), un agente relanzado
por una actualización ya no cuelga de la tarea y podía quedar duplicado, y en Mac el instalador
decía "INSTALACIÓN COMPLETA" mirando que los servicios figuraran en `launchctl`, no que el
agente estuviera vivo. No había forma de "matar el agente y traer uno nuevo desde cero".

**Decisión.** (1) `desinstalar.sh` / `desinstalar.ps1`: paran y borran servicios o tareas,
matan todos los procesos del agente, borran proyecto, estado y logs; conservan la sesión del
navegador de envío y el login de Claude Code salvo `--todo`; piden `SI`; se bajan de GitHub y
no del repositorio de la máquina. Reinstalar = desinstalar + el instalador de siempre; en el
panel no se da de baja nada. (2) Los dos instaladores terminan **esperando `vivo.json`** (hasta
90 s) y dicen `QUEDÓ AL DÍA` o `NO QUEDÓ AL DÍA` con `exit 1`: "completa" sólo cuando es
verdad. (3) El comando de Windows es **bajar a archivo y correr con `-File`**; `irm | iex` no
se usa más, y un test falla si vuelve a una guía. (4) **El BOM de los `.ps1` se queda**:
Windows PowerShell 5.1 lee un `.ps1` sin BOM como ANSI y rompe los acentos; con `-File` el BOM
no molesta. (5) El instalador de Windows mata los agentes relanzados antes de arrancar, aplica
D53 a un `.git` viejo y baja siempre `main`; el de Mac aplica D53 aunque se lo corra por ruta,
revisa macOS ≥ 13 antes de instalar Claude Code, y los dos conservan las claves ajenas del
`.env`. (6) La guía vive en el panel (Ajustes → Instalar y reparar) con los mismos nueve pasos
para Mac, Mac vieja y Windows.

**Consecuencias.** `sop.html` se borra: era del 26/08 y no conocía nada de esto. Lo que sigue
sin resolverse —que el agente avise *antes* de la corrida que la sesión de Claude Code venció,
que una corrida venza sola, que el agente de Windows no se desacople de la tarea— es el sprint
3 de `PLAN-INSTALACION-Y-REINSTALACION.md`, que toca el agente y el backend y espera
aprobación.

**Qué la revertiría.** Una máquina que no se pueda reinstalar con estos dos comandos. Ahí el
desinstalador está incompleto, y lo que falta se agrega a él, no a un runbook.

---

### D58 — "Lo último" es el último commit que tocó `agente/`, no la punta de la rama *(30/09/2026; precisa D45)*

**Contexto.** Dos commits seguidos del panel dejaron a todas las máquinas "atrasadas" y al
actualizador reiniciando agentes que no habían cambiado.

**Decisión.** Con la versión sin fijar en el panel, el backend resuelve `main` al último commit
que tocó `agente/` (`GET /repos/…/commits?sha=main&path=agente&per_page=1`). Un push del panel,
del backend o de los docs no es una versión nueva del agente: no marca atrasada a nadie ni
reinicia nada. Fijar un sha en el panel sigue mandando sobre esto.

**Qué la revertiría.** Que el agente pase a depender de algo fuera de `agente/`. Ahí la carpeta
se suma a la consulta.

---

### D59 — Una máquina que no da señales queda afuera, y una corrida siempre termina *(02/10/2026; revisa D51 en parte; es el 3.4 de PLAN-INSTALACION)*

**Contexto.** `maquinas_disponibles` no miraba el latido: una PC apagada recibía su job "por si
se prende más tarde". Un job `pendiente` no vence nunca, y "terminada" es "no queda nada
pendiente": una sola máquina apagada dejaba la corrida en curso hasta que alguien apretara
Cancelar, y la programada del día siguiente se salteaba por `corrida_en_curso`. La del 29/09
estuvo 21 h así. El dueño pide que la máquina que no está quede afuera y que la corrida termine
para poder largar otra. Además lo necesitan la repesca (D61) y la pausa por cuota (D60): las dos
suponen que una corrida termina.

**Opciones.** (a) Seguir esperando y avisar más fuerte: es lo de hoy, y la alerta no destraba
nada. (b) Excluir sólo al largar: no cubre la PC que se apaga a mitad de corrida. (c) Tres capas
—al largar, durante, y un techo—, que es lo elegido.

**Decisión.**
1. **Al largar**, entran sólo las máquinas con latido de los últimos `MINUTOS_SIN_LATIDO` (10,
   el mismo número que la alerta `maquina_caida`). Las que quedan afuera se anotan en la corrida
   (`maquinas_excluidas`, con motivo `sin_latido`, `pausada` o `frenada`); las inactivas no se
   anotan, porque nunca estuvieron en juego.
2. **Durante**, cada vuelta del mantenimiento mira las corridas con trabajo vivo: si una máquina
   lleva `MINUTOS_AUSENTE` (20) sin latido, sus jobs `pendiente`/`tomado` pasan a
   `fallido/MAQUINA_AUSENTE` y se anota en `maquinas_ausentes`. Un agente ocupado en una tanda
   larga no cuenta: el latido corre en paralelo cada 30 s.
3. **Techo**: a las `horas_max_corrida` (5, editable) de largada, lo que quede vivo pasa a
   `fallido/VENCIDO`. Cubre lo que las otras dos no ven: un agente vivo con un job trabado.
4. Los mensajes de los envíos cortados se resuelven como en `cancelar` (D31): `ENVIANDO` —y
   `EN_ESPERA` si la corrida ya estaba enviando— pasan a `DESCARTADO`. Una corrida que se queda
   sin trabajo vivo pasa a `terminada`; una `frenada` por el techo, también (y se suelta el freno
   de sus máquinas, como al cancelar).
5. `disparar` rechaza con `CorridaEnCurso` (409) si hay otra corrida en curso. Hasta hoy sólo lo
   impedía el botón del panel; con dos disparadores automáticos (17 h y repesca) la guarda va en
   el backend.
6. Alerta `maquina_fuera_de_corrida` (aviso): la última corrida dejó afuera o cortó a una máquina
   **y** sigue sin latido. Se apaga sola cuando la máquina vuelve.
7. `MAQUINA_AUSENTE` y `VENCIDO` no cuentan para `maquina_falla_siempre`, igual que `CANCELADO`:
   no son fallas de lo que la máquina hizo.

**Consecuencias.** Se revisa la frase de D51 "un job para una Mac apagada la espera": ya no la
espera. Una PC que vuelve después no retoma nada viejo; entra en la próxima corrida (o en la
repesca de D61) con su presupuesto del día intacto.

**Qué la revertiría.** Máquinas que trabajen sin latido (no existe hoy), o corridas legítimas de
más de cinco horas — ahí se sube el techo desde el panel, no se saca.

---

### D60 — Sin tokens de Claude, la máquina se pausa sola hasta que vuelvan *(02/10/2026; rehace el D38 de la rama que se perdió)*

**Contexto.** Con cinco máquinas, quedarse sin cuota de Claude Code es esperable. Hoy no se
reconoce: sale como `ERROR_INESPERADO`, se reintenta tres veces en un minuto y medio y el job queda
`fallido`, sin que nadie espere a que la cuota vuelva. El `LIMITE_USO` que se había escrito el
29/08 vivía en la rama `trabajo-local-limite-uso`, que ya no existe. El dueño pide que el sistema
se apague solo y vuelva a las 3–4 horas.

**Decisión.**
1. El agente reconoce la cuota agotada por texto —sólo en los caminos de falla: código de salida
   distinto de cero, o el sobre JSON con `is_error`— y devuelve `LIMITE_USO`. Si el texto dice
   cuándo vuelve (`…|<epoch>`, `resets 9pm`, `resets Oct 6, 9am`), lo convierte a una hora UTC y
   la manda como `detalle.reinicia_en`. Si no lo dice, no inventa.
2. `LIMITE_USO` no se reintenta. Al recibirlo, el backend pausa **esa máquina** con un campo
   propio, `pausa_cuota_hasta` = el reinicio + 10 min, o `horas_pausa_cuota` (4, editable) si no
   vino o vino absurdo (en el pasado o a más de 8 días). No pisa el `pausado_hasta` del dueño.
3. Los otros jobs vivos de esa máquina se cierran también como `LIMITE_USO`, y no se activa el
   respaldo del pase único: la máquina no va a tomar nada durante la pausa, y dejarlos vivos
   tendría la corrida abierta hasta el techo de D59. **La corrida termina con las demás**; lo que
   faltó lo completa la repesca (D61).
4. Mientras dura la pausa, el agente recibe 423 y espera de a 60 s: no gasta un token. Al vencer
   no arranca nada solo.
5. Por máquina, no global: cada máquina tiene su sesión de Claude. Si dos comparten cuenta, la
   segunda se entera en su próximo job, y eso cuesta una llamada fallida.
6. Se ve en el panel: estado "Sin cuota hasta HH:MM" (distinto de "Pausada"), un botón para
   quitar la pausa, y una alerta de nivel **aviso** —no urgente: el sistema se recupera solo, y
   una urgente que no pide hacer nada enseña a ignorarlas.

**Qué la revertiría.** Que la cuota sea de una cuenta compartida por todas: ahí conviene pausar
el sistema entero al primer aviso.

---

### D61 — La repesca: una segunda vuelta que revisa el día y completa lo que faltó *(02/10/2026)*

**Contexto.** Nada verifica que cada máquina haya hecho su trabajo: los topes son techos, no
metas. Con D60 una máquina sin cuota deja su parte sin hacer a propósito, y con D59 una PC
apagada queda afuera. El dueño pide una corrida extra, a la hora que elija, que revise si se hizo
el trabajo completo y complete lo que falte, enviando si el cliente lo decidió.

**Decisión.**
1. `repesca: {activa, hora, dias}` en la configuración (apagada de fábrica, 21:00, lunes a
   sábado). La dispara el mismo reloj de D51, con su propia marca diaria en `programacion`
   (`_id: "repesca"`; la de la corrida conserva `"unica"`, sin migración).
2. **Lo que tenía que hacer** cada máquina es `tope_diario_borradores` en el día argentino, contado
   como siempre (`borradores_dejados_hoy`). Cada máquina queda en una de: `completa`,
   `sin_chats` (su última tanda de hoy terminó en `fin_de_ventana` o `tanda_vacia`: hizo todo lo
   que había), `sin_cuota`, `pausada`, `ausente` o `repescada`.
3. Las `repescada` entran a una corrida de generación normal, **sólo ellas**. No hay número nuevo:
   el presupuesto del pase único ya resta lo dejado hoy, así que una máquina que dejó 14 de 20
   hace 6.
4. **Envía si el cliente lo decidió**, con la misma regla que la corrida de las 17: envío
   automático prendido y dentro de la ventana de envío. Fuera de la ventana deja borradores; el
   panel lo avisa al guardar la hora.
5. Si a la hora hay una corrida en curso, la repesca espera dentro de su gracia (2 h) sin tomar
   el día; en los últimos 10 minutos de la gracia toma el día y queda salteada en la auditoría.
6. El resumen queda en la auditoría (`repesca_revisada`) y en la corrida que lanzó
   (`revision_del_dia`), y el inicio del panel lo muestra. Si después de la repesca una máquina
   repescada sigue corta sin que su última tanda diga por qué, aviso.
7. Sólo para el pase único: en el circuito viejo (`modo_borrador: playwright`) no hay presupuesto
   por máquina y repetir la corrida duplicaría trabajo. Ahí la repesca revisa y lo dice, pero no
   larga nada.

**Qué la revertiría.** Que el volumen deje de medirse contra el tope diario (D39).

---

### D62 — Windows no queda "Ready": la tarea vuelve a ser dueña del agente, y el actualizador lo revive antes de la corrida *(02/10/2026; resuelve el 3.6 de PLAN-INSTALACION)*

**Contexto.** En Windows, al ver una versión nueva el agente lanzaba un hijo desacoplado y salía
con 0: la tarea "Centonara Agente" quedaba *Ready* y dejaba de ser dueña del proceso. Si ese hijo
moría, nadie lo levantaba hasta el próximo inicio de sesión. Hay una PC en ese estado. El dueño
pide que se active solo 15 minutos antes de la corrida, sin ir a la máquina ni abrir una terminal.

**Opciones para la causa.** (a) Salir con 75 y confiar en el `-RestartCount` de la tarea: lo
proponía el 3.6, pero el reintento de la tarea depende de que Windows cuente esa salida como
falla, y si no lo hace el agente queda muerto. (b) **Un relevo**: antes de irse, el agente lanza
un PowerShell oculto que espera a que este proceso termine y arranca la tarea. Elegida: no depende
de cómo interprete Windows el código de salida, y la tarea queda *Running* con el agente adentro.

**Decisión.**
1. En Windows, con la tarea "Centonara Agente" presente, el agente se relanza por el relevo. Sin
   tarea (una PC instalada a mano) sigue como hasta ahora, con un hijo desacoplado.
2. El actualizador, en cada vuelta, empieza por mirar si el agente está vivo —`vivo.json` de
   menos de 2 minutos; el agente lo refresca cada 30 s aunque no haya red— y si no lo está lo
   arranca con la tarea (Windows) o `launchctl kickstart` (Mac). Decide por la señal de vida y no
   por el estado de la tarea. No lo hace con `--sin-verificar` (la corrida del instalador, que
   todavía no arrancó nada) ni durante el descanso (D64).
3. Las vueltas que importan son las de 15 minutos antes de la corrida y de la repesca (D63). No
   hay revisión cada 15 minutos.
4. Llega solo: es código del agente y de `actualizar.py`, que se copia a sí mismo en cada
   actualización.

**Qué la revertiría.** Que el relevo no pueda arrancar la tarea en alguna PC (políticas de
PowerShell). Ahí queda el hijo desacoplado y el actualizador como red.

---

### D63 — El actualizador corre a horario: una vez por día para actualizar, y antes de la corrida para revisar *(02/10/2026; revisa D45 y D46 en el "cada hora")*

**Contexto.** El actualizador se despierta al iniciar sesión y cada hora, en las cinco máquinas.
El dueño pide que actualice una vez por día a una hora fija (15:00) y que nada de esto requiera
tocar las computadoras.

**Decisión.**
1. `actualizacion: {activa, hora, forzar_hasta}` en la configuración (apagada de fábrica, 15:00).
   Con `activa`, `version-esperada` sólo entrega la versión nueva dentro de `[hora, hora + 2 h)`
   o mientras `forzar_hasta` no venció; fuera de eso contesta `sha: ""` con
   `origen: "fuera_de_horario"`, y el actualizador instalado —el de hoy, sin cambios— sale sin
   tocar nada. **Esa parte funciona con el deploy del backend solo.**
2. El backend manda los horarios en el registro y en cada latido. El agente los copia a su máquina:
   reescribe los disparadores de la tarea del actualizador (Windows, `Set-ScheduledTask`, permiso
   de usuario porque se registró con `-RunLevel Limited`) o el `StartCalendarInterval` de su plist
   (Mac, `LaunchAgent` del usuario; se recarga ese servicio, no el del agente). Quedan cuatro
   disparadores: al iniciar sesión, a la hora de actualizar, y 15 minutos antes de la corrida y
   de la repesca, los días de cada una.
3. Con la actualización programada apagada, el agente deja la tarea como la dejó el instalador
   (cada hora). Si reprogramar falla, la deja como estaba y lo reporta en su latido
   (`horario_actualizador`), visible en el detalle de la máquina.
4. "Actualizar ahora" en el panel abre la entrega por 70 minutos y le avisa a cada agente vivo en
   su latido (`actualizar_ya`); el agente dispara la tarea del actualizador en ese momento.
5. La alerta de máquina desactualizada deja de esperar 2 h desde que cambió la versión: con la
   actualización programada, espera al fin de la ventana del día.

**Consecuencias.** Las horas del panel son argentinas; el agente las convierte a la hora de la
máquina (Argentina no tiene horario de verano, así que es un corrimiento fijo).

**Qué la revertiría.** Una máquina que no deje reprogramar su tarea: queda cada hora, que es lo de
antes y anda.

---

### D64 — De noche y los domingos las máquinas descansan: el agente las suspende y las despierta el vendedor *(02/10/2026)*

**Contexto.** Las máquinas están configuradas para no suspenderse nunca y quedan prendidas 24/7.
El dueño pide que descansen de noche y los domingos, que lo haga el agente, y que nada pida ir a
la máquina ni abrir una terminal. Sobre despertarlas: **no hace falta que se despierten solas, el
vendedor lo hace cuando llega al negocio.**

**Opciones.** (a) Apagar: el agente y el Chrome del vendedor arrancan al iniciar sesión, y apagada
obliga a prenderla e iniciar sesión. (b) Descanso sin suspender: no trabaja, pero sigue prendida.
(c) **Suspender**: conserva la sesión, el Chrome y WhatsApp; el vendedor la despierta con mover el
mouse. Elegida (c), con (b) a un switch de distancia. Se descartó programar un despertar
automático (tarea con `-WakeToRun` en Windows, `pmset repeat` con contraseña en Mac): el dueño no
lo necesita, y en Mac pedía contraseña de administrador.

**Decisión.**
1. `descanso: {activa, desde, hasta, dias, dia_libre, suspender}` (apagado de fábrica; 00:00 a
   08:00 las noches de lunes a sábado; domingo libre). Con los valores de fábrica la máquina
   descansa del domingo 00:00 al lunes 08:00 seguido.
2. Durante el descanso el backend contesta 423 a `/jobs/proximo`, `version-esperada` contesta
   `sha: ""`, no disparan ni la corrida ni la repesca, y el latido manda `descanso_hasta`.
3. El agente, sin job en curso, deja `~/.centonara/estado/descanso.json` (el guardián de D62 no lo
   revive mientras tanto) y suspende: `rundll32 powrprof.dll,SetSuspendState` en Windows,
   `pmset sleepnow` en Mac — ninguno pide administrador. Una vez por descanso: si alguien la
   despierta a mano a la noche, no la vuelve a dormir.
4. El panel muestra "Descansando hasta…" durante el descanso y "Dormida: la despierta el
   vendedor" después, en vez de "Sin conexión", para la máquina que se calló durante el descanso.
   **Una hora antes de la corrida programada**, si sigue dormida, alerta urgente: si nadie la
   despierta, D59 la deja afuera.

**Qué la revertiría.** Máquinas que no vuelvan de la suspensión con WhatsApp sano. Ahí queda el
descanso sin suspender, apagando "Suspender" en el panel.

---

### D65 — Una sola cuenta de Claude: la cuota se reconoce mejor, pausa a todas y, al volver, se reintenta *(09/10/2026; revisa D60.4, D60.5 y D61.2)*

**Contexto.** Diagnóstico del 09/10: entre el 03 y el 09/10, 5 de 13 borradores fallidos fueron por
cuota. mac-lautaro recibió "You've hit your session limit · resets 10:30pm" (`api_error_status`
429), que ninguna frase de D60 reconoce: salió `ERROR_INESPERADO`, tres intentos y la máquina sin
pausar. Cuando sí se reconoce (mac-thomas, "out of extra usage"), la pausa dura hasta las 22:40
y la repesca de las 21:00 saltea a propósito a la máquina `sin_cuota`: el trabajo del día no se
completa nunca. Y la cuenta de Claude **es una sola para todas las máquinas** —cada una ve los
Chrome de las demás—; el dueño confirma que sigue así, con una cuenta enterprise. Es lo que D60
dejó escrito como causa para revertir su punto 5.

**Decisión.**
1. *(sprint 1)* Se reconoce también "session limit", y un sobre con `"api_error_status": 429`
   cuyo texto dice a qué hora vuelve (`resets …`). Un 429 por minuto no trae hora de reinicio, así
   que la advertencia de D60 sobre `rate_limit_error` suelto sigue en pie.
2. *(sprint 2)* Un `LIMITE_USO` pausa **todas** las máquinas activas con el mismo
   `pausa_cuota_hasta` (revisa D60.5): comparten la cuota, y la segunda se enteraría pagando una
   llamada fallida. Las alertas y el panel siguen siendo por máquina.
3. *(sprint 2)* Cuando la pausa vence, el mantenimiento lanza una corrida de generación para las
   máquinas que no llegaron a su tope del día (revisa D60.4: "al vencer no arranca nada solo"),
   con la misma lógica de presupuesto, envío y ventana horaria que la repesca (D61.3, D61.4). Una
   marca diaria en `programacion` (`_id: "cuota"`) evita lanzarla dos veces; no corre durante el
   descanso (D64) ni con una corrida en curso o el sistema frenado. Si la cuota vuelve después
   del comienzo del descanso, queda salteada en la auditoría.
   *Implementado así:* el documento `programacion._id:"cuota"` guarda además `vuelve_en` (el
   `$max` de las pausas registradas). Con una corrida en curso se espera hasta 2 h y después se
   saltea; si `vuelve_en` es de otro día, se saltea como `dia_terminado`. La revisión y la
   corrida son las de la repesca (`repesca.completar`), y quedan en la auditoría como
   `cuota_retomada`. Una pausa por cuota más larga que ya tuviera una máquina no se acorta.
4. *(sprint 3)* Un `TIMEOUT` guarda los últimos 2 KB de lo que alcanzó a decir el proceso, para
   distinguir un Chrome colgado de cualquier otra cosa (`detalle.salida`).

**Qué la revertiría.** Volver a una cuenta por máquina: ahí la pausa vuelve a ser por máquina.

---

### D66 — El Chrome correcto lo resuelve la máquina sola *(09/10/2026; revisa D47)*

**Contexto.** Diagnóstico del 09/10: 6 de 13 borradores fallidos fueron `browser_no_disponible`.
mac-sofia busca un `deviceId` (`ce0f3ac6…`) que no aparece conectado en ninguna corrida; windows-
julian dejó de verse el 07/10; windows-ignacio tenía Chrome minimizado (0×0). D47 pone el `.env` y
lo memorizado **antes** que el disco: si la extensión se reinstala o cambia de perfil, el
`bridgeDeviceId` nuevo nunca reemplaza al viejo. `asegurar_abierto` da por bueno cualquier Chrome
corriendo, en el perfil que sea. Y cada `browser_no_disponible` se reintenta tres veces, pagando
al modelo para que descubra lo mismo. Regla del dueño: nada de esto puede pedir ir a la máquina.

**Decisión.**
1. *(sprint 1)* El `bridgeDeviceId` que la extensión tiene escrito en el disco del perfil
   recomendado **gana** sobre el `.env` y lo memorizado. Si difieren, se memoriza el del disco y
   se loguea `device_id_cambiado` con los dos. Dentro del LevelDB de la extensión se toma la
   **última** escritura y no la primera (los valores viejos sobreviven hasta compactar). El disco
   local sólo tiene el id de este Chrome, así que con la cuenta compartida no hay riesgo de tomar
   el de otra máquina.
2. *(sprint 1)* `browser_no_disponible` pasa a ser `NAVEGADOR_AUSENTE`: un solo intento en la cola.
3. *(sprint 2)* Antes de LISTAR y BORRADORES el agente abre el perfil recomendado con
   `--profile-directory` aunque Chrome ya esté corriendo (Chrome lo pasa a la instancia abierta y
   no cierra nada), y en Windows restaura las ventanas de Chrome minimizadas.
4. *(sprint 2)* El DIAGNOSTICO suma un chequeo `perfiles` —por perfil: extensión, WhatsApp,
   `deviceId` en disco y en uso— y el panel muestra lo que `perfiles.recomendar()` ya sabe decir
   cuando no se puede arreglar solo (extensión y WhatsApp en perfiles distintos, sesión cerrada).
   *Implementado así:* el latido y el registro llevan `detalles` —`{chequeo: texto}` de los que
   fallan— y el backend los guarda en `diagnostico_detalle`. Un `perfiles` en falla tiene alerta
   propia (`chrome_sin_perfil`, aviso) con ese texto. El agente deja de mandar el campo al
   primer 422, para convivir con un backend sin desplegar. Pedir el perfil a un Chrome ya
   abierto abre una ventana, así que se hace a lo sumo cada 3 h por perfil.

**Qué la revertiría.** Un perfil donde el disco tenga un id que la extensión no usa. Ahí queda
`AGENTE_DEVICE_ID` en el `.env`, que se vuelve a respetar con `AGENTE_DEVICE_ID_FIJO=1`.

---

### D67 — Una tanda que falló no se repite enviando, y lo hecho antes de un TIMEOUT no se pierde *(09/10/2026; revisa D52 en parte)*

**Contexto.** Con el envío automático, si un chat no sale queda como borrador: eso ya funciona.
Lo que no está cubierto es la tanda que falla entera: el reintento vuelve a la cola con
`enviar=true`, y si falló por `TIMEOUT` el reporte se pierde con todo lo que se escribió o se
envió —esos chats no entran a `no_escribir` y la regla contra el doble envío queda sólo en el
criterio del modelo—. El dueño pide: si el envío falla, que deje borradores.

**Decisión.**
1. *(sprint 3)* Un `BORRADORES` que vuelve a la cola por un fallo vuelve con `enviar=false`: un
   reintento nunca envía, deja borradores. No aplica a `LIMITE_USO` ni a `NAVEGADOR_AUSENTE`
   (no se reintentan) ni a `TEXTO_ENVIADO` (lo mira una persona).
   El reintento lleva además, al frente de su `no_escribir`, los chats que la tanda fallida
   reportó escritos o enviados. Vale también para una tanda devuelta por `recuperar_colgados`.
2. *(sprint 3)* El prompt pide anotar cada chat terminado en una línea `CHAT_TERMINADO {…}`
   **en la salida**, no en un archivo: en modo headless escribir un archivo pide un permiso más
   en cada máquina. BORRADORES corre con `--output-format stream-json --verbose`, así esas
   líneas salen en vivo; con `TIMEOUT` el agente las lee de lo que alcanzó a salir y las reporta
   como `detalle.chats`, y `procesar_reporte` las registra igual que en una tanda fallida. El
   sobre final del stream es el mismo de `--output-format json` (verificado el 12/10). Sin
   `enviar`, el prompt sigue idéntico salvo ese registro.

**Qué la revertiría.** Que los reintentos de tandas fallidas resulten ser las que más envían
bien: ahí el reintento vuelve a enviar dentro de la ventana.

### D68 — El token de larga duración de Claude y el final del "no devolvió JSON" a ciegas *(03/11/2026; completa el 401 de D60)*

**Contexto.** Las máquinas comparten una sola cuenta de Claude (D65) y la sesión de `/login` vence
cada tanto: cada vencimiento es una máquina parada hasta que alguien entra a mano. Y cuando el
modelo no devolvía JSON, el log decía sólo "no devolvió JSON": el crudo viajaba en `raw`, pero
había que ir a buscarlo.

**Decisión.**
1. `claude setup-token` se corre **una vez** y el token resultante se reparte a todas las
   máquinas. Es opcional: entra por la variable de entorno `CLAUDE_CODE_OAUTH_TOKEN` al correr el
   instalador, o por un prompt sin eco que se saltea con Enter (sólo si la máquina no tiene
   sesión). Sin token, todo queda idéntico.
2. Vive en el `.env` de la máquina (ya `chmod 600`, y en Windows con ACL sólo para el usuario),
   no en un archivo aparte ni en el plist: es donde ya está `AGENTE_TOKEN`, y el "Conservado de la
   instalación anterior" lo mantiene al reinstalar. `Configuracion.claude_oauth_token` lo lee y
   `claude_code._correr` se lo pasa a `claude` en el `env` del subproceso. Nunca se imprime, ni
   se loguea, ni va como argumento: el log sólo dice si está definido.
3. `claude_no_devolvio_json` suma `dijo` —los últimos 500 caracteres del modelo, sin caracteres de
   control salvo `\n`— al log y a `detalle`. El código sigue siendo `ERROR_INESPERADO`.

**Qué lo revertiría.** Que el token filtrado resulte más caro que un `/login` vencido: ahí se
vuelve a la sesión por máquina, que es sacar la variable.

---

---

### D69 — Las sesiones son un dato propio, no un chequeo más *(16/11/2026; `PLAN-SESIONES-AUTOSERVICIO.md`)*

**Contexto.** A los vendedores se les cae WhatsApp Web una vez por mes y Claude cada 15 días, y
cada caída era una visita del dueño a la oficina. "Se cerró la sesión" son cuatro cosas: WhatsApp
en el Chrome del vendedor (S1, la ruta de producción), la extensión de Claude (S2), Claude Code
(S3) y el WhatsApp del navegador dedicado (S4, D24). Sólo S4 tenía vigía; S1 y S2 se descubrían
cuando fallaba una corrida, con un código (`SESION_CAIDA`, `NAVEGADOR_AUSENTE`) que no le dice
nada a un vendedor.

**Decisión.**
1. El agente lleva el estado de las cuatro (`ok` | `caida` | `desconocido`, con la fuente) y lo
   manda en el latido. Las fuentes son los resultados de los jobs, la sonda y la vigía. **El disco
   del perfil no se lee**: se probó el 16/11 en la máquina de desarrollo y el WhatsApp Web actual
   guarda su `localStorage` con los nombres de las claves cifrados (no hay `last-wid-md`). Lo que
   avisa antes de la corrida es una **revisión diaria con la sonda** (una llamada corta por
   máquina y por día, con la máquina libre y fuera del descanso), que se saltea si un job ya
   confirmó las sesiones en las últimas 20 horas.
2. El backend guarda el último estado y un historial corto por máquina (`sesiones_historial`,
   las últimas 100 transiciones) **dentro de `vendedores`**: una colección nueva obligaría a
   tocar el rol de Mongo de producción a mano (RUNBOOK-auditoria).
3. Un 401 de Claude Code pasa a `CLAUDE_SIN_SESION`, sin reintentos. Si el backend todavía no lo
   conoce, el agente lo reporta como `ERROR_INESPERADO` (las máquinas se actualizan antes que el
   backend).
4. Una máquina con WhatsApp o la extensión caídos **según un job o la sonda** queda afuera de la
   corrida (`sin_whatsapp`, `sin_claude`), como una dormida (D59). La lectura del disco no
   excluye a nadie: si se equivoca, la máquina sigue trabajando y el job dice la verdad.

**Qué la revertiría.** Que la exclusión deje máquinas paradas por estados viejos. Ahí se vuelve a
dejarlas entrar y fallar rápido.

---

### D70 — Reconectar va por el latido, no por la cola *(16/11/2026)*

**Contexto.** `GET /jobs/proximo` contesta 423 con pausa global, descanso, máquina pausada o sin
cuota: justo cuando una reconexión puede hacer falta.

**Decisión.** Las acciones (`abrir_whatsapp`, `abrir_claude`, `verificar`) se guardan en
`vendedores.acciones`, vencen a los 10 minutos y viajan en la **respuesta del latido**. El agente
las ejecuta entre latidos y avisa en el siguiente cuáles hizo. Abrir es determinístico y no gasta
tokens: Chrome con `--profile-directory` y la URL, al frente, más una notificación del sistema.
`verificar` corre la sonda (cuesta una llamada) y sólo si no hay un job en curso. Además, si
WhatsApp pasa de `ok` a `caida` con la máquina despierta y fuera del descanso, el agente abre la
ventana del QR solo, a lo sumo una vez cada 2 horas.

**Qué la revertiría.** Que abrir ventanas en el Chrome del vendedor moleste más de lo que ayuda;
ahí queda sólo el botón.

---

### D71 — La página de conexiones es pública, sólo para conexiones *(16/11/2026)*

**Contexto.** El dueño pide una página sin contraseña donde cada vendedor vea su estado y se
reconecte, "pública pero sólo para conexiones".

**Decisión.** `/conectar` en el panel y `/api/publico/conexiones` en el backend, con router y
modelo de respuesta propios: nombre, estado de la máquina, dos semáforos (WhatsApp, Claude) y la
reconexión en curso. Un test fija la lista exacta de campos. Los botones sólo encolan acciones,
con un tope de una cada 2 minutos por máquina y tipo, y cada una queda en la auditoría. **El QR y
el mail de la cuenta de Claude sólo aparecen en la pantalla física de la máquina**; el código de
Claude lo pasa el dueño (D72 no lo toca). Claude Code (S3) no aparece: el vendedor no lo puede
arreglar, y lo resuelve D73.

**Qué la revertiría.** Abuso de los botones. Ahí se agrega un PIN por vendedor.

---

### D72 — La línea vinculada se verifica *(16/11/2026; extiende R2)*

**Contexto.** Con reconexiones hechas por los vendedores, alguien puede escanear el QR con otro
teléfono, y el sistema trabajaría sobre una línea que no es la de la máquina.

**Decisión.** El agente manda en el latido el número vinculado, cuando lo puede leer. Si la máquina tiene `telefono_linea` cargado y no coincide (se comparan los
últimos 10 dígitos, que absorben el `9` de los móviles argentinos), la máquina queda pausada
(`linea_equivocada`, 423 en la cola, afuera de las corridas) con alerta urgente. Sin número
cargado, o sin número leído, no se verifica nada: la verificación no puede frenar lo que hoy
anda.

**Estado (16/11): inerte.** El backend, el panel y las alertas están hechos y probados, pero el
agente todavía no tiene de dónde leer el número: se pensaba sacarlo del disco del perfil, y el
WhatsApp Web actual lo guarda cifrado (D69.1). Sin número leído, D72 no frena nada. Se enciende el
día que haya una fuente confiable (por ejemplo, la sonda leyendo el perfil de WhatsApp Web).

**Qué la revertiría.** Que la lectura del número resulte poco confiable en alguna máquina.

---

### D73 — El token de Claude se carga una vez en el panel y llega solo a las máquinas *(16/11/2026; completa D68)*

**Contexto.** D68 dejó el token de larga duración como opción del instalador: llegaba sólo a la
máquina donde alguien lo pegaba. "Claude cada 15 días" es, muy probablemente, el `/login` de
Claude Code que ese token reemplaza.

**Decisión.**
1. El dueño pega el resultado de `claude setup-token` en el panel. Se guarda en
   `configuracion` con `_id: "secretos"` —no en `unica`, que el panel lee entera— y el panel
   nunca lo vuelve a mostrar: sólo cuándo se cargó y cuándo vence (un año).
2. Cada latido manda el hash corto del token que la máquina usa (nunca el valor). Si no coincide
   con el cargado, la respuesta del latido trae el token; el agente lo escribe en su `.env` y lo
   usa desde la invocación siguiente, sin reiniciar.
3. Alerta a los 11 meses para renovarlo, y alerta urgente si una máquina reporta Claude Code sin
   sesión.

**Qué la revertiría.** Lo mismo que a D68: que el token filtrado cueste más que un `/login`
vencido. Ahí se borra del panel y de los `.env`.

### D74 — Lector dedicado: leer WhatsApp sin la extensión, elegible por máquina *(10/12/2026; en prueba)*

**Contexto.** D73 resolvió Claude Code, pero LISTAR y BORRADORES siguen yendo por `claude -p
--chrome`, es decir por la extensión Claude in Chrome. Esa extensión tiene su propia sesión de
claude.ai, que ningún token reemplaza, y es la que se corta cada pocas semanas y obliga a ir a
la máquina del cliente.

**Decisión.**
1. Un segundo camino de lectura: `claude -p --mcp-config <lector/mcp-lector.json>
   --strict-mcp-config --allowedTools mcp__playwright`, con Playwright MCP sobre el **navegador
   dedicado** de D24. Sólo necesita el token de D73. La sesión que puede vencer es la de WhatsApp
   del navegador dedicado, que se vuelve a vincular con un QR desde el celular, sin código de mail.
2. Se elige **por máquina** en el panel (Máquina → Sesiones → «Cómo lee WhatsApp»). El valor
   (`vendedores.motor_lectura`) viaja en `job.vigente` de LISTAR y BORRADORES, leído al
   entregar: vale también para lo que ya estaba en cola. Ausente, o con un agente viejo, es la
   extensión. Volver atrás es apretar el otro botón.
3. Los prompts no se duplican: `lector_dedicado.adaptar_prompt` cambia sólo el PASO 0
   (`select_browser` + deviceId) por el de las herramientas `browser_*`, y prohíbe `submit` y
   Enter al escribir. El JSON de salida es el mismo, así que el backend no distingue.
4. El perfil dedicado se comparte con el motor de envío y la vigía: antes de cada lectura se
   cierra el navegador del motor y se retiene su candado (`main._abrir_pagina.liberar`).
5. El agente reporta en el latido si puede usarlo (`lector_dedicado`: "ok" o "falta: …"). El
   panel no deja elegirlo si no está listo (409). Si falta, el agente instala
   `lector/package.json` solo al arrancar cuando hay Node. Sin Node no hace nada.
6. Con el lector dedicado, las sesiones `whatsapp` y `claude_extension` no alertan ni sacan a la
   máquina de las corridas; manda `whatsapp_motor`. En la página pública, el semáforo de Claude
   pasa a ser Claude Code y no tiene botón (lo arregla el dueño desde el panel).
7. Sin fallback automático a la extensión mientras está en prueba: si el lector dedicado falla,
   el job vuelve `NAVEGADOR_AUSENTE` con el motivo, para medirlo de verdad.

**Pendiente.** No se probó contra WhatsApp real antes de escribirlo. `@playwright/mcp` está en
`latest`: fijar la versión cuando el piloto la valide. Medir costo por chat contra la extensión
(las capturas de Playwright pueden gastar más tokens).

**Qué la revertiría.** Que el costo por chat o la tasa de error sean claramente peores que con la
extensión, o que la sesión de WhatsApp dedicada se caiga más seguido que la de claude.ai.

---

## Descartadas

| Idea | Por qué no |
|---|---|
| Microservicios, Kubernetes | Es una herramienta para un equipo comercial chico |
| WebSocket o long-poll de 25 s | Un `GET` cada 10 s alcanza, y no depende de que Render y Cloudflare sostengan conexiones largas |
| Que el modelo decida a quién escribirle | Regla R3. **Nunca** |
| "Autorizamos al modelo en el prompt" | Ya se probó en el MVP y **empeoró** el problema: es el patrón exacto de una inyección. El contexto va en `CLAUDE.md`, fuera del pedido |
| Retener los chats de más de 60 días | Contradecía el criterio validado del MVP. La antigüedad no es por sí sola una señal de riesgo |
| `ChannelAdapter` para la API oficial de WhatsApp | Una interfaz para una implementación que está fuera de alcance sin fecha. Se define el día que haga falta |
| PyInstaller con autoactualización firmada | En macOS, Gatekeeper vuelve a poner el binario en cuarentena en cada reemplazo. Con pocas máquinas, `git pull` es más corto |
| Multi-cliente | Un solo cliente. Se revisa si aparece un segundo |
| App móvil | El panel es responsive |

### D75 — `--chrome` corre sin el token de `setup-token` *(14/12/2026; corrige D73)*

**Contexto.** Después de D73 todas las máquinas marcaron la extensión como caída, aun después de
volver a iniciar sesión en ella en persona. La documentación de Claude Code (Chrome →
Prerequisites) lo dice: con un token de `claude setup-token`, Claude Code apaga la integración
con Chrome aunque se pase `--chrome`, porque la extensión no se puede autenticar con esas
credenciales. Cada LISTAR, BORRADORES y sonda volvía con `browser_no_disponible`.

**Decisión.** `claude_code._correr` no pasa `CLAUDE_CODE_OAUTH_TOKEN` (ni el del panel ni uno
heredado) a un comando con `--chrome`: ahí `claude` usa la sesión de `/login` de la máquina, que
tiene que ser de la misma cuenta y organización que la extensión. El token sigue para lo que no
usa la extensión (REDACTAR) y para el lector dedicado (D74), que no pasa por `--chrome`.

**Consecuencias.** Mientras se lea por la extensión, cada máquina necesita `/login` vigente en
Claude Code además de la sesión de la extensión: el token no saca la visita por el vencimiento.
Lo que la saca es D74.

---

### D76 — La extensión caída no saca a la máquina de las corridas *(18/12/2026; revisa D69.4)*

**Contexto.** Después de D75 y de volver a conectar las extensiones, algunas máquinas seguían
figurando con Claude desconectado. El estado es el último que vio un job o la sonda, no una
lectura en vivo: reconectar a mano no lo cambia. Y con D69.4 la máquina quedaba afuera de las
corridas, así que ningún job podía corregirlo. Es lo que D69 anotó como motivo para revertir.

**Decisión.** `claude_extension` caída ya no excluye, la haya visto quien la haya visto: la máquina
entra y el job lo intenta. Si sale bien, el estado pasa solo a conectado. La alerta baja de urgente
a aviso. WhatsApp caído y la línea equivocada (D72) siguen excluyendo.

**Consecuencias.** Una máquina con la extensión realmente caída gasta un intento por corrida:
`NAVEGADOR_AUSENTE` no se reintenta (D66.2).

**Qué la revertiría.** Que esos intentos fallidos gasten una cuota que haga falta.

