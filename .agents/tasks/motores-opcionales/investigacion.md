# Investigacion — Motores opcionales (R, Julia, Python) en NEVEN

**Alcance.** Responder con evidencia (fichero y linea) que hace hoy NEVEN ante cada combinacion de
motores presentes/ausentes, determinar cuales de las 8 combinaciones estan soportadas, listar las
brechas por subsistema y las invariantes de la ontologia que condicionan cualquier cambio.

**Codigo leido.** Worktree `f:\ANTIGRAVITY\2026\NEVEN\.worktrees\motores-opcionales`. Las rutas de
este informe son relativas a `src\` dentro de ese worktree salvo indicacion contraria. `CHAT.md` y
`informe-auditoria.md` se leyeron desde el repositorio principal.

**Lo que este paso NO hizo.** No se compilo ni se ejecuto la suite de 369 tests; no se modifico
ningun fichero del producto. La linea base de verificacion que usara la implementacion es la del
brief: `cmake -S src -B src/Build -A x64 -DBUILD_TESTS=ON -DSKIP_LANGUAGE_TARGETS=ON`, construir
`NEVEN_Core`, `rj2xcl_tests` y `mock_engine_backend` en Release, y
`ctest --output-on-failure -C Release --timeout 120` desde `src/Build`.

---

## 1. Que hace hoy el instalador si falta R, Julia, Python, o los tres

### 1.1 Instalador PowerShell (`Install\Install-NEVEN.ps1`, 2474 lineas)

El preflight detecta los tres motores y **nunca aborta por su ausencia**, con una excepcion: una
pregunta sobre R que el usuario puede responder abortando.

| Motor | Deteccion | Si falta |
|---|---|---|
| R | `Find-R` (L136-198): registro `HKLM\SOFTWARE\R-core\R`, PATH (`Rscript.exe`), filesystem `C:\Program Files\R\R-*`; minimo 4.4.1 (L188) | `Write-Log 'R not found' -Level WARN` (L195). En el resumen se marca **`[XX] R not found (REQUIRED for R functions)`** (L409) |
| Julia | `Find-Julia` (L200-272): PATH excluyendo `WindowsApps`, `%LOCALAPPDATA%\Programs`, `C:\Julia`, `%ProgramFiles%\Julia`; minimo 1.12.6 | `Write-Log 'Julia not found' -Level WARN` (L269). Resumen: `[!!] Julia not found (optional - math/ML functions)` (L439) |
| Python | `Find-Python` (L274-346): PATH excluyendo `WindowsApps`, registro `HKLM\SOFTWARE\Python\PythonCore`, `%LOCALAPPDATA%\Programs\Python\Python3*`; minimo 3.10 | `Write-Log 'Python not found' -Level WARN` (L343). Resumen: `[!!] Python not found (optional - AI functions)` (L469) |

`Show-PreflightSummary` (L383-508) ofrece, por cada motor ausente y solo en modo interactivo, abrir
la pagina de descarga (`Start-Process` a CRAN / julialang.org / python.org, L411, L442, L473) y
re-detectar tras instalar.

**El unico punto de aborto.** `Get-UserChoices` (L512-575) pregunta solo por R:

- L545: `Read-Host '  Continue without R? R-based functions will not work. (y/n) [y]'`
- L546-548: si el usuario responde `n` → `Write-Host 'Installation aborted by user.'` + `Exit-Installer 0`
- L550: en cualquier otro caso `$choices.ContinueWithoutR = $true` y la instalacion sigue
- L528: en modo `-Silent`, `ContinueWithoutR = $true` automaticamente

No existe pregunta equivalente para Julia ni para Python: su ausencia nunca detiene nada y nunca se
registra como decision.

**Despliegue.** `Install-NEVENFiles` (L581-717) define `$criticalFiles = @('NEVEN64.xll')` (L616) y
`$binaryFiles` con los tres puentes (L617-618). Un puente ausente del `Dist` produce
`Write-Log "$file not found in $SourceDir - skipping" -Level WARN` (L637) y la instalacion continua;
solo la falta de `NEVEN64.xll` aborta (L2187-2193).

**Fases condicionadas por motor** (todas degradan sin error):

- Paquetes R: L2314-2322, solo si `$choices.InstallRPackages -and $rInfo.Found`
- Paquetes Julia: L2325-2335
- Paquetes Python: L2338-2348; antes, `ensurepip` solo si Python existe (L2158-2174)
- Sysimage Julia (fase 6): L2379-2451; sin Julia imprime `Phase 6: Julia not available - sysimage skipped` (L2450)

**Verificacion final.** `Test-Installation` (L1767-1814) comprueba cinco cosas, y una de ellas es
**`ControlR.exe exists`** (L1779-1781). Ese chequeo no depende de que el usuario tenga R: mide el
binario del puente, que NEVEN siempre despliega. No hay chequeo equivalente para
`ControlJulia.exe` ni `ControlPython.exe`, ni chequeo de motor alguno.

**Respuesta.** Sin R: continua (y puede abortar solo si el usuario lo pide). Sin Julia: continua, con
aviso. Sin Python: continua, con aviso. Sin ninguno: continua igual; el add-in queda instalado y
registrado, y arranca sin ningun motor (ver §3). El instalador **no deja el add-in inservible por si
mismo**, pero tampoco registra la decision del usuario en ningun sitio.

### 1.2 Instalador NSIS (`Install\NEVEN-Setup.nsi`, 11.7 KB)

**No detecta ningun motor.** No hay `Function .onInit` que busque R, Julia o Python
(`.onInit`, L288-296, solo comprueba si NEVEN ya esta instalado). La pagina de bienvenida los declara
opcionales en prosa (`R 4.4+ (opcional)`, `Julia 1.12+ (opcional)`, `Python 3.10+ (opcional)`, L50)
y ahi acaba.

Los tres puentes se copian sin condicion dentro de la seccion `SecCore`, marcada `SectionIn RO`
(obligatoria, no desactivable):

- L90 `File "Dist\ControlR.exe"`
- L91 `File "Dist\ControlJulia.exe"`
- L92 `File "Dist\ControlPython.exe"`
- L95 `File "Dist\neven-config.json"`

`File` en NSIS falla **en tiempo de compilacion del instalador** si el fichero no esta en `Dist\`.
Y sobre todo: **el NSIS no parchea `neven-config.json`**. No existe equivalente de
`Update-NEVENConfig`, de modo que el `neven-config.json` que llega al usuario es exactamente el que
viaja en `Dist\`, con los `home` y los `enabled` que tenia la maquina que lo empaqueto.

---

## 2. Detecta, pregunta, o asume

**Detecta, y no pregunta.** La deteccion es automatica en los tres casos (`Find-R` L136,
`Find-Julia` L200, `Find-Python` L274) y el informe de auditoria la cita como una de las piezas que
funcionan bien (`informe-auditoria.md`, §3.3: *"Preflight de motores del instalador: Find-R (L136),
Find-Julia (L200), Find-Python (L274) ... exclusion del stub de WindowsApps, comprobacion de version
minima, enlace de descarga y pausa interactiva"*).

Lo que el instalador **no** hace es preguntar al usuario que motores quiere habilitar. Las unicas
preguntas relacionadas son reactivas: "¿abro la pagina de descarga?", "¿ya terminaste de instalar?"
y "¿continuo sin R?". El resultado de la deteccion se escribe en el config solo como ruta:

`Update-NEVENConfig` (L2017-2077) asigna `home` cuando el motor fue encontrado:

- L2040-2043 `$config.NEVEN.R.home = $RInfo.Path`
- L2044-2047 `$config.NEVEN.Julia.home = $JuliaInfo.Path`
- L2048-2051 `$config.NEVEN.Python.home = $PythonInfo.Path`

**Nunca toca `enabled`.** Ni para activarlo cuando el motor existe, ni para desactivarlo cuando no.
Si el config no existe, solo avisa: `Write-Log "Config file not found for patching: $ConfigPath" -Level WARN` (L2027).

En el runtime C++ hay, ademas, una segunda deteccion independiente del instalador:
`DiscoveryService` (`Common\DiscoveryService.cc`) con `FindR` (L21), `FindJulia` (L62),
`FindPython` (L104) y `GetBestVersion` (L235). **Si `home` viene relleno, `GetBestVersion` lo
devuelve tal cual sin comprobar que la ruta exista** (L239-248: *"1. If override provided, use it"*).
Esto significa que un `home` heredado del empaquetado o de una desinstalacion posterior de R hace
que el motor se considere configurado con una ruta que no existe.

---

## 3. Que pasa en tiempo de ejecucion al invocar un motor ausente

### 3.1 Como se decide que un motor "existe" para el XLL

`LanguageService::LanguageService` (`Core\src\language_service.cc` L39-139) fija `configured_` en tres
puertas sucesivas:

1. L59-60: `configured_ = !(config["NEVEN"][name].is_null()); if (!configured_) return;`
   → sin seccion `NEVEN.R` / `NEVEN.Julia` / `NEVEN.Python` en `neven-config.json`, el motor no existe.
2. L65-70: `"enabled": false` → `configured_ = false` y log `Language '%s' disabled via configuration`.
3. L92-106: `DiscoveryService::GetBestVersion(...)`; si `home_path` queda vacio →
   `configured_ = false` y `RJ2XCL_LOG_ERR("Failed to discover %s installation")` (L105).

`LanguageManager::ConfigureLanguages` (`Core\src\LanguageManager.cc` L21-30) solo mete en
`language_services_` los servicios con `configured() == true` (L24). **Un motor ausente no entra en el
vector**, con dos consecuencias en cadena.

### 3.2 Consecuencia 1: las funciones del motor no se registran → `#¿NOMBRE?`

