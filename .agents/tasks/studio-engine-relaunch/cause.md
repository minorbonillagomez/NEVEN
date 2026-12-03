# Causa y diseno: Studio no recupera un motor R tras el Zombie cleanup

Base: worktree `.worktrees/studio-engine-relaunch` en `a5f9110`. Rutas relativas a `src/` del worktree. No se edito codigo del repositorio ni se toco C:\NEVEN, servicios ni CHAT.md.

## (a) Causa

### Lo que ocurre (demostrado por codigo y por los hechos medidos)
1. Studio arranco con Excel abierto y lanzo sus motores en `\\.\pipe\neven_<lang>` (`TaskPane/start_studio.py:1104-1115`, `launch_control` 628-694) y cacheo un PipeClient por idioma en `pipe_factory` (`_connect_engines`, 1133-1160).
2. Al abrir Excel, el XLL ejecuta `taskkill /F /IM ControlR.exe /T` (y Julia/Python) en `Core/src/rj2xcl.cc:450-452` (invariante INV-CORE-02). Mata los motores de Studio. `monitor_processes` (`start_studio.py:943-987`) solo escribe `ControlR.exe exited with code 1`; no relanza y trabaja con una instantanea del dict (linea 966).
3. Nadie en Studio vuelve a lanzar un motor. `_get_pipe_client(reconnect=True)` (`startup/neven_http_server.py:930-978`) solo redescubre pipes: `_discover_pipe` (289-343) busca `neven_<lang>` y luego el patron del XLL. Si no encuentra uno conectable lanza `KeyError`, `datalab_handler.py:313-316` lo convierte en "El motor R no esta disponible. Verifique que ControlR.exe este activo." y la factory queda sin entrada (`neven_http_server.py:964-967`). Cada peticion posterior repite el mismo camino. Es el "segundo arreglo": el arreglo anterior (6/109/232/233 + invalidar factory) solo cubria reintentar contra un pipe que existiera.

### Hipotesis "pipe del XLL de instancia unica": REFUTADA por el codigo
- `Common/IPC/pipe.cc:218-225`: `CreateNamedPipeA(..., nMaxInstances = Constants::kMaxPipeCount, ...)`, con `kMaxPipeCount = 4` (`Common/Constants.h:55`). No es instancia unica.
- `ControlR/src/controlr.cc:698-707`: ControlR crea el pipe `-M`, una instancia `-CB` y **tres** instancias del pipe principal (la 1a bloqueante hasta que el XLL conecta). El comentario de la linea 707 dice literalmente "Extra instance for HTTP server".
- El XLL solo abre una conexion al pipe principal (`Core/src/language_service.cc:414`) y una a `-CB` (230-234). Quedan 2 instancias libres para Studio.
- `_discover_pipe` filtra bien el patron: `RJ2XCL2-PIPE-R-<pid>` sin `-CB`/`-M` (`neven_http_server.py:326-338`; el nombre sale de `language_service.cc:135`).

### Experimento local (sin tocar produccion)
Lanzar un `ControlR.exe` de prueba fue bloqueado por Kiro; no se eludio. En su lugar `.agents/tasks/studio-engine-relaunch/exp_pipe_share.py` crea un servidor de pipe falso con `win32pipe` (nombre `RJ2XCL2-PIPE-R-999991`, pid inexistente; nada que ver con los pipes reales), imita `controlr.cc` (CB + N instancias principales, `nMaxInstances`, modo mensaje, `DisconnectNamedPipe`+`ConnectNamedPipe` al cerrar un cliente como `Pipe::Reset`), ocupa una instancia con un "XLL" falso (`CreateFile` igual que `language_service.cc:414`) y ejecuta, importandolos del worktree, `_probe_pipe`, `_discover_pipe` (con `neven_r` de produccion enmascarado) y `PipeClient.connect`. Comando: `python exp_pipe_share.py <max_instancias> <instancias_principales>`.

| Caso | WaitNamedPipe (no conecta) | `_discover_pipe` | `PipeClient.connect` |
|---|---|---|---|
| `4 3` (topologia real de ControlR) | instancia libre | encuentra `RJ2XCL2-PIPE-R-999991` | OK |
| `1 1` (hipotesis instancia unica) | 121 (ocupada) | encuentra el pipe (`_probe_pipe` trata 231 como existente) | FALLA, 231 "Todas las instancias en uso" |

