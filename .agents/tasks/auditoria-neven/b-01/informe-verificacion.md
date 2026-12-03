# B-01 — Informe de verificacion: `.github` en la raiz y CI ejecutandose de verdad

- **Fecha:** 2026-11-22 (push y run a las 04:20-04:27 UTC; 2026-11-21 22:20-22:27 hora local)
- **Item:** B-01 del plan de trabajo de la auditoria de NEVEN
- **Veredicto:** **HECHO Y VERIFICADO CON EVIDENCIA DE EJECUCION REAL**
- **Run que lo prueba:** [44984615668](https://github.com/minorbonillagomez/NEVEN/actions/runs/44984615668) — rama `master`, evento `push`, conclusion `failure`
- **Commit:** `46bed31cdf31266c75f892b857b161ea4bf8e39b` — `fix(ci): mover .github a la raiz del repositorio y resucitar el workflow`
- **Rama `b01-ci-github`:** integrada en `master` local con `--ff-only` y publicada en `origin/master`. La rama sigue existiendo, apuntando al mismo commit que `master`, junto con su worktree en `f:\ANTIGRAVITY\2026\NEVEN\.worktrees\b01-ci-github`.

La prueba de B-01 no es que el fichero se haya movido, es que GitHub ejecute el workflow. Lo ejecuta: el run 44984615668 existe, se disparo solo por el push, descubrio 369 tests y ejecuto 368 con exito. Eso es lo que no ocurria antes.

---

## 1. Decision del usuario sobre el punto abierto de los minutos de runner

El plan advertia que con repositorio privado los minutos de runner de Windows se facturan, y proponia como alternativa un hook de pre-push local. **La premisa era falsa.**

| Dato | Comprobacion | Resultado |
|---|---|---|
| Visibilidad del repositorio | `gh repo view minorbonillagomez/NEVEN --json visibility,isPrivate` | `PUBLIC`, `isPrivate: false` |
| Coste de los minutos | Documentacion de facturacion de GitHub Actions | En repositorios publicos, el uso de los runners estandar alojados por GitHub, `windows-latest` incluido, no se factura. Coste de esta verificacion: 0 |

Fuente: [Billing and usage — GitHub Actions](https://docs.github.com/en/actions/concepts/billing-and-usage) y [About billing for GitHub Actions](https://docs.github.com/en/billing/managing-billing-for-github-actions/about-billing-for-github-actions). Contenido reformulado para cumplir con las restricciones de licencia.

**Decision registrada:** opcion 1, ejecutar el CI en GitHub. Se autorizo integrar y hacer push al caer la premisa del coste, por ser el push la unica via que produce un run real. La alternativa del hook de pre-push local **queda descartada**, no por preferencia sino porque el argumento que la sostenia (el coste) no existe en un repositorio publico. El badge del README, por tanto, pasa a reflejar ejecuciones verdaderas en lugar de ser decorativo.

Segunda premisa corregida: el plan daba `origin/master` en `8ec60ae` con tres commits locales pendientes (`f2f9916`, `4919432`, `da5824c`). En realidad `origin/master` ya estaba en `da5824c`: esos tres commits estaban publicados. El push arrastro **un solo commit**, `46bed31`, el de B-01.

---

## 2. Estado de cada punto del check de B-01

| Punto del check | Estado | Evidencia |
|---|---|---|
| `.github\workflows\build-and-test.yml` existe en la raiz del repositorio | **VERIFICADO EN GITHUB** | El run 44984615668 reporta `path: .github/workflows/build-and-test.yml`. GitHub no habria encontrado el fichero en `src/.github/` |
| Plantillas de incidencia y de PR en la raiz | VERIFICADO LOCALMENTE | `git ls-files '.github*'` en `master` devuelve `ISSUE_TEMPLATE/bug_report.md`, `ISSUE_TEMPLATE/feature_request.md`, `PULL_REQUEST_TEMPLATE.md`, `workflows/build-and-test.yml` |
| Historial preservado con `git mv` | VERIFICADO | El merge a `master` registra los cuatro como `rename {src/.github => .github}`, con similitud 100% en las tres plantillas y 78% en el workflow |
| GitHub dispara el workflow | **VERIFICADO** | Run 44984615668, evento `push`, rama `master`, intento 1 |
| El workflow no asume `src\` como directorio de trabajo | **VERIFICADO EN EL RUNNER** | Los pasos `Configure CMake` y `Build Core + Tests` terminaron en exito con `-S src -B src/Build`. Si la ruta hubiese estado mal, CMake habria fallado al no encontrar `CMakeLists.txt` en la raiz |
| Los filtros de rama dicen `master` | **VERIFICADO EN EL RUNNER** | El push a `master` disparo el run. Con el filtro anterior (`main`, `develop`) no se habria disparado nada |
| `ctest` encuentra y ejecuta tests reales | **VERIFICADO** | 369 tests descubiertos y ejecutados; 368 pasan. En `main` el mismo paso daba un unico test ficticio, `rj2xcl_tests_NOT_BUILT (Not Run)` |
| `ctest --timeout 120` | VERIFICADO | El log del runner muestra `ctest --output-on-failure -C Release --timeout 120` |
| Ruta del artefacto apunta a donde el build produce | **SIN VERIFICAR EN EL RUNNER** | El job `full-build`, que es el que sube artefactos, quedo en `skipped` por `needs: unit-tests`. Ver seccion 5 |
| El badge del README apunta a un workflow que existe | VERIFICADO PARCIALMENTE | El workflow y la rama del badge existen y ya tienen un run. Pero la portada publica la sirve `main`, no `master`. Ver seccion 4 |
| `workflow_dispatch` como disparador | **NO UTILIZABLE HOY** | Ver seccion 3 |
| `INV-BLD-01..04` e `INV-TEST-01..03` | Ninguna contradicha | Ya verificado en `review.md`; el diff no toca ningun `CMakeLists.txt`, `.gitignore` ni `Install/` |

---

## 3. Evidencia de la ejecucion real

### El run

| Campo | Valor |
|---|---|
| Identificador | `44984615668` |
| URL | https://github.com/minorbonillagomez/NEVEN/actions/runs/44984615668 |
| Workflow | `NEVEN Build and Test` (id 293178167) |
| Fichero que lo disparo | `.github/workflows/build-and-test.yml` |
| Evento | `push` |
| Rama | `master` |
| `head_sha` | `46bed31cdf31266c75f892b857b161ea4bf8e39b` |
| Intento | 1 |
| Conclusion | **`failure`** |
| Duracion | 6 m 40 s |

### Resultado por job

| Job | Id | Conclusion | Duracion |
|---|---|---|---|
| Unit Tests (Release) | 137092346546 | **`failure`** | 6 m 40 s |
| Full Build (Release) | 137093872991 | `skipped` | — |

Pasos de `Unit Tests (Release)`: `Set up job` OK, `Checkout` OK, `Setup MSVC` OK, `Configure CMake` OK, `Build Core + Tests` OK, **`Run Unit Tests` FALLA**, `Test Results Summary` OK, `Post Checkout` OK, `Complete job` OK.

### Confirmacion de que lo disparo el fichero de `master`, no la copia de `main`

Tres hechos independientes lo demuestran:

1. `head_sha` del run es `46bed31`, el commit de B-01, que solo existe en la historia de `master`. El run se evalua con el arbol de ese commit.
2. `head_branch` es `master`. La copia del workflow en `origin/main` declara `push.branches: [ main, develop ]`, que excluye `master`, de modo que no pudo ser ella.
3. El log del runner muestra `BUILD_DIR` resuelto a `src/Build` y `ctest --timeout 120`. La copia de `main` tiene `BUILD_DIR: build` y `--timeout 60`. Los valores observados son los del fichero nuevo.

---

## 4. Fallos del CI observados, sin maquillar

No se ha tocado nada para que el run pase en verde. Vaciar esta primera cola de fallos no forma parte de B-01.

### Fallo que hace fallar el job

```
291/369 Test #291: ViewerProfessional_Pandoc.ConvertWithPandoc_FileNotFound ***Failed  0.02 sec
D:\a\NEVEN\NEVEN\src\tests\viewer_professional_tests.cc(251): error:
  Expected: (result.find("file not found")) != (std::string::npos),
  actual: 18446744073709551615 vs 18446744073709551615
99% tests passed, 1 tests failed out of 369
The following tests FAILED:
    291 - ViewerProfessional_Pandoc.ConvertWithPandoc_FileNotFound (Failed)
Errors while running CTest
##[error]Process completed with exit code 1.
```

Un solo test de 369. El assert exige que el mensaje de error devuelto contenga la cadena `file not found`; en el runner el mensaje es otro, porque `pandoc` no esta instalado en `windows-latest` y la conversion falla antes, por una causa distinta a la que el test supone. Es un test acoplado al entorno, no una regresion introducida por B-01: el fichero `viewer_professional_tests.cc` no se toca en `46bed31`. Queda a la vista para el item que corresponda.

### Consecuencia en cadena

`Full Build (Release)` quedo en `skipped`. Su condicion propia se cumplia (`github.event_name == 'push'` y `github.ref == 'refs/heads/master'`), pero `needs: unit-tests` corto el job al fallar el anterior. Es el comportamiento correcto del workflow, y significa que la ruta de artefactos sigue sin ejercitarse en el runner.

### Avisos no bloqueantes

- `##[warning]Node.js 20 is deprecated`, por `actions/checkout@v4` y `microsoft/setup-msbuild@v2`. Forzados a Node 24. Deuda de mantenimiento de acciones, ajena a B-01.
- `##[warning]The process 'C:\Program Files\Git\bin\git.exe' failed with exit code 128` en el paso `Post Checkout`, limpieza posterior de `actions/checkout`. Ruido conocido, sin efecto en el resultado.

### Comparacion con el estado anterior

| | `main`, run [36640534455](https://github.com/minorbonillagomez/NEVEN/actions/runs/36640534455) (hace un mes) | `master`, run 44984615668 (ahora) |
|---|---|---|
| Tests descubiertos | 1, ficticio: `rj2xcl_tests_NOT_BUILT` | 369 reales |
| Resultado de ctest | `0% tests passed, 1 tests failed out of 1` (`Not Run`) | `99% tests passed, 1 tests failed out of 369` |
| `BUILD_DIR` | `build` | `src/Build` |

El job sigue en rojo en ambos casos, pero por motivos de naturaleza distinta: antes porque el binario de tests no se construia y ctest no tenia nada que ejecutar, ahora porque de 369 tests reales uno falla por una dependencia de entorno.

---

## 5. Hallazgo principal: dos historias sin antepasado comun

Esto corrige una conclusion del informe de auditoria. **No es cierto que el CI no exista o que nunca se haya ejecutado.** Existe, se ejecuta desde hace meses y falla siempre, en otra rama.

| | `origin/main` | `origin/master` |
|---|---|---|
| Cabeza | `602b9a2` — `chore: remove legacy RJ2XCLModule_2018 code` | `46bed31` (antes del push, `da5824c`) |
| Rama por defecto en GitHub | **si** | no |
| Commits exclusivos | 181 | 225 |
| `git merge-base origin/main origin/master` | vacio: **historias no relacionadas** | |
| Layout | NEVEN en la raiz (`Core/`, `Common/`, `ControlR/`, `CMakeLists.txt`, `README.md`) | workspace con NEVEN bajo `src/`, mas `android/`, `external/`, `docs/`, `ontologia-fuentes/` |
| `.github/` | en la raiz, desde siempre | estaba en `src/.github/`, movido por B-01 |
| Runs de CI | muchos, **todos en rojo**; el ultimo, `36640534455`, hace un mes | ninguno hasta ahora; el primero es `44984615668` |

El origen de B-01 se entiende asi: al reorganizar el proyecto bajo `src/` en la historia de `master`, el directorio `.github/` viajo con el resto y dejo de estar donde GitHub lo busca. En `main`, la historia anterior y aun rama por defecto, el workflow nunca dejo de ejecutarse, y nunca dejo de fallar. Diez runs consecutivos en rojo, el mas antiguo visible de hace mes y medio, con el mismo fallo de `rj2xcl_tests_NOT_BUILT`.

Lo que esto implica y que **no se ha tocado**, por instruccion expresa y por ser decision del usuario sobre su repositorio, no tarea de B-01:

- La rama por defecto del repositorio sigue siendo `main`, una historia de 181 commits sin relacion con la de trabajo.
- La portada publica del repositorio la sirve el `README.md` de la raiz de `main`. El badge que B-01 añadio esta en `src/README.md` de `master`, asi que **no se vera en la pagina del repositorio** mientras la rama por defecto sea `main`. El badge no esta roto: apunta al workflow y la rama correctos y ya tiene un run que reflejar. Simplemente esta en un fichero que GitHub no muestra en la portada.
- La copia del workflow en `main` sigue con `BUILD_DIR: build`, `--timeout 60` y los filtros `main`/`develop`. Seguira fallando con `rj2xcl_tests_NOT_BUILT` en cada push a `main`.

---

## 6. Que queda sin verificar y por que

| Punto | Por que no se verifico |
|---|---|
| Ruta de los artefactos (`src/Build/Core/Release/NEVEN64.dll` y las otras dos) | El job `full-build` quedo en `skipped` al fallar `unit-tests`. Solo se verificara en el runner cuando el job de tests pase en verde, es decir, cuando se cierre la cola de fallos que B-01 deja a la vista. La ruta esta cotejada estaticamente contra `src/CMakeLists.txt` y contra el arbol de build local, segun consta en `review.md` |
| Que `full-build` instala R y compila el proyecto completo | Mismo motivo. Tampoco se ejecuto nunca en `main` |
| `workflow_dispatch` | Añadido al fichero, pero no utilizable hoy: el evento exige que el workflow este en la rama por defecto, que es `main`, y la copia de `main` no lo declara. Quedara operativo si `master` pasa a ser la rama por defecto o si se lleva el disparador a `main`. Esta fue la razon de descartar la via de verificacion que habia elegido el paso de implementacion y usar el push, que no depende de la rama por defecto |
| El badge visible en la portada de GitHub | Depende de la rama por defecto. Hallazgo, no arreglo |

---

## 7. Comandos ejecutados contra el remoto

En lectura, antes de pedir autorizacion: `git remote -v`, `gh auth status`, `gh repo view`, `git ls-remote --heads origin`, `git fetch origin`, `gh run list`, `gh run view 36640534455`, `gh api .../workflows/293178167`.

De escritura, una vez autorizado: `git merge --ff-only b01-ci-github` en `f:\ANTIGRAVITY\2026\NEVEN` y `git push origin master`. El push publico un unico commit, `46bed31`. No se toco `origin/main`, ni la rama por defecto, ni ninguna configuracion del repositorio. No se escribio nada en `C:\NEVEN\`. Los ficheros sin seguimiento ajenos a la tarea (`$reportPath/`, `NEVEN.code-workspace`, las copias `.bak-*` de `.kiro\contexto\`) quedan intactos.

---

## 8. Entrada propuesta para la bitacora `CHAT.md`

No se escribio en `f:\ANTIGRAVITY\2026\NEVEN\.kiro\contexto\CHAT.md`: la regla 0 del hook de bitacora prohibe a los pasos de workflow escribir en ella, para evitar una entrada redundante por paso, y el fichero esta modificado en el worktree principal por la rotacion automatica. El texto queda aqui para que lo incorpore la sesion principal.

> ### B-01 — `.github` a la raiz y CI resucitado (2026-11-22)
>
> **Problema.** Al reorganizar el proyecto bajo `src/`, el directorio `.github/` viajo con el resto a `src/.github/`. GitHub solo busca workflows en `.github/workflows/` de la raiz, asi que en la rama de trabajo `master` el CI nunca se ejecuto. El informe de auditoria concluia que el CI no existia; es mas preciso decir que no existia en `master`. Hallazgo adicional: el repositorio tiene dos historias sin antepasado comun, `main` (rama por defecto en GitHub, 181 commits propios, NEVEN en la raiz) y `master` (225 commits propios, NEVEN bajo `src/`). En `main` el workflow si corria, y fallaba siempre: ultimo run `36640534455`, con `rj2xcl_tests_NOT_BUILT (Not Run)` porque el binario de tests no se construia.
>
> **Arreglo.** Commit `46bed31`. Movidos con `git mv`, conservando historial: `src/.github/workflows/build-and-test.yml`, `src/.github/ISSUE_TEMPLATE/bug_report.md`, `src/.github/ISSUE_TEMPLATE/feature_request.md` y `src/.github/PULL_REQUEST_TEMPLATE.md`, todos a `.github/` en la raiz. Editados: `.github/workflows/build-and-test.yml` (añadidos `SOURCE_DIR: src` y `BUILD_DIR: src/Build` con `cmake -S`/`-B`; filtros de rama `main` a `master`; guarda de `full-build` a `refs/heads/master`; rutas de artefactos a `src/Build/{Core,Ribbon,ControlR}/Release/`; `ctest --timeout` de 60 a 120; añadido `workflow_dispatch`), `src/tests/repo_hygiene_tests.cc` (los dos tests de `CIWorkflow*` leen ahora `../.github/workflows/build-and-test.yml`), `src/CONTRIBUTING.md` (enlaces a las plantillas) y `src/README.md` (badge estatico de shields.io sustituido por el de estado real del workflow).
>
> **Verificacion.** Rama `b01-ci-github` integrada en `master` con `--ff-only` y publicada en `origin/master`. El push disparo el primer run del CI en `master`: [44984615668](https://github.com/minorbonillagomez/NEVEN/actions/runs/44984615668), conclusion `failure`. `Configure CMake` y `Build Core + Tests` pasan, lo que prueba que las rutas corregidas funcionan; ctest descubre **369 tests** y 368 pasan. Falla uno, `ViewerProfessional_Pandoc.ConvertWithPandoc_FileNotFound` (`src/tests/viewer_professional_tests.cc:251`), porque `pandoc` no esta en el runner y el mensaje de error no contiene `file not found`. `Full Build` queda `skipped` por `needs`. No se maquillo nada para pasar en verde.
>
> **Punto abierto resuelto.** El repositorio es **publico**, asi que los minutos de runner de Windows no se facturan. La alternativa del hook de pre-push local queda descartada por falta de motivo.
>
> **Pendientes.** ALTA: arreglar `ViewerProfessional_Pandoc.ConvertWithPandoc_FileNotFound`, unico fallo que mantiene el CI en rojo. ALTA: decidir que hacer con las dos historias sin merge-base y con la rama por defecto `main`, de lo que dependen que el badge se vea en la portada y que `workflow_dispatch` sea utilizable. MEDIA: verificar `full-build` y las rutas de artefactos, que no se ejercitaron. BAJA: actualizar `actions/checkout@v4` y `microsoft/setup-msbuild@v2`, que avisan de la deprecacion de Node 20.