- `MapLanguageFunctions` (`language_service.cc` L749-751): `if (!connected_) return {};` — sin conexion no hay funciones.
- `RegisterBasicFunctions`, fase 2 (`Core\src\excel_api_functions.cc` L126-182): `NEVEN.<prefix>` y
  `NEVEN.<prefix>.Call` se registran iterando `lm.GetServices()` (L129). Sin R no se registra
  `NEVEN.R`; sin Julia no se registra `NEVEN.J`; sin Python no se registra `NEVEN.P`.

Lo que el usuario ve en la celda es `#¿NOMBRE?` (nombre desconocido), sin ninguna explicacion. El
informe de auditoria lo tiene como `PROD-10` (Alta): *"Si un motor no conecta, sus funciones no se
registran y no hay recuperacion en sesion salvo reiniciar Excel"*, y en §3 lo resume asi: *"cuando un
motor no conecta, el usuario recibe `#¿NOMBRE?` en todas sus formulas sin ninguna indicacion de que
paso"*.

### 3.3 Consecuencia 2 (no documentada antes): las claves de lenguaje se desplazan

`language_services_` es un `std::vector` y `GetLanguageService(uint32_t key)` indexa por posicion
(`LanguageManager.cc` L54-59). Pero tres grupos de funciones estan registrados **siempre**, porque
viven en la tabla estatica `funcTemplates` (`Core\include\basic_functions.h` L35-150), y llaman al
motor con una **clave numerica fija**:

| Funcion | Donde | Clave fija |
|---|---|---|
| `NevenX.R` | `Core\src\basic_functions.cc` L2147 | `RJ_Call_Generic(0, ...)` |
| `NevenX.J` | L2160 | `RJ_Call_Generic(1, ...)` |
| `NevenX.P` | L2173 | `RJ_Call_Generic(2, ...)` |
| `NEVEN.Chart.R` | L2504 | `RJ_Chart_Generic(0, ...)` |
| `NEVEN.Chart.J` | L2516 | `RJ_Chart_Generic(1, ...)` |
| `NEVEN.Chart.P` | L2510 | `RJ_Chart_Generic(2, ...)` |
| `NEVEN.Pluto.Data` | L842 | `CallLanguage(1, ...)` con el comentario `// language key 1 = Julia` |

