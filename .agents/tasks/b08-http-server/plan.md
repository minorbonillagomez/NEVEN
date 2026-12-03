# B-08: una sola fuente de verdad para neven_http_server.py

Worktree: `F:\ANTIGRAVITY\2026\NEVEN\.worktrees\b08-http-server` (rama `b08-http-server`, base `5256fce`). Todas las rutas `src/...` son relativas a ese worktree; usar siempre `git -C <worktree>` y rutas absolutas.

## Decisiones confirmadas por el usuario

1. **Copia canonica: `src/startup/neven_http_server.py`.** Se borran `src/TaskPane/neven_http_server.py` y `src/ControlPython/startup/neven_http_server.py`, y se actualizan todos sus consumidores (pruebas, lanzadores, `start_studio.py`, `Build-Setup.ps1`, pruebas parametrizadas, ontologia P2).
2. **`C:\NEVEN\taskpane\neven_http_server.py` se retira con respaldo** en `C:\NEVEN_backup_<yyyyMMdd-HHmm>` (sufijo `-2`, `-3`... si la carpeta ya existe, mismo patron que el despliegue de a03-descarga). El instalador hace lo mismo en instalaciones existentes. El despliegue lo ejecuta el orquestador tras aprobacion del usuario.

## Reglas del plan

- **No modificar el contenido de `src/startup/neven_http_server.py`.** Hoy es identico a `C:\NEVEN\startup\neven_http_server.py` (sha256 `D9E319ADEF89...`), por lo que el comportamiento de produccion (token, bind 127.0.0.1, https 5555, audiolibros 5557) no cambia. Si algun test obliga a tocarlo, parar y avisar con `send_message` severity `warning`.
- Ningun paso copia a `C:\NEVEN\` ni arranca/para servicios de produccion. Copiar siempre con `[System.IO.File]::Copy`, nunca `Copy-Item`.
- No tocar `CHAT.md` ni el paper. No commitear credenciales en `Install/` (INV-INS-01).
- `src/startup/` no contiene los modulos hermanos (`datalab_handler`, `config_manager`, `sheet_analyzer`, `package_manager_service`, `ontology_*`...); estan en `src/ControlPython/startup/` y en produccion conviven en `C:\NEVEN\startup`. El servidor los importa con `try/except`. En dev y en pruebas hay que mantener `src/ControlPython/startup` en `sys.path` **despues** de `src/startup`, de modo que el servidor salga siempre de `src/startup` y los hermanos sigan resolviendose. Unificar esas carpetas queda fuera de B-08.
- `pipe_client.py` sigue en `src/TaskPane/`; el servidor lo encuentra por `<dir del servidor>/../TaskPane`, que desde `src/startup` resuelve a `src/TaskPane`. No requiere cambio.

## Pasos

- [ ] 1. **Linea base antes de cambiar nada.** Anotar resultados actuales para comparar al final.
      Ejecutar: `python src/scripts/run_python_tests.py` (runner citado en el historial de commits; si el nombre difiere, localizarlo con `git ls-files src/scripts | findstr run_python_tests`) y `ctest -C Release` en el directorio de build del worktree (configurar/compilar con los comandos de `src/docs/MANUAL_MANTENIMIENTO.md` si el worktree no tiene build). Registrar: ctest pasa N/N (N >= 438), Python solo falla lo listado en `src/tests/python_baseline_failures.txt` (14), mas 4 `test_start_studio_4_4` si el servidor de produccion esta corriendo.
      Verify: ambos resultados quedan anotados en `F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\b08-http-server\baseline.txt`.

- [ ] 2. **Ajustar consumidores para que no dependan de las copias a borrar** (todavia sin borrar nada; cada archivo sigue funcionando con las tres copias presentes). Depende de: 1.
      a. `src/TaskPane/start_studio.py` (lineas ~866-890, `_http_candidates`): dejar como candidatos `..\startup` (produccion y repo) y, solo como respaldo para la carpeta del propio archivo, nada mas; quitar `..\ControlPython\startup` como lugar del servidor. Tras encontrar el servidor, anadir `..\ControlPython\startup` al **final** de `sys.path` si existe (hermanos en dev). En produccion `..\ControlPython\startup` no existe, asi que el comportamiento no cambia. Actualizar el comentario "Search for neven_http_server.py..." y el mensaje de `_error`.
      b. `src/TaskPane/start_http_server.py` (lineas 7-9): ademas de `C:\NEVEN\startup`, insertar `os.path.join(<dir del archivo>, "..", "startup")` normalizado, para que en dev encuentre el servidor canonico. Mantener la insercion de `C:\NEVEN\startup`.
      c. `src/TaskPane/neven_studio_server.py` (lineas 13-15): pasar de `..\ControlPython\startup` a `..\startup` e insertar tambien `..\ControlPython\startup` despues (hermanos).
      d. Las siete pruebas `src/TaskPane/tests/test_http_server_6_1.py`, `_6_3`, `_6_4`, `_6_5`, `_7_4`, `_7_5`, `_7_6`: cambiar `_CTRL_STARTUP` para que `sys.path` quede, de mayor a menor prioridad: `src/startup`, `src/ControlPython/startup`, `src/TaskPane`, y que `import neven_http_server` cargue `src/startup`. Corregir el comentario de `_6_1` ("The HTTP server lives in ControlPython/startup"). Seguir el estilo de insercion existente (`sys.path.insert(0, ...)`, el ultimo insertado queda primero).
      e. `src/conftest.py` (linea 16 ya agrega `src/ControlPython/startup`): agregar `src/startup` delante, con la misma forma, para que cualquier `import neven_http_server` resuelva a la canonica.
      Files: los archivos listados.
      Verify: `python -m pytest src/TaskPane/tests/test_http_server_6_1.py src/TaskPane/tests/test_http_server_6_3.py src/TaskPane/tests/test_http_server_6_4.py src/TaskPane/tests/test_http_server_6_5.py src/TaskPane/tests/test_http_server_7_4.py src/TaskPane/tests/test_http_server_7_5.py src/TaskPane/tests/test_http_server_7_6.py src/TaskPane/tests/test_start_studio_4_1.py -q` pasa. Estas pruebas hoy cargan la copia de TaskPane (de 5136 lineas); a partir de aqui cargan la de `startup`, que es un superset (217 lineas mas). Si alguna falla por una diferencia real de comportamiento entre copias, parar y reportar con `send_message` warning, sin parchear el servidor.

- [ ] 3. **Pruebas parametrizadas por copia: pasar a una sola.** Depende de: 2.
      a. `src/tests/test_sec_01_03_http_security.py` (`SERVER_COPIES`, lineas 17-20; fixture `params=sorted(SERVER_COPIES)` linea 43): dejar solo `"startup"`. Los 71 casos pasan a ~24; es esperado.
      b. `src/tests/test_engine_availability.py` (`SERVER_COPIES` lineas 23-26; `_COPY_IDS` linea 29; `test_the_three_copies_expose_the_same_engine_contract` linea ~215): dejar solo `startup` y sustituir esa ultima prueba por una que compruebe el contrato de motores en la copia unica (reusar sus helpers; no dejar una prueba vacia).
      c. `src/tests/test_log_isolation_a03.py` (`_COPIES`, lineas 12-16): dejar solo `src/startup/neven_http_server.py`.
      d. `src/tests/test_audiobook_server_prod01.py` y `src/tests/test_install_permissions.py` ya usan solo `startup`; no cambian.
      Verify: `python -m pytest src/tests/test_sec_01_03_http_security.py src/tests/test_engine_availability.py src/tests/test_log_isolation_a03.py src/tests/test_audiobook_server_prod01.py src/tests/test_install_permissions.py -q` pasa.

- [ ] 4. **Empaquetado: `Build-Setup.ps1` deja de sacar el servidor de TaskPane.** Depende de: 2.
      `src/Install/Build-Setup.ps1` lineas 86-88: la linea 87 (`Sync-Dir TaskPane -> Dist/startup '*.py'`) se mantiene para los demas `.py`, pero despues se agrega `Sync-File (Join-Path $repoRoot 'startup\neven_http_server.py') (Join-Path $distDir 'startup\neven_http_server.py')`, **posterior** a los `Sync-Dir`, para que el canonico sea siempre el ultimo en escribirse. Actualizar el comentario "-- startup (servidor HTTP, RAG engine, ontology service) --". No tocar `Install-NEVEN.ps1` lineas 1057-1062 en este paso (ya copia `startup\neven_http_server.py`).
      Verify: la prueba del paso 8 (analisis estatico del script) y `powershell -NoProfile -Command "[System.Management.Automation.Language.Parser]::ParseFile('<abs>\src\Install\Build-Setup.ps1',[ref]$null,[ref]$e); $e.Count"` devuelve 0 errores.

- [ ] 5. **Instalador: retirar la copia vieja en instalaciones existentes.** Depende de: 4.
      En `src/Install/Install-NEVEN.ps1` crear la funcion `Remove-LegacyTaskPaneServer` (cerca de `Install-TaskPane`, linea ~1013) y llamarla desde `Install-TaskPane` justo despues del bloque "Copy neven_http_server.py to startup" (lineas ~1057-1062). Comportamiento:
        - Si no existe `<TargetDir>\taskpane\neven_http_server.py`: no hace nada.
        - Si existe: crea la carpeta de respaldo `"$TargetDir" + "_backup_" + (Get-Date -Format 'yyyyMMdd-HHmm')`, con sufijo `-2`, `-3`... mientras exista; copia ahi el archivo conservando la ruta relativa (`taskpane\neven_http_server.py`) con `[System.IO.File]::Copy`; solo si la copia existe y su sha256 coincide, borra el original; registra con `Write-Log`.
        - No toca ningun otro archivo, no se ejecuta con `-ConfigureOnly` (verificar como esta definido ese modo en el script y respetarlo) y un fallo se registra con `Write-Log ... -Level WARN` sin abortar la instalacion.
        - Respeta INV-INS-02..05 de P4 (leer antes `install_scripts` en `neven-ontology-p4.yaml` ~lineas 368-630, sobre permisos de instalacion) y no escribe credenciales.
      Verify: la prueba del paso 8 ejecuta la funcion contra un directorio temporal; ParseFile devuelve 0 errores.

- [ ] 6. **Borrar las dos copias y actualizar la documentacion/ontologia.** Depende de: 2, 3, 4, 5 (ninguna referencia debe seguir apuntando a ellas).
      a. `git -C <worktree> rm src/TaskPane/neven_http_server.py src/ControlPython/startup/neven_http_server.py`.
      b. Buscar referencias restantes: `git -C <worktree> grep -n -I "ControlPython/startup/neven_http_server\|ControlPython\\\\startup\\\\neven_http_server\|TaskPane/neven_http_server\|TaskPane\\\\neven_http_server\|G-TP-05\|tres copias\|three copies"` (excluir `.kiro/contexto`, `android/`, `*.jsonl`) y corregir cada una, incluidas `SECURITY.md` si aparece, `.kiro/steering/*` (tabla "Copia al repositorio": la fila `startup\neven_http_server.py -> TaskPane\neven_http_server.py` pasa a `src\startup\neven_http_server.py`) y comentarios de `src/ControlPython/startup/*.py`/`src/scripts/ontology/ontology/chart_handlers.py` que citen la ruta vieja si es una ruta (los que solo nombran el archivo no cambian).
      c. `src/docs/ontologia/neven-core/neven-ontology-p2.yaml`, `studio_backend`: en `fuentes.repo` (linea ~186) sustituir `ControlPython/startup/neven_http_server.py` por `startup/neven_http_server.py`; reemplazar `copias_versionadas_del_servidor` (lineas ~190-199, regla G-TP-05) por `copia_unica_del_servidor` con la ruta canonica, la nota de que el instalador la copia a `C:/NEVEN/startup/`, que `start_studio.py` la busca en `..\startup`, y que el instalador retira `C:/NEVEN/taskpane/neven_http_server.py` con respaldo `C:/NEVEN_backup_<fecha>`; el `como_verificar` pasa a `python -m pytest src/tests/test_b08_single_http_server.py -q`. Agregar la invariante `INV-SB-07` (existe INV-SB-01..06): "Existe una sola copia versionada de neven_http_server.py: src/startup/. Prohibido volver a crear copias en TaskPane/ o ControlPython/startup/." y, si el bloque `trigger` de Modificacion de neven_http_server.py (~linea 821) lista chequeos, anadirla. Corregir tambien la afirmacion inexacta de que `ControlPython/startup` es la que ejecuta `start_studio.py`.
      d. `src/docs/ontologia/neven-core/neven-ontology-p4.yaml`, `install_scripts`: anadir el paso de retiro de la copia heredada al flujo de instalacion (~linea 155) y la nota de `Build-Setup.ps1` (el servidor se empaqueta desde `startup/`). Si el cambio altera una invariante existente, actualizarla y justificarla; si solo agrega, no inventar invariantes nuevas.
      Verify: `python -c "import yaml; [yaml.safe_load(open(r'<abs>\src\docs\ontologia\neven-core\neven-ontology-p%d.yaml', encoding='utf-8')) for n in (2,4)]"` (sustituir `%d` por 2 y 4) no lanza error; `git grep` del punto b no devuelve referencias a las rutas borradas (salvo historia en `.kiro/contexto` y los mensajes de commit).

- [ ] 7. **Prueba nueva de la unificacion.** Depende de: 5, 6.
      Crear `src/tests/test_b08_single_http_server.py` (estilo de `test_install_permissions.py`, que ya parsea scripts de Install y llama a PowerShell; leerlo antes). Casos:
        1. Solo existe un `neven_http_server.py` versionado: `git ls-files '*neven_http_server.py'` devuelve exactamente `src/startup/neven_http_server.py`.
        2. `import neven_http_server` desde `src/TaskPane/start_studio.py`-style `sys.path` resuelve a `src/startup` (cargar via `importlib` con las rutas del paso 2).
        3. `start_studio.py`: sus candidatos incluyen `..\startup` y no listan `ControlPython\startup` como directorio del servidor.
        4. `Build-Setup.ps1` contiene el `Sync-File` de `startup\neven_http_server.py` posterior a los `Sync-Dir` de TaskPane, y ningun `Sync-*` toma `neven_http_server.py` de `TaskPane`.
        5. `Remove-LegacyTaskPaneServer` (extraida de `Install-NEVEN.ps1` con regex y ejecutada con `powershell -NoProfile` en un `tmp_path`): (a) sin archivo no hace nada; (b) con archivo crea `<tmp>_backup_<ts>\taskpane\neven_http_server.py` con el mismo sha256 y borra el original; (c) si la carpeta de respaldo ya existe, crea la de sufijo `-2` sin tocar la existente; (d) no modifica otros archivos de `taskpane\`.
      Verify: `python -m pytest src/tests/test_b08_single_http_server.py -q` pasa.

- [ ] 8. **Verificacion completa y commit.** Depende de: 1-7.
      Ejecutar `python src/scripts/run_python_tests.py` y `ctest -C Release`. Aceptacion: ctest N/N con N >= 438; Python sin fallos fuera de `src/tests/python_baseline_failures.txt` (14 esperados; los 4 `test_start_studio_4_4` cuentan como conocidos si el servidor de produccion esta corriendo); el numero de tests Python baja solo por las copias retiradas en el paso 3. Comparar con `baseline.txt`. Confirmar `git -C <worktree> diff --stat 5256fce` no incluye `src/startup/neven_http_server.py`. Commit en la rama `b08-http-server` con mensaje convencional en espanol, sin push, incluyendo el resultado de las verificaciones.
      Verify: salidas de ambos comandos adjuntas al mensaje del commit.

- [ ] 9. **Preparar el despliegue (no ejecutarlo).** Depende de: 8 (los sha256 de origen deben ser los del commit final).
      Crear en `F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\b08-http-server\deploy\` partiendo del patron de `F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\a03-descarga\deploy\` (leer `New-Manifest.ps1`, `Deploy-NEVEN.ps1`, `Rollback-NEVEN.ps1`, `postcheck.ps1`, `manifest.json` y adaptar; no reutilizar su lista de archivos):
        - `manifest.json`: `commit`, `baseline` `5256fce`, `prodRoot` `C:\NEVEN`, `backupDir` `C:\NEVEN_backup_<yyyyMMdd-HHmm>` (el script resuelve el sufijo unico en tiempo de ejecucion), `neverenConfigModified: false`, y por archivo `source` (ruta en el worktree), `dest`, `sha256Source`, `sha256DestCurrent` (calculado al generar) y `action`.
          Archivos a copiar si su origen cambio respecto al destino actual: `src/TaskPane/start_studio.py` -> `C:\NEVEN\taskpane\start_studio.py`; `src/TaskPane/start_http_server.py` -> `C:\NEVEN\taskpane\start_http_server.py`; `src/docs/ontologia/neven-core/neven-ontology-p2.yaml` y `-p4.yaml` -> `C:\NEVEN\docs\ontologia\neven-core\` (solo si esa carpeta existe).
          Accion `retire`: `C:\NEVEN\taskpane\neven_http_server.py` (sha256 actual `F11972977B8B...`) hacia `<backupDir>\taskpane\neven_http_server.py`.
          Control: `C:\NEVEN\startup\neven_http_server.py` entra al manifest solo como verificacion (`action: verify-unchanged`, sha256 `D9E319ADEF89...`); el despliegue **no la reemplaza**.
        - `Deploy-NEVEN.ps1` (con `-DryRun`): aborta si Excel esta abierto o si el sha256 actual de algun destino difiere del `sha256DestCurrent` del manifest; crea el respaldo con nombre que no choque con carpetas existentes (`-2`, `-3`...) de todo destino que vaya a reescribir y del archivo retirado; copia con `[System.IO.File]::Copy`; verifica sha256 de cada destino contra origen; luego retira `taskpane\neven_http_server.py` (copia al respaldo, verifica sha256, borra). Limpia `C:\NEVEN\taskpane\__pycache__\neven_http_server*.pyc`. No reinicia nada por su cuenta: como el servidor 5555 esta corriendo, el cambio surte efecto al reiniciar Studio; el script lo indica y el orquestador decide cuando.
        - `Rollback-NEVEN.ps1` (con `-DryRun`): restaura desde el respaldo mas reciente listado en el manifest cada archivo copiado y vuelve a poner `taskpane\neven_http_server.py`, verificando sha256 contra `sha256DestCurrent`.
        - `postcheck.ps1`: confirma que `C:\NEVEN\taskpane\neven_http_server.py` ya no existe; que el sha256 de `C:\NEVEN\startup\neven_http_server.py` sigue siendo `D9E319ADEF89...`; que `https://localhost:5555/health` devuelve 200 y escucha en `127.0.0.1`; que `taskpane.html` trae `neven-token`; que un POST a `/api/r` sin token devuelve 401; que 5557 escucha solo en `127.0.0.1` y que `GET /api/audiobook/status` responde. No debe arrancar servicios si no estan corriendo (a diferencia de `postcheck.ps1` de a03, que si los arranca): si 5555 no escucha, informar y salir.
      Verify (solo lectura): ejecutar `Deploy-NEVEN.ps1 -DryRun` y `Rollback-NEVEN.ps1 -DryRun` y confirmar que terminan sin errores y sin escribir en `C:\NEVEN\` (comparar sha256 de los destinos antes y despues). Guardar la salida en `deploy\dryrun-deploy.txt` y `deploy\dryrun-rollback.txt`. Si los scripts no soportan un dry run realmente inocuo, no ejecutarlos y dejar solo el analisis `ParseFile` sin errores.

- [ ] 10. **Informe final al orquestador.** Depende de: 9.
      Entregar: lista de commits, resultados de ctest y Python frente a la linea base, ruta de `deploy\` con el `manifest.json`, y la instruccion para ejecutar `Deploy-NEVEN.ps1` y `postcheck.ps1` tras la aprobacion del usuario, avisando que el cambio de `start_studio.py` solo se ve tras reiniciar Studio.

## Digest

| Archivo | Bloque a cambiar | Prueba que lo cubre | Verificado |
|---|---|---|---|
| `src/startup/neven_http_server.py` (5353 lineas) | Sin cambios. Es la canonica. | `test_sec_01_03_http_security.py`, `test_engine_availability.py`, `test_log_isolation_a03.py`, `test_audiobook_server_prod01.py` | sha256 `D9E319ADEF89` igual a `C:\NEVEN\startup\neven_http_server.py`; tiene `X-NEVEN-Token` (3), `5557` (3), `_audiobook_probe` (3). |
| `src/TaskPane/neven_http_server.py` (5136) | Borrar. | n/a | 217 lineas menos que `startup`; sin 5557 ni sonda. |
| `src/ControlPython/startup/neven_http_server.py` (4982) | Borrar. | n/a | 101 lineas anadidas y 472 quitadas respecto a `startup`; sin audiolibros. |
| `src/TaskPane/start_studio.py` | `_http_candidates` y bloque que sigue (lineas ~866-890) | `test_start_studio_4_*.py`, test nuevo caso 3 | Hoy lista `..\startup`, `..\ControlPython\startup`, carpeta propia; hace `import neven_http_server` en la linea 889. |
| `src/TaskPane/start_http_server.py` | `sys.path.insert` lineas 7-9 | test nuevo caso 2 | Hoy inserta carpeta propia y `C:\NEVEN\startup`; importa `start_server` en la linea 11. |
| `src/TaskPane/neven_studio_server.py` | `sys.path.insert` lineas 13-15 | test nuevo caso 2 | Hoy apunta a `..\ControlPython\startup`; importa `NEVENHandler` en la linea 19. |
| `src/TaskPane/tests/test_http_server_6_1.py`, `_6_3`, `_6_4`, `_6_5`, `_7_4`, `_7_5`, `_7_6` | Bloque `_CTRL_STARTUP`/`sys.path.insert` (6_1 lineas 29-39; las demas lineas ~23-27) | ellas mismas | Hoy cargan la copia de TaskPane. Corren en el entorno del worktree sin Excel/R/Julia. |
| `src/conftest.py` | Linea 16, lista de rutas | suite completa | Ya agrega `src/ControlPython/startup`. |
| `src/tests/test_sec_01_03_http_security.py` | `SERVER_COPIES` lineas 17-20 | ella misma | Parametriza por copia desde la linea 43. |
| `src/tests/test_engine_availability.py` | `SERVER_COPIES` lineas 23-26, `_COPY_IDS` 29, `test_the_three_copies_...` ~215 | ella misma | idem. |
| `src/tests/test_log_isolation_a03.py` | `_COPIES` lineas 12-16 | ella misma | idem. |
| `src/Install/Build-Setup.ps1` | Lineas 86-88 (bloque startup); `$repoRoot` en la linea 35 | `test_b08_single_http_server.py` caso 4 | Linea 87 empaqueta `TaskPane\*.py` en `Dist/startup`, incluida la copia atrasada. |
| `src/Install/Install-NEVEN.ps1` | Nueva `Remove-LegacyTaskPaneServer` + llamada en `Install-TaskPane` (~1013-1075) | `test_b08_single_http_server.py` caso 5 | Lineas 1057-1062 ya copian `startup\neven_http_server.py`; `Install-TaskPane` solo copia 4 archivos de taskpane. |
| `src/tests/test_b08_single_http_server.py` | Nuevo | si mismo | Estilo de `test_install_permissions.py`. |
| `src/docs/ontologia/neven-core/neven-ontology-p2.yaml` | `studio_backend` lineas ~186-199, invariantes ~286-330, trigger ~821 | `yaml.safe_load` + caso 1 | INV-SB-01..06 existen; hay que agregar INV-SB-07. |
| `src/docs/ontologia/neven-core/neven-ontology-p4.yaml` | `install_scripts` (~368-630), flujo ~155 | `yaml.safe_load` | INV-INS-01..05 existen. |

Estado al planificar: ctest y la suite Python no se ejecutaron en esta fase. La base es `5256fce`; produccion tiene 5555 y 5557 en escucha en `127.0.0.1` (procesos 156548 y 140480), por lo que los 4 `test_start_studio_4_4` pueden fallar y se tratan como conocidos. `C:\NEVEN\taskpane\neven_http_server.py` (sha256 `F11972977B8B`, 2598 lineas, 28/09/2026) no tiene `X-NEVEN-Token`.

## Alcance adicional: reconexion DataLab
Pedido por el usuario durante B-08. Diagnostico confirmado reiniciando Studio: `F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\datalab-acp-pipe\report.md`.
**Causa.** `start_studio.py` (`_connect_engines`) cachea un unico `PipeClient` a `neven_r` en `pipe_factory`. El "Zombie cleanup" del XLL (`taskkill /IM ControlR.exe` al arrancar Excel) mata ese ControlR. `datalab_handler.py` (paso 7) usa `get_pipe_client('r')` y falla con `(232,'WriteFile',...)` sin reconectar. `pywintypes.error` no es `OSError`, asi que ni `_is_broken_pipe` ni el `except (OSError, _PipeClientError)` de `/api/{lang}` lo ven hoy; ademas su reintento hace `close(); connect()` sobre el mismo pipe muerto.
**Cambio (opcion 1 del informe).** Sin tocar el taskkill del XLL (invariante P1).
- `src/startup/neven_http_server.py`: (a) `_is_broken_pipe` reconoce tambien errores Win32 232/109/233 (por `winerror`, `args[0]` o texto `(232,`), conservando lo que ya detectaba; (b) `NEVENHandler._get_pipe_client(lang, reconnect=False)`: con `reconnect=True` descarta el cliente cacheado, borra la cache de `_discovered_pipes[lang]`, redescubre con `_discover_pipe(lang)` (`neven_<lang>` y luego `RJ2XCL2-PIPE-<L>-<pid>`), conecta un `PipeClient` nuevo, lo registra en `pipe_client_factory[lang]` y lo devuelve; si no hay pipe, `KeyError` como hoy; (c) `/api/{lang}`: el `except` incluye errores Win32 y el reintento usa `reconnect=True` y, si no hay pipe nuevo, cae al `close(); connect()` actual.
- `src/ControlPython/startup/datalab_handler.py` (R paso 7 y Julia): ante pipe roto, `get_pipe_client(lang, reconnect=True)` y reintenta UNA vez; si falla, el mismo error de hoy. Los clientes frescos de `_HEAVY_FUNCTIONS` no cambian.
- Prueba: `src/tests/test_b08_datalab_pipe_reconnect.py`: cliente falso cuyo `send_code` lanza `OSError(232)` (y variante `pywintypes`-like) la primera vez, descubrimiento que devuelve uno sano; DataLab devuelve slots, no `R_ERROR`; un segundo fallo no reintenta en bucle.
- Despliegue: `datalab_handler.py` y `neven_http_server.py` entran al manifest. Por eso `startup/neven_http_server.py` deja de ser `verify-unchanged` y pasa a `copy`. El servidor en marcha solo carga el cambio al reiniciar Studio.
- Ontologia P2 `studio_backend`: nota en INV-SB-06 vecina o nueva `INV-SB-08` (reconexion con un reintento); sin cambio de invariantes existentes.
Nota: la regla "no modificar `src/startup/neven_http_server.py`" de este plan queda sustituida por este alcance.
