# Decisiones de despliegue (5fac7fd) - fase de analisis, solo lectura

Hechos 1-7 del brief: vigentes. Worktree en 5fac7fd. Produccion (C:\NEVEN\startup\neven_http_server.py, taskpane\start_studio.py) sin cambios desde el brief. Servidor en 5555 no esta escuchando ahora.

## (a) Que copia del servidor va donde
- Evidencia: C:\NEVEN\taskpane\start_studio.py (lineas ~870-890) calcula _http_candidates = [<start_studio>\..\startup, ..\ControlPython\startup, carpeta propia] y hace sys.path.insert del primero que contenga 
even_http_server.py. Importa pues **C:\NEVEN\startup\neven_http_server.py**. El repo trae el mismo orden de candidatos.
- Decision: src\startup\neven_http_server.py (SHA256 BA9753B4...) -> C:\NEVEN\startup\neven_http_server.py (prod 2F74824D..., igual que f444dc7). Es la copia que la documentacion llama de produccion y la unica cuyo diff vs f444dc7 solo anade imports stdlib (shutil, hmac, secrets); ningun modulo nuevo.
- NO se tocan: C:\NEVEN\taskpane\neven_http_server.py (F1197..., de septiembre; no se importa mientras exista startup\, queda obsoleta) ni las copias src\TaskPane y src\ControlPython\startup (no van a ninguna ruta de produccion).
- El resto de startup\ (rag_engine.py, startup.r, enrichers...) difiere de produccion pero el repo no lo cambio desde f444dc7: no viaja (INV-SR-01/02/05: no se despliega .R).

## (b) Lanzador y HTTPS
- Evidencia: neven-config.json de produccion tiene certPath/keyPath (C:\NEVEN\certs\localhost.crt/.key, existen; cert CN=localhost, de confianza en CurrentUser\Root, caduca 2036). El servidor **viejo ya envuelve el socket en TLS** (
even_http_server.py prod linea 4821-4827, ssl_context.wrap_socket). El .vbs del escritorio sondea http://localhost:5555/health y abre http://.... Contra un socket TLS eso no devuelve 200.
- Conclusion: el fallo "tardo mas de 45 segundos" **ya ocurre hoy** con HTTPS activo; el despliegue no lo provoca ni lo agrava (no se cambia la config). Limitacion: sondeo en vivo imposible en esta fase (puerto 5555 sin servidor y fase de solo lectura); la conclusion se apoya en el codigo y la config. La fase de verificacion debe confirmarlo en vivo.
- El repo no contiene ningun .vbs; el unico lanzador del repo es start_studio.py (--no-browser, no sondea). No se corrige nada en el worktree (sin commits). Para el usuario: su .vbs del escritorio debe usar https://localhost:5555/health y https://localhost:5555/taskpane.html (no se edita). La verificacion post-despliegue usara https.

## (c) Herramientas de src\Install
- Ninguna sirve. Install-NEVEN.ps1 copia desde Dist\ (sin poblar; Sync-Dist.ps1 lo puebla desde C:\NEVEN, o sea al reves), usa Copy-Item (viola INV-TF-03/INV-SR), reescribe neven-config.json (respalda a .bak pero lo modifica) y -ConfigureOnly solo toca la config. Build-*/NSIS abortan por Dist vacio. Decision: copia manual con manifiesto, [System.IO.File]::Copy.

## (d) Binarios
- **Compilar y desplegar: NEVEN64.xll y NEVENRibbon.dll** (cambios en Core, Common/SessionToken.h, engine_availability, DiscoveryService, Ribbon).
- **No recompilar ControlR.exe, ControlJulia.exe, ControlPython.exe.** Evidencia: git diff f444dc7..HEAD sobre src/ControlR, src/ControlJulia, src/ControlPython/src y src/PB esta vacio; los tres ejecutables enlazan PB/libprotobuf y librerias del motor, **no Common.lib** (target_link_libraries), y no incluyen ninguno de los ficheros de Common que cambiaron. El protocolo de pipes (PB, Common/IPC) no cambio, por lo que los binarios instalados son compatibles con el XLL nuevo. No hay version mezclada incompatible.
- Nota: el ControlJulia.exe instalado (21/10 15:11) es anterior al commit c5175ca (21/10 22:31, "set error response on all exception paths"), que ya estaba en f444dc7 y no es requisito del despliegue. Julia 1.12.6, R 4.4.1 y Python 3.12 si existen en esta maquina, asi que se podria recompilar; no se hace por minimo riesgo (ver decision abierta 2).
- Compilacion: configurar sin -DSKIP_LANGUAGE_TARGETS=ON (hecho 7) para obtener el target Addin/NEVEN64.xll; construir solo los targets del XLL y del Ribbon (Core/NEVEN64 + NEVENRibbon) y desplegar solo esos dos. Comprobar que el XLL generado es el que empaqueta Addin (nombre NEVEN64.xll). NEVEN-SIM no se toca.
- Sin Excel cerrado no se puede copiar el XLL/DLL (bloqueados); el punto de control ya lo exige.

