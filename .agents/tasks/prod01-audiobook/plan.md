# Implementation Plan: PROD-01 / A-02 + SEC-16 (servidor de audiolibros)

Worktree: `F:\ANTIGRAVITY\2026\NEVEN\.worktrees\prod01-audiobook` (rama `prod01-audiobook`, base master be74bd3). Todas las rutas `src\...` son relativas al worktree. Commits incrementales, sin push ni merge. No se escribe en `.kiro\contexto\CHAT.md`.

## Decisiones (evidencia)

**Puerto: 5557, por defecto en el codigo, clave opcional `Audiobook.port` en `neven-config.json`.**
Busqueda en todo `src` (python, js, cc, h, bat, ps1, json, yaml, xml) de puertos 4-5 cifras. Ocupantes encontrados:
- 5555 Studio (`startup\neven_http_server.py:577`, `Core\src\basic_functions.cc`, `Ribbon\ribbon_connect.h`, manifiestos, `StudioEndpoint.h`).
- 5556 `fallbackPort` de Studio (`neven-config.template.json:56`, los 3 servidores `:578/:666`) y AgentService (`AgentService\neven_ai_service.py:1207`, `package.json`, `sideload.ps1`, `agent.html`, `INV-AS-03` P3:205).
- 1234 Pluto/LM Studio (`ViewerManager.h`), 1235 (`scripts\run_pluto.jl`), 4200 (`libreria\PYTHON\quarto_functions.py:83`), 5432, 11434 (clientes de BD y Ollama), 8080 (solo CLI/modulos sueltos de `src\Audiobook`: `main_server.py`, `server\http_server.py`, `pipeline.py:489`, `start_server.py`; no los arranca ningun servicio de NEVEN).
- 5557 no aparece en `src` fuera de `OfficeTypes\*.tlh` (constantes de la type library, no son puertos). En esta maquina solo escuchan 5555 (127.0.0.1) y 5040; `netsh` no excluye 5557.

Configuracion de produccion (`C:\NEVEN\neven-config.json`): secciones `NEVEN, WebView2, Pluto, TaskPane, Standalone, RAG, AI...`, sin `Audiobook`. Con un valor por defecto en el codigo y la clave opcional, **el usuario no edita nada y no hace falta tocar la config de produccion** (decision 1 del usuario). El despliegue declara en el manifiesto que `neven-config.json` no se modifica. La plantilla `Install\neven-config.template.json` si recibe `"Audiobook": {"port": 5557}` para instalaciones nuevas.

**Sin otro lanzador:** el servidor se sigue iniciando con el boton de la pestana (`POST /api/audiobook/start` del servidor principal). `start_audiobook_server.bat` deja de fijar el puerto.

**Alcance (decision 2 del usuario): A-02 + cierre de SEC-16.** Mecanismo de autenticacion = el de SEC-01, sin segundo esquema: cabecera `X-NEVEN-Token`, `hmac.compare_digest`, Host y Origin locales con el puerto exacto.

**Decision del usuario (delegada y fijada por el orquestador): opcion (b).** Por defecto el servidor escucha solo en `127.0.0.1`. `Audiobook.lan=true` (booleano opcional en `neven-config.json`, ausente = false) vuelve a escuchar en `0.0.0.0`, con aviso visible en la interfaz (banner en la pestana a partir de `lan:true` en `/api/health`) y aviso en el log. La autenticacion aprobada aplica en **los dos modos**. El token de un solo uso en el QR queda fuera: la descarga por QR nunca funciono y arreglarla es de A-03. Con bind loopback `/api/qr` responde 409 `lan_disabled` con su motivo; con `lan=true` se queda como hoy (IP de LAN y puerto propio), sin arreglarlo.