Conclusiones:
- A nivel de transporte, compartir el pipe del XLL es viable con la topologia real (`4 3`), y `_discover_pipe`/`PipeClient` lo encuentran y conectan. El unico caso que reproduce "descubierto pero inconectable" es el de instancia unica, que el codigo descarta.
- **No se demostro por que fallo la conexion real a `RJ2XCL2-PIPE-R-240776`.** Excel esta cerrado ahora (no hay pipe real que consultar) y `neven.log` no registra el lado de Studio. Candidatos no verificados: (1) DACL por defecto (`pipe.cc:225` pasa `NULL`): si Excel corre elevado, un Studio sin elevar solo obtiene lectura, `CreateFile` con GENERIC_WRITE da 5 y `_probe_pipe` lo trata como "no existe" (`neven_http_server.py:270-276`); (2) las instancias libres estaban consumidas o aun no creadas (ControlR crea las instancias 2 y 3 solo despues de que el XLL conecta, `controlr.cc:705-707`). La decision de abajo no depende de cual sea.
- Hallazgo adicional, defecto real: `_probe_pipe` (`neven_http_server.py:243-278`) y `start_studio._probe_pipe_once` (432-469) **conectan y cierran** el pipe. En `controlr.cc:233` cerrar el cliente de la instancia primaria (indice 1) llama a `Shutdown` (ExitProcess). `_get_engine_status` (346-362), que el TaskPane consulta, sondea con ese metodo: si sondea un ControlR recien relanzado antes de que el PipeClient de Studio conecte, puede matar el motor. `WaitNamedPipe` (usado en el experimento) distingue existente-libre / existente-ocupada (121) / inexistente (2) sin conectar. El relanzamiento exige corregir `_probe_pipe`.

## (b) Mecanismo elegido: relanzamiento bajo demanda por un supervisor de Studio

### Por que no compartir el pipe del XLL como solucion
- Esa sesion R es la de Excel: DataLab ejecuta `rm()`/`assign()` en su entorno (`_build_r_script`) y mezclaria estado con las funciones de las celdas; el callback `-CB` va al XLL.
- Muere con Excel (`controlr.cc:233`, cierre del cliente primario) y cambia de nombre cada vez (pid), y la causa de la falla real no esta demostrada.
- Studio necesita un motor propio igualmente cuando Excel esta cerrado. Se mantiene el pipe del XLL como ultimo recurso, no como camino principal.

### Alternativas
| | A. Relanzar en `monitor_processes` al detectar la muerte | B. **Bajo demanda desde el servidor (elegida)** |
|---|---|---|
| Carrera con el taskkill | El XLL mata R, Julia y Python en secuencia (`rj2xcl.cc:450-452`); relanzar ~1 s despues puede caer entre dos taskkill y morir otra vez | Se relanza cuando alguien lo necesita, normalmente mucho despues del arranque de Excel |
| Coste | Relanza los 3 motores en cada apertura de Excel (Julia con sysimage de 415 MB) aunque Studio no se use; Excel ya lanza otros 3 | Solo el idioma pedido |
| Bucle de fallos | Un motor que sale con codigo 1 se relanza sin fin; hace falta backoff | El mismo backoff, pero solo se dispara con peticiones |
| Mensaje al usuario | Ninguno; la 1a peticion durante el arranque falla igual | "Reiniciando motor R" con causa clara |
| Cambio | Solo `start_studio.py` | `start_studio.py` + `neven_http_server.py` + `datalab_handler.py` |

Se elige B. El servidor no puede lanzar procesos por si mismo (el lanzamiento vive en `start_studio.py`), asi que el supervisor se inyecta como callable en la config del servidor, igual que `pipe_client_factory` (`start_studio.py:916-928`, `neven_http_server.py:721-725`).

### Diseno
- `start_studio.py`: nueva clase `EngineSupervisor(config, executables, processes, pipe_factory)` con `ensure(lang) -> "ready" | "starting" | "unavailable"`. No bloquea (el servidor es `HTTPServer` de un solo hilo, `neven_http_server.py:5317`; bloquear detendria todas las peticiones).
  - "ready": existe `neven_<lang>` (comprobado con `os.listdir(r"\\.\pipe")`, sin conectar) y `pipe_factory[lang]` esta registrado.
  - "starting": hay un hijo propio vivo (`processes[lang].poll() is None`) o un hilo conector en curso.
  - Si no: relanza con `launch_control(exe, lang, config)` (ya construye `-p neven_<lang>`, `-r <R_HOME>`, PATH, JULIA_BINDIR), guarda el Popen en `processes` y arranca un hilo que sondea con `PipeClient.connect()` cada 0.5 s (mismo bucle que `_connect_engines`; sin sondeo de conexion previo) hasta `R/Python 60 s, Julia 300 s`, y entonces registra `pipe_factory[lang]` y vacia `_invalidated_pipe_langs` si procede.
  - Un lock y un estado por idioma garantizan un solo lanzamiento aunque lleguen varias peticiones.
  - Backoff: si el hijo sale antes de conectar, tras 3 fallos en 60 s devuelve "unavailable" durante 60 s (evita bucle con el taskkill del XLL o un ControlR roto). Registra con `_info/_error`.
  - `_connect_engines` del arranque pasa a usar el mismo metodo interno, para tener un solo camino de conexion.