## (e) Ficheros que viajan (manifiesto, SHA256 truncado)
| Origen (worktree) | Destino | Hash origen | Hash prod actual |
|---|---|---|---|
| src\startup\neven_http_server.py | C:\NEVEN\startup\neven_http_server.py | BA9753B4459EC7CA | 2F74824D39C364D4 |
| src\TaskPane\start_studio.py | C:\NEVEN\taskpane\start_studio.py | 2D6D3D2445C2E5B0 | B334A6C4C308C326 |
| src\TaskPane\start_http_server.py | C:\NEVEN\taskpane\start_http_server.py | F97F8E84DE6FEA44 | DB0460E54686BFCF |
| src\TaskPane\taskpane.html | C:\NEVEN\taskpane\taskpane.html | ED4B6F8F0C9CDA21 | F7F78DEEDE874FA1 |
| src\TaskPane\taskpane.js | C:\NEVEN\taskpane\taskpane.js | B453F072D1CCE02E | A6761237B836F976 |
| src\TaskPane\neven-auth.js | C:\NEVEN\taskpane\neven-auth.js | 0EC3A8587C9A63BE | (nuevo) |
| src\TaskPane\laboratorio-econometria.html | C:\NEVEN\taskpane\laboratorio-econometria.html | 4CEC37FE44ADD54F | 785BCF4E86C7EF57 |
| build: NEVEN64.xll | C:\NEVEN\NEVEN64.xll | (tras compilar) | (calcular al respaldar) |
| build: NEVENRibbon.dll | C:\NEVEN\NEVENRibbon.dll | (tras compilar) | (calcular al respaldar) |

- Motivos: servidor + start_studio (motores opcionales, SEC-01/03), taskpane.html carga neven-auth.js y lleva la meta neven-token (hecho 3), taskpane.js usa /api/engines nuevo, start_http_server.py cambio de 3 lineas, laboratorio-econometria.html cambio en SEC-01. Todos UTF-8; copiar con File.Copy (INV-TF-03). Respaldar tambien los destinos existentes antes de copiar; neven-auth.js es nuevo (restauracion = borrarlo).
- No viajan: libreria .R y sidecars JSON (sin cambios desde f444dc7; P2 INV-LR/INV-SJ no aplican), neven-config.json (no se modifica), Audiobook\*, AgentService\static\agent.html, audiobook.js (ver abierta 1), ayuda.js/chart-*.js/etc. de taskpane (sin cambios en repo).
- Tras copiar: borrar C:\NEVEN\startup\__pycache__ y C:\NEVEN\taskpane\__pycache__; reiniciar servidor y Excel. Ontologia: P2 INV-SB-06 (secreto + Host/Origin) es justo lo que se activa; INV-TF-04 (sin syntax error JS): 
ode --check sobre taskpane.js y neven-auth.js antes de copiar.

## Decisiones abiertas
1. Audiobook (Audiobook\*, udiobook.js, gent.html): produccion tiene versiones de commits anteriores a f444dc7 y el repo trae cambios posteriores (marker_parser, markdown_to_ssml...). No hay evidencia de que taskpane.html nuevo exija el audiobook.js nuevo ni de que el servidor de audiobook (otro proceso) sea el que fallo. Propuesta: no desplegar; revisar si el usuario ve fallos en Audiobooks. Sin evidencia -> abierta.
2. ControlJulia.exe sin el fix c5175ca: opcional recompilar. Propuesta: no.
3. Si prod 	askpane.html/	askpane.js tienen ediciones locales ajenas al repo no se pudo establecer (comparacion contra el historial incompleta); el respaldo previo las conserva.
4. HTTPS: el .vbs del escritorio hay que cambiarlo a https (lo decide el usuario).
