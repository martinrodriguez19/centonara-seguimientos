#!/usr/bin/env bash
#
# Instala TODO el agente en la Mac de un vendedor, con un solo comando:
#
#   curl -fsSL https://raw.githubusercontent.com/martinrodriguez19/centonara-seguimientos/main/agente/instalador/instalar.sh | bash
#
# Es seguro correrlo las veces que haga falta: lo que ya está hecho lo saltea,
# y lo que falta lo dice en castellano. Cuando algo corta la instalación, la
# respuesta es siempre la misma: arreglar lo que dijo y volver a correr el
# mismo comando.
#
# Actualizar NO requiere volver a correr esto: el instalador deja un
# actualizador (agente/instalador/actualizar.py, D46) que corre solo al
# iniciar sesión y cada hora, y pone el agente en el commit que fija el panel.
# Volver a correr el instalador sigue sirviendo —arregla lo que falte— y
# termina llamando al mismo actualizador.
#
# Qué hace:
#   1. Instala las herramientas que falten (uv y Claude Code). Sin npm, sin
#      Node, sin Xcode: los instaladores nativos alcanzan.
#   2. Comprueba que Claude Code tenga una sesión iniciada
#   3. Baja el proyecto a ~/centonara-seguimientos, o lo actualiza
#   4. Averigua solo el perfil de Chrome, el deviceId y la ruta de claude
#   5. Escribe el .env — sólo pregunta el identificador y el token del panel,
#      y si ya estaban, no pregunta nada
#   6. Configura el arranque automático (delegando en instalar-mac.sh)
#   7. Arranca Chrome con el puerto y el agente
#   8. Ofrece vincular el navegador que escribe los mensajes
#   Y al final espera la señal de vida del agente: dice QUEDÓ AL DÍA con el
#   commit, o NO QUEDÓ AL DÍA con lo que falta. Sin señal de vida no dice
#   "completa" y sale con 1.
#
# Para dejar la Mac como si nunca se hubiera instalado (y reinstalar desde
# cero): desinstalar.sh, en esta misma carpeta.
#
# Qué NO hace, a propósito:
#   - No da el permiso de sitio de la extensión: es una puerta de
#     consentimiento y la abre una persona, en la extensión. El SOP dice cómo.
#   - No activa la máquina. Instalar no es activar: eso se decide en el panel.
#
# Todo el script vive adentro de una función que se llama al final. No es
# estilo: el paso 3 puede sobrescribir ESTE archivo mientras corre, y bash lee
# los scripts de a pedazos; con la función, ya está todo leído antes de empezar.

set -Eeuo pipefail

