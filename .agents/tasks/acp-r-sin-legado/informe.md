# acp-r-sin-legado: informe

Rama `acp-r-sin-legado` (worktree `.worktrees/acp-r-sin-legado`), commit sobre `e39c075`.

## Cambio
- `src/libreria/R/R4XCL-AD-ACP.R`: se quita la ruta de compatibilidad de la forma antigua `ACP(X, Escala, Filtro, TipoOutput, SetDatosPredecir)`. Si `SetDatosY` (posicion 2) llega como numero escalar, la funcion hace `stop()` y ControlR lo muestra como:
  `#NEVEN! R.ACP: SetDatosY debe ser un rango; la forma antigua (X, Escala, Filtro, TipoOutput) ya no se admite, use =R.ACP(X,,Escala,,Filtro,TipoOutput)`
  (con el alias `R.AD_ACP.C` el prefijo lleva el nombre usado). El catalogo TipoOutput 0..14 (y 99) no cambia.
- `src/docs/CONTRATO_FUNCIONES.md` (5.3) y `src/docs/Contexto/Diccionario_Funciones.md`: la forma antigua figura como retirada en R, J y P.
- Tests: `test_acp_paridad.R` prueba el error y la forma nueva con Filtro; `test_visor_r.R` y `test_contrato_envoltorios.R` pasan a la forma del contrato (usaban `ACP(X, 0, NULL, tipo)`).
- Sidecar `R4XCL-AD-ACP.json`: no cita la forma antigua; sin cambios.

## Verificacion (Rscript 4.6.1)
- `test_acp_paridad.R`: 68 PASS, 0 FAIL. `test_visor_r.R`: 125 PASS. `test_contrato_envoltorios.R`: 107 PASS.
- `neven_lint.py --enforce`: OK, sin violaciones nuevas.
- Aceptacion (`aceptacion.R`, salida en `aceptacion.out`): sobre `datasets::USArrests` (50 x 4, con encabezado, con Filtro y datos a predecir), `ACP(X, NULL, Escala, 0, Filtro, TipoOutput)` para TipoOutput 0..14 y Escala 0/1 da el mismo resultado que la version anterior (30 casos IGUAL; la salida 14 solo se compara por tipo porque devuelve una ruta temporal distinta en cada llamada). La forma antigua devuelve el error anterior.
- R: sin BOM, llaves 33/33. Contiene 2 bytes no ASCII preexistentes (`parámetros`, UTF-8) en la rama `TipoOutput > 99`; no se tocaron.

## Formulas que dejan de funcionar (libros de `F:\ordenar`, no modificados)
| Libro | Celda | Formula actual | Reescritura |
|---|---|---|---|
| `PCA Dent v2.xlsx` | PCA-Data D27 (D27:J34) | `=R.AD_ACP.C($I$2:$N$22,$D$26,$P$2:$P$22,$D$25)` | `=R.AD_ACP.C($I$2:$N$22,,$D$26,,$P$2:$P$22,$D$25)` (agregar dos comas) |
| `R4XL-ACP (version 1).xlsx` | ACP A5 | `=R.AD_ACP.C(DATOS!C1:F51,B3,DATOS!G1:G51,B2)` | `=R.AD_ACP.C(DATOS!C1:F51,,B3,,DATOS!G1:G51,B2)` |
| Idem | ACP E21 | `=RJ2XCL.R("tryCatch(AD_ACP.C(iris[,1:4], 0, NULL, 0), ...")` | `AD_ACP.C(iris[,1:4], NULL, 0, 0, NULL, 0)` |
| Idem | ACP E24 | igual con TipoOutput 1 | `AD_ACP.C(iris[,1:4], NULL, 0, 0, NULL, 1)` |
| `Prueba NEVEN.xlsx`, `(version 1).xlsb.xlsx`, `(version 2).xlsx`, `(13OCT2026).xlsx`, `(21OCT2026).xlsx` | Hoja1 F5 (F5:F9) | `=R.ACP(C2:D13,4,1)` | `=R.ACP(C2:D13,,4,,1)` solo si se quiere conservar la intencion Escala=4, Filtro=1; esos valores no tienen sentido (Escala es 0/1), conviene borrar la prueba |

Efecto en cada una: la celda muestra el error `#NEVEN! R.ACP: SetDatosY debe ser un rango...` en lugar de un resultado. En E21/E24 el error queda atrapado por el `tryCatch` de la propia formula.

Sin cambio: `Prueba NEVEN*.xlsx` Hoja1 F1 (`=NevenX.R("AD_ACP.C", C2:D13, , 2)`) asigna posiciones con el sidecar, no depende de la forma antigua.

Ya migradas por el usuario: `C:\NEVEN\examples\Excel\BONILLA\R4XL-ACP.xlsx` (y su copia en el repo), `CAP03.xlsm` 3.2e!S6, `ML.xlsx`. `CAP03.xlsm` S6 con la forma antigua ya estaba desalineada desde acp-paridad.

## Despliegue
Paquete `deploy/` (1 archivo): `R4XCL-AD-ACP.R` -> `C:\NEVEN\functions\R4XCL-AD-ACP.R`. El destino actual coincide con el fuente previo del repo (sha256 `5bc7e680...`, dry-run: "cambiaria"). Requiere Excel cerrado; sin reinicio de Studio necesario (si estuviera abierto, reiniciarlo para recargar el R). Orden: `.\Deploy-NEVEN.ps1 -DryRun`, luego `-Aprobado`; reversa con `-Rollback -Aprobado`.