# Revision B-08 (5256fce...9d44a80)

Veredicto: APPROVED. No quedan bloqueantes.

## Criterios
- Una sola implementacion: `git ls-files '*neven_http_server.py'` devuelve solo `src/startup/neven_http_server.py`. Las dos copias de TaskPane y ControlPython/startup estan borradas.
- Consumidores: `start_studio.py` busca en `..\startup` y anade `..\ControlPython\startup` al final de sys.path. `start_http_server.py`, `neven_studio_server.py`, `conftest.py` y las siete pruebas `test_http_server_*` resuelven a `startup/`. `Build-Setup.ps1` hace `Sync-File` del canonico despues de los `Sync-Dir`. No hay referencias a CMake, ControlPython (C++) ni `.iss` a las rutas borradas. Quedan menciones solo en notas de auditoria y en `.kiro/specs/neven-data-lab/design.md` (historico, no ejecutable).
- Seguridad: el diff de `startup/neven_http_server.py` solo toca `_is_broken_pipe`, `_get_pipe_client(reconnect)` y el reintento de `/api/{lang}`. No toca `X-NEVEN-Token`, bind 127.0.0.1, 5555 ni 5557. La sustitucion de la regla "no modificar el servidor" esta autorizada por el alcance adicional del plan.
- Instalador: `Remove-LegacyTaskPaneServer` hace respaldo `_backup_<fecha>[-N]`, verifica SHA-256 antes de borrar, registra WARN y no aborta. No se anaden credenciales en `Install/`.
- Ontologia: P2 (`copia_unica_del_servidor`, INV-SB-07, INV-SB-08, trigger) y P4 actualizadas. `yaml.safe_load` OK en ambos archivos (reverificado).
- Reconexion: `datalab_handler.py` reintenta una vez con `get_pipe_client(lang, reconnect=True)`. Ese callable es `NEVENHandler._get_pipe_client` (linea 1539), que acepta `reconnect`. En `/api/{lang}` el `except Exception` re-lanza (`raise`) lo que no es pipe roto, igual que antes. El servidor y datalab_handler van juntos en el manifest, por lo que no hay desajuste de firma al desplegar.
- Verificacion registrada (mensaje de commit): ctest 438/438; Python 558 pasados, 14 esperado-fallo, 4 `test_start_studio_4_4` conocidos, sin fallos nuevos; `test_b08_*` 16 OK. No se reejecutaron.
- Despliegue: `deploy/` contiene manifest, Deploy/Rollback/postcheck y dry-runs. Los sha256 de origen del manifest coinciden con los archivos de HEAD. `C:\NEVEN\startup\neven_http_server.py` sigue en `D9E319AD...` y `C:\NEVEN\taskpane\neven_http_server.py` sigue presente, es decir, produccion no se ha tocado y no existe carpeta de respaldo `20261127-1946`.

## Notas no bloqueantes
- Hasta desplegar, `C:\NEVEN` conserva la copia vieja de taskpane. El instalador y `Deploy-NEVEN.ps1` la retiran con respaldo.