principal() {

[ "$(uname)" = "Darwin" ] || { echo "Este instalador es para macOS." >&2; exit 1; }

TARBALL="https://github.com/martinrodriguez19/centonara-seguimientos/archive/refs/heads/main.tar.gz"
REPO="$HOME/centonara-seguimientos"
BACKEND_POR_DEFECTO="https://backend-produccion-7yqr.onrender.com"

# uv y Claude Code se instalan ahí; que se encuentren aunque la terminal sea nueva.
export PATH="$HOME/.local/bin:$PATH"

# Si el script se está corriendo desde un repositorio ya clonado en otro lado
# (una máquina de desarrollo), se usa ese y no ~/centonara-seguimientos. Y se
# recuerda que es desarrollo: es la única situación en la que un `.git` en el
# repo se respeta (ver el paso 3).
#
# ⚠️ "En otro lado" es literal: si el archivo está en ~/centonara-seguimientos
# es la Mac de un vendedor corriéndolo por ruta (`bash ~/centonara-…/instalar.sh`,
# que es lo que el propio script recomienda cuando no se puede bajar), y NO es
# desarrollo. Antes se lo tomaba por desarrollo, se respetaba el `.git` viejo y
# el arreglo D53 no se aplicaba: la Mac terminaba en NO QUEDÓ AL DÍA.
DESARROLLO=no
if [ -f "${BASH_SOURCE[0]:-}" ]; then
  posible=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
  if [ -f "$posible/agente/instalador/instalar-mac.sh" ] && [ "$posible" != "$REPO" ]; then
    REPO="$posible"
    DESARROLLO=si
  fi
fi

titulo() { printf '\n\033[1m%s\033[0m\n' "$*"; }

# Leer del teclado aunque el script llegue por `curl | bash`: ahí stdin es el
# pipe del curl, y lo que escribe la persona está en /dev/tty.
if : </dev/tty >/dev/null 2>&1; then TECLADO=si; else TECLADO=no; fi
preguntar() {
  local respuesta
  printf '%s' "$1" >/dev/tty
  IFS= read -r respuesta </dev/tty
  printf '%s' "$respuesta"
}

# Igual que `preguntar`, pero sin repetir en pantalla lo que se escribe: es para
# el token de Claude, que no tiene que quedar a la vista ni en el historial.
preguntar_secreto() {
  local respuesta
  printf '%s' "$1" >/dev/tty
  IFS= read -rs respuesta </dev/tty
  printf '\n' >/dev/tty
  printf '%s' "$respuesta"
}

# ---------------------------------------------------------------------------
titulo "[1/8] Las herramientas"

if command -v uv >/dev/null 2>&1; then
  echo "  ok  uv"
else
  echo "  instalando uv..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
fi

if command -v claude >/dev/null 2>&1; then
  echo "  ok  claude"
else
  # Claude Code pide macOS 13. Con menos, su instalador aborta con "error 134"
  # y `set -e` cortaba esto sin decir por qué. Sólo se revisa cuando hay que
  # instalarlo: una Mac vieja que ya lo tiene (por el rodeo de Node 18 que
  # describe el panel en "macOS anterior a 13") sigue de largo.
  macos_mayor=$(sw_vers -productVersion 2>/dev/null | cut -d. -f1)
  if [ -n "$macos_mayor" ] && [ "$macos_mayor" -lt 13 ] 2>/dev/null; then
    echo "  Esta Mac tiene macOS $(sw_vers -productVersion), y Claude Code pide 13 o más." >&2
    echo "  No es una falla de este instalador: es el sistema." >&2
    echo >&2
    echo "  Qué hacer: en el panel, Instalar y reparar → «Mac con macOS anterior a 13»." >&2
    echo "  Son diez pasos que dejan Claude Code instalado; después se vuelve a correr" >&2
    echo "  este mismo comando y sigue de largo." >&2
    exit 1
  fi
  echo "  instalando Claude Code..."
  curl -fsSL https://claude.ai/install.sh | bash
fi
command -v claude >/dev/null 2>&1 || {
  echo "  Claude Code no quedó instalado. Cerrá esta Terminal, abrí una nueva" >&2
  echo "  y volvé a correr este instalador." >&2
  exit 1
}

# La ruta REAL, no el atajo: bajo launchd el PATH no es el de esta terminal y
# un atajo puede no resolver (problema #2 del MVP).
CLAUDE_BIN=$(command -v claude)
if [ -L "$CLAUDE_BIN" ]; then
  CLAUDE_BIN=$(readlink -f "$CLAUDE_BIN" 2>/dev/null \
    || perl -MCwd=abs_path -e 'print abs_path(shift)' "$CLAUDE_BIN")
fi
echo "  claude: $CLAUDE_BIN"

# ---------------------------------------------------------------------------
titulo "[2/8] La sesión de Claude Code"
#
# El agente corre `claude` sin nadie mirando: si la sesión no sirve, todo lo
# demás se instala bien y después nada funciona. Mejor cortarlo acá.
#
# Dos chequeos, porque fallan distinto: sin credencial en el Llavero nunca
# hubo sesión; y con credencial igual puede estar VENCIDA — el token OAuth
# caduca cada tanto, y pasó en la primera Mac con todo lo demás en verde. Lo
# segundo sólo se sabe preguntando de verdad: una llamada mínima, que tarda
# unos segundos y cuesta centavos.

# El token de larga duración (`claude setup-token`) es opcional: uno para toda la
# cuenta, el mismo en todas las máquinas, y no vence como la sesión de `/login`.
# Sale, en este orden, de la variable de entorno al correr el instalador, o del
# .env de una instalación anterior (reinstalar no lo pierde). **Nunca se imprime.**
TOKEN_CLAUDE="${CLAUDE_CODE_OAUTH_TOKEN:-}"
if [ -z "$TOKEN_CLAUDE" ] && [ -f "$REPO/.env" ]; then
  TOKEN_CLAUDE=$(sed -n 's/^CLAUDE_CODE_OAUTH_TOKEN=//p' "$REPO/.env" | head -1 \
    | sed 's/[[:space:]]*#.*$//; s/[[:space:]]*$//')
fi
# Que no se herede suelto: sólo se le pasa a `claude` donde se lo prueba.
unset CLAUDE_CODE_OAUTH_TOKEN
case "$TOKEN_CLAUDE" in *[[:space:]]*) TOKEN_CLAUDE="" ;; esac

