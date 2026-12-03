# Revision B-01 — Mover `src\.github\` a la raiz y resucitar el CI

- **Rango revisado:** `da5824c...HEAD` (`46bed31`) en `f:\ANTIGRAVITY\2026\NEVEN\.worktrees\b01-ci-github`
- **Commits:** 1 (`46bed31 fix(ci): mover .github a la raiz del repositorio y resucitar el workflow`)
- **Ficheros tocados:** 7 (4 renombrados, 3 modificados). Arbol de trabajo limpio, sin ficheros sin seguimiento.
- **Veredicto:** APPROVED — sin bloqueantes

## Verificacion del check que prueba el trabajo

| Punto del check | Resultado | Evidencia |
|---|---|---|
| `.github\workflows\build-and-test.yml` existe en la raiz | PASS | `git ls-files '.github*'` devuelve las 4 rutas en la raiz: `workflows/build-and-test.yml`, `ISSUE_TEMPLATE/bug_report.md`, `ISSUE_TEMPLATE/feature_request.md`, `PULL_REQUEST_TEMPLATE.md` |
| Historial preservado (`git mv`, comprobable con `--follow`) | PASS | El diff declara `rename from src/.github/... rename to .github/...` con `similarity index 100%` en las tres plantillas y 78% en el workflow. `git log --follow -- .github/workflows/build-and-test.yml` devuelve `46bed31`, `3762ec4`, `918e511`; igual para `PULL_REQUEST_TEMPLATE.md` |
| Plantillas de incidencia y de PR en la raiz | PASS | Mismo `git ls-files`; `src/CONTRIBUTING.md:198,210` reapuntados con `../.github/ISSUE_TEMPLATE/...`, que resuelve correctamente desde `src/` |
| El workflow no asume que el directorio de trabajo sea `src\` | PASS | `SOURCE_DIR: src`, `BUILD_DIR: src/Build`; los dos pasos `Configure CMake` usan `cmake -S ${{ env.SOURCE_DIR }} -B ${{ env.BUILD_DIR }}`. El `CMakeLists.txt` del proyecto esta en `src/`, luego `cmake -S .` desde la raiz habria fallado |
| Los cuatro filtros de rama dicen `master` | PASS | `push.branches: [ master ]`, `pull_request.branches: [ master ]` y la guarda `github.ref == 'refs/heads/master'`. Barrido del fichero con `main\|develop`: cero coincidencias. `origin/master` es la rama viva (`8ec60ae`, bitacora reciente); `origin/main` quedo en `602b9a2`, codigo legado de 2018 |
| Ruta del artefacto apunta a donde el objetivo produce | PASS | `${{ env.BUILD_DIR }}/Core/Release/NEVEN64.dll`. `src/CMakeLists.txt:106-107` hace `add_subdirectory(Core)` y `add_subdirectory(Ribbon)`; `Core/CMakeLists.txt:7,36` declara `add_library(NEVEN_Core SHARED ...)` con `OUTPUT_NAME "NEVEN64"` y ningun `SUFFIX` ni `RUNTIME_OUTPUT_DIRECTORY`, asi que el generador multiconfig emite en `<build>/Core/Release/NEVEN64.dll`. Lo mismo vale para `Ribbon/Release/NEVENRibbon.dll` y `ControlR/Release/ControlR.exe` |
| `ctest` tiene su `--timeout` | PASS | `ctest --output-on-failure -C ${{ matrix.config }} --timeout 120`. El 120 no es inflado arbitrario: coincide con el comando documentado en `src/docs/Mantenimiento/Aseguramiento_de_calidad.md:113` |
| El badge del README no apunta a un workflow inexistente | PASS | `src/README.md:19` sustituye el badge estatico de shields.io (que enlazaba a `CMakeLists.txt` y no reflejaba nada) por `https://github.com/minorbonillagomez/NEVEN/actions/workflows/build-and-test.yml/badge.svg?branch=master`. El slug coincide con `origin` (`https://github.com/minorbonillagomez/NEVEN.git`) y el nombre de fichero con el workflow ya existente en la raiz |
| Preparado para una verificacion real de ejecucion en GitHub | PASS | `workflow_dispatch:` anadido, lo que permite lanzar la ejecucion sin relajar el filtro de rama. `ctest` tiene tests reales que descubrir: `src/tests/CMakeLists.txt:75-76` hace `include(GoogleTest)` + `gtest_discover_tests(rj2xcl_tests)` y `src/CMakeLists.txt:113` `enable_testing()`, de modo que el paso no puede pasar en verde por ausencia de tests. Los tres objetivos que compila el job (`NEVEN_Core`, `rj2xcl_tests`, `mock_engine_backend`) existen (`tests/CMakeLists.txt:1,50`) |