**Estado de SEC-16 que se declara en el informe:** CERRADO en el modo por defecto; REDUCIDO con `lan=true`. Riesgo residual con `lan=true` (a documentar en `src\SECURITY.md` con su condicion de cierre): las rutas exentas (`GET /api/health`, `GET /api/download/<f>`, `/download`, `/`) son accesibles desde la red local sin secreto; se cierra con el token de descarga de un solo uso en el QR (seguimiento junto a A-03) o desactivando `lan`.

**Como obtiene el secreto el TaskPane:** `audiobook.js` corre en la pagina que sirve el 5555, que ya trae `<meta name="neven-token">`. `neven-auth.js` solo anade la cabecera a peticiones del mismo host (`isLocalApi`, `u.host === window.location.host`), y el 5557 es otro host, asi que `audiobook.js` anade la cabecera el mismo leyendo ese meta. Si el meta no existe, o el servidor responde 401/403, la pestana muestra el motivo ("Falta el secreto de sesion: recargue NEVEN Studio"); nunca falla en silencio.

**Como obtiene el secreto el servidor de audiolibros:** lee el mismo fichero de secreto que publica el servidor principal (`%LOCALAPPDATA%\NEVEN\session.token`, o `tokenFile` de la config, que el servidor principal pasa por la variable `NEVEN_TOKEN_FILE` al lanzar al hijo). Lo relee en cada peticion (cache por mtime), de modo que si el servidor principal se reinicia y rota el secreto, el de audiolibros acepta el nuevo sin reiniciar. Sin fichero o vacio: rechaza con 401 `token_unavailable` (falla cerrado). Riesgo residual declarado: cualquier proceso del mismo usuario puede leer el fichero (instalacion de un usuario por maquina, `SECURITY.md`), y el secreto esta en el HTML del origen 5555 (SEC-04, ya documentado en INV-SB-06).

**Origen permitido:** solo el puerto real del servidor principal, que el hijo recibe en `NEVEN_STUDIO_PORT` (puede ser 5556 si Studio cayo al fallback). Si se arranca a mano sin esa variable, acepta `TaskPane.port` y `fallbackPort` de la config.

**Se mantiene fuera (A-03):** endpoint de descarga, `.m4a/.m4b`, `commonpath`, quitar el fallback por prefijo, `href` sin codificar, resto de URLs a rutas relativas, procedimiento manual de seis pasos. **Solapa minimo e inevitable, incluido a proposito:** la llamada `fetch('http://localhost:5555/api/audiobook/start')` de `audiobook.js:119` (5555 sirve https) se pasa a ruta relativa, porque sin eso el boton Iniciar no funciona y la comprobacion del usuario (iniciar una conversion) no puede pasar. Las descargas `GET /api/download/<f>` quedan exentas de token (no pueden llevar cabecera desde un enlace) pero siguen bajo el control de Host/Origin y de loopback; A-03 las revisa.

**Riesgo a verificar en produccion:** la pagina https del 5555 llama a `http://localhost:5557`. Chromium/WebView2 no bloquea contenido mixto hacia loopback, pero es la hipotesis SEC-17 y se comprueba en el paso 12. Si falla, el servidor puede servir https con los `certPath/keyPath` existentes (seguimiento, no en este plan).

## Invariantes de ontologia
`INV-SB-01..05` no cambian (mutex, utf-8, `/api/query`, rate limiter, contexto consumible). `INV-SB-06` solo se amplia con el endpoint de estado. `INV-AS-03` (5556 para AgentService) se respeta sin cambios. P3 no tiene entidad de audiolibros: se **anade** una (INV-AB-01..04) en el paso 9, y la ontologia se actualiza en el mismo commit que el codigo. Reglas YAML: comillas simples en paths, validar con `python -c "import yaml; yaml.safe_load(open(r'...', encoding='utf-8'))"`.

## Diseno