# Con token, la comprobación usa el token. Sin token, la sesión de `/login`.
claude_responde() {
  if [ -n "$TOKEN_CLAUDE" ]; then
    printf 'Contestá una sola palabra: ok' \
      | CLAUDE_CODE_OAUTH_TOKEN="$TOKEN_CLAUDE" "$CLAUDE_BIN" -p >/dev/null 2>&1
  else
    printf 'Contestá una sola palabra: ok' | "$CLAUDE_BIN" -p >/dev/null 2>&1
  fi
}

sesion_ok=no
if [ -n "$TOKEN_CLAUDE" ]; then
  echo "  comprobando el token de larga duración (unos segundos)..."
  if claude_responde; then
    sesion_ok=si
    echo "  ok  token de Claude configurado y vivo"
  else
    echo "  El token de Claude que se dio NO sirve (¿está completo, o se revocó?)."
    echo "  Se vuelve a la sesión de esta máquina."
    TOKEN_CLAUDE=""
  fi
fi
if [ "$sesion_ok" = si ]; then
  :
elif security find-generic-password -s "Claude Code-credentials" >/dev/null 2>&1 \
   || [ -f "$HOME/.claude/.credentials.json" ]; then
  echo "  comprobando que la sesión siga viva (unos segundos)..."
  if claude_responde; then
    sesion_ok=si
    echo "  ok  sesión iniciada y viva"
  else
    echo "  Hay una sesión guardada, pero está VENCIDA: el token caduca cada tanto."
  fi
else
  echo "  Nunca se inició sesión en Claude Code en esta máquina."
fi

# Sin sesión y con teclado: se ofrece el token, que se puede saltear con Enter.
if [ "$sesion_ok" = no ] && [ "$TECLADO" = si ]; then
  echo
  echo "  Si tenés el token de larga duración de la cuenta (el que sale de"
  echo "  \`claude setup-token\`), pegalo acá. No se ve al escribir. Enter para saltear."
  TOKEN_CLAUDE=$(preguntar_secreto "    Token de Claude (opcional): ")
  case "$TOKEN_CLAUDE" in
    "") ;;
    *[[:space:]]*) echo "    Tiene espacios: no se usa."; TOKEN_CLAUDE="" ;;
    *)
      echo "  comprobando el token (unos segundos)..."
      if claude_responde; then
        sesion_ok=si
        echo "  ok  token de Claude configurado y vivo"
      else
        echo "    No sirve: ¿está completo? Se sigue sin él."
        TOKEN_CLAUDE=""
      fi ;;
  esac
fi

if [ "$sesion_ok" = no ]; then
  echo
  echo "  Cómo se arregla:"
  echo "    1. En esta Terminal, corré:  claude"
  echo "    2. Iniciá sesión (si no la ofrece, escribí /login) con la cuenta"
  echo "       de Claude de ESTA máquina"
  echo "    3. Salí escribiendo:  /exit"
  echo "    4. Volvé a correr este instalador, el mismo comando de antes"
  exit 1
fi

# ---------------------------------------------------------------------------
titulo "[3/8] El proyecto"

if [ -d "$REPO/.git" ] && [ "$DESARROLLO" = si ]; then
  # Un repositorio git de alguien que desarrolla: no se le pisa nada, y
  # tampoco se hace un `git pull` callado. Eso era lo de antes: si la rama
  # era otra, había cambios locales o la credencial venció, el pull fallaba
  # en silencio y esto seguía instalando código viejo como si fuera nuevo.
  echo "  ok  ya está clonado con git en $REPO — se usa como está"
  echo "      (no se hace git pull: quien tiene un clon actualiza con git.)"
  echo "      rama: $(git -C "$REPO" rev-parse --abbrev-ref HEAD 2>/dev/null || echo '?')"
  echo "      commit: $(git -C "$REPO" rev-parse --short HEAD 2>/dev/null || echo '?')"
