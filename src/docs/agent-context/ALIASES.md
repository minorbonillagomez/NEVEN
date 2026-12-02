# Sistema de Aliases — NEVEN
> Un alias es un nombre alternativo para una función. Los nombres oficiales son cortos (D6) y los nombres largos anteriores son alias.
> Ejemplo: `=R.ACP(...)` es la función; `=R.AD_ACP.C(...)` sigue funcionando.
> La guía completa está en `src/docs/CONTRATO_FUNCIONES.md`, sección 7.
---
## Aliases disponibles
Los aliases de `=NevenX.R("Alias", ...)` están en la tabla `.neven_aliases` de `R4XCL-0-NevenX.R` y en `aliases.json`. Las dos fuentes tienen el mismo contenido.
### Análisis de datos
| Alias | Función real | Descripción |
|-------|--------------|-------------|
| `AD_ACP.C`, `PCA` | `ACP` | Análisis de Componentes Principales |
| `KMeans`, `KMedias` | `AD_KMedias.C` | Clustering K-Medias |
| `HClust` | `Jerarquico` | Clustering Jerárquico |
| `Arbol`, `DecisionTree`, `CART` | `AD_ArbolDeDecision.C` | Árbol de Decisión |
### Regresión
| Alias | Función real | Descripción |
|-------|--------------|-------------|
| `Lineal`, `LM`, `OLS` | `MR_Lineal` | Regresión Lineal |
| `Logistica`, `Logit`, `Binario` | `MR_Binario.C` | Regresión Logística |
| `Poisson` | `MR_Poisson.C` | Regresión de Poisson |
| `Tobit` | `MR_Tobit.C` | Regresión Tobit |
| `IV`, `2SLS`, `Instrumentales` | `MR_2SLS` | Variables Instrumentales |
| `Panel`, `PanelData` | `MR_PanelData.C` | Datos de Panel |
| `HAC` | `NeweyWest` | Errores Robustos Newey-West |
| `GLS` | `FGLS` | Mínimos Cuadrados Generalizados |
| `Heckman` | `Heckit` | Corrección de Sesgo de Selección |
| `SVM`, `SupportVector` | `MR_SVM` | Máquinas de Soporte Vectorial |
| `Davidson`, `MacKinnon` | `DavidsonMacKinnon` | J-Test Davidson-MacKinnon |
| `ROC`, `AUC`, `CurvaROC` | `MR_ROC` | Curva ROC y AUC |
### Series de tiempo
| Alias | Función real | Descripción |
|-------|--------------|-------------|
| `AR`, `AutoRegresivo`, `ARIMA`, `SeriesTiempo` | `ST_AutoRegresivos` | Modelos Autorregresivos |
| `Cointegracion`, `ErrorCorrection` | `ECM` | Modelo de Corrección de Error |
| `VectorAR` | `VAR` | Vector Autorregresivo |
### Minería de texto
| Alias | Función real | Descripción |
|-------|--------------|-------------|
| `TextMining`, `NLP`, `Texto` | `TM_TextMining` | Análisis de Texto |
### Álgebra lineal
| Alias | Función real | Descripción |
|-------|--------------|-------------|
| `Cholesky`, `Choleski` | `MM_Cholesky` | Factorización de Cholesky |
Las funciones `RESET`, `FGLS`, `Heckit`, `NeweyWest`, `ECM`, `VAR`, `DavidsonMacKinnon`, `Jerarquico` y `ACP` son funciones reales (no alias): se llaman directamente con `=R.Nombre(...)`.
Se retiraron en la Fase 1 trece aliases que apuntaban a funciones inexistentes y que ningún libro, documento, código ni prueba usaba: `Clustering`, `Correlacion`, `Cor`, `Histograma`, `Hist`, `BoxPlot`, `Box`, `Scatter`, `Dispersion`, `Correlaciones`, `CorrPlot`, `Barras` y `BarChart`.
---
## Cómo agregar un nuevo alias
### Paso 1: tabla del dispatcher R
**Archivo:** `C:\NEVEN\functions\R4XCL-0-NevenX.R` (en el repositorio, `src/libreria/R/R4XCL-0-NevenX.R`). Es ASCII sin BOM y con llaves balanceadas (INV-NX-01/02).
Buscar la tabla `.neven_aliases` y agregar:
```r
.neven_aliases <- list(
    # ... aliases existentes ...
    "MiNuevoAlias" = "NombreFuncionReal",
    # ... más aliases ...
)
```
**Reglas:**
- La **clave** es el alias.
- El **valor** es el nombre exacto de la función en R.
- Los aliases son **case-insensitive** (`acp`, `ACP`, `Acp` funcionan igual).
### Paso 2: aliases.json
**Archivo:** `C:\NEVEN\functions\aliases.json` (en el repositorio, `src/Install/functions/aliases.json`). El servidor HTTP lee `function_to_aliases` para mostrar los aliases en el Tab Ayuda.
```json
"alias_to_function": {
    "MiNuevoAlias": "NombreFuncionReal"
},
"function_to_aliases": {
    "NombreFuncionReal": ["MiNuevoAlias", "OtroAlias"]
}
```
La clave de `function_to_aliases` es la función (`function_name_xll` del sidecar) y el valor es la lista de aliases. Los dos mapas deben decir lo mismo.
### Paso 3: reiniciar
1. Reiniciar el servidor HTTP para que relea `aliases.json`.
2. Reiniciar Excel para que cargue el dispatcher R actualizado.
### Paso 4: verificar
1. Abrir el Tab Ayuda en NEVEN Studio. La función debe mostrar sus aliases.
2. Probar en Excel: `=NevenX.R("MiNuevoAlias", datos)`.
3. Ejecutar `python src/scripts/neven_lint.py --repo-root .` y revisar CF-01 y CF-06.
---
## Ejemplo completo
**Agregar el alias "Regresion" para MR_Lineal.**
**En `R4XCL-0-NevenX.R`:**
```r
.neven_aliases <- list(
    "Lineal"        = "MR_Lineal",
    "LM"            = "MR_Lineal",
    "OLS"           = "MR_Lineal",
    "Regresion"     = "MR_Lineal",   # NUEVO
    ...
)
```
**En `aliases.json`:**
```json
"alias_to_function": { "Regresion": "MR_Lineal" },
"function_to_aliases": { "MR_Lineal": ["Lineal", "LM", "OLS", "Regresion"] }
```
---
## Notas importantes
1. **Compatibilidad:** los nombres completos (`AD_ACP.C`, `MR_Lineal`) siguen funcionando.
2. **Un alias no puede llamarse igual que una función real** del mismo motor (regla CF-01 del lint).
3. **El destino de un alias existe** como función real (regla CF-06).
4. **Un alias apunta a una sola función;** una función puede tener varios aliases.
5. **Antes de borrar un alias** hay que comprobar que ningún libro, documento, código ni prueba lo usa.
