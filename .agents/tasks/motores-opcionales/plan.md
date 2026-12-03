# Implementation Plan — Motores opcionales (R, Julia, Python)

Base: worktree `f:\ANTIGRAVITY\2026\NEVEN\.worktrees\motores-opcionales`, rama `motores-opcionales`,
base `7b207f4` (CI verde). Todas las rutas de este plan son relativas a esa raiz.
Fuente: `.agents\tasks\motores-opcionales\investigacion.md` y las decisiones (a) detectar e informar
con enlaces oficiales y escribir `enabled`, (b) informar siempre, nunca ocultar en silencio,
(c) la eleccion se persiste y se cambia sin reinstalar.

Decisiones de diseno que este plan toma (no quedan abiertas para el implementador):

- **Despacho por nombre, no por indice.** Las funciones estaticas (`NevenX.R/J/P`, `NEVEN.Chart.R/P/J`,
  `NEVEN.Pluto.Data`) resuelven el motor por nombre via `LanguageManager::GetLanguageService(const std::string&)`
  (ya existe, `Core/src/LanguageManager.cc` L61-68). Se descarta "rellenar huecos" en el vector con
  servicios no configurados porque `GetServices()` alimenta el registro de prefijos
  (`Core/src/excel_api_functions.cc` L129) y registrar `NEVEN.J` sin Julia reintroduciria `#¿NOMBRE?`.
- **Motivo del fallo visible en la celda.** `INV-CORE-01` prohibe re-registrar funciones fuera de
  `xlAutoOpen`, asi que la unica via es que la funcion ya registrada devuelva texto explicativo. Se
  distingue "no instalado" de "desactivado por el usuario" guardando el motivo en la fase de
  configuracion (`unavailable_languages_`), sin cambiar que `GetServices()` solo contenga motores usables.
- **Un solo detector en el instalador.** En vez de duplicar `Find-R/Find-Julia/Find-Python` en un script
  nuevo para NSIS, se agrega el modo `-ConfigureOnly` a `Install-NEVEN.ps1` (que ya las contiene y que
  `Build-Installers.ps1` empaqueta como un unico .exe con ps2exe, por lo que no admite dot-sourcing).
  NSIS invoca ese modo; el mismo modo sirve para reconfigurar motores despues sin reinstalar.
- **Un solo escritor de `enabled` en caliente.** El servidor HTTP (`_handle_engines_config`) sigue siendo
  el escritor; los toggles muertos del Ribbon (`ribbon_connect.h` L1164-1265, `WriteMotorEnabled` L131-168,
  edicion del JSON por busqueda de cadenas) NO se exponen: se deja el Ribbon como informador y se le
  agrega un boton que invoca el callback `OnEngineStatusCommand` ya cableado en las tres patas de
  `INV-RIBBON-01`. Asi se evita un segundo escritor fragil.
- **Defaults de la plantilla alineados a la ontologia** (`R: true`, `Julia: false`, `Python: false`,
  P4 `motores_default` L395-398), y el instalador sobreescribe los tres `enabled` con el resultado de la
  deteccion. En modo actualizacion se respeta un `enabled:false` previo del usuario aunque el motor exista.

---

- [ ] 1. Crear el catalogo y los mensajes de disponibilidad de motores, en `Common/`.
      Nuevo par `engine_availability.h/.cc` con: tabla de los tres motores que NEVEN conecta
      (nombre `R`/`Julia`/`Python`, prefijo, URL oficial HTTPS tomada de las que ya usa el instalador en
      `Install-NEVEN.ps1` L411/L441/L471), `EngineDownloadUrl(name)` y
      `EngineUnavailableMessage(name, reason)` que produce texto ASCII (sin acentos ni em-dash, como
      `basic_functions.cc` L1054/L1074) del tipo: `"R no esta disponible: <motivo>. NEVEN no instala
      motores. Descargue R de https://cran.r-project.org/bin/windows/base/ y active el motor en NEVEN
      Studio > Settings > Motores (requiere reiniciar Excel)."`
      **Va en `Common/`, no en `Core/`**: `Common/PlutoManager.cc` tambien lo necesita (item 6b) y
      `Common` no puede depender de `Core`, mientras que `Core` ya incluye `${CMAKE_SOURCE_DIR}/Common`
      (`Core/CMakeLists.txt` L6-16) y enlaza `Common` (L17-25). `Common/CMakeLists.txt` tiene lista
      explicita de fuentes (`COMMON_SOURCES` L3-49), asi que hay que agregar `engine_availability.cc` ahi
      — no basta con crear el fichero.
      Files: `src/Common/engine_availability.h`, `src/Common/engine_availability.cc`, `src/Common/CMakeLists.txt`
      Verify: reconfigurar primero (`cmake -S src -B src/Build -A x64 -DBUILD_TESTS=ON -DSKIP_LANGUAGE_TARGETS=ON`)
      y luego `cmake --build src/Build --config Release --target NEVEN_Core --parallel` compila sin errores.
      El reconfigure es obligatorio: `Core/CMakeLists.txt` usa `file(GLOB src/*.cc)` (L2), que no detecta
      ficheros nuevos sin volver a configurar, y `COMMON_SOURCES` acaba de cambiar.

- [ ] 2. Registrar el motivo por el que un motor no quedo configurado.
      En `LanguageService` agregar `enum class LanguageConfigState { Configured, NotInConfig, DisabledByUser, NotFound }`,
      el miembro `config_state_` y el accesor `config_state()`; asignarlo en las tres puertas del
      constructor (`language_service.cc` L59-60 → `NotInConfig`, L65-70 → `DisabledByUser`,
      L104 → `NotFound`, exito → `Configured`).
      Files: `src/Core/include/language_service.h`, `src/Core/src/language_service.cc`
      Verify: `cmake --build src/Build --config Release --target NEVEN_Core --parallel` compila; el
      comportamiento de `configured()` no cambia.