else
  if [ -d "$REPO/.git" ]; then
    # ⚠️ Un `.git` en la carpeta de un vendedor NO es de un desarrollador: es
    # una instalación vieja, de cuando la guía decía `git clone` (D53). Antes
    # esto lo trataba como un clon y no bajaba nada — y entonces corría el
    # instalar-mac.sh viejo, que no conoce el actualizador, y se cortaba a la
    # mitad: así quedaron las Macs sin actualizarse. Se aparta el `.git` (no se
    # borra: por si hiciera falta mirarlo) y se sigue como en una Mac limpia.
    # El .env, el .venv y todo lo demás quedan en su lugar.
    aparte="$HOME/.centonara/git-viejo-$(date +%Y%m%d-%H%M%S)"
    mkdir -p "$HOME/.centonara"
    mv "$REPO/.git" "$aparte"
    echo "  aviso: $REPO era un clon de git de una instalación vieja."
    echo "         Se apartó a $aparte y se baja la última versión."
  fi
  echo "  bajando la última versión a $REPO"
  mkdir -p "$REPO"
  # El tarball trae el código y nada más: el .env y el entorno de esta máquina
  # no están adentro, así que sobreescribir actualiza sin borrarlos.
  #
  # Y si no se puede bajar —repositorio privado, o sin internet— pero la
  # carpeta ya tiene el proyecto (llegó por AirDrop o USB), se sigue con esa:
  # no poder actualizar no es no poder instalar.
  # --http1.1: el curl de macOS 10.15 (7.64) contesta 503 con HTTP/2 contra
  # la CDN de GitHub. Con HTTP/1.1 anda en todas las Macs, viejas y nuevas.
  if curl -fsSL --http1.1 "$TARBALL" | tar -xz --strip-components=1 -C "$REPO"; then
    echo "  ok  proyecto en $REPO"
  elif [ -f "$REPO/agente/pyproject.toml" ]; then
    echo "  aviso: no se pudo bajar la última versión desde GitHub."
    echo "  Se sigue con la copia que ya está en $REPO."
  else
    echo "  MAL: no se pudo bajar el proyecto desde GitHub, y en $REPO" >&2
    echo "  no hay una copia." >&2
    echo >&2
    echo "  Si el repositorio es privado: copiá la carpeta del proyecto a" >&2
    echo "  esta Mac (AirDrop o USB) como ~/centonara-seguimientos y corré:" >&2
    echo >&2
    echo "    bash ~/centonara-seguimientos/agente/instalador/instalar.sh" >&2
    exit 1
  fi
fi

# ---------------------------------------------------------------------------
titulo "[4/8] El entorno del agente"

uv sync --directory "$REPO/agente"
PYTHON="$REPO/agente/.venv/bin/python"
[ -x "$PYTHON" ] || { echo "  MAL: no quedó $PYTHON" >&2; exit 1; }
echo "  ok  entorno listo"

# D74: el lector dedicado (Playwright MCP). Opcional y sin frenar nada: sin
# Node no se instala, y el agente lo instala solo el día que haya Node.
if command -v npm >/dev/null 2>&1 && [ -f "$REPO/lector/package.json" ]; then
  if (cd "$REPO/lector" && npm install --no-audit --no-fund --omit=dev >/dev/null 2>&1); then
    echo "  ok  lector dedicado instalado"
  else
    echo "  aviso: no se pudo instalar el lector dedicado (npm). El agente lo reintenta al arrancar."
  fi
else
  echo "  aviso: sin Node no se instala el lector dedicado (opcional, D74)."
fi

# ---------------------------------------------------------------------------
titulo "[5/8] Los datos de esta máquina"
#
# Lo que la máquina puede saber sola, se averigua solo: qué perfil de Chrome
# tiene la extensión Y la sesión de WhatsApp, y el deviceId de la extensión.
# Es la misma lógica de `--datos`, sin pedirle a nadie que copie nada.
#
# ⚠️ Y lo que no se puede averiguar NO frena una actualización. Antes, sin
# deviceId el instalador salía con error acá — y una máquina a la que le
# faltaba ese dato no podía bajar ni un arreglo hasta que alguien usara la
# extensión. Ahora se conserva lo que ya estaba en el .env, y si no hay nada,
# el agente se instala igual: el chequeo `device_id` del panel dice en rojo
# qué falta, que es para lo que existe.
#
# Lo que ya estaba en el .env se conserva en general: el token no se vuelve a
# pedir, y una máquina puesta a propósito en otro modo o contra otro backend
# no se resetea.
ENV_ARCHIVO="$REPO/.env"
viejo() {
  [ -f "$ENV_ARCHIVO" ] || return 0
  sed -n "s/^$1=//p" "$ENV_ARCHIVO" | head -1 | sed 's/[[:space:]]*#.*$//; s/[[:space:]]*$//'
}
PERFIL_VIEJO=$(viejo CHROME_PERFIL_DIR)
DEVICE_VIEJO=$(viejo AGENTE_DEVICE_ID)
#  El marcador que dejaba una instalación a medias no es un deviceId.
case "$DEVICE_VIEJO" in PEGA-ACA*) DEVICE_VIEJO="" ;; esac
#
# El `cd` no es decorativo: el paquete `agente` no se instala en el venv (el
# pyproject no tiene build-system, a propósito), así que sólo se puede importar
# parado en esa carpeta — igual que hace `uv run --directory agente` en todos
# los comandos del proyecto, y el launchd con su WorkingDirectory.

