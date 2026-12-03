# Impacto de corregir el desalineamiento del Filtro

Generado en solo lectura el 2026-12-02. Todas las filas completas: `impacto.csv` (mismo directorio).

## (a) Funciones R que usan Filtro

Dos funciones internas aplican el Filtro (`src/libreria/R/R4XCL-0-Interno-1.R`):
- `R4XCL_INT_FILTRAR` (def. :544; llamada desde `R4XCL_INT_DATOS_NUMERO` :227 y `DB_Pivote` en `R4XCL-UT-Pivote.R` :129). **Es la que falla.**
- `R4XCL_INT_DATOS_TEXTO` (:315; filtro en :341 y :408). Alineada bien (quita el encabezado del Filtro y filtra datos ya sin encabezado).

Funciones con parametro `Filtro` que llegan a `R4XCL_INT_DATOS` (ruta numerica = afectada; ruta texto, activada con Categorica>=1 o texto detectado, no afectada): MR_Lineal, MR_Poisson, MR_Tobit, MR_Binario (+.C), MR_2SLS, MR_SVM, MR_PanelData, AD_ACP.C (=R.ACP, ACP), AD_KMedias, AD_ClusteringJerarquico, AD_ArbolDeDecision, AD_NonParRolCor, GR_Graficacion, ST_Multivariadas (2 funciones) y las 5 de `R4XCL-RG-Econometria.R` (FGLS, DavidsonMacKinnon, Heckit, Newey-West, RESET y envoltorios .Studio via `R4XCL_INT_DATOS_YX`, Interno-3.R:26). `DB_Pivote` usa `R4XCL_INT_FILTRAR` con otra convencion (ver causa.md).
Con filtros propios (no pasan por INT_FILTRAR): `MR_ROC` (R4XCL-RG-ROC.R:46-53, ya correcto) y `MR_PanelData` para los vectores i/t (R4XCL-RG-DatosPanel.R:51-53, correcto: `Filtro[2:nrow]`).
Produccion (C:\NEVEN\functions): mismas llamadas a INT_FILTRAR (Interno-1.R:227 y :544; Pivote:129). Interno-1.R de produccion difiere del repo en 1 linea no relacionada (:245). Produccion no tiene aun Econometria, ST-Multivariadas ni ClusteringJerarquico.

## (b) Formulas con Filtro no vacio en libros

Libros revisados: 153 (.xlsx/.xlsm en repo worktree, C:\NEVEN recursivo, F:\ordenar recursivo). Formulas R.* / NEVEN.R / NevenX.R cuyo argumento en la posicion de `Filtro` (segun la firma real de la funcion) no esta vacio: 157. Con algun valor distinto de 0 (cambian de resultado): **45**. Con todo 0 (sin cambio): 108. No determinable: 4 (referencia a una celda sola: ver tabla CSV).

Los libros de ejemplo estan triplicados (repo `src/libreria/EJEMPLOS`, `C:\NEVEN\examples`, `F:\ordenar\NEVEN\NEVEN\ejemplos`) con las mismas formulas. Los libros distintos con filtro no nulo son pocos (ver resumen por libro).

### Resumen por libro (solo los que cambian)

| Libro | Formulas con Filtro | Cambian |
|---|---|---|
| C:\NEVEN\examples\Excel\WOOLDRIDGE\CAP04.xlsm | 12 | 2 |
| C:\NEVEN\examples\Excel\WOOLDRIDGE\CAP07.xlsm | 13 | 4 |
| F:\ordenar\OLS-IA.xlsx | 2 | 2 |
| F:\ordenar\Prueba NEVEN (13OCT2026).xlsx | 3 | 3 |
| F:\ordenar\Prueba NEVEN (21OCT2026).xlsx | 3 | 3 |
| F:\ordenar\Prueba NEVEN (version 1).xlsb.xlsx | 3 | 3 |
| F:\ordenar\Prueba NEVEN (version 2).xlsx | 3 | 3 |
| F:\ordenar\Prueba NEVEN.xlsx | 3 | 3 |
| F:\ordenar\NEVEN\NEVEN\ejemplos\Excel\WOOLDRIDGE\CAP04.xlsm | 12 | 2 |
| F:\ordenar\NEVEN\NEVEN\ejemplos\Excel\WOOLDRIDGE\CAP07.xlsm | 13 | 4 |

### Detalle de formulas que cambian

