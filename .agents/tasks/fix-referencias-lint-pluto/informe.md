# fix-referencias-lint-pluto

Rama `fix-referencias-lint-pluto` (base master `6bed5f4`, sin push). Tres correcciones independientes. Nada se ha desplegado en `C:\NEVEN`.

## 1. R.Referencias (antes R.UT_Referencias)

**Causa raiz.** La opcion "Documentos oficiales en PDF" usaba la ruta heredada `~/BERT2/functions/R4XCL HELP/`, que no existe. `list.files()` devolvia `character(0)`, `dlg_list(character(0))` devolvia un vector atomico y `A$res` fallaba con `$ operator is invalid for atomic vectors`. Cancelar un dialogo tambien rompia (`if (character(0) == ...)`). La opcion "Tabla de sugerencias" no usa la ruta y funcionaba.

**Cambios** (`src/libreria/R/R4XCL-0-UT-Ayuda.R`, ASCII sin BOM, tildes con `\uXXXX`):
- La funcion se llama `Referencias`. `UT_Referencias <- Referencias` queda como alias del mismo objeto (conserva categoria y descripcion).
- Carpeta de PDF: `file.path(Sys.getenv("NEVEN_HOME", "C:/NEVEN"), "libreria", "DOCUMENTACION", "R")`. Se usa `NEVEN_HOME` con `C:/NEVEN` por defecto, igual que `R4XCL-0-NevenX.R` y `R4XCL-0-Shared-WebView.R`, para no fijar la raiz de instalacion. Solo se listan `*.pdf`. Si falta la carpeta o no hay PDF, el error nombra la carpeta.
- Cancelar cualquiera de los dos dialogos devuelve el texto `Operacion cancelada por el usuario` (sin error).
- El PDF se abre con `utils::browseURL(normalizePath(...))` en lugar de `fs::file_show`, para no depender del paquete `fs`. Si falta `svDialogs` el mensaje lo dice y da el `install.packages`.
- Alias oculto, siguiendo el mecanismo de los renombres anteriores (Cholesky, Dummies): `"UT_Referencias"` en `IsLegacyAlias` (`excel_visibility.h` y copia vendor; macro type 0), en `.neven_aliases` (`R4XCL-0-NevenX.R`) y en `aliases.json` (`alias_to_function` y `function_to_aliases`). El servidor HTTP lee `aliases.json`, no hace falta tocar `neven_http_server.py`. Las formulas guardadas con `=R.UT_Referencias()` siguen funcionando.
- `neven_lint.py`: nuevo `R_REGISTERED_ZERO_FILE = {"Referencias"}` (el archivo es `R4XCL-0-*`, que el lint trata como interno, pero el XLL registra la funcion). Con eso `UT_Referencias <- Referencias` se reconoce como alias. `INTERNAS_REGISTRADAS` de `listar_funciones_excel.py` queda vacio. Lista blanca: +`R:Referencias` en CF-02/03/04 (funcion sin argumentos ni `tipo_outputs`, como antes), -`R4XCL-0-UT-Ayuda.R` en CF-07 (el archivo ya es ASCII).
- `src/docs/CONTRATO_FUNCIONES.md`: la frase que nombraba `R.UT_Referencias`.
- No existe sidecar JSON para esta funcion (no hay `UT_Referencias*.json`); la descripcion de ayuda es `attr(Referencias, "description")`.

**Instalador.** `Build-Setup.ps1` solo empaqueta `libreria\R`, `libreria\JULIA` y `libreria\Python`. `libreria\DOCUMENTACION\R` no esta en el repositorio ni en el instalador: los 21 PDF existen solo en la maquina del autor. Una instalacion nueva vera el error "no existe la carpeta de documentos". No se ha tocado el instalador (queda como decision del autor).

## 2. neven_lint CF-10

