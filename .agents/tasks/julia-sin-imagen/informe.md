# julia-sin-imagen: informe del paso de despliegue y paper

Fecha: 17-12-2026. Rama `julia-sin-imagen`, worktree `F:\ANTIGRAVITY\2026\NEVEN_wt_julia-sin-imagen`, HEAD `519ef0d` (= `master` local; 9 commits sobre `480da01`; ver las secciones 7 "Ronda 2" y 9; las secciones 1, 5, 6 y 8 de abajo son del paso original y la 6 y la 8 se corrigen en la 9). Decision del autor (17-12): la imagen de Julia deja de ser requisito y se avisa del costo de la primera vez. Evidencia: `F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\pluto-etapa0\mediciones.md` (secciones 2, 4, 5 y 6).
No existia `review.json` al escribir este informe; los entregables se crearon desde cero.

## 1. Que cambio (paso `code-repo`, leido con `git log` y `git diff master...HEAD`)

46 archivos, 224 inserciones, 156 eliminaciones.

| Commit | Cambio |
|---|---|
| `9f8c8aa` | `Install-NEVEN.ps1`: la Fase 6 (generar `neven_julia.dll`) solo corre con el parametro nuevo `-GenerarSysimage`, tampoco con `-Silent`; nueva funcion `Write-JuliaFirstUseNotice` con el aviso, llamada desde `Install-JuliaPackages`. `Install\README.md`, `Set-InstallPermissions.ps1`, `Sync-Dist.ps1` (comentarios; `Sync-Dist` ya excluia la imagen). |
| `e6ea8c7` | Docs (ANTES_DE_INICIAR, CONTRATO_FUNCIONES, Contexto\, Docusaurus\, Mantenimiento\, NEVEN-BOOK, `build-julia-sysimage.jl`): la imagen pasa a optimizacion opcional, con las cifras medidas. |
| `76818ab` | Comentarios de `neven_lint.py` (CF-15) sin paquetes "de la imagen". Sin cambio de comportamiento. |
| `03c3a58` | `libreria\JULIA\functions.jl` importa `REPL` para que `NEVEN.ListFunctions` conserve la ayuda `fx` sin la imagen (3 lineas). |
| `ce036d9` | SKILL `neven-crear-funcion`: estados de paquete Julia `stdlib / instalado / ausente` (`imagen` solo si existe `neven_julia.dll`); `-J neven_julia.dll` solo si el archivo existe (SKILL.md, references, plantillas, ejemplos, `evaluar_entorno.py`, `verificar_funcion.py`, vendor). |
| `ba5da3d` | Tests: `-J` solo si la imagen existe (`test_datalab_handler.py`, cabeceras de los `.jl`, `test_skill_neven_crear_funcion.py`). |
| `8e00f0c` | Correccion del texto del aviso (primera llamada de `J.*` con o sin imagen). |

No se tocaron `julia_interface.cc`, `language_service.cc`, `PlutoManager.cc`, `excel_visibility.h`, `neven_http_server.py` ni `taskpane.html`. El respaldo de ControlJulia con `jl_init()` (casos C y D de `mediciones.md` 2.6) no se modifico.

## 2. Texto exacto del aviso del instalador

Funcion `Write-JuliaFirstUseNotice` en `src\Install\Install-NEVEN.ps1` (se imprime en cian justo antes de instalar los paquetes de Julia):

```
   AVISO sobre Julia: costo de la PRIMERA vez
   - Funciones J.* de NEVEN: la primera llamada tarda 5-6 s, con o sin imagen
     (compila el codigo propio de NEVEN) en cada sesion de Julia.
   - Los paquetes de usuario (DataFrames, Distributions, CairoMakie) se compilan la
     primera vez que se usan en un depot de Julia nuevo: hasta ~10 minutos, una sola vez
     (cota medida con depot vacio; CairoMakie ~6 min de esos).
   - Despues, en cada sesion de Julia: "using CairoMakie" ~3,5 s y el primer grafico
     ~11-14 s. Es el costo normal.
   - NEVEN no requiere la imagen de Julia (neven_julia.dll, ~1 GiB en disco y ~770 MB
     mas de memoria en reposo). Es una optimizacion opcional y avanzada.
```