datos=$(cd "$REPO/agente" && "$PYTHON" - <<'PY'
from agente.perfiles import listar, recomendar
r = recomendar(listar())
if r.listo:
    print("LISTO"); print(r.perfil.nombre); print(r.perfil.device_id or "")
else:
    print("FALTA"); print(r.problema); print(r.solucion)
PY
)
estado=$(printf '%s\n' "$datos" | sed -n '1p')
linea2=$(printf '%s\n' "$datos" | sed -n '2p')
linea3=$(printf '%s\n' "$datos" | sed -n '3p')

if [ "$estado" = "LISTO" ]; then
  PERFIL="$linea2"
  DEVICE_ID="$linea3"
  echo "  ok  perfil de Chrome: $PERFIL"
else
  # Sin perfil detectado se sigue con el del .env. Sin ninguno de los dos no
  # hay con qué armar el arranque de Chrome: ahí sí se frena.
  PERFIL="$PERFIL_VIEJO"
  DEVICE_ID=""
  if [ -z "$PERFIL" ]; then
    echo "  Todavía no se puede seguir: $linea2"
    echo
    echo "  Qué hacer: $linea3"
    echo "  Después, volvé a correr este instalador."
    exit 1
  fi
  echo "  aviso: no se pudo verificar el perfil de Chrome ($linea2)."
  echo "  Se conserva el del .env: $PERFIL"
fi

if [ -n "$DEVICE_ID" ]; then
  echo "  ok  deviceId: $DEVICE_ID"
elif [ -n "$DEVICE_VIEJO" ]; then
  DEVICE_ID="$DEVICE_VIEJO"
  echo "  ok  deviceId: el que ya estaba en el .env ($DEVICE_ID)"
else
  echo "  aviso: la extensión de Claude todavía no tiene deviceId en esta máquina."
  echo "  El agente se instala y arranca igual; en el panel, el chequeo device_id"
  echo "  va a estar en rojo hasta que se resuelva. Para resolverlo: abrí Chrome"
  echo "  con el perfil de WhatsApp, apretá el ícono de Claude, pedile cualquier"
  echo "  cosa, y volvé a correr este instalador."
fi

BACKEND_URL=$(viejo AGENTE_BACKEND_URL); BACKEND_URL="${BACKEND_URL:-$BACKEND_POR_DEFECTO}"
PUERTO=$(viejo CHROME_PUERTO);           PUERTO="${PUERTO:-9222}"
MACHINE_ID=$(viejo AGENTE_MACHINE_ID)
TOKEN=$(viejo AGENTE_TOKEN)

echo "  comprobando el servidor (si estaba dormido tarda un minuto)..."
salud=$(curl -s -m 120 "$BACKEND_URL/health" || true)
case "$salud" in
  *'"ok":true'*) echo "  ok  el servidor contesta: $BACKEND_URL" ;;
  *)
    echo "  MAL el servidor no contesta: $BACKEND_URL" >&2
    echo "      ¿Hay internet? Esperá un minuto y volvé a correr este instalador." >&2
    exit 1
    ;;
esac