**Causa raiz.** CF-10 exige que todo `.R/.jl/.py` de `C:\NEVEN\functions` este versionado en `src/libreria`. Las funciones de usuario `usr_*` (SKILL neven-crear-funcion) viven solo en produccion por diseno: `usr_RegresionBoxCoxMV.R` y `usr_TrayectoriaEDO.jl` incumplian siempre.

**Cambio.** `neven_lint.USER_FUNCTION_PREFIX = "usr_"` (la misma regla que `listar_funciones_excel.user_functions` usa para `--usuario`, que ahora la lee de ahi). CF-10 excluye esos archivos de los aplicables y los lista en `detalle.excluidos_funciones_de_usuario_usr_`. Copias vendor del SKILL identicas a los originales; tabla de hashes de `vendor/LEEME.md` recalculada. Tests nuevos: `src/tests/test_neven_lint_cf10_usuario.py` (3).

## 3. Mensaje "Pluto ausente" en la cinta

**Causa raiz.** El boton de la cinta (`OnPlutoStartCommand`, `ribbon_connect.h`) ejecuta el comando XLL `NEVEN.Pluto.Start` = `RJ_PlutoStartCmd`. Un comando de Excel no tiene celda donde mostrar su valor de retorno, asi que el texto de `PlutoManager::StartPluto()` con el comando de instalacion se perdia; solo quedaba el `[WARN] Pluto not found in the @pluto environment` en `neven.log`. (`MenuService.cc` con `RJ2XCL.CMD.PLUTO.START` no interviene: `CreateMenu()` no se llama desde ningun sitio.)

**Cambio.** `RJ_PlutoStartCmd` llama a `PlutoManager::StartPlutoNotifying(notify)`, que ejecuta `StartPluto()` y, si el resultado es el mensaje de Pluto ausente (`julia_env::NotifyIfPlutoMissing`), lo entrega una sola vez a `notify`. En el XLL `notify` es un `MessageBoxA` con padre `XLMAIN`, titulo `NEVEN - Pluto`, icono de aviso. Se eligio MessageBox porque es el patron que ya usan los otros comandos de la cinta (`RJ_About_Dialog`, `RJ_NotebookOpen_Dialog`), se ejecuta en el contexto del comando (hilo de Excel, el mismo que lo invoco), y la notificacion se lanza despues de soltar `state_mutex_`, de modo que el dialogo modal no mantiene el mutex. La logica de decision esta en `julia_env.h`, probada sin Excel. `RJ_PlutoStart` (funcion de celda, `#NAME` por diseno) y `ribbon_ui.xml` no cambian: INV-RIBBON-01/02/03 no aplican.
Alcance: solo el caso "Pluto ausente". Los otros fallos de `StartPluto` (sin Julia, "failed to start") siguen sin mensaje visible en la cinta; se pueden anadir al mismo `notify` si el autor lo pide.
Tests: 3 en `julia_env_tests.cc` (notifica una vez con el texto exacto y el comando; no notifica en otros resultados ni sin callback; `StartPlutoNotifying` sin Julia no muestra el de Pluto).

## Verificacion ejecutada

| Comprobacion | Resultado |
|---|---|
| `ctest -C Release` (build en `src\Build` del worktree) | 527/527 (524 previos + 3 nuevos) |
| `pytest src/tests` (python 3.12) | 770 passed, 1 skipped |
| `testthat tests/test_referencias.R` | 8 PASS, 0 FAIL |
| `Rscript` `parse()` de `R4XCL-0-UT-Ayuda.R` | ok; 0 bytes no ASCII, sin BOM, llaves balanceadas |
| `neven_lint --prod-dir C:\NEVEN\functions --allowlist neven_lint_allowlist.json --enforce` (solo lectura) | rc=0 |
| `Deploy-NEVEN.ps1 -DryRun` y `-Rollback -DryRun` | sin errores (avisos por Excel y Studio vivos, esperados) |

