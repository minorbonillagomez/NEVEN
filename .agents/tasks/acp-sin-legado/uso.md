# Uso de la forma antigua de ACP: inventario (solo lectura)

Barrido con openpyxl de 255 libros `.xlsx`/`.xlsm` (más un `.xls` omitido, sin relación con ACP) bajo `F:\ANTIGRAVITY\2026\NEVEN` (incluye `.worktrees`), `C:\NEVEN` y `F:\ordenar`. Se leyó cada fórmula que contiene `ACP` o `PCA`. No se abrió Excel ni se modificó ningún libro.

Firma del contrato (R, J y P): `ACP(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir)`.
Forma antigua de R (5 posiciones): `ACP(SetDatosX, Escala, Filtro, TipoOutput, SetDatosPredecir)`.
Forma antigua de J y P: `ACP(datos, n_componentes, TipoOutput)`.

## 1. Libros con la forma antigua

| Libro | Hoja | Celda | Fórmula actual | Forma | Fórmula equivalente en el contrato |
|---|---|---|---|---|---|
| `F:\ordenar\Ejemplos NEVEN\ML.xlsx` | PCA | A4 (A4:A10) | `=P.ACP(IRIS.x, $B$2, $B$1)` | J/P, escalar en pos. 2 | `=P.ACP(IRIS!$A$1:$D$151,,$B$3,,,$B$1)` |
| ídem | PCA | B4 (B4:B10) | `=J.ACP(IRIS.x, $B$2, $B$1)` | J/P | `=J.ACP(IRIS!$A$1:$D$151,,$B$3,,,$B$1)` |
| ídem | PCA | C4 (C4:C10) | `=R.ACP(IRIS.x, $B$2, $B$1)` | R, escalar en pos. 2 | `=R.ACP(IRIS!$A$1:$D$151,,$B$3,,,$B$1)` |
| `src\Install\Dist\examples\Excel\BONILLA\R4XL-ACP.xlsx` | ACP | A5 (matriz de una celda) | `=R.AD_ACP.C(DATOS!C1:F51,B3,DATOS!G1:G51,B2)` | R, 5 posiciones (Escala=B3, Filtro=G1:G51, TipoOutput=B2) | `=R.AD_ACP.C(DATOS!C1:F51,,B3,,DATOS!G1:G51,B2)` |
| `src\libreria\EJEMPLOS\Excel\BONILLA\R4XL-ACP.xlsx` | ACP | A5 | igual | R, 5 posiciones | igual que la fila anterior |
| `C:\NEVEN\examples\Excel\BONILLA\R4XL-ACP.xlsx` | ACP | A5 | igual | R, 5 posiciones | igual |
| `F:\ordenar\NEVEN\NEVEN\ejemplos\Excel\BONILLA\R4XL-ACP.xlsx` | ACP | A5 | igual | R, 5 posiciones | igual |
| `F:\ordenar\R4XL-ACP (version 1).xlsx` | ACP | A5 | igual (B2=12, B3=0) | R, 5 posiciones | igual |
| ídem | ACP | E21 | `=RJ2XCL.R("tryCatch(AD_ACP.C(iris[,1:4], 0, NULL, 0), ...")` | R, 5 posiciones (Escala=0, Filtro=NULL, TipoOutput=0) | `AD_ACP.C(iris[,1:4], NULL, 0, 0, NULL, 0)` |
| ídem | ACP | E24 | igual con `..., 0, NULL, 1)` | R, 5 posiciones (TipoOutput=1) | `AD_ACP.C(iris[,1:4], NULL, 0, 0, NULL, 1)` |
| `src\libreria\EJEMPLOS\Excel\WOOLDRIDGE\CAP03.xlsm` | 3.2e | S6 (S6:W10) | `=R.AD_ACP.C(L1:O527,,,Q2)` (Q2=2) | R, 5 posiciones (TipoOutput en pos. 4) | `=R.AD_ACP.C(L1:O527,,,,,Q2)` |
| `src\Install\Dist\examples\Excel\WOOLDRIDGE\CAP03.xlsm` | 3.2e | S6 | igual | R, 5 posiciones | igual |
| `C:\NEVEN\examples\Excel\WOOLDRIDGE\CAP03.xlsm` | 3.2e | S6 | igual | R, 5 posiciones | igual |
| `F:\ordenar\NEVEN\NEVEN\ejemplos\Excel\WOOLDRIDGE\CAP03.xlsm` | 3.2e | S6 | igual | R, 5 posiciones | igual |
| `F:\ordenar\PCA Dent v2.xlsx` | PCA-Data | D27 (D27:J34) | `=R.AD_ACP.C($I$2:$N$22,$D$26,$P$2:$P$22,$D$25)` (D26=0, D25=4) | R, 5 posiciones | `=R.AD_ACP.C($I$2:$N$22,,$D$26,,$P$2:$P$22,$D$25)` |
| `F:\ordenar\Prueba NEVEN.xlsx`, `(version 1).xlsb.xlsx`, `(version 2).xlsx`, `(13OCT2026).xlsx`, `(21OCT2026).xlsx` | Hoja1 | F5 (F5:F9) | `=R.ACP(C2:D13,4,1)` | R, escalar en pos. 2 (libro de pruebas) | `=R.ACP(C2:D13,,4,,1)` si la intención era Escala=4 y Filtro=1; los valores no tienen sentido como Escala (0/1), así que es una prueba que conviene borrar o reescribir a mano |

