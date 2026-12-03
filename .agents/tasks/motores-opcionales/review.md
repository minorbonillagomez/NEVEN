# Motores opcionales: segunda pasada sobre los 12 hallazgos

El commit `8e34a27` cierra los 12 hallazgos de la pasada anterior, incluidos los tres
bloqueantes. El botón **Motores** del Ribbon ya tiene rama `else` con el aviso de activar
el complemento y las tres URL oficiales; el NSIS ejecuta la detección desde
`$PLUGINSDIR` con la ruta absoluta de `powershell.exe` y comprueba el código de salida
con un `MessageBox` visible cuando falla; y `LanguageConfigState::DisabledByUser` pasa a
`DisabledInConfig`, con lo que un `enabled: false` escrito por la plantilla o por una
detección fallida ya no se le atribuye al usuario. Las dos comprobaciones que exigía este
paso pasan.

**Watch for:** `preferences.auto_start_engines` gana sobre `enabled` en
`start_studio.resolve_languages` y ningún camino del instalador lo refresca, así que un
`-ConfigureOnly` puede quedar sin efecto para Studio (confirmado). El instalador ahora
vacía el `home` de todo motor que su propia detección no encuentre, incluido un `home`
escrito a mano (confirmado, menor). La fila 0 de la tabla de las 8 combinaciones afirma
que "toda formula de motor devuelve el texto del motor que le toca", y `NEVEN.R` /
`NEVEN.J` / `NEVEN.P` no están registradas cuando falta su motor: devuelven `#¿NOMBRE?`
sin motivo (confirmado).

Resultado de las dos comprobaciones obligatorias:

- **Las siete claves de lenguaje numéricas fijas no están.** `git grep "CallLanguage([0-9]"`
  solo acierta en `engine_matrix_tests.cc:440`, el test que verifica que una clave fuera
  de rango sigue fallando. En `basic_functions.cc` quedan dos llamadas con clave numérica
  (L175 y L240) y en ambas la clave es el `num - 1000` de `BCALL`/`BEXEC`, que por
  construcción es la posición en `GetServices()`. No hay ningún literal 0/1/2.
  `GetLanguageService([0-9]` y `GetServices()[` no aparecen en `Core` ni en `Common`.
- **Ninguna de las 8 combinaciones deja un fallo mudo en las funciones estáticas.** Las
  siete llamadas corregidas pasan por `CallLanguageByName`, que ante un servicio ausente
  escribe `EngineUnavailableMessage(name, GetLanguageState(name))` en `response.err()`, y
  tanto `RJ_Call_Dispatch` como `RJ_Chart_Generic` convierten ese `err` en texto de celda.
  `EngineMatrix/EngineSubsetTest` cubre ahora los seis wrappers (`NevenX.*`,
  `NEVEN.Chart.*`) y `NEVEN.Pluto.Data` sobre las 8 máscaras de bits. El único punto donde
  un motor ausente produce un error de Excel pelado es el de las funciones de prefijo
  (`NEVEN.R`, `NEVEN.J`, `NEVEN.P`), que no se registran: es preexistente y una decisión
  explícita de `plan.md` (líneas 11-15), pero contradice lo que dice el documento nuevo.

**Verdict**: APPROVED

## High-level view

Los tres bloqueantes están cerrados con el remedio que pedía la revisión, no con una
variante más débil. El bloque NSIS nuevo lo compilé yo aparte, porque `makensis` aborta en
la línea 62 del script real y nunca llega a parsearlo en contexto.

La precedencia de capas sobre `enabled` sigue siendo la parte frágil, y ahora hay una capa
más que en la pasada anterior. `languages_from_engine_config` es nueva y antepone
`preferences.auto_start_engines` a `enabled`; el POST de Studio mantiene las dos en
sincronía, pero el instalador escribe solo `enabled` y `home`. Un usuario que guardó una
vez los motores en Studio y después instala Julia y corre `-ConfigureOnly` acaba con el
XLL usando Julia y Studio sin arrancarla.

El vaciado del `home` no rompe a ninguno de sus dos lectores, que tratan la cadena vacía
como "sin override". El coste es que `home` deja de ser un campo que el usuario pueda
fijar: no hay UI que lo escriba y el siguiente `-ConfigureOnly` lo borra si la detección
del instalador no encuentra ese motor.

El toast nuevo de `runScript` cubre los tres estados que faltaban, pero la rama `!info`
diagnostica mal el caso en que el servidor de Studio no responde: `refreshEngineStatus`
deja `ENGINE_INFO` vacío y el usuario lee "Sin informacion. NEVEN no instala motores.
Actívelo en Settings > Motores", que apunta a una pantalla que tampoco puede cargar.