if [ -z "$MACHINE_ID" ] || [ -z "$TOKEN" ]; then
  if [ "$TECLADO" = no ]; then
    echo "  Faltan el identificador y el token, y no hay teclado para" >&2
    echo "  preguntarlos. Corré este instalador desde una Terminal común." >&2
    exit 1
  fi
  echo
  echo "  Dos datos salen del panel, de cuando se dio de alta esta máquina:"
  while [ -z "$MACHINE_ID" ]; do
    MACHINE_ID=$(preguntar "    Identificador de la máquina (ej: mac-rocio): ")
    case "$MACHINE_ID" in
      *[!a-z0-9-]*|"")
        echo "    Sólo minúsculas, números y guiones — idéntico al del panel."
        MACHINE_ID="" ;;
    esac
  done
  while [ -z "$TOKEN" ]; do
    TOKEN=$(preguntar "    Token de la máquina (empieza con sgc_): ")
    case "$TOKEN" in
      sgc_?*) ;;
      *)
        echo "    Tiene que empezar con sgc_. Si se perdió, en el panel se rota"
        echo "    y sale uno nuevo."
        TOKEN="" ;;
    esac
  done
else
  echo "  ok  identificador y token ya estaban en el .env: se conservan"
fi

# Lo que alguien puso a mano en el .env y el instalador no conoce (otro
# navegador de envío, otro repositorio) se conserva: antes se perdía en cada
# reinstalación, y la Mac volvía en silencio a la configuración de fábrica.
AJENAS=""
if [ -f "$ENV_ARCHIVO" ]; then
  AJENAS=$(grep -E '^[A-Z_]+=' "$ENV_ARCHIVO" \
    | grep -Ev '^(AGENTE_BACKEND_URL|CLAUDE_BIN|CHROME_PERFIL_DIR|CHROME_PUERTO|AGENTE_DEVICE_ID|AGENTE_MACHINE_ID|AGENTE_TOKEN|CLAUDE_CODE_OAUTH_TOKEN)=' \
    || true)
fi

# Que el archivo nazca ya sin permisos para otros: el chmod de abajo llega tarde
# para el instante en que se escribe.
umask 077
cat > "$ENV_ARCHIVO" <<ENV_EOF
# Escrito por agente/instalador/instalar.sh. Volver a correr el instalador lo
# regenera conservando estos valores. NO se comparte: tiene el token.
AGENTE_BACKEND_URL=$BACKEND_URL
CLAUDE_BIN=$CLAUDE_BIN
CHROME_PERFIL_DIR=$PERFIL
CHROME_PUERTO=$PUERTO
AGENTE_DEVICE_ID=$DEVICE_ID
AGENTE_MACHINE_ID=$MACHINE_ID
AGENTE_TOKEN=$TOKEN
ENV_EOF
# El token de larga duración de Claude, sólo si hay. Sin él, el .env queda
# idéntico al de siempre. Se dice "configurado" y nada más: el valor no se muestra.
if [ -n "$TOKEN_CLAUDE" ]; then
  printf 'CLAUDE_CODE_OAUTH_TOKEN=%s\n' "$TOKEN_CLAUDE" >> "$ENV_ARCHIVO"
  echo "  ok  token de Claude configurado (se conserva en el .env)"
fi
if [ -n "$AJENAS" ]; then
  printf '# Conservado de la instalación anterior:\n%s\n' "$AJENAS" >> "$ENV_ARCHIVO"
  echo "  ok  conservadas del .env anterior: $(printf '%s\n' "$AJENAS" | cut -d= -f1 | tr '\n' ' ')"
fi
# Tiene el token: que sólo lo lea este usuario.
chmod 600 "$ENV_ARCHIVO"
echo "  ok  .env escrito: $ENV_ARCHIVO"

# ---------------------------------------------------------------------------
titulo "[6/8] El arranque automático"
#
# instalar-mac.sh escribe los dos LaunchAgents (el agente y Chrome con el
# puerto), pone el permiso del modo headless y corre el diagnóstico. RESUMEN=no
# le apaga el resumen final para pegar a mano: acá el .env ya está escrito.

CHROME_PERFIL_DIR="$PERFIL" CHROME_PUERTO="$PUERTO" RESUMEN=no \
  bash "$REPO/agente/instalador/instalar-mac.sh"

# ---------------------------------------------------------------------------
titulo "[7/8] Arrancar ahora"
#
# Ya no hay puerto que verificar ni Chrome que cerrar (D24): el motor de envío
# abre su propio navegador cuando lo necesita. Acá sólo se cargan los dos
# LaunchAgents — el Chrome del vendedor al iniciar sesión, y el agente.

uid=$(id -u)
launchctl bootout "gui/$uid/com.centonara.agente" 2>/dev/null || true
launchctl bootout "gui/$uid/com.centonara.chrome" 2>/dev/null || true
launchctl bootout "gui/$uid/com.centonara.actualizador" 2>/dev/null || true

