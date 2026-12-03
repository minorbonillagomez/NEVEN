# Causa del desalineamiento del Filtro

Repositorio `13f902c`, worktree `.worktrees/filtro-fix`, solo lectura. Rutas relativas a `src/libreria/R`.

## Causa exacta

`R4XCL_INT_FILTRAR` (`R4XCL-0-Interno-1.R:544-594`) construye la matriz con encabezado y le aplica una mascara sin encabezado.

1. `R4XCL_INT_DATOS_NUMERO` (:207) calcula `nX <- nrow(SetDatosX) - 1` (:221), es decir filas de datos sin encabezado, y llama a INT_FILTRAR (:227).
2. En INT_FILTRAR el Filtro llega CON encabezado (INV-LR-01). La linea 562 le quita la fila 1 cuando `nrow(Filtro) > nX`; la 563 lo vuelve vector numerico. Resultado: mascara de `nX` valores, uno por observacion. Hasta aqui esta bien.
3. Las lineas 577 y 582 arman `YX <- cbind(SetDatosY, SetDatosX, c(NA, Ponderadores))`. Esa matriz SI conserva el encabezado en la fila 1, asi que tiene `nX + 1` filas.
4. Las lineas 578 y 583 hacen `YX[Filtro == 0, ]`. R recicla la mascara de `nX` valores sobre `nX + 1` filas: la mascara empieza en el encabezado, de modo que el valor de la observacion i se aplica a la fila i-1 de datos, y la fila 13 (ultima) recibe el valor de la observacion 1.
5. Luego `R4XCL_INT_DATOS_NUMERO` descarta la fila 1 con `SetFiltrado[-1,]` (:235). Si `Filtro[1] == 0` el encabezado sobrevivio y se descarta correctamente, pero las observaciones quedan desplazadas una fila. Si `Filtro[1] != 0` el encabezado se elimina en INT_FILTRAR y `[-1,]` borra ademas la primera observacion.

El error es del lado de los DATOS: la mascara se calcula sin encabezado (el Filtro lo pierde bien) y se aplica a una matriz que aun lo tiene. El encabezado del Filtro no es el problema. Tampoco es ambos: el recorte del Filtro (:562) es correcto.

## Evidencia reproducida

`.agents/tasks/contrato-fase1/c3_filtro.R` (ruta apuntada a `.worktrees/filtro-fix`), Rscript con el caso ensayo-huecos (Y de 12 filas, Filtro 0,0,1,0,0,1,0,0,1,0,0,1):

- Esperado (`lm` sobre filas con Filtro == 0): filas 1,2,4,5,7,8,10,11; residuos 0.2358, -0.2981, -0.4072, 0.4970, 0.4085, -0.6079, 0.3831, -0.2112.
- `MR_Lineal` hoy: residuos 0.1217, -0.0779, -0.3062, -0.1751, 0.4272, 0.2276, 0.0217, -0.2390 (filas 1,3,4,6,7,9,10,12).
- Mascara efectiva sobre las 13 filas (encabezado + 12): TRUE TRUE FALSE TRUE TRUE FALSE TRUE TRUE FALSE TRUE TRUE FALSE TRUE. La primera TRUE cae sobre el encabezado.

## Lugar recomendado para el arreglo

Dentro de `R4XCL_INT_FILTRAR`, lineas 577-583: anteponer el encabezado a la mascara, `YX[c(TRUE, Filtro == 0), ]`. Una sola linea por rama; el resto del flujo (`SetFiltrado[-1,]`) queda igual. Conviene tratar `NA` en la mascara como incluir o excluir de forma explicita (hoy una celda vacia del Filtro produce `NA` y una fila `NA` en `YX[NA, ]`). No se debe arreglar en cada funcion ni en NevenX: todas las funciones pasan por este punto.

## Otras rutas

- `R4XCL_INT_DATOS_TEXTO` (:340-343, :408): quita el encabezado del Filtro (`Filtro[-1,]`) y filtra `Datos` que ya no tiene encabezado. Correcta. Con `Filtro = NULL` usa `rep(0, pNObs)` con `pNObs` que incluye encabezado (:332): un elemento de mas, sin efecto por el recorte.
- `DB_Pivote` (`R4XCL-UT-Pivote.R:113-129`): usa otra convencion, `nX <- nrow(SetDatosX)` con encabezado. Un Filtro con encabezado tiene `nrow == nX`, no se recorta, y la celda del encabezado (texto) pasa a `NA`. No depende del comportamiento actual de la mascara con desplazamiento, pero con un Filtro real hoy queda mal por otra razon (fila `NA` y `SetFiltrado[-1,]`). Un arreglo en INT_FILTRAR debe contemplar esto: lo mas simple es que INT_FILTRAR calcule `nX` internamente como `nrow(SetDatosX) - 1` y que Pivote deje de pasar `nX`.
- `MR_ROC` (`R4XCL-RG-ROC.R:46-53`) y `MR_PanelData` i/t (`R4XCL-RG-DatosPanel.R:51-53`): filtran por su cuenta y bien. No cambian. En PanelData el DT (via INT_DATOS) y los vectores i/t usan hoy mascaras distintas (una desplazada, otra correcta), asi que despues del arreglo pasaran a coincidir.
- NevenX (`R4XCL-0-NevenX.R:410-420`): recorta el Filtro a `nrow(Y)` (que incluye encabezado) con `filtro_df[seq_len(nY), ]`. Conserva el encabezado y la alineacion; no tiene el desajuste y no depende del comportamiento actual. Si el Filtro es mas corto que Y, INT_FILTRAR (:564) lo ignora sin aviso (`rep(0, nX)`): comportamiento a considerar, no parte de este defecto.
- DataLab (`src/ControlPython/startup/datalab_handler.py`): filtra con `WHERE` de DuckDB (`filter_clause`, :249, :608, :681) antes de llamar a R; no usa Filtro de rangos ni INT_FILTRAR. Los `*.Studio.R` solo mencionan "filtro" en mensajes de error. No cambian. Los envoltorios Excel de `.Studio.R` pasan por `R4XCL_INT_DATOS_YX` (`R4XCL-0-Interno-3.R:26`) y si quedan afectados.
- Pruebas que mencionan el comportamiento: `src/tests/test_contrato_envoltorios.R:68-76` solo comprueba `Observaciones < n` y comenta el desfase (seguira pasando); `test_named_args_r.R:19-35` y `test_mr_roc_cholesky.R:80` no dependen de la alineacion exacta salvo conteo (8 filas, igual tras el arreglo).
- Produccion `C:\NEVEN\functions`: las mismas lineas (Interno-1.R:227/544, Pivote:129); difiere del repo en una linea no relacionada.