La evidencia de verificación integral que faltaba (ítem 21 de FEAT-004) está en el mensaje
de `8e34a27` y es aritméticamente coherente: 417 + 8 casos nuevos = 425 ctest, 45 + 8 = 53
en `EngineMatrix`, 44 + 3 (un test parametrizado sobre las tres copias) = 47 pytest, más
`NEVENRibbon`, `node --check`, el parseo del `.ps1` y los dos YAML. Los cuatro
`FEAT-00x.json` no se actualizaron con esa pasada, pero el commit la registra.

El árbol está limpio: sin `__pycache__`, sin `neven-config.json` real, sin credenciales, y
el diff completo no añade ni una descarga, ni un `Invoke-WebRequest`, ni la ejecución de
un instalador de terceros.

<details>
<summary>Issues (8)</summary>

1. **`auto_start_engines` gana sobre `enabled` y nadie lo refresca** (confirmado) — `start_studio.languages_from_engine_config` devuelve `preferences.auto_start_engines` antes de mirar `enabled`, y ni `Install-NEVEN.ps1` ni la plantilla lo tocan. Tras un `-ConfigureOnly` que habilita un motor nuevo, Studio sigue arrancando la lista vieja. Que el instalador reescriba `auto_start_engines` junto con `enabled`, o que `resolve_languages` intersecte ambas.
2. **El instalador borra un `home` escrito a mano** (confirmado) — `Update-NEVENConfig` vacía `NEVEN.<Lang>.home` de todo motor con `Path` vacío, y `Get-EngineStatus` solo rellena `Path` con lo que encuentran `Find-R/Find-Julia/Find-Python`. Un motor en una ruta no estándar pierde su override en cada `-ConfigureOnly`. Vaciar solo cuando el directorio ya no exista, o no vaciar si el valor no lo escribió el instalador.
3. **`home` de una versión inadecuada sin validar** (probable) — `Get-EngineStatus` pone `Path` cuando `Found`, sin exigir `Adequate`, así que un R 3.6 detectado deja `home` apuntando a él con `enabled: false`. Si el usuario activa el motor desde Studio, `GetBestVersion` acepta el override con prioridad 1000 y `LanguageService` no vuelve a comprobar la versión. Escribir `home` solo cuando `Available`, o validar la versión del override.
4. **El toast de `runScript` culpa al motor cuando el servidor está caído** (confirmado) — con `ENGINE_INFO` vacío porque `refreshEngineStatus` falló, la rama `!info` muestra "Sin informacion. NEVEN no instala motores" y remite a Settings > Motores. Distinguir "servidor no disponible" de "motor no disponible", como ya hace el `title` de los puntos.
5. **El selector de lenguaje solo anota "no instalado"** (confirmado, menor) — `annotateScriptLangOptions` mira `installed === false` y no `enabled === false`, así que un motor instalado y desactivado aparece como una opción limpia mientras el toast dice "Desactivado". Anotar también ese estado.
6. **La copia de `$INSTDIR\Install-NEVEN.ps1` y el consejo de ejecutarla** (probable) — el `File "Install-NEVEN.ps1"` a `$INSTDIR` sigue, y el `MessageBox` nuevo le dice al usuario que ejecute `$INSTDIR\Install-NEVEN.ps1 -ConfigureOnly`, que necesita permisos para reescribir el config. El problema de DACL se aplazó, no se eliminó: comprobar la ACL efectiva de `$INSTDIR` tras una instalación limpia y en una ruta elegida por el usuario.
7. **La tabla de las 8 combinaciones promete más de lo que hay** (confirmado) — la fila 0 dice "Toda formula de motor devuelve el texto del motor que le toca", pero `NEVEN.R`/`NEVEN.J`/`NEVEN.P` y `NEVEN.<prefix>.Call` solo se registran para motores configurados (`excel_api_functions.cc` L126-182) y devuelven `#¿NOMBRE?` sin motivo. Decir en la tabla qué familias de funciones sí llevan mensaje y cuál no, o registrar stubs dentro de `xlAutoOpen`.
8. **Sin cobertura automática del Ribbon, de `-ConfigureOnly` ni del bloque NSIS** (confirmado, menor) — ningún test toca `NEVENRibbon`, `-ConfigureOnly` se comprobó a mano y `makensis` nunca llega a la línea 173 del `.nsi` real porque aborta en la 62 por `Dist/` sin poblar. Poblar `Dist/` con un icono de relleno en el paso de empaquetado, o compilar el `.nsi` con un `!define` que salte la página de icono.