Notas:
- `CAP03.xlsm` S6 deja la posición 2 vacía, así que la detección actual de forma antigua (escalar en pos. 2) no la captura. Hoy en master `Q2` cae en `Categorica` y `TipoOutput` queda en 0. Ya está desalineada, con o sin retiro de la ruta antigua.
- `R4XL-ACP.xlsx` (A5): con la ruta antigua retirada, `B3` (=1) sería `SetDatosY` (se ignora), `G1:G51` pasaría a `Escala` y `B2` (=12) a `Categorica`. La fórmula dejaría de funcionar.
- Las copias de `R4XL-ACP.xlsx` bajo `.worktrees\acp-sin-legado` y `.worktrees\graficos-visor` son el mismo archivo versionado, no libros distintos.
- Las dos copias de `R4XL-ACP.xlsx` de `src\Install\Dist` y `C:\NEVEN` tienen un hash distinto del de `src\libreria` y `F:\ordenar\NEVEN`, pero la fórmula de A5 es idéntica en las cuatro.

## 2. Libros revisados sin forma antigua (o no verificable)

| Libro | Hoja | Celda | Fórmula | Comentario |
|---|---|---|---|---|
| `C:\NEVEN\examples\Excel\WOOLDRIDGE\CAP04.xlsm` | 4.10 | O22 | `=R.ACP()` | Sin argumentos (ayuda). No usa la forma antigua. |
| `F:\ordenar\Prueba NEVEN*.xlsx` (6 libros) | Hoja1 | F1 | `=NevenX.R("AD_ACP.C", C2:D13, , 2)` | Va por el despachador `NevenX.R`, que asigna posiciones con el sidecar, no con la firma de R. Pos. 2 vacía. Libro de pruebas. |
| ídem | Hoja1 | F13 | `=NevenX.R("AD_ACP.C", B1:D13,0, 99)` (la versión 2 usa `"ACP"`) | `NevenX.R`; libro de pruebas. Con el contrato `99` en pos. 3 sería `Escala`. Si se quiere conservar: `=NevenX.R("AD_ACP.C", B1:D13,,0,,99)` (sujeto al mapa de posiciones del sidecar, no verificado). |
| `F:\ordenar\Pruebas NEvEN.xlsx` | Hoja1 | M1, O2 | `=NevenX.R("AD_ACP.C",,, 0)`; `=NevenX.R("AD_ACP.C", ...)` | Ayuda (sin datos) y texto de ejemplo. |

No se encontró ningún alias `PCA` ni `ACP` como función de hoja directa en libros. `NevenX.R("PCA", ...)` y `"AD_ACP.C"` figuran como alias en `R4XCL-0-NevenX.R:207-208`.

Observación: el sidecar `functions\R4XCL-AD-ACP.json` (Install y Install\Dist) todavía declara `a3` = `Escala`, o sea el mapa antiguo. Habría que revisarlo aparte; no cambia esta decisión.

## 3. Decisión

`R4XL-ACP.xlsx` (4 copias solicitadas), `CAP03.xlsm` (4 copias) y `PCA Dent v2.xlsx` usan la forma de 5 posiciones de R, y `R4XL-ACP.xlsx` deja de funcionar si se retira en R. Por indicación de la tarea no se retira en R antes de avisar. En J y P sí se retira (solo `ML.xlsx` la usa, y el autor la reescribe).

### Migración propuesta (no aplicada)

| Libro (4 copias cada uno) | Celda | Antes | Después |
|---|---|---|---|
| `R4XL-ACP.xlsx` (`src\Install\Dist\examples`, `src\libreria\EJEMPLOS`, `C:\NEVEN\examples`, `F:\ordenar\NEVEN\NEVEN\ejemplos`) | ACP!A5 | `=R.AD_ACP.C(DATOS!C1:F51,B3,DATOS!G1:G51,B2)` | `=R.AD_ACP.C(DATOS!C1:F51,,B3,,DATOS!G1:G51,B2)` |
| `CAP03.xlsm` (mismas 4 ubicaciones bajo `examples`) | 3.2e!S6 | `=R.AD_ACP.C(L1:O527,,,Q2)` | `=R.AD_ACP.C(L1:O527,,,,,Q2)` |
| `F:\ordenar\PCA Dent v2.xlsx` | PCA-Data!D27 | `=R.AD_ACP.C($I$2:$N$22,$D$26,$P$2:$P$22,$D$25)` | `=R.AD_ACP.C($I$2:$N$22,,$D$26,,$P$2:$P$22,$D$25)` |

Los argumentos añadidos son comas vacías en las posiciones 2 y 4 (SetDatosY y Categorica). Los resultados no cambian, porque cada argumento conserva su valor y solo se desplaza de posición.

Opciones para el informe:
1. Migrar los libros (a mano, como `ML.xlsx`) y luego retirar la ruta antigua en R.
2. Retirar la ruta en J y P ahora y dejarla en R hasta migrar los libros. Opción recomendada por el encargo.

DECISION_R: CONSERVAR
