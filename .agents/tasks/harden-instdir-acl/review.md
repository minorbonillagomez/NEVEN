# Revision — endurecer los permisos de `$INSTDIR` y hacerlo verificable (segunda pasada)

Diff revisado: `dac6156...2824ab3` en `f:\ANTIGRAVITY\2026\NEVEN\.worktrees\harden-instdir-acl`
(8 commits, 12 ficheros). Pasada anterior: `dac6156...8b924f0`, veredicto `CHANGES_REQUESTED`
con 1 blocker.
Veredicto: **APPROVED**.

## Evidencia de verificacion leida (no se reejecuto ninguna suite)

Del mensaje del commit `2824ab3`, que es la verificacion final sobre el arbol con el fix dentro:

- `cmake -S src -B src/Build -A x64 -DBUILD_TESTS=ON -DSKIP_LANGUAGE_TARGETS=ON` -> exit 0; build
  Release de `NEVEN_Core`, `rj2xcl_tests` y `mock_engine_backend` -> exit 0.
- `ctest --output-on-failure -C Release --timeout 120` -> **428/428**, 0 failed.
- `python -m pytest src/tests/test_install_permissions.py src/tests/test_configure_only.py -v` ->
  **18 passed** (10 del contrato de ACL + 8 de `-ConfigureOnly`).
- `yaml.safe_load` de `neven-ontology-p4.yaml` -> OK.

El log que acompana a esos commits (`.agents/tasks/harden-instdir-acl/verify-review-fix.log`) lleva
las mismas cifras: `100% tests passed, 0 tests failed out of 428`, `ctest exit: 0`,
`18 passed in 12.73s`, `pytest exit: 0`, y entre los casos los tres nuevos del destino protegido.

`Check-NSISSyntax.ps1 -> exit 0` esta registrado en `1377b60` y en `8b924f0`; `NEVEN-Setup.nsi` y
`Check-NSISSyntax.ps1` no se tocan desde entonces (`diff --stat 8b924f0..HEAD` solo lista
`Set-InstallPermissions.ps1`, `SECURITY.md`, `neven-ontology-p4.yaml` y
`test_install_permissions.py`), asi que esa evidencia sigue valiendo.

La prueba especifica que exigia la tarea existe y mide: `src/tests/test_install_permissions.py`
compara DACL reales (`Get-Acl`) antes y despues sobre un arbol con la forma de la instalacion,
falla nombrando lo que NEVEN ejecuta mientras es escribible
(`test_the_audit_names_the_files_neven_executes`), y
`test_a_failed_permission_operation_is_reported_with_its_exit_code` demuestra que una operacion de
permisos fallida sale con codigo 2 y hallazgo `OperationFailed` con el codigo de `icacls`.

## Blocker de la pasada anterior: corregido y medido

El blocker era que `Set-DataClassAcl` emitia `*S-1-5-11:(OI)(CI)(M)` y `*S-1-5-11:(RX,W)` sin medir
la DACL previa, de modo que instalar en un destino protegido (`C:\Program Files\NEVEN`) concedia a
cualquier usuario autenticado escritura sobre `functions\*.R` y `neven-config.json` que ahi no
existia antes.

Lo que hace el fix, leido en `src/Install/Set-InstallPermissions.ps1`:

- `Get-DataBaseline` (L353-389) corre en `Invoke-Apply` **antes** de `New-DataClassPath` y de
  `Remove-ForeignGrant` (L662-677), y mide ruta por ruta la escritura que el destino ya concedia.
  Para una ruta que aun no existe usa lo que heredaria (`Measure-InheritedBroadWrite`), que es el
  caso de los directorios que el propio script crea.
- `Measure-BroadWrite` (L300-320) cuenta solo los grupos de `$script:BroadUserSids`
  (`S-1-1-0`, `S-1-5-11`, `S-1-5-32-545`, `S-1-5-4`), descarta los ACE `InheritOnly` y resta los
  `Deny`. Un ACE para una cuenta concreta no cuenta como escritura de "cualquier usuario", que es
  lo correcto para no ampliar por la via de un ACE ajeno.
- `Get-DataGrant` (L391-409) emite `(M)` solo si todos sus bits de escritura ya estaban, `(RX,W)`
  si solo estaban los de escribir en sitio, y cadena vacia si no habia escritura; `Set-DataClassAcl`
  (L625-664) salta el `icacls` cuando la concesion es vacia. El `(AD)` de la raiz se gobierna igual
  via `Set-CodeClassAcl -AllowAppend $baseline.RootAppend` (L544-562), asi que en un destino
  protegido tampoco se concede crear subdirectorios en la raiz.