Esas claves solo son correctas si los tres motores estan configurados y en el orden de
`neven-languages.json` (R, Julia, Python). **Con R ausente y Julia presente, la clave 0 es Julia**:
`=NevenX.R("MR_Lineal", ...)` se despacha a Julia y el usuario recibe el error de sintaxis de Julia
sobre un nombre de proceso de R, no un mensaje de que R no esta instalado. Con un solo motor
configurado, las claves 1 y 2 quedan fuera de rango y `CallLanguage` devuelve el literal
`"invalid language key"` (`LanguageManager.cc` L80), que aparece como texto en la celda.

Rutas de error existentes, para comparar:

- `CallLanguage` con servicio en `HealthStatus::Unavailable` → `"<Nombre> is currently unavailable."` (L74-76)
- `LanguageService::Call` sin pipe → `response.set_err("not connected")` (`language_service.cc` L587)
- `NEVEN.Julia.Start` sin servicio Julia → `"ERROR: Julia no configurada en neven-languages.json"` (`basic_functions.cc` L1054)
- `NEVEN.Julia.Start` con servicio pero sin conectar → `"ERROR: No se pudo conectar a Julia. Verifique la instalacion."` (L1074)

O sea: NEVEN **ya tiene** el patron de mensaje claro, pero solo para Julia bajo demanda. El camino
general (motor no configurado) no produce mensaje: produce `#¿NOMBRE?` o un despacho al motor
equivocado.

### 3.4 Que ve el usuario en el TaskPane

Aqui el comportamiento es sensiblemente mejor, porque el servidor HTTP sondea pipes en vez de
confiar en el config:

- `_discover_pipe(lang)` (`TaskPane\neven_http_server.py` L270-325): busca `neven_<lang>` y
  `RJ2XCL2-PIPE-<LANG>-<PID>`.
- `_get_engine_status()` (L327-345) y `GET /api/engines` (L528-547 del handler, registrado en L660-661)
  devuelven `{"r": bool, "python": bool, "julia": bool}`.
- `POST /api/{r,python,julia}` → `_handle_script` (L4253-4322): si no hay cliente de pipe responde
  **HTTP 503 con `{"status":"error","message":"<lang> engine not available"}`** (L4278-4282), y lo
  mismo tras un reintento fallido (L4296-4301).
- DataLab devuelve `{"status":"error","code":"ENGINE_UNAVAILABLE"}` (`ControlPython\startup\datalab_handler.py`
  L288-311 para R, L666-689 para Julia) y `"Idioma '<x>' no soportado. Use 'r', 'python' o 'julia'."` (L149).
- RPivot: `"R engine not available for RPivot"` (`neven_http_server.py` L4418, L4474).

En la interfaz, `refreshEngineStatus()` (`TaskPane\taskpane.js` L1148-1176) pinta un punto por motor
(`engine-dot available|unavailable`) y `loadEnginesStatus` (L4679-4722) muestra
`Conectado` / `Desconectado` en Settings. **Pero nada se deshabilita**: el selector `script-lang` de
Run Script y los botones siguen ofreciendo los tres motores, y el usuario descubre la ausencia al
ejecutar y recibir el 503.

---

## 4. Ribbon y TaskPane: ¿ofrecen acciones de motores ausentes?

**Si, los dos.**

### Ribbon (`Ribbon\ribbon_ui.xml`, 3.4 KB)

El XML es estatico: 7 botones, **ningun `getEnabled` ni `getVisible`**. Dependen de un motor:

- `btnSimulation` ("Simulacion") y `btnTextAnalysis` ("Texto"), que acaban en `NEVEN.r` / `NEVEN.j`
  (`ribbon_connect.h` L718, L723, L757, L776, L797, L830, L838)
- `btnPlutoStart` ("Pluto.jl"), que requiere Julia
- `btnReloadFunctions` ("Actualizar"), que recarga `.R`, `.jl` y `.py` sin preguntar si el motor existe
  (`ribbon_connect.h` L823-860)

Dos mensajes del Ribbon afirman algo que puede ser falso:

- L1100-1101: `"NEVEN ya esta activo.\nLos motores R, Julia y Python estan disponibles."`
- L1118-1119: `"NEVEN activado correctamente.\nR, Julia y Python estan disponibles."`

**Codigo muerto relevante.** `ribbon_connect.h` ya implementa toggles por motor —
`OnEnableRCommand`/`OnEnableJuliaCommand`/`OnEnablePythonCommand` con sus `GetEnable*Pressed` y
`GetEnable*Label` (L287-292 del enum `DispIds`, L413-418 de `GetIDsOfNames`, L1164-1265 de `Invoke`),
apoyados en `ReadMotorEnabled` (L102-128) y `WriteMotorEnabled` (L131-168), que leen y escriben
`"enabled"` en `C:\NEVEN\neven-config.json` con busqueda de texto. **Ningun boton del XML los
invoca**: `ribbon_ui.xml` no contiene `btnEnableR`, `btnEnableJulia` ni `btnEnablePython`, aunque
`Invoke` los invalida por nombre (L1173, L1206, L1239). Es infraestructura ya escrita y no expuesta.

Nota de riesgo para el plan: `WriteMotorEnabled` reescribe el JSON por manipulacion de cadenas
(busca `"R"`, la primera `{`, la primera `}`), de modo que es fragil ante reordenaciones y no es una
base solida para persistir la decision del usuario.

### TaskPane

- Settings tiene toggles `toggle-engine-r|julia|python` y `saveEnginesConfig()` (`taskpane.js`
  L4724-4780) que hacen `POST /api/engines/config`.
- El servidor los persiste en `C:\NEVEN\neven-config.json`: `_handle_engines_config`
  (`neven_http_server.py` L4544-4600) escribe `NEVEN.R.enabled`, `NEVEN.Julia.enabled`,
  `NEVEN.Python.enabled` **y** `preferences.auto_start_engines`, con el mensaje
  `"Los cambios se aplicaran al reiniciar Excel."` (`taskpane.js` L4757-4766).