</details>

<details>
<summary>Details</summary>

## Las cuatro capas que deciden qué motor arranca

Tras el commit de arreglos hay cuatro fuentes de verdad para "qué motores usar" y solo dos
escritores. El orden que aplica `resolve_languages` es:

```
--languages (CLI)  ->  Standalone.languages  ->  preferences.auto_start_engines  ->  NEVEN.<Lang>.enabled
                            (manual)                (POST /api/engines/config)        (instalador, POST)
```

`Standalone.languages` quedó documentada en `MOTORES_OPCIONALES.md`, que era el remedio
aceptado para el hallazgo 7. Lo que aparece con `languages_from_engine_config`, que es
nueva en esta rama, es la tercera capa: `preferences.auto_start_engines`. El POST de
`/api/engines/config` la deriva del `enabled` ya persistido, así que las dos no pueden
divergir por ese camino; el instalador, en cambio, no la escribe nunca
(`grep auto_start_engines src/Install/Install-NEVEN.ps1` no devuelve nada) y la plantilla
no trae sección `preferences`.

La consecuencia concreta: una instalación nueva se comporta bien (sin `preferences`, se cae
a `enabled`), pero en cuanto el usuario guarda una vez los motores en Studio, esa lista se
congela frente al instalador. Instala Julia, corre `-ConfigureOnly`, el XLL la usa, y
Studio sigue arrancando solo lo que había en `auto_start_engines`. No es un fallo mudo (el
punto del panel queda ámbar, "Habilitado, sin conectar"), pero el remedio que el producto
recomienda no surte todo su efecto.

## Vaciar `home` y lo que eso cambia del contrato