El build completo de `cmake --build` falla al enlazar `ControlJulia`/`ControlR` en el worktree porque faltan `libjulia.lib` y `R64.lib` (no versionadas); no es consecuencia de estos cambios y esos binarios no cambian. Se compilaron `NEVEN_Core`, `rj2xcl_tests`, `mock_engine_backend` y `controlpython_convert_tests`.

## Paquete de despliegue

`.agents/tasks/fix-referencias-lint-pluto/deploy/` (`Deploy-NEVEN.ps1`, `New-Manifest.ps1`, `manifest.json`, `files/`). Solo se ejecuto `-DryRun` (salida en `dryrun.txt`, `dryrun-rollback.txt`).

| Destino en C:\NEVEN | Hash previo | Hash nuevo |
|---|---|---|
| `NEVEN64.xll` | AB0CE4AA2D1F | 1D338980FC4F |
| `functions\R4XCL-0-UT-Ayuda.R` | BAC8DB97DF41 | 8F12B2C5BF70 |
| `functions\R4XCL-0-NevenX.R` | 0D9C99A3C8E7 | E5E1F6BF3F36 |
| `functions\aliases.json` | 8964929F2AEA | B8D399428FFC |
| `skills\neven-crear-funcion\scripts\vendor\` excel_visibility.h, LEEME.md, listar_funciones_excel.py, neven_lint.py, neven_lint_allowlist.json | hashes en `manifest.json` | idem |

- XLL nuevo: DllCharacteristics `0x4160` en PE+94, **2111 exports**; el de produccion hoy tiene 0x4160 y 2111 (sin cambio en el numero de exports).
- Los archivos de produccion coincidian con la base `6bed5f4` salvo fin de linea (comprobado), asi que no se pisan cambios ajenos.
- Backup: `C:\NEVEN_backup_referencias_<fecha>` con hash verificado; el script se niega con `EXCEL.EXE` vivo o con un destino en uso.
- **Reiniciar Studio tras desplegar** (el servidor HTTP lee `aliases.json` al arrancar y el vendor del SKILL se recarga). `neven_http_server.py` no cambia. Reiniciar Excel para cargar el XLL nuevo.

## Pruebas manuales para el autor (Excel)

1. `=R.Referencias()` en una celda (aparece en el Asistente de funciones, categoria "Sistema y utilidades").
   - Elegir "Documentos oficiales en PDF de librerias empleadas": aparece la lista con los 21 PDF de `C:\NEVEN\libreria\DOCUMENTACION\R`; al elegir uno se abre y la celda dice `Ver documento PDF`.
   - Repetir y pulsar Cancelar en el primer o el segundo dialogo: la celda dice `Operacion cancelada por el usuario`, sin `#NEVEN!`.
   - Elegir "Tabla de sugerencias": tabla TEMA | RECURSO | ENLACE como antes.
2. `=R.UT_Referencias()` sigue devolviendo lo mismo y **no** aparece en el Asistente de funciones (alias oculto).
3. Pluto ausente: con `JULIA_DEPOT_PATH` apuntando a un deposito vacio (p. ej. `F:\temp\depot_vacio`), abrir Excel y pulsar el boton Pluto.jl de la cinta: sale un cuadro "NEVEN - Pluto" con el mensaje y el comando `julia --project=@pluto -e "import Pkg; Pkg.add(\"Pluto\"); Pkg.precompile()"`. Con Pluto instalado, el boton arranca Pluto como antes. `=NEVEN.Pluto.Start()` en una celda sigue dando `#NAME?`.
4. Lint: `python neven_lint.py --prod-dir C:\NEVEN\functions --repo-root <repo> --allowlist neven_lint_allowlist.json --enforce` devuelve rc=0.
5. Requisito para `R.Referencias`: paquete `svDialogs` instalado (el autor ya lo instalo).

## Lo que no se hizo

- No se probo el MessageBox en un Excel real (no se abre Excel desde este paso): la prueba 3 es la comprobacion real.
- No se fusiono en master ni se desplego; lo hace el orquestador.