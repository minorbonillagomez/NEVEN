# Conflictos de la integracion previo-paper + pluto-etapa0

Rama `integracion-previo-pluto`, worktree `F:\ANTIGRAVITY\2026\NEVEN_wt_integracion-previo-pluto`, base `0bf6f6f`.
Metodo: `git merge --no-ff` (previo-paper primero, pluto-etapa0 despues). No se uso rebase: las dos ramas ya estaban aprobadas con sus shas y el merge los conserva; ademas el segundo merge tenia un conflicto, que un rebase habria repetido commit a commit.

- Merge 1 (previo-paper): sin conflictos.
- Merge 2 (pluto-etapa0): 1 conflicto.

## src/skills/neven-crear-funcion/scripts/vendor/LEEME.md
- Causa: previo-paper cambio los hashes de `listar_funciones_excel.py` (a `60234b41...`) y de `neven_lint_allowlist.json`; pluto-etapa0 cambio el de `neven_lint.py` (a `5f83ad75...`) y corrigio el de la allowlist al mismo valor `e1342323...`. Las filas de `listar_funciones_excel.py` y `neven_lint.py` quedaron en el mismo bloque con valores distintos en cada lado: cada lado tenia el hash viejo de lo que el otro modifico.
- Resolucion: se quitaron los marcadores y se recalculo el SHA-256 de las 7 filas con `Get-FileHash -Algorithm SHA256` sobre el original de `src` (no se copio un lado). Resultado: `listar_funciones_excel.py` `60234b41838da0318ae06b73a549f9b7c033c1fd3df7e8f2da243bc3daba622c`; `neven_lint.py` `5f83ad75ef9fab9ebcd6cc13246d1bf72e3b19c9f6f09aecb9b7aa1218d78395`; las otras 5 filas no cambian.
- Verificacion: para las 7 filas, hash del LEEME == hash del original en `src` == hash de la copia vendor (todo True). Sin marcadores ni entradas sin resolver. Pruebas por archivo: test_skill_neven_crear_funcion 50 passed, test_listar_funciones 30 passed, test_neven_lint 1 passed, test_neven_lint_enforce 34 passed, test_simular_registro 65 passed 1 skipped; `neven_lint.py --enforce` rc=0. Correr test_skill y test_listar_funciones en el mismo proceso pytest da 1 fallo (`test_lista_de_alias_ocultos_se_lee_del_header_y_coincide_con_el_lint`), la interferencia entre modulos que el informe de pluto-etapa0 ya documenta como preexistente; por separado pasan.

## Sin conflicto textual pero tocados por ambas ramas
- `evaluar_entorno.py`, `references/librerias.md`, `vendor/neven_lint.py`: solo los cambia pluto-etapa0; la fusion es limpia. `vendor/listar_funciones_excel.py`: solo previo-paper. Ambas copias vendor coinciden con su original (ver arriba).
- `R4XCL-0-UT-Ayuda.R` (previo-paper): sin BOM; sin conflicto.