### Puerto y errores de bind (`neven_audiobook_server.py`)
- `resolve_port(args_port, config_path)`: precedencia `--port` > `Audiobook.port` > 5557. Ruta de config: `--config` o `<dir padre de Audiobook>\neven-config.json`. Debe ser entero 1024-65535 y no estar en `{TaskPane.port, TaskPane.fallbackPort, 5555, 5556}`; si no, sale con codigo 2 y mensaje en stderr y log que nombra la clave y el valor.
- Sin opcion `--host`. El host es `127.0.0.1`, salvo que la config tenga `Audiobook.lan` igual a `true` (debe ser booleano; otro tipo -> salida 2 con mensaje), en cuyo caso es `0.0.0.0`, con `WARNING` en stderr/log ("expuesto a la red local; los endpoints /api exigen secreto, las descargas no"). Se sustituye `app.run(host='0.0.0.0')` por `werkzeug.serving.make_server(host, port, app, threaded=True)` dentro de `try/except OSError`: puerto ocupado -> mensaje `[NEVEN Audiobook] ERROR: el puerto N esta ocupado (...)` a stderr y salida con codigo 3. Luego `serve_forever()`.
- `GET /api/health` devuelve `{status, service:'neven-audiobook', version, port, studio_port, pid, lan}` (sin secretos). Ojo: `routes.py:1245` define otro `/api/health` (`version 0.1.0`, sin `service`); gana el del `app`, y un test lo fija.
- `/api/system` y `/api/qr` usan el puerto real en lugar de `DEFAULT_PORT`; `/api/qr` responde 409 `lan_disabled` si `lan` es false. El banner muestra "escucha solo en 127.0.0.1" o el aviso de LAN.

### Autenticacion (`Audiobook\neven_local_auth.py`, nuevo, solo libreria estandar)
Mismas reglas que `startup\neven_http_server.py:486-545`: `TOKEN_HEADER`, `host_is_local`, `origin_is_local`, `token_matches` (constant-time), resolucion del fichero de secreto. `install_guard(app, own_port, studio_ports, token_file)`:
- `before_request`, orden: (1) Host debe ser `localhost|127.0.0.1|[::1]:<puerto propio>` si no 403 `forbidden_origin` (con `lan=true` esta comprobacion solo se aplica a rutas no exentas, para que las descargas lleguen por la IP de LAN; las no exentas exigen ademas el secreto); (2) si hay Origin, debe ser local en un puerto de Studio, si no 403; (3) `OPTIONS` -> 204 con cabeceras CORS solo si el Origin es valido; (4) si la ruta empieza por `/api/` y no esta exenta, exige token valido, si no 401 `auth_required` (o `token_unavailable`).
- Exentas: `GET /api/health`, `GET /api/download/<ruta>` y las paginas `/`, `/download`. Cualquier otra ruta, incluida cualquier ruta futura, queda protegida por defecto (lista de exencion, no de proteccion).
- `after_request`: `Access-Control-Allow-Origin` = el Origin recibido (nunca `*`), `Vary: Origin`, `Allow-Headers: Content-Type, X-NEVEN-Token`. Se elimina `CORS(app, origins ['*'])` de `create_app`.
- Rechazos se registran sin cuerpo ni cabeceras (nunca la clave de DeepL ni el secreto). El servidor no registra cuerpos de peticion.