launchctl bootstrap "gui/$uid" "$HOME/Library/LaunchAgents/com.centonara.chrome.plist"
echo "  ok  Chrome al iniciar sesión"
launchctl bootstrap "gui/$uid" "$HOME/Library/LaunchAgents/com.centonara.agente.plist"
echo "  ok  agente corriendo"

# El actualizador (D46) se corre UNA vez acá, a mano y sin esperar al agente:
# deja agente/VERSION con el commit que fija el panel —lo que se bajó arriba
# es "lo último de main", que puede no ser lo que el panel pide— y así la
# tarjeta de la máquina muestra desde el primer minuto qué versión corre.
# Después queda el LaunchAgent, que lo corre al iniciar sesión y cada hora.
#
# Y antes de cargarlo se comprueba que exista: un `launchctl bootstrap` sobre
# un plist que no está corta el instalador (set -e) sin decir por qué, con el
# agente ya andando con código viejo. Pasó (D53). Si falta algo, se dice qué y
# se sigue: lo que queda instalado sirve igual, y el resumen final lo repite.
PLIST_ACTUALIZADOR="$HOME/Library/LaunchAgents/com.centonara.actualizador.plist"
COPIA_ACTUALIZADOR="$HOME/.centonara/bin/actualizar.py"
ACTUALIZADOR_FALTA=""
[ -f "$COPIA_ACTUALIZADOR" ] || ACTUALIZADOR_FALTA="no está la copia $COPIA_ACTUALIZADOR"
[ -f "$PLIST_ACTUALIZADOR" ] || ACTUALIZADOR_FALTA="${ACTUALIZADOR_FALTA:+$ACTUALIZADOR_FALTA; }no está $PLIST_ACTUALIZADOR"

if [ -z "$ACTUALIZADOR_FALTA" ]; then
  echo "  poniéndose en la versión que fija el panel..."
  "$PYTHON" "$COPIA_ACTUALIZADOR" --repo "$REPO" --sin-verificar \
    || echo "  aviso: el actualizador no pudo terminar; lo va a reintentar solo en una hora"
  if launchctl bootstrap "gui/$uid" "$PLIST_ACTUALIZADOR"; then
    echo "  ok  actualizador al iniciar sesión y cada hora"
  else
    ACTUALIZADOR_FALTA="launchctl no pudo cargar $PLIST_ACTUALIZADOR"
  fi
fi
if [ -n "$ACTUALIZADOR_FALTA" ]; then
  echo "  MAL el actualizador no quedó instalado: $ACTUALIZADOR_FALTA" >&2
  echo "      Esta Mac NO se va a actualizar sola hasta que se resuelva. Suele ser" >&2
  echo "      que instalar-mac.sh es viejo: volvé a correr este instalador." >&2
fi

# ---------------------------------------------------------------------------
titulo "[8/8] El navegador que escribe los mensajes"
#
# Se ofrece acá y no se deja para un comando suelto en la guía: es el paso
# donde más gente se traba, necesita el teléfono a mano, y el instalador ya
# está hablando con una persona. Se puede decir que no y hacerlo después.

VINCULAR_CMD="cd $REPO && uv run --directory agente python -m agente.main --vincular"

# El `cd` es obligatorio (ver el paso 5): sin él el import fallaba siempre y
# el instalador volvía a ofrecer vincular en cada corrida, aunque ya estuviera.
if (cd "$REPO/agente" && "$PYTHON" - <<'PY') >/dev/null 2>&1
import sys

from agente.adaptadores import conexion

carpeta = conexion.carpeta_dedicada("")
sys.exit(0 if carpeta.is_dir() and any(carpeta.iterdir()) else 1)
PY
then
  echo "  ok  ya estaba vinculado, no hace falta escanear de nuevo"
elif [ "$TECLADO" = si ]; then
  echo "  Este navegador es aparte del de todos los días: tiene su propia"
  echo "  sesión de WhatsApp y es el que va a escribir los mensajes."
  echo "  Para vincularlo hay que escanear un QR con el teléfono del vendedor."
  echo
  respuesta=$(preguntar "  ¿Lo vinculamos ahora? Necesitás el teléfono a mano [S/n]: ")
  case "$respuesta" in
    [nN]*)
      echo "  Listo, después. El comando es:"
      echo "    $VINCULAR_CMD"
      ;;
    *)
      (cd "$REPO/agente" && "$PYTHON" -m agente.main --vincular) || {
        echo
        echo "  No quedó vinculado. Se puede reintentar cuando quieras:"
        echo "    $VINCULAR_CMD"
      }
      ;;
  esac