- [ ] 3. Agregar despacho por nombre y lista de motores ausentes a `LanguageManager` (usa el item 2).
      En `ConfigureLanguages` guardar los servicios no configurados en un vector
      `unavailable_languages_` (`{name, LanguageConfigState}`) sin tocar `language_services_`;
      exponer `GetUnavailableLanguages()`, `LanguageConfigState GetLanguageState(const std::string&)` y
      `CallLanguageByName(const std::string& name, response, call)` que resuelve por nombre, respeta el
      chequeo `HealthStatus::Unavailable` de `CallLanguage` (L72-77) y, si no hay servicio, hace
      `response.set_err(EngineUnavailableMessage(...))` con el motivo del item 2.
      `Shutdown()`/`ResetForTesting()` deben limpiar tambien `unavailable_languages_`.
      Files: `src/Core/include/LanguageManager.h`, `src/Core/src/LanguageManager.cc`
      Verify: compila `NEVEN_Core`; `ctest --test-dir src/Build --output-on-failure -C Release --timeout 120`
      sigue pasando igual que antes del cambio.

- [ ] 4. Exponer `CallLanguageByName` en el singleton del motor.
      Agregar el forwarder en `RJ2XCL_Engine` junto a `CallLanguage` (`rj2xcl.cc` L591-593,
      declaracion en `rj2xcl.h` L144).
      Files: `src/Core/include/rj2xcl.h`, `src/Core/src/rj2xcl.cc`
      Verify: compila `NEVEN_Core`.

- [ ] 5. Reemplazar las claves de lenguaje fijas por nombres en las funciones estaticas (usa el item 4).
      Extraer el cuerpo de `RJ_Call_Generic` (`basic_functions.cc` L194-240) a un helper interno que
      acepte nombre o clave, dejar `RJ_Call_Generic` igual (lo usan las macros `BCALL`, cuya clave SI
      coincide con el indice del vector por construccion en `excel_api_functions.cc` L126-182) y agregar
      `RJ_Call_ByName(const char* lang, ...)`. Cambiar: `NevenX_R` L2147 → `"R"`, `NevenX_J` L2160 → `"Julia"`,
      `NevenX_P` L2173 → `"Python"`; la firma de `RJ_Chart_Generic` L2264 a nombre y sus tres llamadas
      L2504/L2510/L2516 a `"R"`/`"Python"`/`"Julia"` (con su `CallLanguage` interno L2467);
      `RJ_PlutoData` L842 `CallLanguage(1,...)` → `CallLanguageByName("Julia", ...)`.
      Files: `src/Core/src/basic_functions.cc`, `src/Core/include/basic_functions.h`
      Verify: compila `NEVEN_Core` y `rj2xcl_tests`; `ctest` sigue en verde (los tests existentes
      `BasicFunctionsTest.RJCallGeneric_HandlesInvalidInputType` y `RJExecGeneric_HandlesInvalidInputType`
      siguen usando la firma numerica y deben pasar sin cambios).

- [ ] 6. Hacer que `NEVEN.Status` informe de los tres motores, presentes o no (usa los items 1 y 3).
      Reescribir `NEVEN_Status` (`basic_functions.cc` L1131-1175) para recorrer el catalogo del item 1:
      por cada motor, `OK` / `activado, sin conectar` / `DESACTIVADO por el usuario` /
      `NO INSTALADO` con su URL oficial; cerrar con una linea que indique donde se cambia la eleccion
      (NEVEN Studio > Settings > Motores, efecto al reiniciar Excel, `INV-CMN-01`). Reutilizar
      `EngineUnavailableMessage` para el texto del motor ausente en `NEVEN_IniciarJulia` L1054/L1074.
      Hoy `NEVEN_Status` solo recorre `GetServices()` y con cero motores imprime `0/0 engines connected`
      sin nombrar lo que falta: eso es exactamente el fallo silencioso que la decision (b) prohibe.
      Files: `src/Core/src/basic_functions.cc`
      Verify: cubierto por el item 8 (`EngineMatrix.StatusListsAllThreeEngines`).

- [ ] 6b. Dar el motivo y el enlace al unico boton del Ribbon que depende de un motor (usa el item 1).
      `btnPlutoStart` → `RunXllFunction(L"NEVEN.Pluto.Start")` (`ribbon_connect.h` L1034) → `RJ_PlutoStart`
      (`basic_functions.cc` L736) → `PlutoManager::StartPluto()`, que sin Julia devuelve
      `"Pluto server failed to start - check Julia installation"` (`PlutoManager.cc` L108-109, y lo mismo
      en L166 y L184). Es un mensaje, pero no dice que NEVEN no instala motores, no da el enlace oficial y
      lleva un em-dash no ASCII. Sustituir el caso `julia_path_.empty()` (L108-109) por
      `EngineUnavailableMessage("Julia", NotFound)` del item 1 y dejar los otros dos mensajes (L166, L184)
      en ASCII, que son fallos de lanzamiento, no de ausencia.
      Comprobado y sin cambio necesario: `btnTextAnalysis` (`ribbon_connect.h` L994-1008) y `btnSimulation`
      (L1011-1025) solo llaman `NEVEN.View` sobre un HTML estatico de `C:/NEVEN/workspace/`, no despachan a
      ningun motor; la investigacion los daba como dependientes de R/Julia, y no lo son en la capa Ribbon.
      Files: `src/Common/PlutoManager.cc`
      Verify: `cmake --build src/Build --config Release --target NEVEN_Core --parallel` compila; el test
      `EngineMatrix.PlutoStartWithoutJuliaNamesJuliaAndItsUrl` del item 8 afirma el texto nuevo llamando a
      `PlutoManager::Instance().StartPluto()` con `julia_path_` vacio (sin Julia instalado, `INV-TEST-03`).

- [ ] 7. Validar la ruta `home` del override en `DiscoveryService::GetBestVersion`.
      Si `override_home` no existe como directorio, registrar el aviso y continuar con la deteccion
      automatica en vez de devolver la ruta invalida (`DiscoveryService.cc` L239-248), para que un
      `home` heredado del empaquetado o de un motor desinstalado no haga pasar un motor por presente.
      Actualizar `DiscoveryServiceTest.GetBestVersionOverrides` (`discovery_tests.cc` L28-45), que hoy
      afirma lo contrario: usar un directorio temporal real para el caso valido y afirmar el fallback
      para `C:\Manual\R`.
      Files: `src/Common/DiscoveryService.cc`, `src/tests/discovery_tests.cc`
      Verify: `ctest --test-dir src/Build --output-on-failure -C Release --timeout 120 -R DiscoveryService`
      pasa con los 4 tests.