Mensajes de la Fase 6 sin `-GenerarSysimage`: `Phase 6: Julia (imagen opcional, no se genera por defecto)`, `No se genera la imagen de Julia. Opcional y avanzada, sin mantenimiento;` y `si la quiere: Install-NEVEN.ps1 -GenerarSysimage`.

Cotejo del aviso con `mediciones.md`: 5-6 s (J.ACP 5,31-5,62 con imagen y 5,80-6,08 sin ella, 2.3); ~10 minutos (2.2: DataFrames 96-114 s, Distributions 20-31 s, CairoMakie 370-389 s, mas 80-86 s en los `.jl`); `using CairoMakie` 3,32-3,59 s y primer grafico 10,75-13,9 s (2.4); 1 GiB (2.7) y ~770 MB (959 frente a 189-190 MB, 2.5). "CairoMakie ~6 min" sale de 370-389 s. Esas cifras son una **cota con depot vacio** (`mediciones.md` 5): el costo real con un depot poblado no esta medido.

**Reserva sobre el aviso (no verificada):** el instalador instala los paquetes con `Pkg.add`, que normalmente precompila al terminar. Si esa precompilacion usa la misma cache que `using` en ControlJulia, los ~10 minutos se pagarian durante la instalacion y no "la primera vez que se usan". La medicion lo hizo con un depot temporal vacio y `using`, no con `Pkg.add`. El aviso conserva la formulacion de la decision del autor; conviene medir una instalacion real antes de afirmar en que momento cae el costo.

## 3. Paquete de despliegue (entregable a)

