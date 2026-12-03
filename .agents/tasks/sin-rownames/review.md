# Rownames 1..n ya no se envían de ControlR a Excel

ControlR deja de emitir los nombres de fila cuando son solo numeración. La decisión se toma en una función pura, `IsDefaultRowNames` (`ControlR/include/r_rownames.h`), que `SEXPToVariable` usa en la rama data.frame y en la rama `dimnames` de matrices. La regla es la ancha recomendada: enteros positivos en texto, sin ceros a la izquierda, sin repetidos y estrictamente crecientes. Cubre "1".."n" y los ids con huecos ("1","2","4"). Cualquier otro nombre se conserva. `AD_KMedias.C` TipoOutput 2 pasa a devolver el número de grupo como columna explícita `R4XCL_Cluster`. Se documentó en CONTRATO D8 (matrices dinámicas, sin `{}`) y D9 (regla), y se actualizaron P1 y P2.

Watch for: ninguna prueba ejercita `SEXPToVariable` con un SEXP real (confirmed, solo se prueba el predicado), y el cambio de KMedias no se ejecutó en R (confirmed, el coder no tenía Rscript).

**Verdict**: APPROVED

## High-level view

La regla vive en un único predicado sin dependencia de R y se aplica en las dos rutas de `SEXPToVariable` que emitían rownames. Por eso `VariableToXLOPER` y la variante COM, que añaden la columna izquierda solo si `rownames_size()==rows`, no necesitan cambios. Julia, Python, DataLab y Studio no leen rownames de esta ruta y no cambian.

La decisión sobre numeración no consecutiva se documenta en D9, con la evidencia del inventario: los huecos nacen de `lm`/`glm` al descartar NA, y ninguna función de la librería nombra filas con enteros. El costo aceptado y documentado es que un data.frame del usuario con años como nombres de fila también pierde esos nombres.

El único caso donde los ids eran información, el número de cluster, se resuelve devolviéndolo como columna con encabezado. El ancho de la salida queda igual que antes.

<details>
<summary>Issues (3)</summary>

1. **Sin prueba de integración de `SEXPToVariable`** (confirmed, no bloquea) — Los tests cubren el predicado (consecutivo, hueco, 1 fila, 0 filas, texto, mixto, desordenado, repetido, cero, negativo, "01"). Ninguno construye un data.frame o matriz y comprueba que no se agrega `rownames`. Si R no está disponible en CI, verificar a mano en Excel: `=R.MR_Lineal(...,12)`, `cor()` con nombres y la hoja KMEANS.
2. **KMedias TipoOutput 2 sin ejecutar** (confirmed, no bloquea) — `data.frame(R4XCL_Cluster = seq_len(nrow(A)), "Centros"= A)` no se corrió en R. Probar con `Rscript` y revisar que los encabezados queden `R4XCL_Cluster, Centros.<var>`.
3. **Evidencia roja débil** (confirmed, menor) — El test "falla sin el arreglo" porque `r_rownames.h` no existe (error de compilación), no por una aserción sobre el comportamiento previo. Es aceptable porque el predicado es nuevo, pero no prueba que `SEXPToVariable` lo invoque.

</details>

<details>
<summary>Details</summary>

## Regla de numeración por defecto y sus bordes

El predicado devuelve falso para vacío (0 filas), así que no emite nada y el caso queda igual que antes. Con una fila, `{"1"}` se descarta y `{"a"}` se conserva. La cota de 15 caracteres evita desbordar `unsigned long long`; los nombres más largos se conservan, que es el lado seguro. Un caso que cambia de comportamiento respecto a la regla estricta es el de nombres como "2019","2020" puestos por el usuario: D9 lo declara.

En la rama data.frame el filtro `isString` ya existía, así que los nombres enteros compactos de R nunca se emitían. La rama de matrices antes no tenía ningún filtro, por lo que esta ruta es donde el cambio tiene efecto nuevo. Un `cor()` o `cbind` con nombres textuales no cambia.

## Verificación de otras rutas

El inventario (`impacto.md`) muestra que DataLab serializa con `jsonlite` y no emite rownames de tipo "1".."n", Studio (`pipe_client.py`) no lee `rownames`, NevenX hereda la regla y ControlJulia/ControlPython no usan rownames. El diff no toca ninguno de esos archivos, y eso coincide con el inventario.

## Cambio en KMedias

La columna `R4XCL_Cluster` conserva la información que antes llegaba como ids. Las demás salidas con ids (residuos, ajustados, predichos, `cptable` del árbol) pierden la columna, que es lo aprobado por el autor. Los libros de ejemplo afectados (R4XL-ArbolDecision, R4XL-SVM, ensayo-huecos) tienen valores guardados con la columna y se recalculan al abrir. No se encontraron referencias a las columnas desplazadas.

## Alcance y pruebas

El diff toca solo ControlR, tests, una función R, CONTRATO y las dos ontologías. Los YAML cargan con `yaml.safe_load` (verificado). El commit registra 473/473 en ctest Release (466 + 7 nuevos), por encima del mínimo de 469. No se volvieron a correr las suites. La rama no modifica CHAT.md ni archivos de `C:\NEVEN`. En el checkout principal hay cambios sin confirmar en `.kiro/contexto/CHAT*.md`, pero no provienen de esta rama (su diff no los incluye) y el worktree está limpio.

</details>

<details>
<summary>File map</summary>

- `src/ControlR/include/r_rownames.h`: predicado `IsDefaultRowNames`.
- `src/ControlR/src/rinterface_common.cc`: aplica el predicado en data.frame y dimnames.
- `src/libreria/R/R4XCL-AD-KMediass.R`: columna `R4XCL_Cluster` en TipoOutput 2.
- `src/tests/r_rownames_tests.cc`, `src/tests/CMakeLists.txt`: 7 tests nuevos.
- `src/docs/CONTRATO_FUNCIONES.md`: D8 y D9.
- `src/docs/ontologia/neven-core/neven-ontology-p1.yaml`, `...-p2.yaml`: archivo nuevo y nota de rownames.

Diff completo: `git diff master...HEAD` en `.worktrees/sin-rownames`.

</details>
