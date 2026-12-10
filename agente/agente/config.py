"""Configuración del agente. Un único origen de verdad, leído del entorno.

Nada de `os.environ` suelto por el código: si una variable hace falta, se
declara acá y se valida al arrancar. Un valor mal escrito tiene que romper el
arranque, no aparecer a las tres semanas como un comportamiento raro.

En la Mac del vendedor la configuración va a venir de
`/opt/centonara/config.json` (04-AGENTE.md §2), que lo escribe el instalador.
Eso llega con el registro, en la fase 1. El esqueleto lee del entorno y nada
más.
"""

import sys
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Ya no hay staging: un solo entorno desplegado, que es producción (D17).
Entorno = Literal["local", "produccion"]

# El agente instalado está siempre operativo (D32): qué pasa con cada mensaje
# —borrador o envío— lo decide el panel y viaja en el payload de cada job.
# `simulado` existe sólo como flag explícito de desarrollo (`--simulado`):
# corre contra la página en memoria, sin navegador. No hay forma de llegar a
# `simulado` por configuración — la perilla AGENTE_MODO fue la causa del
# incidente del 26/08 (dos Macs quedaron en simulado tras instalar) y se
# eliminó; si quedó en un `.env` viejo, se ignora.
Modo = Literal["simulado", "operativo"]


def _carpeta_agente() -> Path:
    """La carpeta `agente/`, resuelta sin depender del directorio actual.

    Importa por dos motivos, los dos del historial del MVP:

    - el `.env` del repo no está donde se corre el comando;
    - `LISTAR_CHATS` va a necesitar pasarla como `cwd=` para que Claude Code
      encuentre su contexto (04-AGENTE.md §5).

    Si algún día se empaqueta con PyInstaller, `__file__` apunta a un temporal que
    se borra al salir: ahí manda la carpeta del ejecutable.
    """
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


CARPETA_AGENTE = _carpeta_agente()


class Configuracion(BaseSettings):
    """Variables de entorno del agente.

    Los valores por defecto son los de `.env.example` y sirven para local. En la
    Mac del vendedor los escribe el instalador.
    """

    model_config = SettingsConfigDict(
        # Rutas absolutas y no relativas al directorio actual: el agente se
        # arranca desde la terminal en desarrollo y desde launchd en la Mac del
        # vendedor, y ahí el directorio actual no es el nuestro.
        # El de más a la derecha pisa al anterior.
        env_file=(CARPETA_AGENTE.parent / ".env", CARPETA_AGENTE / ".env"),
        env_file_encoding="utf-8",
        # Los campos se pueden pasar por su nombre además de por el nombre de
        # la variable de entorno: lo usan los tests para construir una
        # configuración sin tocar el entorno del proceso.
        populate_by_name=True,
        # El mismo archivo trae las variables del backend, que acá no son
        # asunto nuestro.
        extra="ignore",
        frozen=True,
    )

    # Las variables del agente van con prefijo AGENTE_ y CLAUDE_BIN no, así que
    # el nombre del entorno se declara campo por campo en vez de con env_prefix.
    # Es más verboso y a cambio no hay que adivinar cómo se llama ninguna.

    # A quién puede escribirle el sistema lo gobierna
    # `configuracion.destinos_permitidos` (regla R4), no una variable de entorno.
    # El agente revalida esa lista antes de escribir, porque un job pudo quedar
    # encolado y la lista pudo cambiar en el medio.
    entorno: Entorno = "local"

    backend_url: str = Field("http://localhost:8000", validation_alias="AGENTE_BACKEND_URL")
    token: str = Field("", validation_alias="AGENTE_TOKEN")
    machine_id: str = Field("mac-1", validation_alias="AGENTE_MACHINE_ID")

    # Fijo por máquina. Sin esto, con más de un Chrome abierto headless no sabe
    # a cuál conectarse (problema #5 del MVP). Lo verifica el chequeo `device_id`.
    device_id: str = Field("", validation_alias="AGENTE_DEVICE_ID")
    # D66: el que la extensión tiene escrito en el disco le gana al del .env. Con
    # esto en 1 vuelve a mandar el .env, para el perfil raro donde el disco mienta.
    device_id_fijo: bool = Field(False, validation_alias="AGENTE_DEVICE_ID_FIJO")

    # Ruta COMPLETA al ejecutable: `shutil.which("claude")` devolvía None
    # (problema #2 del MVP). Lo verifica el chequeo `claude_bin`.
    claude_bin: str = Field("", validation_alias="CLAUDE_BIN")

    # El token de larga duración de `claude setup-token`: uno para la cuenta
    # compartida, el mismo en todas las máquinas. Es opcional; sin él, Claude Code
    # usa la sesión de `/login` de la máquina, que vence. Es una credencial: el
    # agente se lo pasa a `claude` en el entorno del subproceso y nada más.
    claude_oauth_token: str = Field("", validation_alias="CLAUDE_CODE_OAUTH_TOKEN")

    # --- Chrome, para el motor de envío -------------------------------------
    #
    # El motor de envío usa un navegador DEDICADO (D24): una carpeta de datos
    # propia, con su propia sesión de WhatsApp vinculada con `--vincular`. El
    # Chrome del vendedor no se toca. Vacío = la carpeta estándar del sistema.
    navegador_dir: str = Field("", validation_alias="AGENTE_NAVEGADOR_DIR")

    # Ruta al ejecutable de Chrome. Vacío = se buscan las rutas habituales del
    # sistema, que es lo que va a pasar en casi todas las máquinas.
    chrome_bin: str = Field("", validation_alias="CHROME_BIN")
    chrome_perfil: str = Field("", validation_alias="CHROME_PERFIL")

    # ⚠️ El perfil DENTRO de `User Data`. Sin esto Chrome abre `Default`, que en
    # una máquina con varios perfiles no es el que tiene la extensión ni la
    # sesión de WhatsApp. Es el error más caro de esta sección.
    chrome_perfil_dir: str = Field("Default", validation_alias="CHROME_PERFIL_DIR")
    chrome_puerto: int = Field(9222, validation_alias="CHROME_PUERTO")

    # D74: el lector dedicado. Node corre el servidor de Playwright MCP que usa
    # `claude -p` en vez de la extensión. Vacío = se busca en el PATH y en las
    # rutas habituales (el PATH de launchd no es el de la terminal).
    node_bin: str = Field("", validation_alias="NODE_BIN")

    # Logs en JSON: cómodo para archivo y para soporte, ilegible en una
    # terminal. Por defecto, JSON en todo lo que no sea local.
    log_json: bool | None = Field(None, validation_alias="LOG_JSON")

    @property
    def logs_en_json(self) -> bool:
        if self.log_json is not None:
            return self.log_json
        return self.entorno != "local"

    def resumen_para_log(self) -> dict[str, object]:
        """Lo que se puede escribir en un log, y sólo eso.

        `token` es una credencial: se reporta si está o no está, nunca su
        valor. Los logs del agente terminan en la Mac del vendedor y en un
        adjunto de soporte.
        """
        return {
            "entorno": self.entorno,
            "machine_id": self.machine_id,
            "device_id": self.device_id or None,
            "backend_url": self.backend_url,
            "claude_bin": self.claude_bin or None,
            "chrome_perfil_dir": self.chrome_perfil_dir,
            "chrome_puerto": self.chrome_puerto,
            "token_definido": bool(self.token),
            "claude_token_definido": bool(self.claude_oauth_token),
        }


@lru_cache
def obtener_configuracion() -> Configuracion:
    """Configuración cacheada. Se lee una vez, al arrancar."""
    return Configuracion()
