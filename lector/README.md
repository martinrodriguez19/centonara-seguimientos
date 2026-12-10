# lector

El lector dedicado (D74): `claude -p` lee WhatsApp en el navegador dedicado de D24 a través de
Playwright MCP, en vez de la extensión Claude in Chrome. Se elige por máquina en el panel.

- `package.json` es lo único versionado. `node_modules/` lo instala el agente al arrancar si hay
  Node (`agente/agente/lector_dedicado.py`, `asegurar_instalado`), o el instalador.
- `mcp-lector.json` lo escribe el agente antes de cada lectura. No se versiona.
- El actualizador no toca `node_modules/` (está en sus `EXCLUIDOS`).

⚠️ `@playwright/mcp` está en `latest`: fijar la versión cuando el piloto la valide, porque un
cambio de nombres en sus herramientas rompe el PASO 0 del prompt.