Es decir: **ya existe un camino para cambiar la decision sin reinstalar** (TaskPane → config →
`configured_`), pero no esta conectado con la deteccion del instalador ni con la ausencia real del
motor: el toggle se puede poner en ON para un motor que no esta instalado, y entonces el fallo
reaparece como `#¿NOMBRE?`.

---

## 5. Papel de `neven-languages.json`

`Install\neven-languages.json` (33 lineas) es el **catalogo de los puentes que NEVEN ofrece**, no la
decision del usuario. Declara tres entradas con `name`, `executable`, `prefix`, `extensions`,
`command_arguments`, `prepend_path`, `priority` y `startup_resource`:

| name | executable | prefix | extensiones | startup |
|---|---|---|---|---|
| R | `ControlR.exe` | `R` | `r`, `R` | `startup.r` |
| Julia | `ControlJulia.exe` | `J` | `jl` | `startup.jl` |
| Python | `ControlPython.exe` | `P` | `py` | `startup.py` |

Se carga por nombre fijo: `#define LANGUAGE_CONFIG_FILE_NAME "neven-languages.json"`
(`Core\include\rj2xcl.h` L54), leido en `rj2xcl.cc` L367 y pasado a `ConfigureLanguages` (L391).

**No refleja la decision del usuario y no debe hacerlo.** El fichero no tiene campo `enabled`; la
decision vive en `neven-config.json` (`NEVEN.<Lang>.enabled`, `NEVEN.<Lang>.home`,
`NEVEN.<Lang>.lazyLoad`). La relacion es: `neven-languages.json` define *que conexiones existen*,
`neven-config.json` define *cuales se usan*. El orden de las entradas de `neven-languages.json` es,
ademas, lo que fija implicitamente las claves 0/1/2 de §3.3.

Hallazgo de consistencia: `neven-config.template.json` trae `R.enabled: true`, `Julia.enabled: true`,
`Python.enabled: false`, mientras la ontologia P4 documenta como defaults
`R: "enabled: true"`, `Julia: "enabled: false (usuario activa desde Ribbon)"`,
`Python: "enabled: false (usuario activa desde Ribbon)"`
(`docs\ontologia\neven-core\neven-ontology-p4.yaml`, bloque `config_template.motores_default`,
L395-400). Plantilla y ontologia discrepan en Julia.

---

## 6. Los puentes: ¿siempre o condicionalmente?

**Siempre, en las tres capas, y ninguna de ellas pregunta por el motor.** Es coherente con la
politica (NEVEN ofrece las conexiones) y no es una brecha en si mismo; lo que falta es lo que viene
despues.

| Capa | Comportamiento | Evidencia |
|---|---|---|
| Build | `ControlR`, `ControlJulia` siempre; `ControlPython` bajo `NEVEN_ENABLE_PYTHON`. Los tres se omiten con `SKIP_LANGUAGE_TARGETS=ON` | `CMakeLists.txt` L89, L97-104; `Addin\CMakeLists.txt` (copias a `Dist/`) |
| `Sync-Dist.ps1` | Los tres en `$Files` sin condicion | `Install\Sync-Dist.ps1` L37-48 |
| PS1 | Los tres en `$binaryFiles`, no criticos: si faltan, WARN y sigue | `Install-NEVEN.ps1` L617-618, L637 |
| NSIS | Los tres con `File` en `SecCore` `SectionIn RO` | `NEVEN-Setup.nsi` L90-92 |

Tres problemas colaterales del empaquetado, relevantes porque determinan **que `neven-config.json`
recibe el usuario**:

1. `Addin\CMakeLists.txt` copia `${CMAKE_SOURCE_DIR}/Install/neven-config.json` a `Dist/`, y ese
   fichero **no existe en el repositorio**: `src\Install\` contiene solo
   `neven-config.template.json`. Es exactamente lo que anticipa `INV-BLD-04`
   (*"El build.ps1 -Package copiara el template. El instalador debe renombrarlo"*), y hoy nadie lo
   renombra. `CHAT.md` (L1358-1363) registra ademas que el target `Addin` no se ejercita en ningun
   job de CI porque `SKIP_LANGUAGE_TARGETS=ON` lo omite tambien.
2. `Sync-Dist.ps1` copia `neven-config.json` **desde `C:\NEVEN`** (L37-48, `$SourceDir = 'C:\NEVEN'`),
   es decir desde la maquina de desarrollo, con sus `home` y sus `enabled`.
3. `Build-Setup.ps1` no sincroniza ni `neven-config.json` ni `neven-languages.json` ni los binarios:
   depende de que `Dist\` ya este poblado por `Sync-Dist.ps1`.

Si el `Dist` llega sin `neven-config.json`, el PS1 avisa (L637 y L2027) y NEVEN arranca **sin
config**: `ConfigService::Initialize` devuelve `Failure` (`Common\ConfigService.cc` L39-46), `config`
queda vacio y la puerta 1 de §3.1 (`config["NEVEN"][name].is_null()`) cierra los tres motores a la
vez. El add-in carga, el Ribbon aparece, y ninguna formula de motor existe.

---

## 7. Las 8 combinaciones: estado actual

Leyenda: **Soportada** = la instalacion termina y el producto se comporta de forma coherente y
explicable al usuario. **Parcial** = funciona para los motores presentes pero degrada mal (mensaje
engañoso, accion ofrecida que falla, o `#¿NOMBRE?` sin explicacion). **No soportada** = hay despacho
al motor equivocado o la combinacion produce fallos sin diagnostico posible para el usuario.

