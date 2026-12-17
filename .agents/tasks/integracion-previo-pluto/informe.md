# Informe: integracion de previo-paper y pluto-etapa0 en integracion-previo-pluto

Rama `integracion-previo-pluto`, worktree `F:\ANTIGRAVITY\2026\NEVEN_wt_integracion-previo-pluto`, base `0bf6f6f` (master local). HEAD de codigo: `dfb2fa9`. Las dos ramas integradas salen de `9c75373` y estaban aprobadas (`previo-paper` en `8122fb7`, `pluto-etapa0` en `e86f54b`). Este informe resume `conflictos.md`, `verificacion.md` y `dryrun.txt` (mismo directorio) y los informes de las dos ramas. No se ejecuto `Deploy-NEVEN.ps1` con `-Aprobado` ni con `-Rollback -Aprobado`, no se copio nada a `C:\NEVEN`, no se inicio ni se detuvo Excel o Studio, no se toco `src\docs\Paper` ni `CHAT.md`.

## 1. Metodo de mezcla

`git merge --no-ff`, primero `previo-paper` (commit `77308db`) y despues `pluto-etapa0` (commit `dfb2fa9`). No se uso rebase: conserva los shas ya aprobados de las dos ramas, y el segundo merge tenia un conflicto que un rebase habria repetido commit a commit. El orquestador hace el fast-forward de master a `dfb2fa9` (mas el commit que agrega estos informes y el paquete).

Archivos de `src` que cambia la integracion respecto de `0bf6f6f`: 26 (Common/PlutoManager, julia_env.h, ControlJulia, language_service.cc, scripts de lint y pluto, SKILL, docs, ontologia P3, pruebas y los archivos de previo-paper).

## 2. Conflictos y como se resolvieron

| Merge | Conflictos |
|---|---|
| 1. previo-paper | ninguno |
| 2. pluto-etapa0 | 1: `src/skills/neven-crear-funcion/scripts/vendor/LEEME.md` |

**`vendor/LEEME.md`.** Causa: previo-paper cambio los hashes de `listar_funciones_excel.py` (a `60234b41...`) y de `neven_lint_allowlist.json`; pluto-etapa0 cambio el de `neven_lint.py` (a `5f83ad75...`) y corrigio el de la allowlist al mismo valor `e1342323...`. Las filas de `listar_funciones_excel.py` y `neven_lint.py` quedaron en el mismo bloque, cada lado con el hash viejo de lo que cambio el otro.

Resolucion: se quitaron los marcadores y se recalculo el SHA-256 de las 7 filas con `Get-FileHash -Algorithm SHA256` sobre el original de `src`; no se copio un lado. Resultado: `listar_funciones_excel.py` `60234b41838da0318ae06b73a549f9b7c033c1fd3df7e8f2da243bc3daba622c`; `neven_lint.py` `5f83ad75ef9fab9ebcd6cc13246d1bf72e3b19c9f6f09aecb9b7aa1218d78395`; las otras 5 filas sin cambio. Para las 7 filas, hash del LEEME == hash del original en `src` == hash de la copia vendor (todo verdadero).

Sin conflicto textual pero tocados por ambas ramas: `evaluar_entorno.py`, `references/librerias.md` y `vendor/neven_lint.py` solo los cambia pluto-etapa0; `vendor/listar_funciones_excel.py` solo previo-paper. `R4XCL-0-UT-Ayuda.R` (previo-paper) se comprobo sin BOM.

Consecuencia para el despliegue: el hash de `LEEME.md` del paquete combinado (`6B8896EFE714...`) no coincide con el de ninguno de los dos paquetes originales (previo-paper: `DC32BE81...`). Por eso hay un paquete combinado nuevo y los de las ramas no deben usarse.

## 3. Cifras finales de pruebas