- El informe pasa a decir lo medido: `Measure-DataState` / `Set-DataStateFromBaseline` llenan
  `$script:DataWritable` y `Get-ResidualExposure` (L768-790) condiciona las dos lineas que antes
  afirmaban que `functions\`, `prompts\` y `neven-config.json` "siguen escribibles", y anade la
  linea que nombra las rutas que quedan en solo lectura con su consecuencia (guardar funciones o
  prompts y reconfigurar los motores exigira una consola elevada). Es lo que pide la politica del
  producto.

Comprobado que el camino por defecto no cambia: bajo `C:\`, la raiz lleva el ACE heredado
`Authenticated Users (OI)(CI)(M)` sin `InheritOnly`, de modo que el baseline trae los bits de
`Modify`, `RootAppend` sale `$true` y las concesiones emitidas son las mismas que antes del fix.

Los tres casos nuevos de `test_install_permissions.py` lo fijan sobre un padre con la herencia
cortada (`/inheritance:r` + Administradores + el usuario del test), que es la forma de
`C:\Program Files`: ninguna entrada de `DataClass` con `Granted`, ninguna operacion con `(M)`,
`(RX,W)` ni `(AD)` en sus argumentos, las rutas de datos medidas como no escribibles por los
usuarios autenticados, y el texto residual con `solo lectura`, `elevada` y `functions`.

## Verificado en esta pasada sobre los caminos que el fix afecta

- Idempotencia: una segunda ejecucion sobre una instalacion ya endurecida mide los ACE explicitos
  que el modelo dejo (`(M)` en los directorios de datos, `(RX,W)` en los ficheros) y vuelve a
  emitir la misma concesion; nunca mas de la que habia.
- Orden en los dos instaladores sin cambios respecto a la pasada anterior y sigue siendo correcto:
  en `NEVEN-Setup.nsi` el sondeo va tras `SetOutPath` (L85-105) y antes del primer `File` (L112), la
  aplicacion al final de `SecCore` (L231-252), despues de `WriteUninstaller` (L172) y de la
  deteccion de motores que reescribe `neven-config.json` (L215), y antes de las secciones COM,
  catalogo, ubicacion de confianza y accesos directos (L255-307); el instalador corre elevado
  (`RequestExecutionLevel admin`, L17), asi que escribir despues de endurecer no es un problema.
  En `Install-NEVEN.ps1`, sondeo tras `Initialize-LogFile` y fase 8 tras `New-Uninstaller`.
- `-ConfigureOnly` sigue fuera de los dos puntos y el fix no anade nada antes de su
  `Exit-Installer 0`; lo miden `test_configure_only.py` (SDDL antes/despues, 8 passed) y
  `ConfigureOnlyDoesNotTouchPermissions` en ctest.
- Rutas de escritura en tiempo de ejecucion contra la clase datos: `bridge\` (sibling de
  `staticDir`, `neven_http_server.py`), `user-charts\`, `workspace\`, `functions\` y
  `neven-config.json` estan todas en la tabla y se crean antes de endurecer. No hay generacion de
  certificados en tiempo de ejecucion que el endurecimiento de `certs\` pudiese romper.
- Alcance respetado: el diff toca 12 ficheros y ninguno es `config_manager.py`; de
  `MOTORES_OPCIONALES.md` solo se reescribe la fila 6, que es el hallazgo de permisos, y la cifra de
  tests que la tarea dejaba fuera no se toca; `Check-NSISSyntax.ps1` sigue sin invocarse desde
  ningun build ni CI; `NEVEN-SIM` intacto.
- Ontologia: `INV-INS-05` se amplia con la regla de que el endurecimiento solo restringe
  (`clase_datos.solo_donde_ya_existia`); no se reescribe ni se debilita ninguna invariante previa.
  La semilla de `packages-status-cache.json` sigue en UTF-8 sin BOM (INV-INS-04) y los tests nuevos
  no necesitan Excel, R, Julia ni Python (INV-TEST-03). YAML valido.
- Disciplina: `git status --short` vacio, `master` y `origin/master` en `dac6156`, sin push ni
  merge, sin credenciales.

## Observaciones sin bloqueo (no exigen cambio en esta tarea)

- Si en el futuro se anade una ruta a la clase datos y se aplica el script sobre una instalacion ya
  endurecida, el baseline de esa ruta nueva se mide sobre la raiz endurecida (herencia `RX`), asi
  que no recibira escritura. Queda en solo lectura, no en silencio: `Measure-DataState` lo mete en
  la lista de rutas cerradas y el informe lo imprime y se registra en `install.log`.
- Siguen en pie las tres observaciones de la pasada anterior (el `neven_http.log` de la raiz, el
  `-ErrorAction SilentlyContinue` de la copia del script en la fase 8, y el `OwnedByNonPrivileged`
  de una reinstalacion con ficheros del usuario). No se reabren: ninguna es un fallo alcanzable de
  correccion, seguridad o datos, y la ultima es la regla aprobada en el plan.