### Arranque, vida y logs (`startup\neven_http_server.py`, solo esta copia)
`_handle_audiobook_start` solo existe en `startup\neven_http_server.py:2575` (ruta en `:1479`); las copias `TaskPane\` y `ControlPython\startup\` no tienen el endpoint, asi que **no se parchean** (se verifico con grep; B-08 las sincroniza).
- `_audiobook_port()`: lee `Audiobook.port` de `neven-config.json` (misma ruta que usa `:2690`, `dirname(staticDir)\neven-config.json`), por defecto 5557.
- `POST /api/audiobook/start` (ya exige token por el guard de POST): (a) si no existe el script -> 404 como hoy; (b) sonda `GET http://127.0.0.1:<port>/api/health` (timeout 2 s, `http.client`): `service=='neven-audiobook'` y `studio_port` igual a `_server_port` -> 200 `already_running`; mismo servicio con otro `studio_port` -> 409 `studio_port_mismatch` con instruccion; (c) algo escucha pero no es el servicio (connect_ex==0 sin health valido) -> 409 `port_in_use`, nombra el puerto y la clave `Audiobook.port`, **no lanza nada**; (d) libre -> `Popen` con `stdout/stderr` a `audiobook-server.log` en el directorio de logs del servidor principal (el mismo que usa `_log`; el implementador lo lee en el modulo), `env` con `NEVEN_STUDIO_PORT=<_server_port>` y `NEVEN_TOKEN_FILE=<_token_file_path()>`, guarda el `Popen` en `_audiobook_proc` y responde 200 `starting` sin bloquear (el servidor principal es un `HTTPServer` de un hilo).
- Nuevo `GET /api/audiobook/status` -> `{state, port, detail}` con `state` en `running | starting | port_in_use | failed | not_running`. `failed` cuando el hijo salio: `detail` incluye codigo de salida y las ultimas lineas del log. Lo calcula en vivo con la misma sonda; el connect a ciegas desaparece.
- `_config.get("audiobookDir", r"C:\NEVEN\Audiobook")` en lugar de la ruta fija, con el mismo valor por defecto, para poder probar con servidores reales.

### Cliente (`TaskPane\audiobook.js`)
`AUDIOBOOK_PORT` pasa a `let` con 5557 por defecto; al iniciar el modulo lee `/api/audiobook/status` (ruta relativa) y toma `port`. `abFetch(url, init)` anade `X-NEVEN-Token` desde el meta y, ante 401/403 o falta del meta, muestra el mensaje (`showToast` + texto de estado). Muestra un banner de aviso si `/api/health` trae `lan:true`. Sustituye los 10 `fetch(${AUDIOBOOK_API_BASE}...)` (`:76, 197, 287, 304, 357, 392, 487, 504, 541, 676`). `startServer` usa `/api/audiobook/start` relativo (`:119`), luego sondea `/api/audiobook/status` cada 1 s hasta 20 s y muestra `detail` si `state` es `failed` o `port_in_use`. `showQR` pide la imagen con `abFetch` como blob y muestra el 409 `lan_disabled` en el modal en vez de la imagen (con `lan=true` la pide como hoy). `download_url` (`:604`) se queda como esta (A-03).

## Pasos

- [ ] 1. Crear `src\Audiobook\neven_local_auth.py` con las funciones y `install_guard` descritos.
      Files: `src\Audiobook\neven_local_auth.py`
      Verify: `python -c "import sys; sys.path.insert(0,'src/Audiobook'); import neven_local_auth"` sin error. Commit.

- [ ] 2. Reescribir arranque, puerto y bind de `neven_audiobook_server.py`: `DEFAULT_PORT=5557`, `resolve_port`, `--config`, `make_server` a 127.0.0.1 con codigos de salida 2 y 3, `install_guard` en lugar de `CORS('*')`, `/api/health` ampliado, `/api/system` y `/api/qr` sin LAN, banner. Actualizar `start_audiobook_server.bat` (quitar `--port 5556`, lineas 4, 12, 34, 38) y su texto.
      Files: `src\Audiobook\neven_audiobook_server.py`, `src\Audiobook\start_audiobook_server.bat`
      Depends on: 1
      Verify: `python src\Audiobook\neven_audiobook_server.py --port 5599` arranca y `Invoke-RestMethod http://127.0.0.1:5599/api/health` devuelve `service=neven-audiobook`; se detiene con Ctrl+C / `Stop-Process`. Commit.

- [ ] 3. Servidor principal: `_audiobook_port`, nuevo `_handle_audiobook_start`, `GET /api/audiobook/status`, `audiobookDir` configurable. Solo `src\startup\neven_http_server.py` (rutas `do_GET` y `do_POST` junto a `:1479`).
      Files: `src\startup\neven_http_server.py`
      Depends on: 2
      Verify: `python src\scripts\run_python_tests.py` sin fallos nuevos (los de `test_sec_01_03_http_security.py` siguen en verde en las 3 copias). Commit.