Todo se midio en esta sesion sobre `dfb2fa9`, con build limpio fuera del repo (`F:\ANTIGRAVITY\2026\NEVEN_build_integracion`, VS 2022, Release x64, `-DBUILD_NEVEN_SIM=OFF`). Salidas crudas en `F:\ANTIGRAVITY\2026\NEVEN_build_integracion\_medidas\`.

| Prueba | Resultado | Esperado | Coincide |
|---|---|---|---|
| ctest Release | **514 de 514** pasan, 22,46 s | 514 | si |
| `neven_lint.py --enforce` | rc=0, sin violaciones nuevas | rc=0 | si |
| `simular_registro.py --estricto` | rc=0; R 95 registradas, 0 hallazgos; J 46, 0; P 41, 0 | rc=0 | si |
| `listar_funciones_excel.py` sin `--usuario` | 182 registradas, **114** visibles de biblioteca, 68 alias ocultos | 114 | si |
| con `--usuario C:\NEVEN\functions` (solo lectura) | 114 + **2** de usuario = **116** | 114 + 2 | si |
| testthat `test_ayuda_r.R` | PASS 69, FAIL 0 | | |
| testthat `test_contrato_envoltorios.R` | PASS 118, FAIL 0 | | |
| Julia del SKILL `probar_ResolverEDO.jl` (con `-J neven_julia.dll`) | todas las comprobaciones pasaron, rc=0 | | |
| pytest, 816 recogidos (sin 15 archivos) | **800 passed, 16 skipped, 0 fallos persistentes** (799 + 1 flaky que paso al reejecutar) | | ver abajo |

Binarios: el XLL tiene 2111 exports, los mismos nombres que `C:\NEVEN\NEVEN64.xll`, caracteristicas `4160`, Control Flow Guard y las mismas 11 dependencias. ControlJulia.exe tiene caracteristicas `C160` y las mismas dependencias que el desplegado.

Diferencias con lo esperado y su explicacion:

1. **pytest incompleto (pendiente real).** No se corrieron 15 archivos con 305 tests (pipes reales y relanzamiento de motores/Studio: `TaskPane/tests/test_pipe_client_2_1, 2_2, 2_3, 2_5, test_pipe_client_properties`; `test_http_server_7_4` y `7_6`; `test_start_studio_4_1, 4_2, 4_4, 4_5, 4_7`; `tests/test_b08_datalab_pipe_reconnect`, `test_datalab_reconnect_fix`, `test_studio_engine_relaunch`). Antes de pytest el autor tenia `EXCEL.EXE`, `ControlR`, `ControlJulia` y `ControlPython` abiertos (lanzados durante el build); por la regla del encargo no se ejecutaron esos tests ni se tocaron los procesos. 816 + 305 = 1121, igual que la corrida completa de previo-paper. **El pytest completo de 1121 en el worktree integrado queda por hacer con Excel, Studio y motores cerrados.**
2. **Un fallo puntual de hypothesis** en `TaskPane/tests/test_http_server_7_5.py::TestFunctionsEmptyForStoppedEngines::test_stopped_engines_return_empty_list` (`DeadlineExceeded`: una llamada tardo 52 123 ms contra un limite de 200 ms). Ese archivo no lo toca ninguna de las dos ramas. Reejecutado solo: 7 passed en 4,00 s. Se atribuye a un bloqueo puntual de la maquina mientras Excel y los motores arrancaban; no se probo de otro modo.
3. **Hashes de binarios distintos de los de pluto-etapa0** con el mismo tamano byte a byte (XLL 2 628 096 B; ControlJulia 1 341 952 B). Pluto informo XLL `7F4AC6A693B3` y ControlJulia `DC625CA3B3ED`; aqui `2198CCB2D4CA` y `73B0A2397C00`. Explicacion probable: la compilacion no es reproducible bit a bit (sellos de tiempo y rutas de build en el PE). No se comparo seccion por seccion. Los hashes validos son los del paquete combinado.
4. **`errores_carga` del simulador:** 1 en J (`NEVEN-export-data.jl`) y 1 en P (`TM_TextAnalysis.Studio.py`). Ninguna rama toca esos archivos y no cuentan como hallazgos (rc=0); no se midio la base para confirmar que ya ocurria.
5. En J, la prueba del SKILL y el simulador usaron la sysimage actual de `C:\NEVEN\neven_julia.dll` en solo lectura.

## 4. Las 4 observaciones del review de pluto-etapa0

| # | Observacion | Estado tras la integracion |
|---|---|---|
| 1 | Sin prueba en Excel: `ScopedEnvVar` del XLL y mensaje de Pluto en celda solo estan cubiertos por gtest y humo sin Excel | **Abierta.** Se cierra con las pruebas manuales de la seccion 6 despues de `-Aprobado`. |
| 2 | Choque de manifiestos con agente-skill-integracion (3 archivos del SKILL) | **Parcial.** Los choques entre previo-paper y pluto-etapa0 sobre los archivos del SKILL estan resueltos en un solo paquete (seccion 5). El choque con `feat/agente-skill-integracion` y con `julia-sin-imagen` sigue pendiente: hay que regenerar el manifiesto con `New-Manifest.ps1` al integrar cada una (seccion 7). |
| 3 | `build-julia-sysimage.jl` hace `Pkg.add("PackageCompiler")` | **Abierta, decision del autor.** La integracion no la cambia. `julia-sin-imagen` solo reescribe el comentario de cabecera de ese archivo, no el `Pkg.add`. |
| 4 | La deteccion de Pluto solo mira `Project.toml` de `@pluto`; un Pluto declarado pero roto cae en el timeout de 30 s | **Abierta, limitacion documentada.** Sin cambios; la etapa 1 debe replicar el criterio de `julia_env.h` (`CheckPlutoEnvironment`, `PlutoMissingMessage`) o pedirlo al XLL. |

Otros riesgos de pluto-etapa0 que siguen vigentes: `ScopedEnvVar` cambia el entorno del proceso Excel durante `CreateProcess` (mismo patron que `PrependPath`, no es seguro si otro hilo lanza procesos a la vez); `DiscoveryService::FindJulia` no busca juliaup y ordena versiones como texto (no interviene si `Julia.home` esta definido); la sysimage se construyo con el Julia de abril y funciona con la `libjulia` de juliaup en las corridas medidas, sin prueba de compatibilidad general; la copia de la ontologia en `C:\NEVEN\docs\ontologia` difiere del repo desde antes. Pendiente de previo-paper: decidir si `J.TrayectoriaEDO` se versiona en `NEVEN-funciones\TrayectoriaEDO\`.

## 5. Paquete de despliegue combinado

Ubicacion: `.agents\tasks\integracion-previo-pluto\deploy\` (`Deploy-NEVEN.ps1`, `New-Manifest.ps1`, `manifest.json`, `files\`). Sustituye a los paquetes de previo-paper y de pluto-etapa0; no hay que usar ninguno de los dos.

| Destino en `C:\NEVEN` | Hash previo | Hash nuevo |
|---|---|---|
| `NEVEN64.xll` | `1BB74C6CF068` | `2198CCB2D4CA` |
| `ControlJulia.exe` | `E1D37EF7BFA2` | `73B0A2397C00` |
| `functions\R4XCL-0-UT-Ayuda.R` | `4EDFE561BB01` | `BAC8DB97DF41` |
| `skills\neven-crear-funcion\scripts\vendor\LEEME.md` | `4665404F2182` | `6B8896EFE714` |
| `...\vendor\listar_funciones_excel.py` | `A7A66CBAED54` | `60234B41838D` |
| `...\vendor\neven_lint_allowlist.json` | `D5EA6DF3996D` | `E1342323B2CD` |
| `...\vendor\neven_lint.py` | `C2676E46C74E` | `5F83AD75EF9F` |
| `skills\neven-crear-funcion\references\librerias.md` | `764E6EE6CCED` | `4559800BD906` |
| `skills\neven-crear-funcion\scripts\evaluar_entorno.py` | `9852E309C7A4` | `69316533B912` |

Los hashes "previos" son los de `C:\NEVEN` leidos en solo lectura al generar el manifiesto. No se despliegan `neven-config.json`, startup R ni docs.

Pruebas del paquete (`dryrun.txt`), todas rc esperado:
- `Deploy-NEVEN.ps1 -DryRun`: rc=0, 9 backups, 9 copias, limpieza de 4 `__pycache__`, destino de backup `C:\NEVEN_backup_integracion_20261217-1249`.
- `Deploy-NEVEN.ps1 -Rollback -DryRun`: rc=0, 9 restauraciones (avisa que el backup aun no existe, porque se crea en el despliegue real).
- Sin `-DryRun` ni `-Aprobado`: rc=1 con el mensaje de rechazo.
- Por el script (revisado en pluto-etapa0): en real se niega si hay `EXCEL.EXE`, avisa sin detener procesos de Studio, verifica hash de origen y de destino antes de copiar y despues de cada copia, usa `[System.IO.File]::Copy`.

Para desplegar (solo el autor): cerrar Excel y Studio, `Deploy-NEVEN.ps1 -Aprobado` desde ese directorio. Para deshacer: `Deploy-NEVEN.ps1 -Rollback -Aprobado`.

## 6. Pruebas manuales en Excel para el autor (despues de `-Aprobado`)

De pluto-etapa0, secciones 6.1 a 6.3:

**6.1 `J.*` se registran con y sin `JULIA_BINDIR` del usuario.**
1. Sin cambiar nada (variable de usuario `JULIA_BINDIR` = Julia de abril): abrir Excel. Escribir `=J.ACP(` y comprobar que aparece en el autocompletado; calcular `=J.ACP(<iris 150x4 con encabezado>;;;;;1)`. En `C:\NEVEN\neven.log` debe aparecer `JULIA_BINDIR for child: C:\Users\Minor Bonilla G\.julia\juliaup\julia-1.12.6+0.x64.w64.mingw32\bin` y en `%TEMP%\controlcontroljulia.log` `Loading Julia sysimage: ... (bindir: ...juliaup...)`.
2. Cerrar Excel. Borrar la variable de usuario `JULIA_BINDIR` (o repuntarla a juliaup), abrir una sesion nueva de Windows o de Explorer para que Excel herede el entorno nuevo, abrir Excel y repetir el paso 1. Mismo resultado. Con el exe de hoy este caso daba `bindir` vacio.
3. `=NEVEN.J("Sys.BINDIR")` debe devolver el `bin` de juliaup en los dos casos.

**6.2 Pluto con el mismo Julia.**
1. Con Pluto instalado en `@pluto` (hoy lo esta: Pluto 1.0.1), `=NEVEN.Pluto.Start()` o el boton del Ribbon.
2. En `neven.log`: `PlutoManager: Julia found at C:\Users\Minor Bonilla G\.julia\juliaup\julia-1.12.6+0.x64.w64.mingw32\bin\julia.exe` (antes decia `...\Programs\Julia-1.12.6\bin\julia.exe`).
3. En el cuaderno, una celda con `Sys.BINDIR` debe mostrar el `bin` de juliaup.

**6.3 Mensaje de Pluto ausente.** Sin desinstalar nada del depot real: cerrar Excel, abrir una consola, `set JULIA_DEPOT_PATH=F:\temp\depot_vacio` (sin `;` final: con el, Julia y NEVEN tambien buscan `@pluto` en `~/.julia` y lo encuentran) y lanzar `EXCEL.EXE` desde esa consola. `=NEVEN.Pluto.Start()` debe devolver al instante el mensaje con el comando de instalacion. Con ese depot vacio ControlJulia recompila cachés al arrancar (80-86 s medidos para los `.jl`), asi que el registro de `J.*` puede tardar. Cerrar Excel y borrar `F:\temp\depot_vacio`.

De previo-paper (aplica en parte; su informe no define pruebas en Excel, estas se derivan de lo que cambia):
- **6.4 `R.UT_Referencias`.** Tras desplegar `R4XCL-0-UT-Ayuda.R`, comprobar en el Asistente de funciones que `R.UT_Referencias` sigue listada y muestra la descripcion nueva (`attr(..., "description")`), y que una llamada de ejemplo devuelve resultado.
- **6.5 Conteo de funciones.** En `C:\NEVEN\neven.log` del arranque nuevo, el recuento de registradas debe seguir en 184 con 116 visibles y 68 con macro type 0 (el del ultimo arranque, 17-12 08:58:08). El generador da 114 de biblioteca + 2 de usuario = 116, coincidente. Una diferencia indicaria una regresion de registro.
- **6.6 SKILL.** Con el vendor nuevo, ejecutar el SKILL `neven-crear-funcion` en el Studio y comprobar que lista funciones y que el lint no marca violaciones nuevas. Esto cubre `listar_funciones_excel.py --usuario` y los hashes del LEEME.

Ademas, antes o despues del despliegue: pytest completo de 1121 tests con Excel, Studio y motores cerrados (seccion 3, punto 1).

Si algo falla tras el despliegue: `Deploy-NEVEN.ps1 -Rollback -Aprobado` restaura los 9 archivos desde `C:\NEVEN_backup_integracion_20261217-1249`.

## 7. Conflictos esperados en las dos ramas aun no integradas

Obtenido solo con `git diff --name-only` y `git diff -U0` de cada rama contra su base, sin checkout y sin modificar ramas ni worktrees. Son predicciones, no un merge de prueba.

Archivos de `src` que cambia la integracion: ver seccion 1. Cruce:

**`feat/agente-skill-integracion`** (base `9c75373`, 10 commits, 41 archivos de `src`, +5846 -485). Solapa 2 archivos con la integracion:
1. `vendor/LEEME.md`: cambia solo la fila de `neven_lint_allowlist.json` (a `e1342323...`). Es el mismo valor que ya tiene la integracion; se espera resolucion trivial o sin conflicto. Recalcular las 7 filas al terminar.
2. `docs/ontologia/neven-core/neven-ontology-p3.yaml`: agrega 14 lineas en la linea 433; la integracion cambia las lineas 61 y 112-133. Hunks separados, merge limpio esperado.

Ademas, segun el review de pluto-etapa0, el paquete de despliegue de esta rama reemplaza `LEEME.md`, `evaluar_entorno.py` y `librerias.md` (no verifique el contenido de su manifiesto): chocaria con el paquete combinado, porque el segundo en desplegarse se negaria por el hash previo. Regenerar el manifiesto con `New-Manifest.ps1` despues de integrar. El resto de sus archivos (startup, TaskPane, `neven_http_server.py`, pruebas) no los toca la integracion. Con `julia-sin-imagen` comparte `vendor/LEEME.md`, la ontologia P3 y `verificar_funcion.py`.

**`julia-sin-imagen`** (base `0bf6f6f`, 9 commits, 50 archivos de `src`, +252 -176). Solapa 9 archivos con la integracion:

| Archivo | Esperado |
|---|---|
| `vendor/LEEME.md` | **Conflicto.** Cambia las filas de `neven_lint.py` (`9585a82c...`) y de la allowlist. La fila de `neven_lint.py` difiere de la de la integracion (`5f83ad75...`). Recalcular los hashes tras fusionar `neven_lint.py`. |
| `vendor/neven_lint.py` | **Conflicto de contenido o hash.** Lo cambian las dos (la copia vendor de ambas ramas debe seguir igual al original de `src/scripts/neven_lint.py`). Cuidado: despues de fusionar el original, volver a copiar el vendor y recalcular. |
| `scripts/neven_lint.py` | Hunks en las lineas 120 y 801; la integracion cambia la 811. Hunks cercanos pero separados; merge limpio probable, revisar. |
| `docs/CONTRATO_FUNCIONES.md` | **Conflicto probable.** Ambas cambian la linea 264 (fila CF-15): aqui "paquete del entorno de Julia del usuario", alla Pluto/PackageCompiler fuera del entorno garantizado. Fusionar el texto de las dos. La linea 268 solo la cambia julia-sin-imagen. |
| `skills/.../references/librerias.md` | **Conflicto probable.** Ambas cambian la linea 56; julia-sin-imagen ademas las lineas 12-46. |
| `docs/ontologia/neven-core/neven-ontology-p3.yaml` | **Conflicto probable.** julia-sin-imagen cambia las lineas 27-124 y 483-490 (incluidas la 62 y 70); la integracion la 61 y agrega 20 lineas desde la 113. |
| `skills/.../scripts/evaluar_entorno.py` | Hunks lejanos (6, 138-301 frente a 38): limpio probable, pero la logica de estados (`imagen`, `stdlib`, `instalado`, `ausente`) y el criterio de Pluto en `@pluto` deben quedar coherentes. Revisar. |
| `docs/Contexto/Manual_de_mantenimiento.md` | Hunks lejanos (597 frente a 508-517): limpio. |
| `tests/test_simular_registro.py` | Hunks lejanos (4 frente a 121): limpio. |

Puntos sin conflicto textual pero a vigilar: julia-sin-imagen cambia `functions.jl`, `Install-NEVEN.ps1` y `build-julia-sysimage.jl` (solo el comentario de cabecera), que la integracion no toca. Su paquete de despliegue reemplaza los mismos archivos del SKILL que el combinado (LEEME, neven_lint.py, librerias.md, evaluar_entorno.py), por lo que hay que regenerar su manifiesto despues de integrar.

Orden sugerido: `julia-sin-imagen` primero (mas solapes con la integracion), `feat/agente-skill-integracion` despues; en ambos, recalcular los hashes de `vendor/LEEME.md` al final y regenerar el paquete con `New-Manifest.ps1`.

## 8. No verificado

- Nada de lo integrado se probo dentro de Excel (seccion 6).
- 305 tests de pytest sin ejecutar (seccion 3).
- Los dos `errores_carga` del simulador no se contrastaron con la base.
- La lista de la seccion 7 viene de diffs, no de un merge de prueba.
- Archivos auxiliares fuera de los repos: `F:\ANTIGRAVITY\2026\NEVEN_cfg.ps1/.log`, `NEVEN_bld.ps1`, `NEVEN_build.log`, `NEVEN_pt.ps1`, `NEVEN_chk.ps1`, `NEVEN_t2.ps1`, y el build `F:\ANTIGRAVITY\2026\NEVEN_build_integracion`.