| # | R | Julia | Python | Estado hoy | Que ocurre, con evidencia |
|---|---|---|---|---|---|
| 1 | si | si | si | **Soportada** | Caso nominal. Claves 0/1/2 correctas (`basic_functions.cc` L2147/2160/2173). Es el unico caso en que `NevenX.*` y `NEVEN.Chart.*` apuntan al motor que dicen |
| 2 | si | si | no | **Parcial** | `NEVEN.P` no se registra (`excel_api_functions.cc` L129). `NevenX.P` y `NEVEN.Chart.P` usan clave 2, fuera de rango → celda con `"invalid language key"` (`LanguageManager.cc` L80). TaskPane: 503 correcto |
| 3 | si | no | si | **No soportada** | Python ocupa la posicion 1. `NevenX.J` (clave 1) **despacha a Python**; `NevenX.P` (clave 2) queda fuera de rango. `NEVEN.Pluto.Data` (`CallLanguage(1)`, L842) va a Python. Boton "Pluto.jl" del Ribbon visible y sin motor |
| 4 | si | no | no | **Parcial** | Solo clave 0 valida y es R: `NevenX.R` correcto. `NevenX.J`/`NevenX.P` → `"invalid language key"`. Ribbon sigue ofreciendo Pluto y los mensajes L1100/L1118 afirman que los tres estan disponibles |
| 5 | no | si | si | **No soportada** | Julia ocupa la 0 y Python la 1. `NevenX.R` **despacha a Julia**; `NevenX.J` **despacha a Python**; `NEVEN.Chart.R` idem. El instalador, ademas, puede haber abortado antes si el usuario respondio `n` en L545 |
| 6 | no | si | no | **No soportada** | Julia en la 0: `NevenX.R` **despacha a Julia**. `NEVEN.R` no existe → `#¿NOMBRE?`. Toda la libreria R (`libreria\R`, ~90 procedimientos) inalcanzable sin aviso |
| 7 | no | no | si | **No soportada** | Python en la 0: `NevenX.R` **despacha a Python**. DataLab (que asume R: `datalab_handler.py` L288) devuelve `ENGINE_UNAVAILABLE` para todo su catalogo |
| 8 | no | no | no | **Parcial** | `language_services_` vacio. Se registran las funciones estaticas de `funcTemplates` (incluidas `NevenX.R/J/P` y `NEVEN.Chart.*`), y todas devuelven `"invalid language key"`. `NEVEN.Status` (L1131) si informa correctamente. El Ribbon carga completo y afirma que los tres motores estan disponibles. La instalacion termina sin error |

**Resumen.** Soportada hoy: **1 de 8** (la de los tres motores). Parcial: **3** (casos 2, 4 y 8). No
soportada: **4** (casos 3, 5, 6 y 7) — y lo que las hace no soportadas no es la falta de un mensaje,
es que **las claves de lenguaje fijas despachan al motor equivocado** en cuanto falta un motor que no
sea el ultimo de la lista.

---

## 8. Brechas por subsistema

### 8.1 Instalador PowerShell (`Install\Install-NEVEN.ps1`)

- **G-PS1-01** La decision del usuario no se captura ni se persiste. El unico dato que se guarda es
  la ruta (`home`, L2040-2051); `enabled` nunca se escribe. Sin eso, nada distingue "no tengo Julia"
  de "no quiero Julia".
- **G-PS1-02** Asimetria de trato: solo R tiene pregunta de continuidad y puede abortar (L545-548), y
  solo R se marca `[XX] ... REQUIRED` (L409). Julia y Python son `[!!] optional`. La politica del
  producto dice que los tres son igual de opcionales.
- **G-PS1-03** `Test-Installation` verifica `ControlR.exe exists` (L1779-1781) y ningun otro puente,
  ni ningun motor. La verificacion no refleja lo que el usuario eligio.
- **G-PS1-04** Con un `home` detectado y luego invalido (motor desinstalado), `GetBestVersion`
  devuelve el override sin validar (`DiscoveryService.cc` L239-248) y el motor se considera presente.
- **G-PS1-05** `Show-InstallationResult` (L1816-1848) sugiere `=NEVEN.R("1+1")` como prueba incluso
  cuando R no esta (L1832).

### 8.2 Instalador NSIS (`Install\NEVEN-Setup.nsi`)

- **G-NSI-01** Cero deteccion de motores. `.onInit` (L288-296) no los mira.
- **G-NSI-02** Cero parcheo de config: ni `home` ni `enabled`. El `neven-config.json` del usuario es
  el de la maquina empaquetadora (L95).
- **G-NSI-03** Sin pagina de componentes: el comentario `; Section descriptions removed - requires Components page`
  (L282) confirma que no hay forma de elegir nada. Todas las secciones relevantes son `SectionIn RO`.
- **G-NSI-04** Los dos instaladores divergen en comportamiento para el mismo producto: el PS1 detecta
  y parchea, el NSIS no. Cualquier arreglo tiene que cubrir los dos o declarar uno obsoleto.

### 8.3 Configuracion (`Install\neven-config.template.json`, `neven-languages.json`)

- **G-CFG-01** La plantilla discrepa de la ontologia P4 en el default de Julia (`true` en la
  plantilla, `false` documentado).
- **G-CFG-02** Tres escritores independientes de `NEVEN.<Lang>.enabled` con tres mecanismos:
  `WriteMotorEnabled` por cadenas (`ribbon_connect.h` L131-168), `_handle_engines_config` con
  `json.load`/`json.dump` (`neven_http_server.py` L4544-4600) y `Update-NEVENConfig` con
  `ConvertTo-Json -Depth 5` (`Install-NEVEN.ps1` L2069-2071). Ninguno conoce a los otros, y
  `-Depth 5` puede truncar estructuras anidadas mas profundas.
- **G-CFG-03** No existe ningun campo que distinga "motor ausente" de "motor desactivado por el
  usuario". `configured_ = false` colapsa los dos casos (`language_service.cc` L60, L68, L104) y por
  eso es imposible emitir un mensaje distinto para cada uno.
- **G-CFG-04** `Addin\CMakeLists.txt` referencia `Install/neven-config.json`, inexistente en el repo
  (`INV-BLD-04`), y `Sync-Dist.ps1` lo toma de `C:\NEVEN`. El origen del config que recibe el usuario
  no esta definido de forma reproducible.