| Libro | Hoja | Celda | Funcion | Argumento Filtro | Distinto de 0 |
|---|---|---|---|---|---|
| F:\ANTIGRAVITY\2026\NEVEN\.worktrees\filtro-fix\src\libreria\EJEMPLOS\Excel\BONILLA\NEvEN-GermanCredit.xlsx | german | Z1 | MR_Binario.C | `W1:W1001` | SI |
| F:\ANTIGRAVITY\2026\NEVEN\.worktrees\filtro-fix\src\libreria\EJEMPLOS\Excel\BONILLA\R4XL-PanelData.xlsx | PANEL DATA | B4 | MR_PanelData.C | `DATOS!$L$1:$L$1950` | SI |
| F:\ANTIGRAVITY\2026\NEVEN\.worktrees\filtro-fix\src\libreria\EJEMPLOS\Excel\BONILLA\R4XL-Pivote.xlsx | PIVOT | J4 | DB_Pivote | `H1:H151` | SI |
| F:\ANTIGRAVITY\2026\NEVEN\.worktrees\filtro-fix\src\libreria\EJEMPLOS\Excel\BONILLA\R4XL-RegresionLineal v2.xlsx | DATOS | J8 | MR_Lineal | `DATOS!F3:F160` | SI |
| C:\NEVEN\examples\Excel\BONILLA\NEvEN-GermanCredit.xlsx | german | Z1 | MR_Binario.C | `W1:W1001` | SI |
| C:\NEVEN\examples\Excel\BONILLA\R4XL-PanelData.xlsx | PANEL DATA | B4 | MR_PanelData.C | `DATOS!$L$1:$L$1950` | SI |
| C:\NEVEN\examples\Excel\BONILLA\R4XL-Pivote.xlsx | PIVOT | J4 | DB_Pivote | `H1:H151` | SI |
| C:\NEVEN\examples\Excel\BONILLA\R4XL-RegresionLineal v2.xlsx | DATOS | J8 | MR_Lineal | `DATOS!F3:F160` | SI |
| C:\NEVEN\examples\Excel\WOOLDRIDGE\CAP04.xlsm | 4.7 | Q1 | MR_Lineal | `M1:M30` | SI |
| C:\NEVEN\examples\Excel\WOOLDRIDGE\CAP04.xlsm | 4.9 | K1 | MR_Lineal | `G1:G1389` | SI |
| C:\NEVEN\examples\Excel\WOOLDRIDGE\CAP05.xlsm | 5.2 | M1 | MR_Lineal | `H1:H1389` | SI |
| C:\NEVEN\examples\Excel\WOOLDRIDGE\CAP07.xlsm | 7.3 | N1 | MR_Lineal | `J1:J472` | SI |
| C:\NEVEN\examples\Excel\WOOLDRIDGE\CAP07.xlsm | 7.7 | Q1 | MR_Lineal | `L1:L89` | SI |
| C:\NEVEN\examples\Excel\WOOLDRIDGE\CAP07.xlsm | 7.7 | S1 | MR_Lineal | `M1:M89` | SI |
| C:\NEVEN\examples\Excel\WOOLDRIDGE\CAP07.xlsm | 7.8 | V1 | MR_Lineal | `P1:P157` | SI |
| C:\NEVEN\examples\Excel\WOOLDRIDGE\CAP07b.xlsm | 7.3 | R1 | MR_Lineal | `N1:N472` | SI |
| F:\ordenar\OLS-IA.xlsx | Hoja3 | G1 | MR_Lineal | `$E$1:$E$527` | SI |
| F:\ordenar\OLS-IA.xlsx | Hoja3 | I1 | MR_Lineal | `E1:E527` | SI |
| F:\ordenar\Prueba NEVEN (13OCT2026).xlsx | Hoja1 | F1 | AD_ACP.C | `2` | SI |
| F:\ordenar\Prueba NEVEN (13OCT2026).xlsx | Hoja1 | F5 | ACP | `1` | SI |
| F:\ordenar\Prueba NEVEN (13OCT2026).xlsx | Hoja1 | F13 | AD_ACP.C | `99` | SI |
| F:\ordenar\Prueba NEVEN (21OCT2026).xlsx | Hoja1 | F1 | AD_ACP.C | `2` | SI |
| F:\ordenar\Prueba NEVEN (21OCT2026).xlsx | Hoja1 | F5 | ACP | `1` | SI |
| F:\ordenar\Prueba NEVEN (21OCT2026).xlsx | Hoja1 | F13 | AD_ACP.C | `99` | SI |
| F:\ordenar\Prueba NEVEN (version 1).xlsb.xlsx | Hoja1 | F1 | AD_ACP.C | `2` | SI |
| F:\ordenar\Prueba NEVEN (version 1).xlsb.xlsx | Hoja1 | F5 | ACP | `1` | SI |
| F:\ordenar\Prueba NEVEN (version 1).xlsb.xlsx | Hoja1 | F13 | AD_ACP.C | `99` | SI |
| F:\ordenar\Prueba NEVEN (version 2).xlsx | Hoja1 | F1 | AD_ACP.C | `2` | SI |
| F:\ordenar\Prueba NEVEN (version 2).xlsx | Hoja1 | F5 | ACP | `1` | SI |
| F:\ordenar\Prueba NEVEN (version 2).xlsx | Hoja1 | F13 | ACP | `99` | SI |
| F:\ordenar\Prueba NEVEN.xlsx | Hoja1 | F1 | AD_ACP.C | `2` | SI |
| F:\ordenar\Prueba NEVEN.xlsx | Hoja1 | F5 | ACP | `1` | SI |
| F:\ordenar\Prueba NEVEN.xlsx | Hoja1 | F13 | AD_ACP.C | `99` | SI |
| F:\ordenar\NEVEN\NEVEN\ejemplos\Excel\BONILLA\NEvEN-GermanCredit.xlsx | german | Z1 | MR_Binario.C | `W1:W1001` | SI |
| F:\ordenar\NEVEN\NEVEN\ejemplos\Excel\BONILLA\R4XL-PanelData.xlsx | PANEL DATA | B4 | MR_PanelData.C | `DATOS!$L$1:$L$1950` | SI |
| F:\ordenar\NEVEN\NEVEN\ejemplos\Excel\BONILLA\R4XL-Pivote.xlsx | PIVOT | J4 | DB_Pivote | `H1:H151` | SI |
| F:\ordenar\NEVEN\NEVEN\ejemplos\Excel\BONILLA\R4XL-RegresionLineal v2.xlsx | DATOS | J8 | MR_Lineal | `DATOS!F3:F160` | SI |
| F:\ordenar\NEVEN\NEVEN\ejemplos\Excel\WOOLDRIDGE\CAP04.xlsm | 4.7 | Q1 | MR_Lineal | `M1:M30` | SI |
| F:\ordenar\NEVEN\NEVEN\ejemplos\Excel\WOOLDRIDGE\CAP04.xlsm | 4.9 | K1 | MR_Lineal | `G1:G1389` | SI |
| F:\ordenar\NEVEN\NEVEN\ejemplos\Excel\WOOLDRIDGE\CAP05.xlsm | 5.2 | M1 | MR_Lineal | `H1:H1389` | SI |
| F:\ordenar\NEVEN\NEVEN\ejemplos\Excel\WOOLDRIDGE\CAP07.xlsm | 7.3 | N1 | MR_Lineal | `J1:J472` | SI |
| F:\ordenar\NEVEN\NEVEN\ejemplos\Excel\WOOLDRIDGE\CAP07.xlsm | 7.7 | Q1 | MR_Lineal | `L1:L89` | SI |
| F:\ordenar\NEVEN\NEVEN\ejemplos\Excel\WOOLDRIDGE\CAP07.xlsm | 7.7 | S1 | MR_Lineal | `M1:M89` | SI |
| F:\ordenar\NEVEN\NEVEN\ejemplos\Excel\WOOLDRIDGE\CAP07.xlsm | 7.8 | V1 | MR_Lineal | `P1:P157` | SI |
| F:\ordenar\NEVEN\NEVEN\ejemplos\Excel\WOOLDRIDGE\CAP07b.xlsm | 7.3 | R1 | MR_Lineal | `N1:N472` | SI |

Notas: `ensayo-huecos.xlsx` y `ensayo-huecos-v2.xlsx` (`.agents\tasks\contrato-unico`) estan fuera de las rutas pedidas y no se escanearon; contienen el caso con Filtro 0,0,1,... que cambia. Un argumento `Filtro` escrito como `0` o `NULL` cuenta como 'no'. Las formulas J. y P. no usan INT_FILTRAR. Las 4 no determinables (R4XL-Tobit E1 y ML.xlsx PCA C4) referencian una celda sola.