## Comprobaciones adicionales exigidas por el enunciado

**`INV-BLD-01..04` (`src/docs/ontologia/neven-core/neven-ontology-p4.yaml:167-201`) — ninguna contradicha.**
El diff no toca ningun `CMakeLists.txt`, ningun `.gitignore`, ni nada bajo `Install/`, que son los tres soportes de esas invariantes: INV-BLD-01 (`/MT` via `CMAKE_MSVC_RUNTIME_LIBRARY`), INV-BLD-02 (`/GS /guard:cf /DYNAMICBASE /NXCOMPAT /CETCOMPAT`), INV-BLD-03 (`Build/` y `Dist/` excluidos; siguen en `src/.gitignore:6-7`, y `BUILD_DIR: src/Build` cae dentro de esa exclusion) e INV-BLD-04 (`Install/neven-config.json` ausente del repo). `INV-TEST-01..03` tampoco: el job de tests conserva `-DBUILD_TESTS=ON -DSKIP_LANGUAGE_TARGETS=ON`, que es precisamente el modo que INV-TEST-03 prescribe para CI sin runtimes, y sigue compilando `mock_engine_backend` (INV-TEST-02).

**Sin maquillaje para pasar en verde.** Barrido del workflow con `continue-on-error|if: false|gtest_filter|--exclude|fail-fast|\|\| true`: cero coincidencias. El unico `if: always()` es el `echo` del paso `Test Results Summary`, preexistente y sin efecto sobre el resultado del job. El `--timeout` sube de 60 a 120 con respaldo documental, no para esconder cuelgues.

**Sin arreglos de otros items ni escrituras fuera del alcance.** Los 7 ficheros del diff son consecuencia directa del movimiento: el workflow, las 3 plantillas, los dos enlaces relativos de `CONTRIBUTING.md`, el badge del `README.md` (pedido explicitamente por el check) y los dos tests de `repo_hygiene_tests.cc` que leian la ruta vieja. No hay cambios de B-02, B-08 ni del congelado de SIM. `Test-Path 'C:\NEVEN\.github'` -> False y `Get-ChildItem C:\NEVEN -Recurse -Filter build-and-test.yml` no devuelve nada: no se escribio en produccion. `git status --porcelain --untracked-files=all` sale vacio.

**Nada vivo quedo apuntando a la ruta antigua.** `git grep 'src/\.github'` solo encuentra coincidencias en `.agents/tasks/auditoria-neven/*` y `.kiro/contexto/CHAT_LARGO.md`, que son registro historico de la auditoria y deben seguir diciendo lo que decian. Las referencias a `.github/...` en `src/docs/**` (INFORME_AUDITORIA, `audit/01_inventario_archivos.md`, `sops/testing-guide.md`) ya estaban escritas como rutas de raiz y ahora son correctas por primera vez.

**Adaptacion de los tests, correcta.** `ReadProjectFile` (`src/tests/repo_hygiene_tests.cc:28-29`) concatena `CMAKE_SOURCE_DIR` + `/` + ruta relativa, y `CMAKE_SOURCE_DIR` se inyecta como la ruta absoluta de `src/` (`src/tests/CMakeLists.txt:70-72`). El `../.github/workflows/build-and-test.yml` resuelve a la raiz del repositorio. Son los dos unicos tests de todo el arbol que referencian `.github` (`git grep` sobre `src/tests`, `src/TaskPane/tests`, `src/scripts`), asi que no queda ningun otro assert desincronizado.

## Evidencia de verificacion registrada por el coder

El mensaje de `46bed31` registra: carga del YAML con `yaml.safe_load`; rutas de build cotejadas contra `src/CMakeLists.txt` y contra el arbol de build real; `repo_hygiene_tests.cc` compilado con `cl /MT /std:c++17` y ejecutado con `--gtest_filter=RepoHygieneTests.CIWorkflow*` con 2/2 PASSED contra la nueva ubicacion; `git grep` de referencias vivas a la ruta antigua. Declara explicitamente que no ejecuto el build completo ni la suite entera y por que, lo cual es coherente con el enunciado del item ("el primer `push` probablemente fallara, y eso es el objetivo") y con que la evidencia de ejecucion en GitHub se recoge en un paso posterior. No he vuelto a ejecutar ninguna suite; las comprobaciones de arriba son lecturas estaticas del arbol y consultas a `git`.

## Bloqueantes

Ninguno.