- `neven_http_server.py`: `_get_pipe_client`, cuando el descubrimiento no da un pipe propio (`neven_<lang>`) y `_config["engine_relauncher"]` existe, llama a `ensure(lang)`:
  - "starting" -> `EngineStartingError(KeyError)` con `engine_starting = True` (los `except KeyError` existentes siguen valiendo).
  - "ready" -> redescubre.
  - "unavailable" -> sigue con lo que ya hacia (pipe del XLL si existe, si no `KeyError`).
  `_probe_pipe` pasa a `WaitNamedPipe` (sin conectar). `/api/{lang}` devuelve 503 con "reiniciando motor" cuando `engine_starting`.
- `datalab_handler.py`: ambos `except KeyError` (R: 313 y reconexion 330; Julia: 699 y 714) devuelven `{"status": "error", "code": "ENGINE_STARTING", "message": "Reiniciando el motor R; reintente en unos segundos."}` si `engine_starting`. Hoy la llamada con `reconnect=True` (330, 714) esta dentro de un `except Exception` y su `KeyError` acaba como "Error en ControlR: ..." (`R_ERROR`); hay que capturarla ahi.

### Compromisos
- La primera peticion tras el cleanup no devuelve slots: responde "Reiniciando motor" (~segundos de arranque de R; Julia puede tardar mas) y la siguiente funciona. Es el coste de no bloquear el servidor de un solo hilo. Una espera acotada (p. ej. 15 s) dentro de la peticion es posible si luego se pasa a `ThreadingHTTPServer`; no se propone ahora.
- El taskkill del XLL al arrancar Excel volvera a matar el motor propio; el siguiente uso lo relanza. Si la peticion cae durante el arranque de Excel (antes del taskkill) el motor relanzado puede morir de nuevo; el backoff lo contiene y el usuario reintenta.
- Python y Julia: el supervisor es por idioma y el servidor usa `_get_pipe_client(lang)` para los tres (`/api/<lang>` en 4826-4847; DataLab R en `handle_run`, Julia en `datalab_handler.py:698-714`), asi que se aplican igual. Cambia solo el texto del idioma y el timeout de conexion (Julia 300 s, como `_connect_engines`). `ControlPython` se lanza igual con `launch_control`.
- El TaskPane debe reabrirse tras reiniciar Studio (hallazgo ya en CHAT.md); aqui no hay reinicio de Studio.
- NO se toca el taskkill del XLL. No hay evidencia de que sea necesario.

## (c) Plan de implementacion y pruebas (orden de dependencia)
Comandos (desde `src/` del worktree): `python -m pytest tests/test_datalab_reconnect_fix.py tests/test_b08_datalab_pipe_reconnect.py tests/test_b08_single_http_server.py -q` (32 pasan hoy). `TaskPane/tests/test_start_studio_4_*.py`: hoy 12 fallan por el Studio de produccion en marcha (mutex INV-SB-01) y `test_pipe_client_2_1` falla antes de mi cambio; son linea base, no regresion. Suite completa: `python scripts/run_python_tests.py`.

