# Revision filtro-fix

Veredicto: APROBADO. Sin bloqueantes.

## Coincidencia con la causa
- causa.md: mascara de nX valores aplicada a YX con encabezado (nX+1 filas), reciclada y desplazada una fila. El arreglo en `R4XCL_INT_FILTRAR` (Interno-1.R:577-583) usa `YX[c(TRUE, Filtro==0),,drop=FALSE]` en ambas ramas. El `SetFiltrado[-1,]` de `R4XCL_INT_DATOS_NUMERO` (:235) ahora siempre descarta el encabezado y nunca una observacion.
- Un solo lugar: no se tocaron funciones MR_/AD_, NevenX ni DataLab.
- Se conserva: Filtro NULL o escalar 0 = no filtrar (largo != nX cae a `rep(0, nX)`), 0 = incluir, distinto de 0 = excluir, recorte del encabezado del Filtro (:564).
- Agregado `Filtro[is.na(Filtro)] <- 0` (celda vacia = incluir). Lo pedia causa.md para evitar la fila NA; es minimo y esta cubierto por un test.

## NevenX / DataLab / Pivote
- NevenX (R4XCL-0-NevenX.R:410-420) recorta el Filtro a nrow(Y) con encabezado y pasa por INT_DATOS; queda alineado por el arreglo. Sin cambios necesarios.
- DataLab filtra con WHERE de DuckDB antes de R y no usa INT_FILTRAR. Sin impacto.
- `DB_Pivote` pasaba `nX = nrow(SetDatosX)` (con encabezado). INT_FILTRAR ahora recalcula nX internamente y ignora el argumento, por lo que Pivote queda alineado (Filtro con encabezado tiene nrow == nX_nuevo+1 y se recorta). Las dos unicas llamadas (Interno-1.R:227 y Pivote:129) fueron revisadas.
- MR_ROC y los vectores i/t de MR_PanelData ya filtraban bien y no cambian.

## Formato
- Interno-1.R sin BOM (primeros bytes 35,43,43), llaves 77/77. Los caracteres no ASCII ya existian en master. El test nuevo es ASCII puro y sin BOM.

## Verificacion registrada (mensaje de commit e3447f2)
- Test nuevo test_filtro_alineacion.R: sin arreglo FAIL 7 / PASS 5; con arreglo FAIL 0 / PASS 12. Cubre ensayo-huecos contra lm() (0.2358 ... -0.2112), Filtro todo 0, encabezado de texto/data.frame/NA/corto, y MR_Poisson.C contra glm.
- Tests R existentes: contrato_envoltorios 107 OK, named_args 48 OK, mr_roc_cholesky 49 OK, rg_econometrico 40 OK (3 skip por paquetes ausentes).
- neven_lint.py --enforce OK. ctest 466/466 corrido en el Build de otro worktree con el mismo commit base; el cambio solo toca R, por lo que es aceptable.
- No se re-corrieron las suites.

## Nota (no bloqueante)
Impacto.md: 45 formulas en libros cambian de resultado, que es el efecto buscado. Al desplegar conviene recalcular esos libros.