else
  echo "  Sin teclado para preguntar. Cuando puedas, corré:"
  echo "    $VINCULAR_CMD"
fi

# ---------------------------------------------------------------------------
titulo "¿Quedó al día?"
#
# Lo que importa al final no es que cada paso haya dicho "ok" sino que la Mac
# haya quedado como tiene que quedar: los tres servicios cargados, una versión
# escrita, y el agente DANDO SEÑAL DE VIDA. Se comprueba de verdad, contra
# launchctl, contra el disco y contra ~/.centonara/estado/vivo.json —que el
# agente escribe en cada latido, y que es lo mismo que mira el actualizador—, y
# se dice en una línea que se pueda leer por teléfono: QUEDÓ AL DÍA o NO QUEDÓ
# AL DÍA. Que el servicio figure en launchctl no alcanza: un agente que se cae
# en bucle también figura.
FALTA=""
cargados=$(launchctl list 2>/dev/null || true)
for etiqueta in com.centonara.chrome com.centonara.agente com.centonara.actualizador; do
  printf '%s\n' "$cargados" | grep -q "$etiqueta" \
    || FALTA="${FALTA:+$FALTA; }falta el servicio $etiqueta"
done
SHA_INSTALADO=""
if [ -f "$REPO/agente/VERSION" ]; then
  SHA_INSTALADO=$(awk 'NR==1 {print $1}' "$REPO/agente/VERSION")
fi
[ -n "$SHA_INSTALADO" ] || FALTA="${FALTA:+$FALTA; }no se escribió agente/VERSION"

echo "  esperando la señal de vida del agente (hasta 90 segundos)..."
VIVO=no
for _ in $(seq 1 30); do
  if "$PYTHON" - <<'PY' 2>/dev/null
import json, sys
from datetime import UTC, datetime
from pathlib import Path
try:
    marca = json.loads((Path.home() / ".centonara" / "estado" / "vivo.json").read_text())
    cuando = datetime.fromisoformat(marca["cuando"])
    edad = (datetime.now(UTC) - cuando).total_seconds()
    sys.exit(0 if edad < 120 else 1)
except Exception:
    sys.exit(1)
PY
  then VIVO=si; break; fi
  sleep 3
done
if [ "$VIVO" = si ]; then
  echo "  ok  el agente dio señal de vida"
else
  FALTA="${FALTA:+$FALTA; }el agente no dio señal de vida en 90 s (mirá ~/Library/Logs/centonara/agente.err)"
fi

if [ -z "$FALTA" ]; then
  echo "  QUEDÓ AL DÍA: $SHA_INSTALADO"
  echo "  (el panel muestra ese commit en la tarjeta de esta máquina)"
else
  echo "  NO QUEDÓ AL DÍA: $FALTA" >&2
  echo "  Volvé a correr este instalador. Si vuelve a decir lo mismo, mandá" >&2
  echo "  esta pantalla entera y los logs de ~/Library/Logs/centonara/" >&2
  titulo "INSTALACIÓN INCOMPLETA"
  exit 1
fi

# ---------------------------------------------------------------------------
titulo "INSTALACIÓN COMPLETA"

cat <<FIN
  A partir de ahora, cada vez que el vendedor prenda esta Mac e inicie sesión,
  Chrome y el agente arrancan solos. Si el agente se cae, se vuelve a levantar
  solo. Y una vez por hora se pone en la versión que fija el panel: para
  actualizar no hay que volver a correr esto. No hay que tocar nada más en
  esta computadora.

  Lo que queda, y NO se hace desde acá:

  1. En Chrome, con el mouse (una sola vez):
     ícono de Claude → configuración → permisos de sitios → web.whatsapp.com

  2. En el panel: registrar el consentimiento del vendedor y activar la
     máquina. Instalada no es activada: hasta activarla, no toma trabajo.

  Cuando WhatsApp cambie por dentro y los mensajes dejen de salir, esto dice
  qué selector se rompió (con un número de PRUEBA, no envía nada):

    cd $REPO && uv run --directory agente python -m agente.main --verificar-selectores --chat +549XXXXXXXXXX

  Los logs quedan en ~/Library/Logs/centonara/
FIN

exit 0
}

principal "$@"