- [ ] 4. Cliente: cambios de `audiobook.js` descritos (puerto, `abFetch`, mensajes, `startServer`, `showQR`). Nada de A-03 mas alla de la llamada de `startServer`.
      Files: `src\TaskPane\audiobook.js`
      Depends on: 3
      Verify: `node --check src\TaskPane\audiobook.js` (si node no esta, `python -c` no sirve: usar el comprobador que ya use el repo; si ninguno, declararlo) y revision de que ningun `fetch(` a `AUDIOBOOK_API_BASE` queda sin `abFetch`. Commit.

- [ ] 5. Plantilla de configuracion: anadir `"Audiobook": {"port": 5557}` a `src\Install\neven-config.template.json` (el JSON debe seguir valido; no hay credenciales).
      Files: `src\Install\neven-config.template.json`
      Verify: `python -c "import json; print(json.load(open(r'src/Install/neven-config.template.json', encoding='utf-8'))['Audiobook'])"` imprime `{'port': 5557}`. Commit.

- [ ] 6. Tests nuevos con servidores reales: `src\tests\test_audiobook_server_prod01.py` (ver lista abajo). Se ejecutan con subprocesos `python neven_audiobook_server.py` y con el servidor principal `startup` cargado por `importlib` como en `test_sec_01_03_http_security.py:43-71`.
      Files: `src\tests\test_audiobook_server_prod01.py`
      Depends on: 1-5
      Verify: `python -m pytest src\tests\test_audiobook_server_prod01.py -c src\pytest.ini` todos pasan; luego `python src\scripts\run_python_tests.py` sin fallos nuevos (14 esperado-fallo de `src\tests\python_baseline_failures.txt`, parado el servidor de produccion por el mutex). Commit.

- [ ] 7. Suite completa de C++: `ctest` (438 de 438) desde el directorio de build con cmake/ctest de `C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin` (no esta en el PATH). El cambio no toca C++; se corre para confirmar la linea base.
      Verify: `438/438 passed`, salida redirigida a fichero desde un `.ps1`.

- [ ] 8. Documentacion de seguridad: `src\SECURITY.md` (fila nueva: servidor de audiolibros en 127.0.0.1:5557, token y Origin, `Audiobook.lan`, SEC-16 cerrado por defecto y reducido con `lan=true`, riesgo residual de las rutas exentas con su condicion de cierre, riesgo residual del fichero de secreto) y la fila SEC-16 del registro de la auditoria solo si el repo la mantiene en el worktree (si esta solo en `.agents`, no se toca).
      Files: `src\SECURITY.md`
      Verify: `git diff --stat` solo muestra ese fichero. Commit.

- [ ] 9. Ontologia: en `neven-ontology-p3.yaml` anadir la entidad `audiobook_server` con INV-AB-01 (puerto propio de la config, defecto 5557, disjunto de `TaskPane.port`, `fallbackPort`, 5556), INV-AB-02 (127.0.0.1 salvo `Audiobook.lan=true` explicito, con aviso), INV-AB-03 (endpoints `/api/*` salvo la lista de exencion exigen `X-NEVEN-Token` y Origin/Host locales), INV-AB-04 (fallo de bind visible: codigo de salida, log y `GET /api/audiobook/status`; nunca DEVNULL). En `neven-ontology-p2.yaml` ampliar INV-SB-06 con el endpoint de estado y la variable `NEVEN_TOKEN_FILE`. Comillas simples para paths.
      Files: `src\docs\ontologia\neven-core\neven-ontology-p3.yaml`, `src\docs\ontologia\neven-core\neven-ontology-p2.yaml`
      Verify: `python -c "import yaml; [yaml.safe_load(open(f, encoding='utf-8')) for f in (r'src/docs/ontologia/neven-core/neven-ontology-p2.yaml', r'src/docs/ontologia/neven-core/neven-ontology-p3.yaml')]; print('OK')"` imprime OK. Commit.

