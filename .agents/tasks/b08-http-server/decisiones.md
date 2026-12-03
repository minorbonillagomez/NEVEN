# B-08: decisiones abiertas (unificar neven_http_server.py)

Base: master 5256fce, worktree `.worktrees/b08-http-server`. Solo investigacion, nada modificado.

## Evidencia

| Copia | Lineas | Diferencia con `src/startup` |
|---|---|---|
| `src/startup/` | 5353 | Identica a `C:\NEVEN\startup\` (sha256 `D9E319ADEF89`). Tiene `X-NEVEN-Token`, audiolibros 5557 y `_audiobook_probe`. |
| `src/TaskPane/` | 5136 | La de `startup` sin 217 lineas: no tiene audiolibros 5557 ni sonda. Tiene el token. |
| `src/ControlPython/startup/` | 4982 | Mas atrasada: 101 lineas anadidas y 472 quitadas respecto a `startup`. Sin audiolibros. |
| `C:\NEVEN\taskpane\` (produccion) | 2598 | Del 28/09/2026. Sin token (0 coincidencias de `X-NEVEN-Token`). |

El servidor de produccion (5555) y el de audiolibros (5557) estan corriendo ahora; no se tocan.

### Quien usa cada copia

- **`src/startup`**
  - `Install-NEVEN.ps1` lineas 1057-1062 copia `startup\neven_http_server.py` a `C:\NEVEN\startup`.
  - `start_studio.py` lineas 868-889 busca primero `..\startup` (en produccion y en el repo).
  - `test_audiobook_server_prod01.py` la carga directamente.
- **`src/TaskPane`**
  - Las seis pruebas `TaskPane/tests/test_http_server_6_*/7_*` hacen `import neven_http_server`. Insertan `_TASKPANE` despues de `ControlPython/startup` en `sys.path`, asi que cargan esta copia.
  - Los lanzadores `neven_studio_server.py` y `start_http_server.py` la importan por el directorio del script. En produccion `start_http_server.py` antepone `C:\NEVEN\startup`, asi que no la usa.
  - **`Build-Setup.ps1` linea 87** hace `Sync-Dir TaskPane -> Dist/startup '*.py'`: empaqueta la copia atrasada de TaskPane como servidor del instalador y puede pisar la de `startup`, que no se sincroniza. Es el riesgo mas serio de la divergencia.
- **`src/ControlPython/startup`**
  - Segundo candidato de `start_studio.py` (modo desarrollo).
  - Es la carpeta donde viven los modulos hermanos `datalab_handler.py`, `config_manager.py`, `ontology_*`, etc., que `src/startup` no tiene.
  - La ontologia P2 (lineas 186-198) dice que es la que ejecuta `start_studio.py`. Es inexacto: `start_studio.py` elige primero `src/startup`.
- **Pruebas que recorren las tres copias:** `test_sec_01_03_http_security.py`, `test_engine_availability.py` (incluye `test_the_three_copies_expose_the_same_engine_contract`), `test_log_isolation_a03.py`. `test_install_permissions.py` solo usa la ruta de `startup`.
- **C++ y CMake:** sin referencias a `neven_http_server.py`, salvo comentarios en `SessionToken.h` y `StudioEndpoint.h`.
- **Ontologia P2:** `copias_versionadas_del_servidor` y la invariante G-TP-05 exigen mantener las tres sincronizadas. B-08 elimina esa regla, asi que hay que actualizarla y validar el YAML con `yaml.safe_load`.

## Decision 1: copia canonica y destino de las otras dos

**Opcion A (recomendada): canonica `src/startup/neven_http_server.py`; se borran las otras dos.**
- Es la mas actual y la que ya copia el instalador a produccion.
- Se actualizan a la vez sus consumidores: pruebas de TaskPane y lanzadores apuntan a `src/startup` en `sys.path`; `start_studio.py` deja de buscar en `ControlPython/startup` y en su propia carpeta; `Build-Setup.ps1` empaqueta `src/startup` y deja de sacar el servidor de TaskPane; las pruebas parametrizadas por copia pasan a una sola; se actualiza la ontologia P2.
- Costo: unos 10 archivos. Despues una sola edicion cubre todo.

**Opcion B: canonica `src/startup`; las otras dos quedan como stubs que delegan.**
- Cada stub carga la canonica y la registra en `sys.modules` con el mismo nombre, para que `patch("neven_http_server.NEVENHandler...")` siga funcionando.
- Protege a quien importe esas rutas fuera del repo, pero no veo consumidores externos.
- Deja dos archivos con el mismo nombre; en produccion el stub de `taskpane` seria un respaldo silencioso de `start_studio.py`.

**Opcion C: canonica `ControlPython/startup`.**
- Tiene los modulos hermanos al lado, pero es la mas atrasada. Habria que portarle token, audiolibros y sonda a mano, que es lo que causo las divergencias. Descartada.

Nota (opcion A): `src/startup` no tiene los modulos hermanos de `ControlPython/startup`; en produccion conviven en `C:\NEVEN\startup`. B-08 no lo cambia.

## Decision 2: `C:\NEVEN\taskpane\neven_http_server.py` en instalaciones existentes

Es una copia sin token. El `start_studio.py` de produccion solo llega a ella como ultimo recurso, si falta `..\startup`.

**Opcion 1 (recomendada): retirarla con respaldo.**
- Mover el archivo a un respaldo con nombre unico, por ejemplo `C:\NEVEN\backup\b08-<timestamp>\` (o la ruta que prefieras, sin chocar con carpetas existentes).
- El instalador hace lo mismo en instalaciones existentes: si encuentra `taskpane\neven_http_server.py`, lo respalda y lo quita. No toca ningun otro archivo.
- Despliegue preparado en `.agents/tasks/b08-http-server/deploy/` (patron de `a03-descarga`): `manifest.json` con sha256, `Deploy-NEVEN.ps1` con respaldo, `Rollback-NEVEN.ps1`, `postcheck`. Lo ejecuta el orquestador tras tu aprobacion.

**Opcion 2:** reemplazarla por la canonica. Mantiene un duplicado en produccion que volveria a divergir.

**Opcion 3:** dejarla. No cambia nada, pero deja un servidor sin token en el directorio de arranque.

## Respuesta pedida al usuario

1. Decision 1: A, B o C.
2. Decision 2: 1, 2 o 3 (y ruta de respaldo si eliges la 1).