### 8.4 Core C++ (`Core`, `Common`)

- **G-CPP-01 (la mas grave)** Claves de lenguaje fijas donde el vector es variable:
  `RJ_Call_Generic(0|1|2, ...)` en `basic_functions.cc` L2147, L2160, L2173;
  `RJ_Chart_Generic(0|1|2, ...)` en L2504, L2510, L2516; `CallLanguage(1, ...)` en L842. Si falta un
  motor que no sea el ultimo, estas funciones despachan al motor equivocado. Hace falta resolucion
  por nombre (`GetLanguageService(const std::string&)` ya existe, `LanguageManager.cc` L61-68).
- **G-CPP-02** No hay mensaje para "motor no configurado". Los mensajes existentes cubren
  `Unavailable` (L75), `not connected` (`language_service.cc` L587) y clave invalida (L80), pero no
  "R no esta instalado en este equipo".
- **G-CPP-03** `funcTemplates` (`basic_functions.h` L35-150) registra sin condicion funciones de un
  solo motor: `NEVEN.Console.R`, `NEVEN.Console.Julia`, `NEVEN.Julia.Start`, `NEVEN.Julia.Sysimage`,
  `NEVEN.Pluto.*`, `NevenX.R/J/P`, `NEVEN.Chart.R/P/J`. Son visibles en el asistente de funciones de
  Excel aunque el motor no exista. Nota: esto es tambien la **unica via viable** para dar un mensaje
  claro, porque `INV-CORE-01` prohibe re-registrar funciones fuera de `xlAutoOpen` — la salida no es
  registrar mas tarde, es que estas funciones estaticas devuelvan un texto explicativo.
- **G-CPP-04** `GetBestVersion` no valida la ruta del override (`DiscoveryService.cc` L239-248).
- **G-CPP-05** `language_service_tests.cc` (54 lineas) no cubre `configured_`, ni el camino
  `enabled: false`, ni el fallo de discovery; sus dos tests son un `EXPECT_CALL` sobre el mock y un
  cuerpo comentado. `discovery_tests.cc` solo comprueba que `FindR`/`FindJulia` no revientan y el
  override. No hay red de seguridad para los cambios de §8.4.

### 8.5 Ribbon (`Ribbon`)

- **G-RIB-01** `ribbon_ui.xml` no tiene `getEnabled` ni `getVisible` en ningun boton: nada puede
  reaccionar a la ausencia de un motor. Cualquier cambio aqui debe respetar `INV-RIBBON-01`
  (cada callback nuevo necesita entrada en `GetIDsOfNames`, valor en `DispIds` y `case` en `Invoke`).
- **G-RIB-02** Dos mensajes afirman que los tres motores estan disponibles sin comprobarlo
  (`ribbon_connect.h` L1100-1101, L1118-1119).
- **G-RIB-03** Toggles por motor implementados y no expuestos (enum L287-292, `GetIDsOfNames`
  L413-418, `Invoke` L1164-1265). Decidir si se exponen es parte de las decisiones abiertas.
- **G-RIB-04** `WriteMotorEnabled` (L131-168) edita el JSON por busqueda de cadenas; fragil como
  mecanismo de persistencia.
- **G-RIB-05** "Actualizar" recarga los tres lenguajes sin comprobar disponibilidad
  (L823-860), y el aviso final dice "Funciones recargadas para R, Julia y Python" (L860).

### 8.6 TaskPane y servidor HTTP (`TaskPane`)

- **G-TP-01** La interfaz muestra el estado pero no lo usa: el selector `script-lang` y los botones
  ofrecen los tres motores con independencia de `/api/engines` (`taskpane.js` L1148-1176, L4679-4722).
  Reutilizar `showToast()` para el aviso esta alineado con `INV-TF-01`/`INV-TF-03`.
- **G-TP-02** Los toggles de Settings permiten activar un motor que no esta instalado
  (`_handle_engines_config`, `neven_http_server.py` L4544-4600): no validan contra
  `_get_engine_status()`.
- **G-TP-03** `_handle_engines_config` escribe `preferences.auto_start_engines` con defaults
  implicitos distintos por motor (`r`/`python` por defecto `True`, `julia` por defecto `False`,
  L4590-4597), lo que puede reactivar motores que el usuario no pidio.
- **G-TP-04** DataLab es R-dependiente de hecho (`datalab_handler.py` L288) y su catalogo no advierte
  nada antes de ejecutar; el error llega como `ENGINE_UNAVAILABLE` al pulsar.