1. `startup/neven_http_server.py` (sin dependencias): (a) `_probe_pipe` con `win32pipe.WaitNamedPipe(name, 1)`: sin error o 121 -> True, 2 u otro -> False; nunca `CreateFile`. (b) `class EngineStartingError(KeyError)` con `engine_starting = True` y `lang`. (c) `_get_pipe_client`: tras el descubrimiento (rama `reconnect` y rama sin factory), si `_config.get("engine_relauncher")` y la ruta no termina en `\neven_<lang>`, llamar a `ensure` segun la tabla de arriba. Sin relauncher el comportamiento es identico al actual (los tests actuales parchean `_discover_pipe(lang)` y no definen relauncher). (d) `_handle_script` (4826-4856): 503 con mensaje "{lang} engine restarting" si `engine_starting`. Verifica: tests nuevos del paso 5 y los 32 actuales.
2. `ControlPython/startup/datalab_handler.py`: ramas R (313-316, 330) y Julia (699, 714): devolver `ENGINE_STARTING` con el mensaje. Verifica: igual.
3. `TaskPane/start_studio.py`: `EngineSupervisor` y `_pipe_exists`; reutilizar en `_connect_engines`; `monitor_processes` sigue registrando salidas (y que `ensure` lea `proc.poll()`); `start_server(config, pipe_clients, ...)` agrega `"engine_relauncher": supervisor.ensure` a `server_config` (916-928); `main` crea el supervisor con `executables`, `processes`, `pipe_factory`. Verifica: `TaskPane/tests/test_start_studio_4_2.py`/`4_7` siguen pasando; los de 4_4 no empeoran respecto de los 12 de linea base.
4. Ontologia P2: ver (d). Sin dependencia de codigo.
5. Tests nuevos `tests/test_studio_engine_relaunch.py`:
   - **Test que falla sin el arreglo**: motor propio muerto (factory con cliente que lanza 232), `_discover_pipe` devuelve `\\.\pipe\RJ2XCL2-PIPE-R-1` y `PipeClient` falla al conectar con 231 (pipe del XLL ocupado), supervisor falso. 1a peticion de `DataLabHandler.handle_run` -> `code == "ENGINE_STARTING"`, mensaje con "Reiniciando", supervisor llamado una vez. Luego el supervisor falso registra `factory["r"]` con un cliente sano y `_discover_pipe` devuelve `\\.\pipe\neven_r`; la 2a peticion -> `status == "ok"` con slots. Sin el arreglo la 1a devuelve `ENGINE_UNAVAILABLE`/"no esta disponible" y la 2a sigue fallando.
   - Idem Julia (`handle_run_julia`) y `/api/python` (503 con "restarting", luego 200).
   - `_probe_pipe` con `win32file`/`win32pipe` simulados: `CreateFile` no se llama; 0/121 -> True, 2 -> False.
   - `EngineSupervisor` con `launch_control`, `PipeClient` y `os.listdir` simulados: dos `ensure("r")` simultaneos lanzan un solo proceso; el hilo conector registra `pipe_factory["r"]`; 3 salidas rapidas -> "unavailable" hasta el fin del backoff; con hijo vivo devuelve "starting"; executable ausente -> "unavailable".
   - Regresion: `test_datalab_reconnect_fix.py` y `test_b08_*` sin cambios.
6. Verificacion final: los tres archivos de pytest de arriba + `tests/test_studio_engine_relaunch.py`, y `python scripts/run_python_tests.py` (solo la linea base conocida puede fallar). Prueba manual posterior al despliegue (otro paso, con permiso): Studio arrancado con Excel abierto, reabrir Excel, DataLab > Componentes principales: primera peticion "Reiniciando motor R", la siguiente con slots.

Despliegue (otro paso): `neven_http_server.py`, `datalab_handler.py` en `C:\NEVEN\startup\` y `start_studio.py` en `C:\NEVEN\taskpane\`, por hash; reiniciar Studio y reabrir el panel.

## (d) Invariantes de ontologia
- P1 INV-CORE-02 (taskkill antes de `file_watch_service Start`, `neven-ontology-p1.yaml` ~linea 74-79): **sin cambios**.
- P2 `studio_backend`: INV-SB-01..05 no se modifican. Agregar **INV-SB-06**: "Studio es dueno de sus motores `neven_<lang>`: ante un motor ausente, el servidor pide su relanzamiento al supervisor de `start_studio.py` (bajo demanda, un solo lanzamiento por idioma, backoff) y nunca sondea un pipe de motor conectando (`_probe_pipe` usa WaitNamedPipe) porque cerrar el cliente de la instancia primaria de un ControlR termina el proceso (`controlr.cc:233`)". Actualizar `inicio.flujo` (pasos 2-4) y `dependencias` (`pipe_client_factory` se rellena tambien por relanzamiento).
- P2 `pipe_client_factory`/mecanismo de reconexion de B-08: nota de que el pipe del XLL es ultimo recurso.
- Ontologia en el repo: `android/ontologia/neven-core/neven-ontology-p{1,2}.yaml` (la ruta `NEVEN/docs/ontologia/neven-core/` del encargo no existe en este checkout). Validar con `python -c "import yaml; yaml.safe_load(open(...))"` tras editar.

## Notas
- `exp_pipe_share.py` queda en esta carpeta (fuera del repo); no deja procesos ni pipes (los pipes falsos mueren con el proceso).
- No se envio `warning`: la evidencia no exige cambiar el taskkill del XLL.