- [ ] 8. Agregar la suite de las 8 combinaciones de motores (usa los items 3, 5, 6 y 7).
      Nuevo `tests/engine_matrix_tests.cc` registrado en `tests/CMakeLists.txt` (lista de fuentes L1-33),
      siguiendo el patron de `language_service_tests.cc` (CallbackInfo + COMObjectMap + json11 inline) y
      de `basic_functions_tests.cc` (`ResetForTesting()` en SetUp/TearDown). Sin R, Julia ni Python
      instalados (`INV-TEST-03`): se crean directorios temporales como `home` y se inyecta el catalogo
      de `neven-languages.json` como array json11. Casos, parametrizados sobre los 8 subconjuntos:
      (a) `GetServices()` contiene exactamente los motores del subconjunto;
      (b) `CallLanguageByName("R"|"Julia"|"Python")` sobre un motor ausente devuelve un `err` que contiene
      el nombre pedido y su URL oficial, y NO el nombre de otro motor (regresion del despacho cruzado);
      (c) sobre un motor presente pero sin conectar devuelve `"not connected"` (`language_service.cc` L587);
      (d) `enabled:false` produce `DisabledByUser` y seccion ausente produce `NotInConfig`;
      (e) `CallLanguage(key)` fuera de rango sigue devolviendo `"invalid language key"`;
      (f) `NEVEN_Status()` con cero motores menciona `R`, `Julia`, `Python` y las tres URLs.
      Files: `src/tests/engine_matrix_tests.cc`, `src/tests/CMakeLists.txt`
      Verify: `ctest --test-dir src/Build --output-on-failure -C Release --timeout 120` pasa, con los
      tests nuevos visibles y el total previo (369) intacto.

- [ ] 9. Cerrar el contrato de configuracion y empaquetado.
      En `neven-config.template.json` poner `Julia.enabled: false` (L18-24) para alinear con la
      ontologia P4 `motores_default` (L395-398); en `Addin/CMakeLists.txt` cambiar la copia
      `Install/neven-config.json` (inexistente en el repo, `INV-BLD-04`) por
      `Install/neven-config.template.json` → `Dist/neven-config.json` (bloque L55-64).
      Agregar en `tests/repo_hygiene_tests.cc` tres tests de contrato: la plantilla existe y declara
      `enabled` para `R`, `Julia` y `Python`; `Install/neven-config.json` no existe en el repo;
      `Addin/CMakeLists.txt` no referencia `Install/neven-config.json`.
      Files: `src/Install/neven-config.template.json`, `src/Addin/CMakeLists.txt`, `src/tests/repo_hygiene_tests.cc`
      Verify: reconfigurar (`cmake -S src -B src/Build -A x64 -DBUILD_TESTS=ON -DSKIP_LANGUAGE_TARGETS=ON`)
      y `ctest ... -R RepoHygiene` pasa.

- [ ] 10. Hacer que el instalador PowerShell escriba la decision del usuario (usa el item 9).
      En `Update-NEVENConfig` (`Install-NEVEN.ps1` L2017-2078): escribir `enabled` para los tres motores
      segun `Found -and Adequate` ademas de `home` (L2042-2053); en modo actualizacion
      (`$choices.IsUpdate`) preservar un `enabled:false` previo aunque el motor se detecte, y registrarlo
      en el log; subir `ConvertTo-Json -Depth 5` a `-Depth 10` manteniendo `UTF8Encoding $false`
      (`INV-INS-04`). Pasar `-IsUpdate` desde la llamada L2188.
      Files: `src/Install/Install-NEVEN.ps1`
      Verify: parse sin errores con
      `[System.Management.Automation.Language.Parser]::ParseFile('src\Install\Install-NEVEN.ps1',[ref]$null,[ref]$e)`
      y el funcional del item 11.

- [ ] 11. Agregar el modo `-ConfigureOnly` al instalador (usa el item 10).
      Nuevo switch en el bloque `param` (L31-35). Antes de la validacion de `$DistDir` (L2104-2114),
      si `-ConfigureOnly`: ejecutar la deteccion (L2116-2121), `Show-PreflightSummary` (que ya ofrece los
      enlaces oficiales y re-detecta en la misma ejecucion), parchear `"$InstallDir\neven-config.json"`
      con `Update-NEVENConfig` y salir con `Exit-Installer 0`, sin desplegar ni registrar nada. Documentarlo
      en el bloque de ayuda (L18-30) como la via para reconfigurar motores sin reinstalar NEVEN.
      Files: `src/Install/Install-NEVEN.ps1`
      Verify: copiar `src\Install\neven-config.template.json` a `$env:TEMP\nevencfg\neven-config.json`,
      ejecutar `powershell -NoProfile -File src\Install\Install-NEVEN.ps1 -ConfigureOnly -Silent -InstallDir $env:TEMP\nevencfg`
      y comprobar con `ConvertFrom-Json` que `NEVEN.R/Julia/Python.enabled` coincide con lo que
      `Find-R/Find-Julia/Find-Python` reportan en esta maquina y que `home` quedo relleno solo para los detectados.