Carpeta: `F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\julia-sin-imagen\deploy\`

- `Deploy-NEVEN.ps1` (parametros `-DryRun`, `-Aprobado`, `-Rollback`, `-Manifest`, `-BackupDir`), `New-Manifest.ps1`, `manifest.json`, `files\` (12 artefactos), `LEEME.md`, `dryrun.log`, `rollback-dryrun.log`, `manifest-gen.log`, `snap-antes.txt`, `snap-despues.txt`.
- Alcance: solo `C:\NEVEN\skills\neven-crear-funcion\`, 12 archivos (todos `replace`, ninguno nuevo): `assets\ejemplos\README.md`, `assets\ejemplos\resolver-edo\probar_ResolverEDO.jl` y `referencia.md`, `assets\plantillas\Plantilla.jl`, `references\contrato.md`, `librerias.md`, `motores.md`, `scripts\evaluar_entorno.py`, `scripts\verificar_funcion.py`, `scripts\vendor\LEEME.md`, `scripts\vendor\neven_lint.py`, `SKILL.md`. Son exactamente los 12 archivos del SKILL que cambia el diff contra `master`; los otros 19 del SKILL ya tienen el mismo contenido en produccion.
- Docs: **ninguno se despliega.** Ninguno de los 19 docs que cambio la rama existe en `C:\NEVEN` (busque por nombre de archivo; `C:\NEVEN\docs\` solo tiene `agent-context\`, `ontologia\`, `COMO_AGREGAR_LIBROS.md`, `neven-docs.html` y `__combined.md`, y `__combined.md` no menciona `sysimage` ni `neven_julia`).
- Manifiesto: por archivo `sourceSha256`, `destSha256Current` (hash de lo desplegado hoy en `C:\NEVEN`, leido en solo lectura), `baseSha256` (en `master`) y `prodEqualsBase` (los 12 son `true`: produccion coincide con `master` ignorando el fin de linea). El manifiesto registra tambien tamano y fecha de `neven_julia.dll` (1 122 110 372 bytes) y el script comprueba antes y despues que no cambian.
- Fin de linea: el worktree es CRLF (`core.autocrlf=true`) y produccion es mayormente LF. Un hash directo marcaba 26 de los 31 archivos del SKILL como distintos (14 solo por el fin de linea); `New-Manifest.ps1` compara ignorando el fin de linea y escribe cada artefacto con el fin de linea que ya tiene ese archivo en produccion (LF en 10; CRLF en `vendor\LEEME.md` y `vendor\neven_lint.py`, que ya eran CRLF). `neven_lint.py` desplegado tiene el SHA-256 `9585a82c...` que lista `vendor\LEEME.md`.
- Seguridad del script: se niega sin `-DryRun` ni `-Aprobado`; con `EXCEL.EXE` en ejecucion se niega en modo real (en `-DryRun` avisa); nombra Studio y motores vivos pero no los detiene ni exige confirmacion (solo copia archivos de texto del SKILL); destinos solo bajo `skills\neven-crear-funcion\`, nunca `.dll/.exe/.xll`, `neven-config.json`, `aliases.json`, `startup.r` ni `neven_julia.*`; backup en `C:\NEVEN_backup_<fecha>\` verificado por hash antes de copiar; se niega si produccion cambio desde el manifiesto; copia con `[System.IO.File]::Copy`; verifica cada destino por hash; limpia `__pycache__` bajo el SKILL; `-Rollback` restaura desde el backup y se niega si un archivo cambio despues del despliegue.

**Ejecutado:** parser de PowerShell sobre `Deploy-NEVEN.ps1` y `New-Manifest.ps1`: 0 errores (el script es ASCII puro). `New-Manifest.ps1`: 12 a desplegar, 19 omitidos. `Deploy-NEVEN.ps1 -DryRun`: exit 0, "DRY RUN completado: sin errores" (Excel no estaba abierto). `Deploy-NEVEN.ps1 -Rollback -DryRun`: exit 0 (lista los 12 `restore`; aun no hay backup). `Deploy-NEVEN.ps1` sin parametros: exit 1 con el mensaje esperado. Hash de solo lectura de `skills\neven-crear-funcion\` y de `neven_julia.dll` antes y despues: iguales; no se creo ninguna carpeta `C:\NEVEN_backup_*`. `python -m pytest tests/test_skill_neven_crear_funcion.py -q` en el worktree: 52 passed.
**No ejecutado:** `-Aprobado`, `-Rollback -Aprobado`. Nada se copio a `C:\NEVEN`; no se borro `neven_julia.dll`; no se paro ningun proceso; `CHAT.md` no se toco.

### Dependencia de `C:\NEVEN\neven_julia.dll`

- **Instalador: no depende.** Solo la comprueba (`Test-Path`) para omitir la Fase 6 y la construye con `-GenerarSysimage`. `Sync-Dist.ps1` la excluye de `Dist\` junto con `neven_julia.version`.
- **SKILL desplegado: no depende.** `evaluar_entorno.py` usa `-J` solo si `os.path.isfile(neven_julia.dll)`; `verificar_funcion.py` pasa `--sysimage ""` si no existe; `simular_registro.py` (vendor) tambien comprueba `isfile`. Sin imagen, el estado `imagen` no existe.
- Matiz: el SKILL decide por la existencia del archivo, no por `neven_julia.version`. ControlJulia, en cambio, descarta una imagen cuyo `.version` no coincide (casos C y D). Con una imagen vieja en `C:\NEVEN` y otro Julia, el SKILL probaria con `-J` mientras ControlJulia usaria `jl_init()`. No se probo ni se corrigio.

## 4. Paquetes que instala el instalador y si siguen siendo necesarios

`Install-JuliaPackages` ejecuta `Pkg.add` de 4 paquetes (stdlib no se instala):

| Paquete | Uso en el repo | Necesario sin la imagen |
|---|---|---|
| `Distributions` | `NEVEN-SIM\libreria\JULIA\NEVENSim.jl` (`using Distributions`) y notebooks de ejemplo | Si. La imagen nunca los instalo: solo los precompilaba. |
| `CairoMakie` | `TaskPane\chart-gallery.js` genera `using CairoMakie` para los graficos de Julia | Si, para la Chart Gallery de Julia. |
| `Colors` | `chart-gallery.js` (`using Colors`; los archivos anyplot usan `colorant"..."`) | Si, mismo uso. |
| `ColorSchemes` | `chart-gallery.js` (`using ColorSchemes`) | Si, mismo uso. |

`DataFrames` no lo instala el instalador: aparece en el aviso como ejemplo de paquete de usuario. Ninguno de los `.jl` de `libreria\JULIA` los importa (solo stdlib), de modo que el costo sin imagen solo recae en NEVEN-SIM, la Chart Gallery de Julia y el codigo del usuario (coincide con `mediciones.md` 4, punto 2). Busque con `git grep` en `src`; no revise los 17 `.jl` de produccion de `C:\NEVEN\functions`.

## 5. Paper (entregable b, punto 5): lista de IDs y texto nuevo propuesto

`src\docs\Paper` **no se toco.** Fuente: `F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\paper-update\plan-cambios.md` (874 lineas). IDs que hablan de la imagen: **C-010** (lineas 153-161), **C-069** (729-737) y **C-058** (649-657), mas notas para C-036 y C-012. Busque `sysimage|system image|neven_julia|image|PackageCompiler` en el plan y en el paper vigente: el texto afectado esta solo en `sections\02_architecture.tex:132` y `sections\05_discussion.tex:101`, y en las mismas lineas de `arxiv-submission\sections\`; `sections_old\` no se usa. `PackageCompiler2023` solo se cita en `02_architecture.tex:132`.

Base de las cifras (toda proviene de `mediciones.md`): worker ControlJulia por su named pipe, no una celda de Excel; i7-11800H, 63,7 GB, Julia 1.12.6; depot caliente (repeticiones 2 y 3 de cada serie); sin imagen = caso B, con imagen = caso A. Los textos son propuestas en ingles y deben pasar por `unslop-academic-writing` antes de aplicarse (instruccion ya anotada en C-057).

### C-010 (reescrito): ya no hay tamano de imagen que "corregir"
- Ubicacion: `02:132`, `05:101`. Texto actual: "approximately 1 GB"; "$\approx 415$ MB"; "all 10 core Julia modules".
- Plan original: "about 1.1 GB (1,122,110,372 bytes)" en ambos sitios. **Nuevo:** la imagen deja de ser requisito, de modo que las dos frases se reescriben (ver C-069). Solo se conserva la cifra de la imagen opcional: "1~GiB" (1 122 110 372 bytes, `mediciones.md` 2.7). Se elimina "all 10 core Julia modules" (como pedia el plan) y la cifra de 415 MB.
- Evidencia: `(Get-Item C:\NEVEN\neven_julia.dll).Length`; `mediciones.md` 2.7.

### C-069 (reescrito): arranque de Julia
- Ubicacion: `02:132` (parrafo `\paragraph{Julia Cold-Start Elimination}`) y `05:101` (`\paragraph{Disk Footprint vs.\ Julia JIT Latency}`). Texto actual: "reducing first-call latency in Excel to under one second"; "from 30--60 seconds to under one second".
- Texto propuesto para `02:132`:

```
\paragraph{Julia Startup and First-Use Cost}
\neven{} does not require a precompiled Julia system image. The Julia worker starts with the standard initialization; if an optional image (\texttt{neven\_julia.dll}) is present and its version file matches the running Julia, the worker loads it, and otherwise it starts without it. On the development machine (Julia 1.12.6, warm package cache) the worker answered 0.22--0.34~s after launch and was ready to run \neven{} functions after 2.9--3.3~s; with the image the figures were 0.9--1.2~s and 4.4--4.8~s. The first call to a \neven{} Julia function took 5.3--6.1~s with or without the image, because the \neven{} code is compiled in every session and the image does not contain it. The image changes only the loading of third-party packages (Section~\ref{sec:discussion-julia-image}). These times were measured on the worker through its named pipe, not from an Excel cell.
```
(La etiqueta `sec:discussion-julia-image` es provisional: si el paper no tiene una, reemplazar la referencia por "the Discussion section".) Se conserva `\citep{PackageCompiler2023}` solo si se nombra PackageCompiler.jl al describir la imagen opcional; si no, quitar la entrada de `references.bib`.

- Texto propuesto para `05:101`:

```
\paragraph{Optional Julia Image vs.\ First-Use Cost}
\neven{} does not depend on a precompiled Julia system image. An image can be built with \texttt{PackageCompiler.jl} \citep{PackageCompiler2023}; the one we measured occupies 1~GiB on disk, adds about 770~MB of memory at rest and about 0.7--0.9~s to the start of the worker. Without it, the cost moves to third-party packages. In an empty Julia depot, the first use of DataFrames, Distributions and CairoMakie compiled for up to about ten minutes (an upper bound with an empty depot, paid once per depot). In every later Julia session, \texttt{using CairoMakie} took 3.3--3.6~s and the first plot 10.8--13.9~s, against 0.002~s and 0.8~s with the image. We decided to warn the user about the first-use cost instead of shipping an image that must be rebuilt for each Julia version. Users who only need R or Python can omit Julia.
```
- Se retira "30 to 60 seconds": no tiene medicion. La medicion del plan original (`julia-startup.txt`: 1,21-1,42 s con imagen, `julia -J ... -e 1+1`) queda reemplazada por `mediciones.md` 2.1 (worker, no proceso desnudo).
- Tipo: T para las cifras de `mediciones.md`; sigue siendo M la primera llamada **desde una celda de Excel** (no medida). Evidencia: `mediciones.md` 2.1 a 2.5, 4 y 5.
- Para el autor: el "usable" de 2,9-3,3 s es el del binario juliaup; con el Julia de abril fue 3,54-8,22 s (una repeticion con ruido de 6,1 s en los `.jl`). El rango 0,22-0,34 s junta los dos binarios (0,22-0,23 y 0,29-0,34).

### C-058 (reescrito): instalacion de paquetes
- Texto propuesto (sustituye al del plan en lo que habla de la imagen):

```
\neven{} provides package installation for R and Python (\texttt{R.Instalar}, \texttt{P.Instalar}). For Julia, the Skill never installs packages: it checks whether a package belongs to the standard library, is installed in the user's Julia, or is missing, tells the user the command, the typical time and size, and the function loads the package lazily and returns a one-line message if it is absent. \neven{} does not require a Julia system image, so no package comes preloaded: the user manages their own Julia packages, and the first load of a newly installed package can take minutes.
```
- Motivo: el plan decia "in the system image"; con la rama `julia-sin-imagen` el estado `imagen` solo existe si el usuario genero la imagen opcional. Evidencia: `skill-funciones\informe.md` §6 y `SKILL.md` de la rama.

### Notas para otros IDs (sin cambio de texto del paper)
- **C-036** (factorizaciones de Julia): la evidencia dice "Julia 1.12.6 con `neven_julia.dll`". Las salidas numericas no dependen de la imagen; anotar "con la imagen opcional" en la evidencia. Si el autor quiere, repetir `julia_desc.jl` sin imagen.
- **C-012** (hardware): el plan propone "Dell XPS 15 9510, Intel Core i7-11800H, 63.7 GB RAM" para cuando haya mediciones. Las de `mediciones.md` ya salen de esa maquina; el texto de C-069 puede llevar esa frase.
- Filas 38-39 de la tabla de verificacion del plan (tamano de la imagen y "arranque del proceso Julia"): quedan como registro del 16-12 y no se citan en el paper.

## 6. Pendientes (estado original; superado, ver seccion 9: functions.jl ya va en el paquete y el paper ya se aplico)

1. Aprobacion del autor para `Deploy-NEVEN.ps1 -Aprobado` (SKILL, 12 archivos) y decision de reiniciar Studio.
2. `libreria\JULIA\functions.jl` (`import REPL`) **no se despliega en este paquete** (fuera del alcance indicado: solo `skills\` y docs). Sin ese despliegue, la correccion de `NEVEN.ListFunctions` queda solo en el repo.
3. Docs de la rama (19 archivos), `Install-NEVEN.ps1` y `Install\README.md`: llegan al usuario al reconstruir el instalador, no por este despliegue.
4. Aplicar los textos de la seccion 5 al paper (paso del paper).
5. Medir, antes de afirmar el momento del costo, una instalacion de paquetes con `Pkg.add` frente a `using` (reserva de la seccion 2).
6. Medir la primera llamada `=J.xxx()` desde Excel (sigue pendiente, C-069 tipo M).
7. Opcional: que el SKILL compruebe `neven_julia.version` como ControlJulia (matiz de la seccion 3).

## 7. Que no se verifico

- **No se probo en una maquina limpia**: ni el instalador (fase de paquetes, aviso, Fase 6 omitida, `-GenerarSysimage`), ni el SKILL sin `neven_julia.dll`, ni la maquina sin Julia. No ejecute `Install-NEVEN.ps1`.
- El despliegue real y el rollback real no se ejecutaron; solo el parser y `-DryRun` (con `C:\NEVEN` en solo lectura).
- No se corrio la suite completa de pytest/ctest, solo `test_skill_neven_crear_funcion.py` (52 passed). No se revisaron los tests de los otros commits.
- Las cifras de tiempo son las de `mediciones.md` (3 repeticiones por serie, 2 calientes; depot temporal vacio para la primera vez), no se repitieron. No hay medicion desde Excel, con el XLL ni con un depot real ya poblado.
- El efecto de `Pkg.add` sobre la primera carga y el comportamiento de ControlJulia con la imagen de `C:\NEVEN` y `juliaup` en una sesion real de Excel no se probaron.
- No inspeccione el contenido de los 17 `.jl` de `C:\NEVEN\functions` ni compare `functions.jl` de produccion con el de la rama.
- El texto del paper no se compilo con LaTeX; la etiqueta `\ref` propuesta es provisional.

## 8. Respuesta al review (B1) y archivos que se dejan a proposito (SUPERADO en lo del paper: `NEVEN_Paper.tex` ya no conserva "415 MB"; el autor aplico las seis lineas de `decisiones-autor-paper-18-12.md`, ver seccion 7 y 9)
Commit 4b92467 corrige: Estado_del_arte.md, Estado_de_Arquitectura.md, Playbook de Negocio, neven-ontology-p3.yaml (`yaml.safe_load` ok; `git grep "415|cold|elimina el"` sobre el YAML sin resultados).

**Se conservan a proposito (decision del orquestador / registro historico):**
- `src/docs/Latex/NEVEN_Paper.tex` (documento en espanol, clase report, distinto de `src/docs/Paper`; lo modifico el autor el 01-12; su revision es del autor). Conserva "415 MB / cold start" en las lineas 110, 151, 252, 544, 546 y 591. Texto propuesto para que el autor lo aplique:
  - l.110: "ControlJulia.exe (Julia 1.12.6; imagen de sistema opcional)".
  - l.151: "Motor Julia (imagen opcional)".
  - l.252: "NEVEN no requiere una imagen de sistema de Julia. Medido sin imagen, Julia responde en 0,22-0,34 s y queda lista para usar en 2,9-3,3 s; con imagen, en 0,9-1,2 s y 4,4-4,8 s. La imagen (neven_julia.dll, 1 GiB en disco y unos 770 MB mas de memoria en reposo) es una optimizacion opcional que no ayuda a las funciones J.* propias de NEVEN. El costo sin imagen esta en los paquetes del usuario: el primer uso en un depot nuevo compila hasta unos 10 minutos, una sola vez."
  - l.544: "Tiempo de inicio Julia (sin imagen, hasta poder usar) ~3 s".
  - l.546: "Tamano imagen opcional Julia: 1 GiB".
  - l.591: "Hito historico (imagen opcional)" en lugar de "Julia arranca en segundos".
- Registro historico, sin cambio: Evaluaciones, Plan_trabajo, Requerimientos y la fila de Estado_de_las_cosas l.835.

### Ajuste final (ronda 2 de revision)
- Ontologia P3, seccion errores: el sintoma 'Funciones Julia lentas en primera llamada (2-5 minutos)' pedia reconstruir la imagen. Se reescribio como costo normal de la primera vez (5-6 s en J.*; minutos solo por paquetes de usuario en depot nuevo), con -GenerarSysimage como opcion. Commit en rama julia-sin-imagen. yaml.safe_load: ok.
- Re-ejecutado: parser de PowerShell sobre Deploy-NEVEN.ps1 -> 0 errores; Deploy-NEVEN.ps1 -DryRun -> 'DRY RUN completado: sin errores', neven_julia.dll intacta (1122110372 bytes). No se ejecuto -Aprobado ni -Rollback -Aprobado.


## 7. Ronda 2 (integracion sobre master 480da01)

Rama `julia-sin-imagen` rebasada sobre master `480da01` y luego sobre `b7db86c` (master avanzo con pdfs-referencias; rebase limpio, sin conflictos; HEAD `519ef0d`, fast-forward posible). Master `480da01` ya traia integracion-previo-pluto, fix-julia-respawn-loop y fix-referencias-lint-pluto). HEAD de la rama: ver `git log` (commit `docs: rebase sobre master 480da01; ...`). Los 8 commits de la rama se conservan; el de la ronda 2 es el noveno.

**Conflictos del rebase y como se resolvieron**
- `CONTRATO_FUNCIONES.md` CF-15: se conservan las dos intenciones. La lista de paquetes permitidos queda sin Pluto ni PackageCompiler (NEVEN no los instala; los instala el usuario; Pluto corre en `@pluto`), y la imagen es la opcional (`neven_julia.dll`, no requerida).
- `skills/neven-crear-funcion/references/librerias.md`: Julia sin imagen (paquetes en el entorno del usuario) y Pluto instalado por el autor, sin garantia en otras maquinas.
- `neven-ontology-p3.yaml`: paso 3 con `(bindir: ver INV-CJ-04)` de master y paso 4 `jl_init()` "arranque normal sin imagen, seguro" de la rama. YAML valido.
- `vendor/LEEME.md`: se tomo la tabla de master y se recalcularon los hashes al final. `vendor/*` identicos a los originales (7 de 7); el lint (`neven_lint.py`) y la lista blanca de master se conservan, mas los comentarios de CF-15 de la rama.
- `evaluar_entorno.py` combino sin conflicto y es coherente con CF-15 y con el SKILL (estados `stdlib / instalado / ausente`; `imagen` solo si existe `neven_julia.dll`).
- Invariante conservado: `src/libreria/JULIA/functions.jl` contiene `import REPL` (linea 14).

**Bloqueos de la revision anterior**
1. `src/docs/Latex/NEVEN_Paper.tex`: solo las lineas aprobadas por el autor en `decisiones-autor-paper-18-12.md`: 110 (`ControlJulia.exe (Julia 1.12.6)`), 151 (`Motor Julia`), 252 (nota de arranque, version con cifras), 544 y 546 (filas de tiempo de inicio y tamano de la sysimage quitadas), 591 (opcion B: `Sysimage Julia (luego opcional)`). `git diff` muestra 4 inserciones y 6 eliminaciones, fin de linea CRLF y UTF-8 sin BOM conservados. Llaves (316/316) y entornos balanceados. `pdflatex` genera el PDF; los errores que muestra (caracteres Unicode de dibujo de cajas y un error de guionado en la linea 67) ya existian y no tocan las lineas editadas.
2. `src/docs/ontologia/neven-core/graph_visualization.html`: regenerado con `generate_visualization.py` desde los YAML (17 nodos, 21 aristas). El diff son 3 lineas.

**Verificacion**: `ctest -C Release` 527/527 (build nuevo en `src\Build` del worktree; solo los destinos de tests, ControlJulia/ControlR no enlazan en el worktree por faltar `libjulia.lib` y `R64.lib`); `pytest src/tests` (Python 3.12.10) 772 passed, 1 skipped; `neven_lint.py --enforce` sin violaciones nuevas.

**Paquete de despliegue**: regenerado con `New-Manifest.ps1` contra la produccion actual (ya tiene lo de fix-referencias-lint-pluto): 12 a desplegar (todos `replace`), 19 omitidos por ser identicos. `vendor\neven_lint.py` de produccion coincide con el de master, asi que el despliegue lo actualiza solo con los comentarios de CF-15. `Deploy-NEVEN.ps1 -DryRun` y `-Rollback -DryRun`: sin errores; `neven_julia.dll` intacta (1122110372 bytes). No se ejecuto `-Aprobado`, no se copio nada a `C:\NEVEN`, no se toco ningun proceso.

**Pasos manuales en Excel (despues de desplegar, con la imagen todavia presente)**
1. Cerrar Excel y Studio; el orquestador despliega con `Deploy-NEVEN.ps1 -Aprobado`; abrir Excel.
2. `=NEVEN.Status()` (o la funcion de estado): Julia `OK`, 3/3 motores.
3. `=J.ACP(...)` sobre un rango de datos: devuelve resultado (la primera llamada de la sesion tarda 5-6 s).
4. Ayuda `fx` de `J.*`: el cuadro de argumentos muestra descripcion y ayuda de cada parametro de una funcion `J.` (p. ej. `J.ACP`). Esto depende de `import REPL` en `functions.jl`, que este paquete no despliega; con la copia de produccion actual la comprobacion confirma el estado de hoy, no el de la rama.
5. En Studio, chat de Data IA: "Ejecuta el SKILL neven-crear-funcion" y pedir una funcion Julia con un paquete instalado y otro ausente: el SKILL informa estado `instalado` o `ausente` (y `imagen` solo mientras exista `neven_julia.dll` y el modulo este cargado).
6. Comprobar que `C:\NEVEN\neven_julia.dll` sigue en su lugar (esta ronda no la borra; esa decision es del autor).

## 9. Cierre de observaciones de la ronda 2 (master 519ef0d)

**Paquete de despliegue regenerado** (`deploy\New-Manifest.ps1` contra produccion, solo lectura; ahora toma el arbol principal y suma `functions.jl`). 13 archivos, todos `replace`, 19 omitidos por identicos. `Deploy-NEVEN.ps1` acepta como unico destino fuera del SKILL `C:\NEVEN\functions\functions.jl`; sigue rechazando `.dll/.exe/.xll` y no toca `neven_julia.dll` (1122110372 bytes, fecha sin cambio). Ejecutado solo `-DryRun` y `-Rollback -DryRun`: ambos "sin errores". NO se ejecuto `-Aprobado`.
- `functions.jl`: origen `src\libreria\JULIA\functions.jl` (commit 76eb6b1, `import REPL` en la linea 14); destino `C:\NEVEN\functions\functions.jl` (no es `C:\NEVEN\startup\functions.jl`, que es otro archivo). Hash produccion hoy `1FC45FC769F9...` (sin `import REPL`), hash a desplegar `61070F701606...` (SHA-256 completo `61070F7016061234AFC693B3582A135A61DE5943FAE5798864DCA95F5C1B1497`); 39044 bytes, UTF-8 sin BOM, CRLF (283 CR en produccion, 286 en la fuente: las 3 lineas nuevas). `Meta.parseall` con Julia 1.12.6: 0 errores de sintaxis, 54 expresiones, sin cargar NEVEN.
- Los 12 archivos del SKILL: hashes de produccion y de origen en `deploy\manifest.json` (mismos que antes del rebase final).

**Observacion 2 (informe.md)**: cabecera con HEAD `519ef0d`; secciones 6 y 8 marcadas como superadas. El paper ya recibio las seis lineas (110, 151, 252, 544, 546, 591) segun `decisiones-autor-paper-18-12.md`; `NEVEN_Paper.tex` ya no conserva "415 MB". La seccion 7 "Que no se verifico" y la seccion 1 describen el estado del paso original. Hay dos secciones numeradas 7; la segunda es "Ronda 2".

**Observacion 3**: `deploy\LEEME.md` cita ahora `519ef0d` y el alcance de 13 archivos.

**Observacion 4 (BOM en Install-NEVEN.ps1)**: no lo introdujo el rebase. Aparece en el commit `40751d2` ("versionar PDFs de referencia R e incluirlos en el instalador", en master), cuyo mensaje no lo menciona; antes (`9d44a80`) no habia BOM. El archivo tiene caracteres no ASCII, uno de ellos dentro de una cadena de codigo (linea 1788: `Write-Log '... not found — Studio shortcut skipped'`, raya larga). Sin BOM, Windows PowerShell 5.1 lee el archivo como ANSI y el byte 0x94 de la raya se interpreta como comilla tipografica, lo que puede cortar la cadena. **Decision: se conserva el BOM** (no se modifica el archivo): es lo que hace seguro el parseo en 5.1.

**Observacion 5: prueba manual que discrimina la ayuda `fx` de J.\* sin la imagen** (la hace el autor; no se ejecuto). Requiere haber desplegado antes `functions.jl` (`Deploy-NEVEN.ps1 -Aprobado`, con Excel cerrado). Como `functions.jl` solo se importa con `import REPL` si no hay imagen que lo cargue, la prueba solo vale con la imagen ausente:
1. Cerrar Excel y confirmar en el Administrador de tareas que no quedan `EXCEL.EXE`, `ControlJulia.exe` ni `ControlR.exe`.
2. Renombrar la imagen: `Rename-Item C:\NEVEN\neven_julia.dll neven_julia.dll.off` (si existe `neven_julia.version`, dejarlo).
3. Abrir Excel con NEVEN. Escribir `=J.ACP(` y abrir el cuadro "Insertar funcion" (fx): debe mostrar descripcion y ayuda por argumento. La primera llamada tarda unos segundos mas (sin imagen).
4. Resultado esperado: descripcion y argumentos visibles. Si aparece `nothing` o ayuda vacia en J.*, `import REPL` no llego a produccion o falla (comparar con el hash `61070F7016...`).
5. Opcional: repetir con la version anterior de `functions.jl` (backup en `C:\NEVEN_backup_<fecha>\functions\functions.jl`) para ver el contraste.
6. Cerrar Excel y devolver el nombre: `Rename-Item C:\NEVEN\neven_julia.dll.off neven_julia.dll`. Comprobar tamano 1122110372 bytes.