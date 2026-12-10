"""El lector dedicado (D74): LISTAR y BORRADORES sin la extensión de Chrome.

El camino de siempre es `claude -p --chrome`: el modelo maneja WhatsApp a
través de la extensión Claude in Chrome, en el Chrome del vendedor. Esa
extensión tiene su propia sesión de claude.ai, y es la que vence cada pocas
semanas y obliga a ir a la máquina. El token de `setup-token` (D68, D73) cubre
a Claude Code, no a la extensión.

Este camino saca la extensión del medio: `claude -p` maneja el **navegador
dedicado** de D24 —el mismo Chrome con carpeta propia que usa el motor de
envío— a través de un servidor de Playwright MCP. Lo único que necesita para
autenticarse es el token anual de Claude Code.

Se elige por máquina desde el panel (`motor_lectura`), y viaja en
`job.vigente`: se lee al entregar el job, así que el cambio vale también para
lo que ya estaba en cola. Por defecto, y para un backend viejo, es la extensión.

Lo que este módulo resuelve:

- **dónde está** el servidor MCP (`disponible`), para que el panel no deje
  prender el modo en una máquina que no lo tiene instalado;
- **la config** que se le pasa a `claude` con `--mcp-config` (`escribir_config`);
- **el prompt**: los mismos archivos de siempre, con el PASO 0 de la extensión
  (`select_browser` + deviceId) cambiado por el de este navegador
  (`adaptar_prompt`). Las reglas de la tarea quedan en un solo lugar.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from agente.config import CARPETA_AGENTE
from agente.logging import obtener_logger

log = obtener_logger(__name__)

EXTENSION = "extension"
DEDICADO = "dedicado"
MODOS = (EXTENSION, DEDICADO)

#  El nombre del servidor en la config: las herramientas quedan como
#  `mcp__playwright__browser_navigate`, y `--allowedTools` las habilita a todas.
SERVIDOR = "playwright"
HERRAMIENTAS = f"mcp__{SERVIDOR}"

#  Donde vive `npm install` de `lector/package.json`. La carpeta está en el
#  repo para que el actualizador no la borre; `node_modules` está en sus
#  excluidos, así que lo instalado sobrevive a cada actualización.
CARPETA_LECTOR = CARPETA_AGENTE.parent / "lector"
CLI_MCP = CARPETA_LECTOR / "node_modules" / "@playwright" / "mcp" / "cli.js"

#  Donde se escribe la config. Se regenera en cada job: si cambia Chrome o la
#  carpeta, no hay nada viejo que limpiar.
ARCHIVO_CONFIG = CARPETA_LECTOR / "mcp-lector.json"

#  Las rutas habituales de Node cuando no está en el PATH del servicio.
_NODE_HABITUALES = {
    "darwin": ["/opt/homebrew/bin/node", "/usr/local/bin/node"],
    "win32": [r"C:\Program Files\nodejs\node.exe"],
}


def modo_de(vigente: dict | None) -> str:
    """El modo que pidió el backend para este job. Cualquier cosa rara es la extensión."""
    pedido = str((vigente or {}).get("motor_lectura") or EXTENSION)
    return pedido if pedido in MODOS else EXTENSION


def encontrar_node(configurado: str = "") -> Path | None:
    if configurado:
        ruta = Path(configurado)
        return ruta if ruta.exists() else None
    en_path = shutil.which("node")
    if en_path:
        return Path(en_path)
    for candidato in _NODE_HABITUALES.get(sys.platform, ["/usr/bin/node", "/usr/local/bin/node"]):
        if Path(candidato).exists():
            return Path(candidato)
    return None


def asegurar_instalado(*, node_bin: str = "", timeout: float = 600.0) -> str:
    """Instala Playwright MCP en `lector/` si falta y hay Node. Dice qué pasó.

    Lo corre el agente al arrancar, en un hilo: las máquinas ya instaladas no
    vuelven a correr el instalador, y el actualizador sólo baja código. Así el
    lector queda disponible sin que nadie vaya a la máquina. Sin Node no hace
    nada: instalar Node no es algo que el agente haga solo.
    """
    if CLI_MCP.exists():
        return "ya instalado"
    node = encontrar_node(node_bin)
    if node is None:
        return "sin Node"
    npm = node.parent / ("npm.cmd" if sys.platform == "win32" else "npm")
    if not npm.exists():
        return f"sin npm junto a {node}"
    entorno = dict(os.environ)
    #  `npm` en Mac es un script `#!/usr/bin/env node`: necesita a Node en el PATH.
    entorno["PATH"] = str(node.parent) + os.pathsep + entorno.get("PATH", "")
    try:
        proceso = subprocess.run(
            [str(npm), "install", "--no-audit", "--no-fund", "--omit=dev"],
            cwd=str(CARPETA_LECTOR),
            env=entorno,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        log.warning("lector_dedicado_no_instalado", error=str(error)[:300])
        return f"falló: {error}"[:300]
    if proceso.returncode != 0 or not CLI_MCP.exists():
        detalle = (proceso.stderr or proceso.stdout or "")[-300:]
        log.warning("lector_dedicado_no_instalado", codigo=proceso.returncode, detalle=detalle)
        return f"falló: {detalle}"
    log.info("lector_dedicado_instalado")
    return "instalado"


@dataclass(frozen=True)
class Disponibilidad:
    ok: bool
    detalle: str

    def para_latido(self) -> str:
        """Lo que viaja en el latido: "ok" o "falta: <qué>"."""
        return "ok" if self.ok else f"falta: {self.detalle}"[:200]


def disponible(*, node_bin: str = "", chrome_bin: str = "") -> Disponibilidad:
    """¿Esta máquina puede leer con el navegador dedicado?"""
    from agente.adaptadores import navegador

    if encontrar_node(node_bin) is None:
        return Disponibilidad(False, "Node no está instalado (o NODE_BIN no apunta a él)")
    if not CLI_MCP.exists():
        return Disponibilidad(False, f"no está instalado @playwright/mcp en {CARPETA_LECTOR}")
    chrome = Path(chrome_bin) if chrome_bin else navegador.encontrar_chrome()
    if not chrome or not chrome.exists():
        return Disponibilidad(False, "no se encontró Chrome")
    return Disponibilidad(True, "listo")


def escribir_config(
    *, carpeta_perfil: Path, node_bin: str = "", chrome_bin: str = "", destino: Path | None = None
) -> Path:
    """La config de `--mcp-config`: Playwright MCP sobre el perfil dedicado.

    Con ventana, como el motor (D24): WhatsApp Web trata distinto a los
    navegadores sin interfaz.
    """
    from agente.adaptadores import navegador

    node = encontrar_node(node_bin)
    if node is None:
        raise FileNotFoundError("Node no está instalado")
    chrome = Path(chrome_bin) if chrome_bin else navegador.encontrar_chrome()
    argumentos = [str(CLI_MCP), "--browser", "chrome", "--user-data-dir", str(carpeta_perfil)]
    if chrome and chrome.exists():
        argumentos += ["--executable-path", str(chrome)]
    config = {"mcpServers": {SERVIDOR: {"command": str(node), "args": argumentos}}}

    archivo = destino or ARCHIVO_CONFIG
    archivo.parent.mkdir(parents=True, exist_ok=True)
    archivo.write_text(json.dumps(config, indent=2), encoding="utf-8")
    return archivo


# El PASO 0 que comparten los prompts de la extensión: desde "PASO 0" hasta la
# primera línea en blanco.
_PASO_0_EXTENSION = re.compile(r"\APASO 0 .*?\n\s*\n", re.DOTALL)

PASO_0_DEDICADO = """PASO 0 (obligatorio, antes que cualquier otra cosa): en esta maquina el
navegador se maneja con las herramientas browser_* (browser_navigate,
browser_snapshot, browser_click, browser_type, browser_press_key,
browser_wait_for, browser_tabs). Es el Chrome dedicado de esta maquina, con su
propia sesion de WhatsApp vinculada a la linea del vendedor: NO hay que elegir
navegador ni deviceId. Donde mas abajo dice "abri una pestania nueva", usa
browser_navigate en la pestania que ya esta abierta. Para leer lo que hay en
pantalla usa browser_snapshot. Al escribir con browser_type NUNCA uses
submit: true y NUNCA apretes Enter: el texto queda escrito, y si la tarea
trae el bloque de envio del sistema, se envia con click en el boton de enviar.
Si las herramientas browser_* no estan disponibles o el navegador no abre,
devolve el JSON de error con motivo "browser_no_disponible".

"""


def adaptar_prompt(texto: str) -> str:
    """El prompt de la extensión, con el PASO 0 de este navegador."""
    if _PASO_0_EXTENSION.search(texto):
        return _PASO_0_EXTENSION.sub(lambda _: PASO_0_DEDICADO, texto, count=1)
    log.warning("prompt_sin_paso_0_de_extension")
    return PASO_0_DEDICADO + texto


QUE_SIGNIFICA = {
    "sesion_no_iniciada": (
        "el WhatsApp del navegador dedicado pide escanear el QR: volver a vincularlo "
        "desde la página de Conexiones"
    ),
    "browser_no_disponible": (
        "el navegador dedicado no abrió para leer (Playwright MCP, Node o Chrome)"
    ),
}


@dataclass(frozen=True)
class Preparado:
    """Lo que entrega `main._preparar_lector`: la config, o por qué no hay."""

    config: Path | None
    problema: str

    @property
    def ok(self) -> bool:
        return self.config is not None