- [ ] 12. Quitar la asimetria de R y la promesa falsa en los mensajes del instalador.
      En `Show-PreflightSummary` cambiar `'[XX] R not found (REQUIRED for R functions)'` (L409) por el
      mismo trato que Julia y Python (`[!!] ... (opcional)`), y reformular los tres avisos para decir que
      instalar motores es responsabilidad del usuario. En `Get-UserChoices` (L512-575) reemplazar la
      pregunta solo-R que aborta (L539-552) por una unica pregunta simetrica que se hace solo si NO se
      detecto ningun motor ("Continuar sin motores? NEVEN se instala y usted podra activar motores
      despues"), conservando `ContinueWithoutR` para no romper los usos posteriores. En `Test-Installation`
      (L1767-1814) cambiar el chequeo `ControlR.exe exists` (L1779-1781) por un chequeo de los tres
      puentes (`ControlR.exe`, `ControlJulia.exe`, `ControlPython.exe`), que NEVEN siempre despliega, y
      agregar lineas informativas (no fallos) con el estado de cada motor detectado. En
      `Show-InstallationResult` (L1816-1848) sustituir la sugerencia fija `=NEVEN.R("1+1")` (L1832) por un
      resumen de motores habilitados, el enlace oficial de los que falten y la frase de que se pueden
      activar despues desde NEVEN Studio > Settings > Motores o con `-ConfigureOnly`.
      Files: `src/Install/Install-NEVEN.ps1`
      Verify: parse sin errores (item 10) y ejecucion `-ConfigureOnly -Silent` del item 11 sin excepciones;
      revisar la salida impresa: ningun motor aparece como REQUIRED.

- [ ] 13. Dar al instalador NSIS la deteccion y el parcheo que hoy no tiene (usa el item 11).
      En `NEVEN-Setup.nsi`: incluir `Install-NEVEN.ps1` en `SecCore` (junto a los configs, L94-99) e
      invocar al final de la seccion
      `nsExec::ExecToLog 'powershell -NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\Install-NEVEN.ps1" -ConfigureOnly -Silent -InstallDir "$INSTDIR"'`;
      reformular el texto de bienvenida (L50) para decir que los tres motores son opcionales y los instala
      el usuario, y el de la pagina final para mencionar el boton Motores del Ribbon y Settings > Motores;
      agregar `Delete "$INSTDIR\Install-NEVEN.ps1"` en la seccion `Uninstall`.
      Files: `src/Install/NEVEN-Setup.nsi`
      Verify: `& 'C:\Program Files (x86)\NSIS\makensis.exe' /V2 src\Install\NEVEN-Setup.nsi` falla
      exactamente igual que en la base — primer error `Error while loading icon from "Dist\NEVEN_studio.ico"`
      en la linea 62, sin errores de sintaxis nuevos (sin `Dist\` poblado no se puede compilar mas alla).

- [ ] 14. Publicar el estado real de los motores en el servidor HTTP.
      En `neven_http_server.py` agregar `_ENGINE_DOWNLOAD_URLS` (las tres URLs oficiales HTTPS) y
      `_detect_engine_installations(config_path=None)`, que devuelve por motor
      `{enabled, installed, home, running, url}` combinando: `NEVEN.<Lang>.enabled` y `home` de
      `neven-config.json`, verificacion de la ruta (`bin\x64\R.dll`, `bin\julia.exe`, `python.exe`),
      `shutil.which` como respaldo, y `_get_engine_status()` (L327-343) para `running`. Registrar
      `GET /api/engines/config` en el router GET (junto a `api/engines`, L660-662) devolviendo ese dict;
      `GET /api/engines` mantiene su forma `{r,python,julia}` booleana porque la consumen
      `taskpane.js` L1160 y el Ribbon por WinHttp. En `_handle_engines_config` (L4544-4610) devolver
      `warnings` cuando se habilita un motor no detectado (texto con la URL oficial, sin instalar nada) y
      calcular `auto_start_engines` a partir del `enabled` persistido de cada motor en vez de los defaults
      asimetricos hardcodeados (L4592-4597).
      **Son TRES copias versionadas, no dos** (`git ls-files '*neven_http_server.py'`), y las tres tienen
      ya los mismos endpoints de motores, en lineas distintas:
      `src/TaskPane/` (`_get_engine_status` L327, router `api/engines` L660 y `api/engines/config` L1124,
      `_handle_engines` L4528, `_handle_engines_config` L4544);
      `src/startup/` (L327, L660, L1144, L4607, L4623) — es la que el instalador despliega a
      `C:\NEVEN\startup\neven_http_server.py` (`Install-NEVEN.ps1` L1042-1046) via `Dist\startup\`;
      `src/ControlPython/startup/` (L415, L748, L1172, L4374, L4390) — la que la ontologia P2 L178 llama
      "servidor HTTP principal" y de la que cuelgan `src/TaskPane/tests/test_http_server_6_1.py` L29 y
      `start_studio.py` L808. Aplicar el mismo cambio a las tres; si no, la divergencia que ya documenta
      `G-TP-05` crece y el motor queda informado en una copia y no en la que se ejecute.
      Files: `src/TaskPane/neven_http_server.py`, `src/startup/neven_http_server.py`, `src/ControlPython/startup/neven_http_server.py`
      Verify: item 15.

- [ ] 15. Cubrir la deteccion del servidor con pytest (usa el item 14).
      Nuevo `tests/test_engine_availability.py` al estilo de `tests/test_datalab_handler.py`: carga las
      TRES copias del servidor del item 14 con `importlib.util.spec_from_file_location` (fijando
      `NEVEN_LOG_DIR` a `tmp_path`), parametrizando sobre las tres rutas, y por cada copia afirma: las tres
      URLs son HTTPS y de dominio oficial; con un config temporal donde `R.enabled=false` el resultado
      marca `enabled False`; con `home` apuntando a un directorio vacio `installed` es `False`; con `home`
      que contiene el archivo esperado `installed` es `True`; un motor sin seccion en el config no revienta.
      Un test final afirma que las tres copias exponen las mismas claves y las mismas URLs (evita que las
      copias divergan, `G-TP-05`).
      Files: `src/tests/test_engine_availability.py`
      Verify: `python -m pytest src/tests/test_engine_availability.py -q` — todos los tests pasan.

- [ ] 16. Dejar que el TaskPane muestre lo que falta y no sobreescriba la eleccion (usa el item 14).
      En `taskpane.js`: `loadEnginesStatus()` (L4677-4733) consulta `/api/engines/config` y pone
      `toggle.checked` desde `enabled` (hoy lo pone desde la conexion del pipe, L4721-4723, de modo que
      guardar desactiva un motor habilitado pero no arrancado), y escribe en
      `engine-<lang>-status` uno de `Conectado` / `Habilitado, sin conectar` / `Desactivado` /
      `No instalado`, y en `engine-<lang>-version` la ruta detectada o un enlace al sitio oficial creado
      con `document.createElement('a')` (sin `innerHTML`); `saveEnginesConfig()` (L4744-4790) muestra los
      `warnings` del servidor con `showToast()` (`INV-TF-01`/`INV-TF-03`: sin renderers nuevos);
      `refreshEngineStatus()` (L1151-1179) anota las opciones del `<select id="script-lang">` con
      `(no instalado)` cuando corresponde, sin quitar ninguna opcion (decision b), y `runScript()`
      (L1183-1196) avisa con `showToast()` y el enlace oficial si el motor elegido no esta instalado.
      No se toca `taskpane.html` (la definicion inline de `refreshEngineStatus` en L4560-4585 queda
      sobreescrita por `taskpane.js`, que carga despues en L6971).
      Files: `src/TaskPane/taskpane.js`
      Verify: `node --check src/TaskPane/taskpane.js` sin errores (`INV-TF-04`).

- [ ] 17. Hacer que el lanzador respete la eleccion persistida (usa el item 14).
      En `start_studio.py`, `resolve_languages` (L237-296): cuando no hay `--languages` ni
      `Standalone.languages`, en vez de devolver los tres, usar `preferences.auto_start_engines` si existe
      y si no los motores con `NEVEN.<Lang>.enabled` distinto de `false`; si el resultado queda vacio,
      arrancar el servidor sin motores (ya degrada con `_warn(...)` en L338/L687/L1050) en vez de intentar
      los tres. Actualizar el docstring para reflejar el nuevo orden de resolucion.
      Files: `src/TaskPane/start_studio.py`
      Verify: ampliar `tests/test_engine_availability.py` con tests de `resolve_languages` sobre dicts de
      config sinteticos (CLI gana; `Standalone.languages` gana sobre `enabled`; solo `enabled`;
      ninguno habilitado → conjunto vacio) y correr `python -m pytest src/tests/test_engine_availability.py -q`.

- [ ] 18. Dejar de prometer en el Ribbon motores que pueden no estar.
      En `ribbon_connect.h`: reescribir los dos mensajes que afirman que los tres motores estan
      disponibles (L1099-1101 y L1117-1119) para que remitan al boton Motores, y el aviso de recarga
      (L860) para hablar de "los motores disponibles" en vez de "R, Julia y Python". En `ribbon_ui.xml`
      agregar al grupo `grpNEVEN` un boton `btnEngineStatus` ("Motores") con
      `onAction="OnEngineStatusCommand"` — el callback ya cumple las tres patas de `INV-RIBBON-01`
      (`DispIds` L287-298, `GetIDsOfNames` L394, `Invoke` L866-885) y muestra la salida de `NEVEN.Status`
      del item 6, por lo que no hace falta codigo nuevo; su `supertip` explica que los motores son
      opcionales y donde se activan. No se exponen los toggles por motor (ver decisiones).
      Files: `src/Ribbon/ribbon_connect.h`, `src/Ribbon/ribbon_ui.xml`
      Verify: `cmake --build src/Build --config Release --target NEVENRibbon --parallel` compila sin
      errores (el XML viaja embebido en el recurso `IDR_XML2`).

- [ ] 19. Escribir el documento de las 8 combinaciones.
      Nuevo `docs/MOTORES_OPCIONALES.md`: politica (NEVEN ofrece las conexiones, el usuario instala los
      motores), que escribe y lee cada capa (`neven-languages.json` = catalogo, `neven-config.json`
      `NEVEN.<Lang>.enabled`/`home` = decision), la tabla de las 8 combinaciones con el comportamiento
      esperado por subsistema (formulas de Excel, `NEVEN.Status`, Ribbon, TaskPane, instalador) y, por
      cada fila, como se comprueba: el caso de `engine_matrix_tests.cc` que la cubre, el test de pytest, y
      el comando `-ConfigureOnly` del item 11. Incluir los tres enlaces oficiales y la instruccion de
      cambiar motores sin reinstalar (Settings > Motores o `-ConfigureOnly`; efecto al reiniciar Excel,
      `INV-CMN-01`).
      Files: `src/docs/MOTORES_OPCIONALES.md`
      Verify: cada fila de la tabla cita un test que existe; correr `ctest --test-dir src/Build -C Release -R EngineMatrix`
      y comprobar que los nombres citados aparecen en la salida.

- [ ] 20. Actualizar la ontologia con los cambios de contrato (usa los items 9, 13, 14).
      En `neven-ontology-p2.yaml` agregar `GET /api/engines/config` a la lista de endpoints (L209-221) y
      anotar en `studio_backend` que el servidor es el unico escritor en caliente de
      `NEVEN.<Lang>.enabled`. En `neven-ontology-p4.yaml` actualizar la descripcion de `INV-BLD-04`
      (L193-201) para reflejar que `Addin/CMakeLists.txt` ya copia el template, y anotar en
      `motores_default` (L395-398) que el instalador escribe los tres `enabled` desde la deteccion y que
      `-ConfigureOnly` permite cambiarlos sin reinstalar.
      Files: `src/docs/ontologia/neven-core/neven-ontology-p2.yaml`, `src/docs/ontologia/neven-core/neven-ontology-p4.yaml`
      Verify: `python -c "import yaml,sys; [yaml.safe_load(open(p,encoding='utf-8')) for p in sys.argv[1:]]" src/docs/ontologia/neven-core/neven-ontology-p2.yaml src/docs/ontologia/neven-core/neven-ontology-p4.yaml`
      sin excepciones.

- [ ] 21. Verificacion integral final.
      Reconfigurar y correr toda la cadena del brief sobre el arbol completo.
      Files: ninguno (solo verificacion)
      Verify: `cmake -S src -B src/Build -A x64 -DBUILD_TESTS=ON -DSKIP_LANGUAGE_TARGETS=ON`;
      `cmake --build src/Build --config Release --target NEVEN_Core rj2xcl_tests mock_engine_backend --parallel`;
      `ctest --test-dir src/Build --output-on-failure -C Release --timeout 120` (369 tests previos + los
      nuevos, 0 fallos); `cmake --build src/Build --config Release --target NEVENRibbon --parallel`;
      `python -m pytest src/tests/test_engine_availability.py -q`; `node --check src/TaskPane/taskpane.js`.
      Nota: `cmake`/`ctest` no estan en el PATH de esta maquina; usar
      `C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\`.

---

## Digest

Comandos de verificacion del proyecto (de `.github/workflows/build-and-test.yml` y del brief; no los
ejecute en este paso de planificacion, `cmake` no esta en el PATH y la base `7b207f4` es la que CI dejo
verde con exactamente estos comandos):

- Configure: `cmake -S src -B src/Build -A x64 -DBUILD_TESTS=ON -DSKIP_LANGUAGE_TARGETS=ON`
- Build: `cmake --build src/Build --config Release --target NEVEN_Core rj2xcl_tests mock_engine_backend --parallel`
- Test: `ctest --test-dir src/Build --output-on-failure -C Release --timeout 120` (369 tests segun el brief)
- Ribbon: `cmake --build src/Build --config Release --target NEVENRibbon --parallel`
- Python: `python -m pytest <archivo> -q` (Python 3.12.10, pytest 8.4.2 disponibles)
- JS: `node --check <archivo>` (node disponible)
- NSIS: `makensis` existe en `C:\Program Files (x86)\NSIS\makensis.exe`; sin `Dist/` poblado aborta en la
  linea 62 con `Error while loading icon from "Dist\NEVEN_studio.ico"` — esa es la linea base.
- `cmake`/`ctest`: `C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\CMake\CMake\bin\`

| Archivo | Bloque a cambiar (lo leido) | Test que lo cubre |
|---|---|---|
| `src/Common/engine_availability.h` (nuevo) | catalogo R/Julia/Python + URLs oficiales + `EngineUnavailableMessage` | `engine_matrix_tests.cc` (nuevo) |
| `src/Common/engine_availability.cc` (nuevo) | implementacion | idem |
| `src/Common/CMakeLists.txt` | `COMMON_SOURCES` L3-49 es lista EXPLICITA: hay que agregar `engine_availability.cc`; `add_library(Common STATIC ...)` L50, includes PUBLIC L51-60 (ya exporta `Common/`) | compilacion de `Common` y `NEVEN_Core` |
| `src/Common/PlutoManager.cc` | `Initialize` L42-67 (resuelve Julia via `GetBestVersion`, WARN L64 si falta); `StartPluto` L101-110 (`state_==RUNNING` L104, `julia_path_.empty()` L108-109 devuelve el mensaje sin efectos secundarios), fallos de lanzamiento L166 y L184 | `engine_matrix_tests.cc` |
| `src/Core/CMakeLists.txt` | `file(GLOB src/*.cc)` L2 (no se edita, pero obliga a reconfigurar cuando se agregan fuentes); includes `${CMAKE_SOURCE_DIR}/Common` L9; `target_link_libraries(... Common ...)` L17-25 | — |
| `src/Core/include/language_service.h` | `HealthStatus` L40; `configured()` L171; `prefix()` L189; `name()` L195; agregar `LanguageConfigState`/`config_state()` | `engine_matrix_tests.cc` |
| `src/Core/src/language_service.cc` | ctor L38-139 con las 3 puertas (L59-60 seccion ausente, L65-70 `enabled:false`, L92-106 discovery); `Call` L563-589 devuelve `"not connected"` sin pipe; `Shutdown` L518-550 seguro sin conexion | `engine_matrix_tests.cc`, `language_service_tests.cc` (2 tests hoy) |
| `src/Core/include/LanguageManager.h` | clase L35-105: `GetLanguageService(uint32_t)` L54, `(const std::string&)` L61, `CallLanguage` L69, `GetServices()` L95 | `engine_matrix_tests.cc` |
| `src/Core/src/LanguageManager.cc` | `ConfigureLanguages` L21-30 (solo guarda `configured()`), `GetLanguageService` L54-68, `CallLanguage` L70-83 (`"invalid language key"` L80, `Unavailable` L72-76) | `engine_matrix_tests.cc` |
| `src/Core/include/rj2xcl.h` / `src/Core/src/rj2xcl.cc` | `GetLanguageService` L143/L574, `CallLanguage` L144/L591; `Init()` L349+ con el orden fijo de `INV-CORE-02` (`ConfigureLanguages` L388, `MapFunctions`/`RegisterFunctions` al final) | compilacion de `NEVEN_Core` |
| `src/Core/src/basic_functions.cc` | `RJ_Call_Generic` L194-240; `RJ_PlutoData` L842 `CallLanguage(1,...)`; `NEVEN_IniciarJulia` L1036-1120 (mensajes L1054/L1074); `NEVEN_Status` L1131-1175; `NevenX_R/J/P` L2135-2180 (claves 0/1/2 en L2147/L2160/L2173); `RJ_Chart_Generic` L2264 + `CallLanguage` L2467; `RJ_Chart_R/P/J` L2504/L2510/L2516 | `basic_functions_tests.cc` (4 tests hoy), `engine_matrix_tests.cc` |
| `src/Core/include/basic_functions.h` | `funcTemplates` L35-150 (registra siempre `NevenX.*`, `NEVEN.Chart.*`, `NEVEN.Status`); `BCALL` L152-173; declaracion `RJ_Call_Generic` L175-196 | compilacion |
| `src/Core/src/excel_api_functions.cc` | fase 2 L126-182: registra `NEVEN.<prefix>` y `.Call` con `lang_index` = indice del vector (coherente, no se toca); despacho por descriptor L231/L324 | `ctest` completo |
| `src/Common/DiscoveryService.cc` / `.h` | `GetBestVersion` L235-273, override sin validar L239-248; declaracion L64-66 | `discovery_tests.cc` L28-45 (hay que actualizarlo) |
| `src/tests/CMakeLists.txt` | lista de fuentes L1-33; `mock_engine_backend` L48-49; `CMAKE_SOURCE_DIR` como define L64-66; `gtest_discover_tests` L77 | — |
| `src/tests/engine_matrix_tests.cc` (nuevo) | 8 combinaciones, mensajes por nombre, `NEVEN_Status` | el propio |
| `src/tests/repo_hygiene_tests.cc` | helpers `ReadProjectFile` L28-37, patron de tests de contrato L85-205 | el propio |
| `src/Install/neven-config.template.json` | `NEVEN.R` L11-17 (`enabled:true`), `Julia` L18-24 (`true` → debe ser `false`), `Python` L25-31 (`false`) | `repo_hygiene_tests.cc` (nuevo test) |
| `src/Install/neven-languages.json` | catalogo de 3 entradas (orden R, Julia, Python) — no se modifica; es lo que fija los prefijos | `engine_matrix_tests.cc` (lo replica inline) |
| `src/Addin/CMakeLists.txt` | copia de configs L55-64 (referencia a `Install/neven-config.json`, inexistente) | `repo_hygiene_tests.cc` (nuevo test) |
| `src/Install/Install-NEVEN.ps1` | `param` L31-35; `Find-R` L136-198, `Find-Julia` L200-272, `Find-Python` L274-346; `Show-PreflightSummary` L383-506 (enlaces y re-deteccion L411-489, `[XX] R ... REQUIRED` L409); `Get-UserChoices` L512-575 (aborto solo-R L539-552); `Test-Installation` L1767-1814 (`ControlR.exe exists` L1779-1781); `Show-InstallationResult` L1816-1848 (`=NEVEN.R("1+1")` L1832); `Update-NEVENConfig` L2017-2078 (solo `home` L2042-2053, `-Depth 5` L2070); flujo principal: validacion de Dist L2104-2114, deteccion L2116-2121, parcheo L2186-2188 | parse + ejecucion `-ConfigureOnly -Silent` sobre config temporal |
| `src/Install/NEVEN-Setup.nsi` | bienvenida L50 (motores "opcional"); `SecCore` L86-99 (3 puentes L90-92, configs L94-99); `.onInit` L288-296 (no detecta motores); `Uninstall` L240-285 | `makensis /V2` con la linea base documentada arriba |
| `src/TaskPane/neven_http_server.py` | imports stdlib L36-44; `_discover_pipe` L270-324; `_get_engine_status` L327-343; router GET L651-666; router POST L1086-1130 (`api/engines/config` L1124-1126); `_handle_script` 503 L4253-4322; `_handle_engines` L4528-4542; `_handle_engines_config` L4544-4610 (defaults asimetricos L4592-4597) | `tests/test_engine_availability.py` (nuevo) |
| `src/startup/neven_http_server.py` | misma copia desfasada: `_get_engine_status` L327, router L660/L1144, `_handle_engines` L4607, `_handle_engines_config` L4623; es la que el instalador copia a `C:\NEVEN\startup\` (`Install-NEVEN.ps1` L1042-1046) | idem (el test carga las tres copias) |
| `src/ControlPython/startup/neven_http_server.py` | TERCERA copia versionada, con los mismos endpoints en otras lineas: `_discover_pipe` L358, `_get_engine_status` L415, router L748/L1172, `_handle_engines` L4374, `_handle_engines_config` L4390. La ontologia P2 L178 la llama "servidor HTTP principal"; `src/TaskPane/tests/test_http_server_6_1.py` L29 y `start_studio.py` L808 apuntan aqui | idem |
| `src/Install/Sync-Dist.ps1` | `$Files` L35-47 y `$Directories` L50-60 copian `neven-config.json`, `startup/` y `TaskPane/` desde `C:\NEVEN` (`$SourceDir` L23) — explica por que el config del usuario es el de la maquina empaquetadora (`G-CFG-04`); no se modifica en este plan | — |
| `src/TaskPane/taskpane.js` | `refreshEngineStatus` L1151-1179; `runScript` L1183-1196; `loadEnginesStatus` L4677-4733 (`toggle.checked = connected` L4721-4723); `onEngineToggleChange` L4735-4742; `saveEnginesConfig` L4744-4790 | `node --check` |
| `src/TaskPane/taskpane.html` | no se modifica: markup de motores L2006-2084 (`engine-<lang>-status/version`, `toggle-engine-<lang>`), `<select id="script-lang">` L556-564, copia inline de `refreshEngineStatus` L4560-4585, carga de `taskpane.js` L6971 | — |
| `src/TaskPane/start_studio.py` | `resolve_languages` L237-296 (ignora `enabled` y `auto_start_engines`); degradacion ya correcta en L338, L687, L1050 | `tests/test_engine_availability.py` |
| `src/Ribbon/ribbon_connect.h` | `ReadMotorEnabled` L102-128 / `WriteMotorEnabled` L131-168 (edicion por cadenas; se deja sin exponer); `GetIDsOfNames` L354-429 (`OnEngineStatusCommand` L394); `OnReloadCommand` L821-864 (mensaje L860); `OnEngineStatusCommand` L866-885 (ya llama `NEVEN.Status`); `OnActivateNEVENCommand` L1090-1128 (mensajes falsos L1099-1101 y L1117-1119); toggles muertos L1164-1265 | build de `NEVENRibbon` |
| `src/Ribbon/ribbon_ui.xml` | 7 botones sin `getEnabled`/`getVisible`: `grpNEVEN` L8-25, `grpAnalysis` L28-45, `grpServer` L48-61, `grpNotebooks` L64-72 | build de `NEVENRibbon` |
| `src/docs/MOTORES_OPCIONALES.md` (nuevo) | tabla de 8 combinaciones + como se comprueba cada una | referencias cruzadas a `EngineMatrix.*` |
| `src/docs/ontologia/neven-core/neven-ontology-p2.yaml` | endpoints GET L209-221, POST L222-236; `INV-SB-01..05` L266-300 | `yaml.safe_load` |
| `src/docs/ontologia/neven-core/neven-ontology-p4.yaml` | `INV-BLD-04` L193-201; `motores_default` L395-398; `INV-INS-01..04` L471-505 | `yaml.safe_load` |

Invariantes que condicionan estos cambios (de la investigacion, §9): `INV-CORE-01` (no re-registrar
funciones fuera de `xlAutoOpen` — de ahi que la salida sea texto en la celda), `INV-CORE-02` (no
reordenar `Init()`), `INV-RIBBON-01` (callback nuevo = 3 patas; por eso se reusa `OnEngineStatusCommand`),
`INV-RIBBON-02` (nada que lance en `OnConnection`), `INV-CMN-01` (el cambio de `enabled` surte efecto al
reiniciar Excel), `INV-TF-01`/`INV-TF-03`/`INV-TF-04` (reusar `showToast`, UTF-8, ES5/ES6 sin bundler),
`INV-TEST-03` (los tests no requieren R/Julia/Python instalados), `INV-INS-03`/`INV-INS-04` (backup y
JSON UTF-8 sin BOM), `INV-BLD-04` (el build copia el template, el instalador lo nombra),
`INV-INS-01` (nunca commitear `neven-config.json`). No se tocan `NEVEN-SIM`, ni archivos `.R`
(no hace falta: `INV-NX-01`/`INV-SR-01` no entran en juego).

---

## Validacion del plan (revision posterior, sobre el codigo del worktree)

Revalidado contra el worktree en `7b207f4`. Lo que se comprobo leyendo codigo, y lo que cambio:

**Confirmado sin cambios.**

- Las claves fijas son exactamente las siete citadas y no hay mas: `grep` de
  `RJ_Call_Generic|RJ_Chart_Generic|CallLanguage\(|GetLanguageService\(` sobre `Core/src` y `Core/include`
  devuelve `basic_functions.cc` L842, L2147, L2160, L2173, L2504, L2510, L2516 como los unicos literales
  numericos. El resto de `CallLanguage` (L174, L226, L2467) recibe la clave como parametro.
- La razon de dejar `RJ_Call_Generic` numerica es correcta: `excel_api_functions.cc` L126-182 registra
  `RJ_ExecLanguage_<1000+lang_index>` / `RJ_CallLanguage_<1000+lang_index>` con `lang_index` = posicion en
  `GetServices()`, y `BCALL`/`BEXEC` (`basic_functions.h` L152-173, L197-201) hacen `num - 1000`, de modo
  que `NEVEN.r`/`NEVEN.j`/`NEVEN.p` resuelven bien con cualquier subconjunto de motores.
- `OnEngineStatusCommand` ya cumple las tres patas de `INV-RIBBON-01` y no tiene boton en el XML:
  `DispIds` L260, `GetIDsOfNames` L394, `Invoke` L866-885 (invoca `NEVEN.Status` por `_Run2` y lo muestra
  en un `MessageBoxA`). `ribbon_ui.xml` tiene 7 botones y ninguno es `btnEngineStatus`.
- `NEVEN_Status` (L1131-1175) solo recorre `GetServices()`: con cero motores imprime
  `0/0 engines connected` sin nombrar ninguno. El item 6 es necesario, no cosmetico.
- Las tres puertas de `configured_` estan donde dice el plan (`language_service.cc`: seccion ausente
  L58-59, `enabled:false` L63-70, discovery fallido L95-107).
- `discovery_tests.cc` L28-45 afirma hoy que `GetBestVersion("R","","C:\\Manual\\R")` devuelve la ruta
  inventada con `version == "Override"`: el item 7 tiene que actualizar ese test, como dice.
- `tests/CMakeLists.txt` lista las fuentes una por una (L1-33), asi que el fichero nuevo del item 8 hay
  que declararlo; `repo_hygiene_tests.cc` existe (8.824 bytes) y es el sitio correcto para los tests de
  contrato del item 9.
- `Addin/CMakeLists.txt` referencia `${CMAKE_SOURCE_DIR}/Install/neven-config.json`, que no existe
  (`INV-BLD-04` incumplida), y `neven-config.template.json` trae `Julia.enabled: true` frente al
  `false` que documenta P4 `motores_default`. Los dos arreglos del item 9 siguen aplicando.
- `Install-NEVEN.ps1` tiene las tres URLs oficiales ya escritas (L411 CRAN, L441 julialang.org,
  L471 python.org), `Update-NEVENConfig` escribe solo `home` (L2043, L2047, L2051) con
  `ConvertTo-Json -Depth 5` (L2070), el `param` esta en L31-34 (solo `-Silent`), y la llamada a parchear
  es L2188 sin `-IsUpdate` (que `$choices` si calcula, L524/L530/L571).
- `start_studio.py::resolve_languages` (L237-300) ignora `enabled` y devuelve los tres como fallback.
  Un conjunto vacio es seguro para el item 17: `main` solo itera `enabled_langs` (L1029-1033), el bucle de
  lanzamiento itera `executables` (L1038-1049), `_connect_engines` sale antes si `not processes`, y
  `start_server` arranca igual.

**Cuatro ajustes aplicados.**

1. **El catalogo pasa de `Core/` a `Common/` (item 1).** `Common/PlutoManager.cc` tambien necesita el
   mensaje y `Common` no puede depender de `Core`. `Common/CMakeLists.txt` tiene lista explicita de
   fuentes, asi que hay que editarla; crear el `.cc` no basta. Y como `Core/CMakeLists.txt` usa
   `file(GLOB)`, el verify del item 1 reconfigura antes de compilar.
2. **Item 6b nuevo: `PlutoManager::StartPluto()`.** `btnPlutoStart` es el unico boton del Ribbon que
   despacha a un motor, y sin Julia devuelve `"Pluto server failed to start — check Julia installation"`
   (`PlutoManager.cc` L108-109): mensaje sin enlace oficial, sin la frase de que NEVEN no instala motores y
   con un em-dash no ASCII. Queda cubierto por la decision (b) con el mismo texto que el resto.
   De paso se descarta trabajo que la investigacion sugeria: `btnTextAnalysis` (L994-1008) y
   `btnSimulation` (L1011-1025) solo abren un HTML estatico con `NEVEN.View` y no tocan ningun motor.
3. **Tres copias del servidor HTTP, no dos (items 14 y 15).** `git ls-files '*neven_http_server.py'`
   devuelve `src/TaskPane/`, `src/startup/` y `src/ControlPython/startup/`, y las tres ya tienen
   `_handle_engines_config`. Tocar dos dejaria el aviso de motor ausente en una copia y no en la que se
   ejecute, segun el arranque.
4. **Los verifies que agregan ficheros reconfiguran primero.** Un `cmake --build` a secas no recoge una
   fuente nueva cuando la lista viene de `file(GLOB)`.

**Reparto en FEAT.** El plan se ejecuta en cuatro tandas, cada una con su verificacion y su commit:

| FEAT | Items | Tema |
|---|---|---|
| FEAT-001 | 1-8 (incluido 6b) | Despacho por nombre, motivo visible en la celda, suite de las 8 combinaciones |
| FEAT-002 | 9-13 | Contrato de config y empaquetado, `-ConfigureOnly`, simetria de motores, NSIS |
| FEAT-003 | 14-18 | Servidor HTTP (3 copias) + pytest, TaskPane, `start_studio`, Ribbon |
| FEAT-004 | 19-20 | Documento de las 8 combinaciones y ontologia |

El item 21 (verificacion integral) no es de ninguna FEAT: lo ejecuta el paso de convergencia posterior.