- **G-TP-05** `PROD-29` del informe de auditoria: cinco copias de `neven_http_server.py` en el repo
  con cinco hashes distintos (`src\startup\`, `src\TaskPane\`, `src\ControlPython\startup\`,
  `src\Install\Dist\startup\`, `src\Install\Dist\TaskPane\`). Cualquier cambio en el servidor debe
  decidir cual es la copia canonica; el de produccion es `C:\NEVEN\startup\neven_http_server.py`.

### 8.7 Scripts de arranque (`startup`)

- **G-ST-01** Los tres `startup.*` se despliegan siempre (`Addin\CMakeLists.txt`; `Install-NEVEN.ps1`
  L2282-2290). No es un problema: el motor ausente nunca los ejecuta.
- **G-ST-02** `startup.r` hace `source(...)` de `R4XCL-NEVEN-pluto-read.R` sin `file.exists`
  (`startup\startup.r` L126). Si falta, el startup se corta y con el `NEVEN$list.functions`
  (`INV-SR-03`): ninguna funcion R aparece.
- **G-ST-03** `PROD-16` del informe: `INV-SR-01` ya violada hoy en los tres scripts de arranque
  (8 bytes > 127 en codigo activo de `startup.r`, 10 en `startup.jl`, 3 en `startup.py`). Cualquier
  edicion de estos ficheros arrastra esa deuda y debe dejarlos ASCII sin BOM.
- **G-ST-04** `start_studio.py` ya degrada bien: `_warn(f"{exe_name} not found — skipping {lang}")`
  (L338), `_warn(f"{lang} pipe timeout — skipping")` (L687),
  `_warn(f"Failed to launch {lang} engine: {exc} — skipping")` (L1050). Es el patron a imitar en los
  demas subsistemas.

---

## 9. Invariantes aplicables

Invariantes de la ontologia (`src\docs\ontologia\neven-core\`) que condicionan cualquier cambio en
estos subsistemas. Un cambio que viole una de ellas no se implementa; si debe cambiar, primero se
actualiza la ontologia con justificacion.

### Nucleo y registro de funciones (P1)

| Invariante | Por que aplica |
|---|---|
| **INV-CORE-01** `MapFunctions()` + `RegisterFunctions()` solo durante `xlAutoOpen()`; fuera de ahi `xlfRegister` da error 2 y **todas** las funciones se pierden | Prohibe la solucion aparente de "registrar funciones de sustitucion cuando el motor conecte". El informe de auditoria la descarta explicitamente (§6.4 punto 1), citando `rj2xcl.cc:544-550`. La via valida es que las funciones **ya registradas** devuelvan un mensaje |
| **INV-CORE-02** Orden fijo en `Init()`: ConfigureLanguages → zombie cleanup → file watcher → ConnectLanguages → Initialize → LoadUserFiles → MapFunctions → RegisterFunctions | Cualquier logica nueva de disponibilidad debe encajar en ese orden sin reordenarlo (`rj2xcl.cc` L391, L452-470, L475-476, L500-503) |
| **INV-CORE-03** El guard `g_neven_initialized` evita doble init | Vale tambien para cualquier reinicializacion por cambio de motores en caliente |
| **INV-CORE-04** `rj2xcl.def` debe exportar los entry points del SDK; toda funcion XLL nueva va al `.def` | Si se añade una funcion (p. ej. una de diagnostico de motores), hay que añadirla al `.def` |

### Ribbon (P1)

| Invariante | Por que aplica |
|---|---|
| **INV-RIBBON-01** Cada `onAction`/`getPressed` del XML necesita entrada en `GetIDsOfNames`, valor en `DispIds` y `case` en `Invoke`; si falta, el boton aparece y no hace nada, en silencio | Cualquier `getEnabled`/`getVisible` o toggle nuevo debe cumplir las tres patas. La auditoria confirma que hoy los 7 callbacks cumplen |
| **INV-RIBBON-02** `OnConnection()` siempre `S_OK`, todo dentro de `try{}` | Si se añade lectura de config o sondeo de motores en `OnConnection`, no puede lanzar: Excel bajaria `LoadBehavior` a 2 |
| **INV-RIBBON-03** `LoadBehavior` = 3 (DWORD) | Verificar tras cualquier re-registro |
| **INV-RIBBON-04** Namespace `2009/07/customui`, `onLoad='Ribbon_Load'`, recurso XML `IDR_XML2` | Condiciona como se edita `ribbon_ui.xml` |
| **INV-RIBBON-05** Excel cerrado antes de copiar el DLL; `regsvr32 /s` despues | Procedimiento de despliegue |

### Motores y arranque (P1, P3)

| Invariante | Por que aplica |
|---|---|
| **INV-CR-01** `R.dll` se carga desde `{R_HOME}\bin\x64\R.dll`; sin las 25 funciones requeridas, `ControlR` termina con `PROCESS_ERROR_UNSUPPORTED_VERSION` | Es el fallo real tras "R configurado con `home` invalido". El mensaje al usuario debe poder distinguirlo |
| **INV-CR-02** Retry del pipe: maximo 30 intentos x 100 ms = 3 s; agotado → `HealthStatus=Unavailable` | Fija el coste maximo de intentar conectar un motor ausente: 3 segundos por motor en `xlAutoOpen` |
| **INV-CR-03** R minimo 3.5 segun `minMajor`/`minMinor` de `neven-config.json` | El instalador exige 4.4.1 y el config declara 3.5: dos umbrales distintos que conviene no empeorar |
| **INV-CJ-01** `neven_julia.version` debe coincidir con la version de Julia; una sysimage de otra version **crashea** | Si el flujo cambia la activacion de Julia, no puede saltarse esta comprobacion |
| **INV-CJ-02** El script de precompile debe correr solo antes de `create_sysimage()` | Fase 6 del instalador |
| **INV-CJ-03** `ControlJulia` usa el mismo protocolo y el mismo retry que `ControlR` | El tratamiento de ausencia debe ser simetrico entre motores |
| **INV-SR-01** `startup.r` ASCII puro, sin BOM | Ya violada (`PROD-16`); si se edita, hay que dejarla conforme |
| **INV-SR-02** Sin `library()` en el nivel superior de `startup.r` | Vale para cualquier linea nueva |
| **INV-SR-03** `NEVEN$list.functions` debe quedar definido al terminar el startup | Es la pieza que decide si aparecen las funciones R |
| **INV-SR-05** Desplegar con `UTF8Encoding($false)`, nunca `::UTF8`; regenerar el `.sha256` | Procedimiento obligatorio al tocar `.R` |
| **INV-CMN-01** `ConfigService` es singleton, `Initialize()` idempotente, el config se lee una sola vez | Cambiar `enabled` en caliente no se refleja hasta reiniciar Excel: es exactamente lo que el TaskPane ya le dice al usuario |
| **INV-CMN-02** `SecurityService::VerifyScriptIntegrity` valida HMAC antes de enviar el fichero al motor; sin `.sha256` actualizado el fichero no se carga | Afecta a todo despliegue de `.R`/`.jl` |

### Dispatcher NevenX y sidecars (P2)

| Invariante | Por que aplica |
|---|---|
| **INV-NX-01** `R4XCL-0-NevenX.R` ASCII puro, sin BOM | `NevenX.R/J/P` son el centro del problema de claves fijas; si el arreglo toca el lado R, aplica |
| **INV-NX-02** Llaves `{}` balanceadas | Igual |
| **INV-NX-04** La funcion R destino debe existir en `globalenv()` o en el env `NEVEN`; el dispatcher comprueba `exists()` y devuelve `data.frame(R4XCL_Error=...)` | Es el patron de error **del lado del motor**; el caso "motor ausente" ocurre antes y no lo cubre |
| **INV-SJ-02** El campo `function_name_xll` del sidecar debe coincidir exactamente con el nombre de la funcion | Si se renombran o condicionan funciones, los 28 sidecars deben seguir resolviendo |

### Servidor Studio y TaskPane (P2, P3)

| Invariante | Por que aplica |
|---|---|
| **INV-SB-01** Singleton por mutex `Global\NEVEN_Studio_Launcher` | Condiciona cualquier cambio en el arranque del servidor |
| **INV-SB-02** Escritura de `.R` desde Studio en UTF-8 sin BOM | Si se guardan ficheros desde el nuevo flujo |
| **INV-SB-03/04/05** Whitelist de `/api/query`, rate limiter 300/60 s, `/api/ai/context/pending` consumible | No romper al añadir o modificar endpoints de motores |
| **INV-TF-01** `buildSlotElement()` es el **unico** renderer de resultados; no crear renderers paralelos | Los avisos de "motor no disponible" deben reutilizar los componentes existentes (`showToast()`), no un renderer nuevo |
| **INV-TF-03** UTF-8 en HTML/JS/CSS; copiar con `[System.IO.File]::Copy()`, nunca `Copy-Item` | Procedimiento obligatorio |
| **INV-TF-04** JavaScript ES5/ES6 vanilla, sin bundlers; `node --check` debe pasar | Condiciona como se escribe el JS nuevo |

### Build, tests e instalador (P4)

| Invariante | Por que aplica |
|---|---|
| **INV-BLD-01** `/MT` obligatorio en todos los targets | No alterar al tocar CMake |
| **INV-BLD-02** `/GS /guard:cf /DYNAMICBASE /NXCOMPAT /CETCOMPAT` presentes; `build_verification_tests.cc` lo verifica | Igual |
| **INV-BLD-03** No commitear binarios de `Build/Dist/` | Vale para cualquier `Dist` regenerado |
| **INV-BLD-04** `Addin/CMakeLists.txt` copia `Install/neven-config.json`, que ya no existe en el repo: *"El build.ps1 -Package copiara el template. El instalador debe renombrarlo"* | Es la invariante que **ya esta incumplida** y que hay que resolver para que el config que recibe el usuario sea reproducible (G-CFG-04) |
| **INV-TEST-01** `build_verification_tests.cc` bloquea el deploy si se quitan los flags de seguridad | Debe seguir pasando |
| **INV-TEST-02** `mock_engine_backend.exe` junto a `rj2xcl_tests.exe` | Es por esto que el brief pide construir ese target |
| **INV-TEST-03** **Los tests no requieren Excel, R, Julia ni Python instalados; si un test falla por un runtime externo, es un bug del test. Usar `SKIP_LANGUAGE_TARGETS=ON`** | Invariante central de esta tarea: los tests nuevos sobre combinaciones de motores deben correr sin ningun motor instalado, con config inyectado y mocks |
| **INV-INS-01** Nunca commitear `neven-config.json` con credenciales; el repo solo tiene el template | Prohibe "arreglar" G-CFG-04 metiendo un `neven-config.json` real en el repositorio |
| **INV-INS-02** `Register-RibbonCOM` debe dejar `LoadBehavior=3` | Verificar tras cambios en el instalador |
| **INV-INS-03** En modo actualizacion, backup de `neven-config.json` → `.bak` antes de sobreescribir | Si el flujo nuevo reescribe el config, debe preservar la eleccion previa del usuario |
| **INV-INS-04** JSON desplegados en UTF-8 sin BOM | `Update-NEVENConfig` ya usa `UTF8Encoding $false` (L2071); mantenerlo |

### Restricciones del brief, no de la ontologia

- No instalar, descargar ni empaquetar R, Julia ni Python.
- No tocar `NEVEN-SIM` (congelado). Nota: `NEVEN-SIM\src\sim_bridge.cc` L98, L129, L151, L155 llama a
  `NEVEN.r` y `NEVEN.j` por nombre, de modo que depende de que esas funciones existan — otra razon
  para resolver por nombre y no por clave posicional, pero sin editar ese modulo.
- No commitear credenciales.

---

## 10. Las tres decisiones abiertas, con el estado real del codigo

Para que el usuario decida con datos. **No se elige por el.**

**(a) ¿Detectar automaticamente o pedir seleccion explicita?**
Hoy detecta y no pregunta (`Find-R` L136, `Find-Julia` L200, `Find-Python` L274), y el resultado solo
se escribe como `home`, nunca como `enabled` (L2040-2051). El NSIS no hace ni lo uno ni lo otro.

**(b) ¿Ocultar, deshabilitar, o dejar visible con mensaje?**
Los tres caminos tienen distinto coste y distinto roce con las invariantes:
el Ribbon no tiene hoy `getEnabled`/`getVisible` en ningun boton y añadirlos obliga a cumplir
`INV-RIBBON-01` en las tres patas; el TaskPane ya calcula el estado (`/api/engines`) y solo le falta
usarlo; y las funciones de Excel **no se pueden ocultar ni re-registrar** despues de `xlAutoOpen`
(`INV-CORE-01`), asi que para ellas la unica opcion tecnicamente disponible es "visible con mensaje".

**(c) ¿Persistir la eleccion y poder cambiarla sin reinstalar?**
La infraestructura existe y esta desconectada: `NEVEN.<Lang>.enabled` lo lee el XLL
(`language_service.cc` L65-70), lo escribe el TaskPane (`neven_http_server.py` L4544-4600) y lo
escribe el Ribbon (`ribbon_connect.h` L131-168, sin boton que lo invoque). `INV-CMN-01` implica que
el cambio surte efecto al reiniciar Excel, que es justo lo que el TaskPane ya anuncia.