- [ ] 10. Preparar el despliegue: copiar `Deploy-NEVEN.ps1`, `Rollback-NEVEN.ps1` y el formato de `manifest.json` desde `.agents\tasks\fix-https-julia\deploy\` (y `Verify-NEVEN.ps1` de `deploy-prod-5fac7fd`) a `.agents\tasks\prod01-audiobook\deploy\`; generar el manifiesto con los ficheros de abajo (hash de origen y de destino actual). Ejecutar `Deploy-NEVEN.ps1 -DryRun -Manifest` y `Rollback-NEVEN.ps1 -DryRun -Manifest`. El script debe: negarse si hay `EXCEL.EXE`, parar `python ...start_studio.py` y cualquier `python ...neven_audiobook_server.py` (por linea de comandos), crear `C:\NEVEN_backup_<AAAAMMDD-HHMM>\` verificado por hash, copiar con `[System.IO.File]::Copy`, borrar `__pycache__` en `C:\NEVEN\Audiobook`, `C:\NEVEN\startup`, y verificar hashes de destino. Si un hash de destino actual no coincide con el de be74bd3, se declara en el manifiesto y se pausa.
      Verify: ambos `-DryRun` terminan sin errores y listan los mismos ficheros.

- [ ] 11. **PUNTO DE CONTROL** (`send_message` severity `warning`): mostrar manifiesto, copia de seguridad y vuelta atras en seco; declarar que `neven-config.json` NO se modifica; pedir cerrar Excel. Aceptar cualquier respuesta afirmativa en lenguaje natural. Solo entonces ejecutar el despliegue real.

- [ ] 12. Verificacion en produccion tras desplegar (sin leer ni imprimir el secreto ni la clave de terceros): `https://localhost:5555/health` -> 200 (comprobar tambien con `Get-NetTCPConnection -LocalPort 5555 -State Listen` si curl no responde); lanzar `start_studio.py`, `POST /api/audiobook/start` con el secreto leido del fichero sin mostrarlo, `GET /api/audiobook/status` -> `running`; `GET http://127.0.0.1:5557/api/health` -> `neven-audiobook`; `Get-NetTCPConnection -LocalPort 5557 -State Listen` muestra solo `127.0.0.1`; `POST /api/upload` sin secreto -> 401. Si algo falla y no se arregla en el acto: `Rollback-NEVEN.ps1 -Manifest` y confirmar por hash.

- [ ] 13. Peticion al usuario por `send_message`: abrir NEVEN Studio, pestana Audiolibros, comprobar que ya no dice "Servidor no disponible" (pulsar Iniciar servidor si hace falta) y que puede iniciar una conversion sencilla; confirmar que R.ACP, J.ACP, P.ACP, el Ribbon y el panel de Studio siguen funcionando. Informar que SEC-16 queda CERRADO por defecto y REDUCIDO con `Audiobook.lan=true`, y que el QR al movil no se arregla aqui (A-03).