Lo que cambia es quién manda sobre `home`. La tabla del documento ya lo declara
("El instalador: lo escribe para los motores detectados y lo vacia para los que no
detecta"), pero el efecto es que `home` deja de ser utilizable como override manual: no hay
UI que lo escriba y el siguiente `-ConfigureOnly` lo borra. Para un R instalado en una ruta
que `Find-R` no inspecciona, el usuario no tiene forma estable de apuntar a él.

Hay un caso adicional en el que `home` sí sobrevive y no debería. `Get-EngineStatus` rellena
`Path` con `$info.Path` cuando `$found`, sin exigir `$info.Adequate`:

```powershell
$found = [bool]($info -and $info.Found)
if ($found) { $version = $info.Version; $path = $info.Path }
...
Available = [bool]($found -and $info.Adequate)
```

Un R por debajo de `minMajor/minMinor` queda con `enabled: false` y `home` apuntando a él.
Si el usuario lo activa desde el panel de Studio, `LanguageService` no revalida la versión
después de `GetBestVersion` (`language_service.cc` L94-107: acepta cualquier
`home_path` no vacío), así que el override de prioridad 1000 pasa por encima del chequeo
de versión del instalador.

## El toast nuevo y el caso del servidor caído

La condición nueva cubre los tres estados que faltaban:

```js
if (!info || (!info.running && (info.installed === false || info.enabled === false))) {
```

El problema está en `!info`: `ENGINE_INFO` solo
se llena en `refreshEngineStatus` y `loadEnginesStatus`, y el `catch` de la primera deja el
objeto vacío cuando el servidor no responde. En ese caso el texto es "Sin informacion.
NEVEN no instala motores. Actívelo en Settings > Motores", que describe un problema de
motor cuando el problema es el servidor, y remite a una pestaña que tampoco va a cargar. El
mismo `catch` ya sabe decirlo bien en el `title` del punto ("servidor no disponible").

## Lo que la tabla de combinaciones no dice

La fila 0 de `MOTORES_OPCIONALES.md` afirma que "Toda formula de motor devuelve el texto del
motor que le toca, con motivo y enlace". Vale para las siete funciones estáticas corregidas
y para `NEVEN.Status`, no para las dinámicas. `RegisterBasicFunctions` fase 2 itera
`lm.GetServices()`, que solo contiene motores configurados, así que sin Julia no existen
`NEVEN.J` ni `NEVEN.J.Call` y la celda recibe `#¿NOMBRE?`.

`plan.md` L11-15 lo decide a propósito (rellenar huecos en el vector desplazaría las claves
de `BCALL`/`BEXEC`) y `investigacion.md` §3.2 lo tenía catalogado como `PROD-10`, así que no
lo cuento como hallazgo bloqueante ni como regresión: es la línea base. Pero un libro que
usaba `=NEVEN.J("...")` abierto en una máquina sin Julia sigue sin recibir el motivo, y el
documento nuevo da a entender lo contrario. Registrar un stub por motor del catálogo dentro
de `xlAutoOpen` (donde `INV-CORE-01` lo permite) sería compatible con mantener
`GetServices()` limpio, porque el stub no necesita entrar en ese vector.

## Verificación

Comprobé el bloque NSIS nuevo por mi cuenta, porque es el único cambio de esta tanda que
`makensis` no puede validar en contexto: el script real aborta en la línea 62
(`Error while loading icon from "Dist\NEVEN_studio.ico"`, línea base) antes de llegar a la
173. Aislado en un `.nsi` mínimo con `InitPluginsDir`,
`File "/oname=$PLUGINSDIR\Install-NEVEN.ps1"`, `nsExec::ExecToLog`, `StrCmp`, `IfSilent`,
`MessageBox` y la etiqueta `engine_detection_done`, `makensis /V2` devuelve 0. El uso de
`StrCmp $0 "0"` también cubre los valores no numéricos que `nsExec` empuja cuando no
consigue lanzar el proceso.

No reejecuté las suites. La evidencia del mensaje de `8e34a27` (425/425 ctest, 53/53
`EngineMatrix`, 47 pytest, `NEVENRibbon` compilado, `node --check`, parseo del `.ps1`,
`yaml.safe_load` de P2 y P4) es consistente con el diff: los 8 casos C++ nuevos son
`ChartAndPlutoWrappersReportTheirOwnAbsentEngine` sobre las 8 máscaras, y los 3 pytest
nuevos son `test_both_config_readers_tolerate_a_bom` parametrizado sobre las tres copias
del servidor. Eso cierra el ítem 21 de FEAT-004, aunque los `FEAT-00x.json` siguen citando
los números de la pasada anterior.

Las tres copias del servidor HTTP recibieron el cambio de `utf-8-sig` (líneas 426/4709,
426/4788 y 514/4555). Siguen difiriendo entre sí, pero también difieren en la base
`7b207f41`, así que esa divergencia no es de esta rama.

</details>

<details>
<summary>Ficheros tocados en esta pasada (8e34a27)</summary>

| Fichero | Qué cambió |
|---|---|
| `src/Ribbon/ribbon_connect.h` | Rama `else` del botón **Motores**: aviso de activar el complemento y las tres URL oficiales |
| `src/Install/NEVEN-Setup.nsi` | Detección desde `$PLUGINSDIR` con la ruta absoluta de `powershell.exe`; comprobación de `$0` con `MessageBox` visible |
| `src/Install/Install-NEVEN.ps1` | Vacía `NEVEN.<Lang>.home` de los motores no detectados |
| `src/Common/engine_availability.{h,cc}` | `DisabledByUser` pasa a `DisabledInConfig`; el consejo añade `-ConfigureOnly`; el enlace y el consejo dejan de ser excluyentes |
| `src/Core/src/basic_functions.cc`, `language_service.cc`, `include/language_service.h` | Renombrado del estado y texto `DESACTIVADO en neven-config.json` |
| `src/TaskPane/taskpane.js` | `runScript` avisa también con `enabled === false` y con `ENGINE_INFO` vacío, vía `engineStatusText` |
| `src/TaskPane/neven_http_server.py` + copias en `src/startup` y `src/ControlPython/startup` | El POST de `/api/engines/config` lee con `utf-8-sig` |
| `src/tests/engine_matrix_tests.cc` | `ChartAndPlutoWrappersReportTheirOwnAbsentEngine` (x8) y aserto de `-ConfigureOnly` en los dos tests de `NEVEN.Status` |
| `src/tests/repo_hygiene_tests.cc` | `EngineEnabledValue` lee el valor anclado al `:` de la clave |
| `src/tests/test_engine_availability.py` | `test_both_config_readers_tolerate_a_bom` (x3 copias) |
| `src/docs/MOTORES_OPCIONALES.md` | Fila de `Standalone.languages`, precedencia de capas, dependencia de Python de Studio, textos de estado nuevos |
| `src/docs/ontologia/neven-core/neven-ontology-p2.yaml`, `p4.yaml` | Lector `utf-8-sig` del POST; `home` vaciado de los motores no detectados |

Diff completo: `git -C f:\ANTIGRAVITY\2026\NEVEN\.worktrees\motores-opcionales diff 7b207f41e278a6c8e5ec00e47541180eeef36c0d...HEAD`

</details>