## Tests nuevos (`src\tests\test_audiobook_server_prod01.py`)
Fixtures: puerto libre via `socket.bind(('127.0.0.1',0))`, secreto en un fichero temporal (`NEVEN_TOKEN_FILE`), `NEVEN_STUDIO_PORT`, subproceso real del servidor de audiolibros con carpetas temporales de uploads/output, espera por `/api/health` y limpieza por pid. `importorskip('flask')` (el runner lista los skips con motivo).
1. **No comparten puerto:** servidor principal real (`startup`) y servidor de audiolibros real vivos a la vez en puertos distintos, cada uno responde su identidad; la plantilla de config tiene `Audiobook.port` fuera de `{TaskPane.port, fallbackPort, 5556}`; el `--port` por defecto de `neven_ai_service.py` sigue siendo 5556 y `DEFAULT_PORT` del audiolibros es 5557; la config con `Audiobook.port` igual a `fallbackPort` hace salir al servidor con codigo 2 y mensaje.
2. **Solo 127.0.0.1 por defecto; `lan=true` es explicito:** parsear `netstat -ano -p tcp` filtrando el pid del hijo: la direccion local en estado LISTENING es `127.0.0.1:<puerto>` y no existe `0.0.0.0:<puerto>` ni `[::]`. Con `Audiobook.lan=true` en otro subproceso: escucha en `0.0.0.0`, `/api/health` trae `lan:true`, el log contiene el aviso, y aun asi sin secreto los endpoints de subida/generacion/clave dan 401 y con Origin ajeno 403 (la autenticacion aplica en los dos modos). `lan` no booleano -> salida 2.
3. **Puerto ocupado = error visible:** (a) un socket ocupa el puerto: el servidor sale con codigo 3 y stderr/log dicen que el puerto esta ocupado; (b) un impostor HTTP en el puerto que contesta 200 en `/api/health` sin `service`: `POST /api/audiobook/start` del servidor principal real devuelve 409 `port_in_use`, no lanza proceso, y `GET /api/audiobook/status` da `port_in_use`; (c) puerto libre: `start` -> `starting`, `status` pasa a `running`, segundo `start` -> `already_running`; (d) config con puerto reservado: el hijo sale con 2, `status` da `failed` y `detail` incluye el motivo y el codigo de salida.
4. **Autenticacion con servidor real:** sin secreto, `POST /api/upload`, `/api/generate`, `/api/extract`, `/api/generate-from-markdown`, `/api/markdown/upload`, `PUT /api/markdown/x`, `POST /api/translate/deepl/configure` (con una clave centinela falsa), `POST /api/serve` y `GET /api/system`, `/api/jobs` -> 401 y no ejecutan nada (carpeta de uploads vacia, `/api/jobs` con secreto vacio, centinela ausente del log). Con secreto correcto la peticion llega al manejador (400 por cuerpo vacio, no 401).
5. **Cobertura por construccion:** con `create_app()` y `app.url_map`, toda regla `/api/*` fuera de la lista de exencion responde 401 sin secreto (atrapa rutas futuras).
6. **Origin y Host:** secreto valido + `Origin: https://evil.example` -> 403 sin ejecutar; `Origin: http://localhost:<otro puerto>` -> 403; Host ajeno (`evil.example:<puerto>`) -> 403; `Origin` del puerto de Studio -> 200 con `Access-Control-Allow-Origin` igual al Origin y nunca `*`; preflight `OPTIONS` desde origen ajeno sin ACAO.
7. **Rotacion del secreto:** reescribir el fichero de secreto: el viejo se rechaza y el nuevo se acepta sin reiniciar; fichero ausente -> 401 `token_unavailable`.
8. **Paridad con SEC-01:** tabla de entradas para `host_is_local`, `origin_is_local`, `token_matches` frente a las de `startup\neven_http_server.py` dan los mismos resultados.
9. **Secreto de terceros:** tras `deepl/configure` con centinela, el centinela no esta en `audiobook-server.log` ni en stdout/stderr del hijo.
10. **Identidad de health:** `GET /api/health` devuelve `service=='neven-audiobook'` (no el health de `routes.py`).

## Despliegue: que copiar
Origen (worktree) -> destino (`C:\NEVEN\`), con hash de origen y destino actual en el manifiesto y copia de seguridad por hash:
- `src\Audiobook\neven_local_auth.py` -> `Audiobook\neven_local_auth.py` (nuevo; sin copia de seguridad, la vuelta atras lo borra)
- `src\Audiobook\neven_audiobook_server.py` -> `Audiobook\neven_audiobook_server.py`
- `src\Audiobook\start_audiobook_server.bat` -> `Audiobook\start_audiobook_server.bat`
- `src\startup\neven_http_server.py` -> `startup\neven_http_server.py` (la produccion usa esta ruta, no `taskpane\`)
- `src\TaskPane\audiobook.js` -> `taskpane\audiobook.js`
- `src\docs\ontologia\neven-core\neven-ontology-p2.yaml` y `p3.yaml` -> `docs\ontologia\neven-core\` (si existe la carpeta)
No se copia: `neven-config.json` (sin cambios; si apareciera la necesidad, backup previo y declaracion en el manifiesto), copias `TaskPane\neven_http_server.py` y `ControlPython\startup\...`, `api\routes.py`, NEVEN-SIM, binarios C++. Ficheros `.py` UTF-8 sin BOM, copiados con `[System.IO.File]::Copy`.

## Digest
Verificado leyendo codigo y entorno (no se edito ninguna fuente):
- `src\Audiobook\neven_audiobook_server.py`: `DEFAULT_PORT = 5556` (`:29`), `CORS(app, origins ['*'])` (`:38-45`), `/api/health` (`:67`), `/api/system` usa `DEFAULT_PORT` (`:80`), `/api/qr` usa `get_local_ip()` y `DEFAULT_PORT` (`:128-140`), `main()` con `app.run(host='0.0.0.0', ...)` (`:376-382`), banner `print_banner`. Cubre: tests 1-10.
- `src\Audiobook\api\routes.py`: `create_api_blueprint(upload_folder, output_folder)`; rutas sensibles `:243 /upload, :288 /generate, :412 /extract, :486/:504 /markdown, :524 /markdown/upload, :592 /generate-from-markdown, :1221 /translate/deepl/configure, :1273 /serve`; segundo `/health` (`:1245`) y `/system` (`:1253`). No se modifica. `configure_deepl` no registra la clave (`:1221-1231`).
- `src\Audiobook\start_audiobook_server.bat`: `python neven_audiobook_server.py --port 5556` (`:38`).
- `src\startup\neven_http_server.py`: secreto `TOKEN_HEADER`, `_init_session_token`, `_host_is_local`, `_origin_is_local`, `_token_matches` (`:486-545`); `_guard_local/_guard_token` (`:855-875`); `do_POST` aplica ambos guard a todo POST (`:~1450`); ruta `api/audiobook/start` (`:1479`); `_handle_audiobook_start` (`:2575-2630`) con `connect_ex(('127.0.0.1', 5556))` y `stdout/stderr=DEVNULL`; servidor `HTTPServer` de un hilo (`:5122`); `start_server` (`:5094`); la config que recibe es la seccion TaskPane, el config completo se lee de `dirname(staticDir)\neven-config.json` (`:2690`). Las otras dos copias (hash `C48150...` TaskPane, `1A639C...` ControlPython; startup `BA9753...`) no contienen `audiobook/start`.
- `src\TaskPane\audiobook.js`: `AUDIOBOOK_PORT = 5556` (`:20`), `fetch('http://localhost:5555/api/audiobook/start')` (`:119`), fetches a `AUDIOBOOK_API_BASE` en `:76,197,287,304,357,392,487,504,541,676`, QR por `<img src>` (`:685`), `download_url` (`:604`).
- `src\TaskPane\neven-auth.js`: parchea `fetch` solo para el mismo `host` (no cubre el 5557).
- `src\Install\neven-config.template.json`: `TaskPane.port 5555`, `fallbackPort 5556` (`:55-56`), sin seccion `Audiobook`.
- `src\tests\test_sec_01_03_http_security.py`: patron de fixture con servidor real y las 3 copias; sus referencias a `http://localhost:5556` como origen ajeno siguen siendo validas.
- Comandos: build C++ y tests con cmake/ctest del path de VS2022 (ver paso 7); Python `python src\scripts\run_python_tests.py` (usa `src\pytest.ini`, baseline en `src\tests\python_baseline_failures.txt`, 14 esperados). Flask 3.1.3 y flask_cors instalados. No ejecutado: ctest y la suite Python (no se corrieron en esta fase de planificacion).
- Produccion: `C:\NEVEN\Audiobook` existe; 5555 escuchando en 127.0.0.1; 5557 libre.
