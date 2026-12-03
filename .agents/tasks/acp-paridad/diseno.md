# Paridad de ACP entre motores: diseño (D10)

Fecha: 02-12-2026. Rama `acp-paridad` (worktree `.worktrees/acp-paridad`, base `3082b98`). Estado: **pausa de diseño, a la espera de aprobación del autor**.

## 0. Resumen y decisiones que necesito del autor

`J.ACP` y `P.ACP` se reescriben con la firma del contrato (7 posiciones) y el catálogo `TipoOutput` 0 a 14 de `R.ACP`, con la misma matemática (la de `princomp(cor=TRUE)` de R). Se implementan con `LinearAlgebra`/`Statistics` en Julia y solo `numpy` en Python. No hace falta reconstruir la sysimage ni instalar paquetes. Las salidas 3 y 12 (gráficos) quedan pendientes hasta que exista el helper del visor.

Hallazgos de la exploración que cambian el enunciado y que el autor debe conocer:

1. **`R.ACP` hoy NO tiene la firma del contrato.** Sus argumentos son `ACP(SetDatosX, Escala, Filtro, TipoOutput, SetDatosPredecir)` (5 posiciones; `R4XCL-AD-ACP.R:85-91`). No tiene `SetDatosY` ni `Categorica`. Un libro como `R4XL-ACP.xlsx` (`=R.AD_ACP.C(DATOS!C1:F51, B3, DATOS!G1:G51, B2)`) usa esa forma. Si `J.ACP`/`P.ACP` adoptan las 7 posiciones y `R.ACP` queda con 5, no hay paridad de firma.
2. **`TipoOutput` 13 de `R.ACP` está roto.** Llama a `Extraer_outputs(res.pca, "AD_ACP")`, que no está definida en ningún `.R` del repositorio ni de `C:\NEVEN` (`Interno-3.R:5` y `startup.r:84` dicen que vive en el otro; ninguno la define). Se corrige en esta tarea.
3. **`TipoOutput` 0 de `R.ACP` exige datos** (calcula `princomp` antes de decidir). El contrato (5.4) pide que 0 funcione sin datos. Se corrige.
4. **El único libro que usa `J.ACP`/`P.ACP` es `F:\ordenar\Ejemplos NEVEN\ML.xlsx`** (hoja `PCA`, `A4`, `B4`, `C4`), y su rango `IRIS.x` = `IRIS!$A$2:$D$151` **no tiene encabezado**. Con D4 el primer dato se tomaría como encabezado.
5. `src/NEVEN-SIM/libreria/JULIA/J4XCL-ML-Avanzado.jl` contiene una copia de la `ACP` antigua de Julia (línea 352).

Decisiones que se piden (la recomendación va en negrita):

| Id | Pregunta | Opciones |
|---|---|---|
| Q1 | Firma común de los tres motores | **C**: 7 posiciones en R, J y P (se modifica también `R.ACP`). A: los tres con las 5 posiciones actuales de `R.ACP`; no toca R, pero contradice D3 y deja la migración al contrato para después. |
| Q2 | Qué pasa con las fórmulas antiguas | **Compatibilidad por detección** (sección 6): si la posición 2 llega como número escalar, se ejecuta la forma antigua. Alternativa: ruptura limpia y editar `ML.xlsx`. |
| Q3 | Salidas 3 y 12 en J y P | **Pendientes** (devuelven `#NEVEN! ... requiere el visor`), sin adaptar nada al visor hasta ver `graficos-visor/diseno.md` (no existe aún). |
| Q4 | Salida 13 | **Tabla larga `Seccion, Parametro, Metrica, Valor`** definida en 3.2, implementada igual en R, J y P. |
| Q5 | `Categorica` en J y P | **Aceptar la posición pero no implementar**: si hay texto, error claro. R sí convierte texto a variables ficticias. |
| Q6 | Copia en `src/NEVEN-SIM/libreria/JULIA` | **No tocar** (fuera de alcance, se anota en pendientes). |

## 1. Firma y catálogo (idénticos en los tres motores)

```
=Motor.ACP(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir)
```

| Pos. | Argumento | Uso en ACP | Defecto |
|---|---|---|---|
| 1 | `SetDatosX` | Variables numéricas, encabezado en la fila 1 | obligatorio salvo `TipoOutput = 0` |
| 2 | `SetDatosY` | Se ignora (la ACP no tiene variable dependiente). Reservado por D3 | `NULL`/`nothing`/`None` |
| 3 | `Escala` | 1 estandariza los datos antes del análisis; 0 no | 0 |
| 4 | `Categorica` | R: como en el contrato. J y P: ver Q5 | 0 |
| 5 | `Filtro` | Una columna con encabezado. 0 (o celda vacía) incluye la fila, distinto de 0 la excluye | sin filtro |
| 6 | `TipoOutput` | 0 a 14 (tabla 3.1) | 0 |
| 7 | `SetDatosPredecir` | Observaciones nuevas, solo salida 11 | sin datos |

No hay parámetro de posición 8. El número de componentes (`n_componentes` de la `ACP` antigua) no existe en `R.ACP`, así que no se agrega a ningún motor (todas las salidas usan los p componentes). Es una ampliación posible para otra tarea.

Catálogo de `TipoOutput` y texto de ayuda: son las 14 líneas de `R4XCL_INT_PROCEDIMIENTOS()$ACP` (`Interno-2.R:146-160`), copiadas literalmente en J y P. La salida 0 devuelve esa lista como una columna de 14 celdas, sin leer datos, aunque la fórmula no tenga ningún argumento.

## 2. Origen de los números de R (respuesta a la pregunta del informe B2)

R calcula `DT` (datos tras `Filtro` y `Escala`) y luego `res.pca = princomp(DT, cor = TRUE)`. Lo que hace `princomp` con `cor = TRUE`:

- **Centra con la media y divide cada columna entre la desviación estándar con divisor n** (`res.pca$scale = s_n`), no n-1.
- La matriz de correlación se obtiene de esa misma estandarización; la correlación no depende del divisor. Por eso **valores propios, cargas y correlaciones son iguales con n o con n-1**.
- Las coordenadas son `Z V` con `Z = (X - media) / s_n`. Una implementación con divisor n-1 (`prcomp`, scikit-learn, la `ACP` antigua de ML) da `Z' = Z · sqrt((n-1)/n)`, es decir coordenadas **menores** en el factor `sqrt(n/(n-1))`. Con n = 50 el factor es 1,0101: eso es el 1 % que midió el informe B2 (coordenada fila 1, PC1: 1,4907 en AD frente a 1,4757 en ML). Con n = 150 (iris) el factor es 1,0034.
- `princomp` aplica `fix_sign = TRUE` (valor por defecto desde R 3.5): se multiplica cada vector propio por -1 si su **primer elemento** es negativo (si es 0 se deja). Esto fija el signo de cargas, coordenadas y predicciones.
- La covarianza de la salida 2 es `cov(DT)` de R, con **divisor n-1**. Es la única cantidad de la ACP con n-1. Con `Escala = 1` coincide con la matriz de correlación.

Resultado: J y P deben usar divisor n al estandarizar para las coordenadas, n-1 solo en `cov` y en `Escala = 1` (`scale()` de R usa n-1), y aplicar la regla de signo.

### 2.1 Verificación hecha en esta fase (datos de iris, 150 × 4)

Calculé las salidas de R 4.6.1 con las fórmulas literales de `R4XCL-AD-ACP.R` (CSV en `ref/R_t*.csv`) y las reproduje con prototipos de `numpy` (`ref/proto.py`) y de Julia 1.12.6 con `LinearAlgebra`/`Statistics` (`ref/proto.jl`):

| Salida | Dif. máxima numpy vs R | Dif. máxima Julia vs R |
|---|---|---|
| 1, 2, 4, 5, 6, 8, 9, 11 | ≤ 1e-14 | ≤ 1e-14 |
| 7 y 10 | 1,3e-13 y 2,1e-13 | 5,8e-14 y 1,7e-13 |

Con divisor n-1 las coordenadas salen 0,99666 veces las de R, como predice la teoría. **Tolerancia de aceptación: diferencia absoluta ≤ 1e-8** (siete órdenes de magnitud sobre lo observado). Excepción documentada: si dos valores propios son iguales dentro de 1e-8, los vectores propios no son únicos y la comparación de cargas/coordenadas no es exigible; las pruebas no usan ese caso.

Nota: producción usa R 4.4.1; el R instalado con `Rscript` es 4.6.1. `princomp` y `fix_sign` no cambian entre ambas.

## 3. Definición numérica de cada salida

Notación: `X` es n × p tras `Filtro` y `Escala`; `m` = media de cada columna; `s_n` = desviación con divisor n; `R = cor(X)`; `R = V Λ V'` con valores propios `λ_1 ≥ ... ≥ λ_p` (negativos por redondeo se llevan a 0) y signo fijado como arriba; `Z = (X - m)/s_n`; `S = Z V` (n × p); `d_i = Σ_j Z_ij²`. Los nombres de variables salen de la fila 1 del rango; si una celda de encabezado está vacía se usa `V<j>`. Las columnas de componentes se rotulan `Comp.1` a `Comp.p`.

Convención de rótulos (reproduce lo que ControlR entrega hoy, `type_conversions.h:484-523`): una matriz con nombres de fila y de columna se muestra con fila de encabezado, columna de nombres y celda `""` en la esquina. Según D9 no se muestran nombres de fila que sean enteros crecientes, así que las salidas por observación (5, 6, 7, 11) llevan solo fila de encabezado. J y P devuelven explícitamente esa disposición (arreglo de 2 dimensiones con la esquina `""`); no pueden apoyarse en nombres de fila porque los motores J y P no transportan `rownames`/`colnames`.

### 3.1 Tabla de salidas

| TipoOutput | Contenido | Definición | Forma (filas × columnas) | Rótulos |
|---|---|---|---|---|
| 0 | Ayuda | 14 líneas de `Procedimientos$ACP` | 14 × 1 | ninguno |
| 1 | Correlaciones | `R` | p × p | variables en filas y columnas, esquina `""` |
| 2 | Covarianzas | `cov(X)`, divisor n-1 | p × p | igual que 1 |
| 3 | Gráfico de correlaciones | pendiente (sección 5) | | |
| 4 | Componentes principales | filas 1..p: `V`; fila p+1: `λ`, rotulada `SIGMA_2` | (p+1) × p | variables + `SIGMA_2` en filas; `Comp.k` en columnas |
| 5 | Coordenadas de individuos | `S` (divisor n) | n × p | solo encabezado `Comp.k` |
| 6 | COS² de individuos | `S_ik² / d_i` (cada fila suma 1) | n × p | solo encabezado `Comp.k` |
| 7 | Contribución de individuos | `100 · S_ik² / (n · λ_k)` (cada columna suma 100) | n × p | solo encabezado `Comp.k` |
| 8 | Aporte a la varianza | columnas `Valores Propios` = `λ`, `Aporte a la Varianza` = `λ/Σλ`, `Aporte Acumulado` = suma acumulada | p × 3 | `Comp.k` en filas; los tres nombres en columnas |
| 9 | COS² de variables | `(V_jk · sqrt(λ_k))²` | p × p | variables en filas, `Comp.k` en columnas |
| 10 | Contribución de variables | `100 · c_jk / Σ_j c_jk` con `c_jk` = salida 9 (equivale a `100 V_jk²`) | p × p | igual que 9 |
| 11 | Predicción fuera de muestra | sin datos nuevos: igual que 5. Con datos nuevos `N` (m × p): `((N - m) / s_n) V`, con `m` y `s_n` del ajuste con `Escala = 0` | m × p | encabezado `R4XCL_PrediccionFueraDeMuestra.Comp.k` |
| 12 | Biplot | pendiente (sección 5) | | |
| 13 | Tabla completa | ver 3.2 | variable | encabezado `Seccion, Parametro, Metrica, Valor` |
| 14 | Informe visual | HTML del Viewer (3.3) | 1 celda | |

Detalles que fijan los mismos números en los tres motores:

- **Salida 11, "sin datos nuevos"**: `SetDatosPredecir` omitido, o con menos de 2 filas (solo encabezado). Las columnas de los datos nuevos se emparejan por posición, no por nombre; deben ser p. La fila 1 es encabezado y se descarta (D4). `Filtro` no se aplica a los datos nuevos. Con `Escala = 1` el ajuste de predicción se hace con los datos sin escalar (como hace R); el resultado numérico es el mismo.
- **`Escala`** solo cambia las salidas 2 (con `Escala = 1` sale la correlación) y 13 (secciones `Centro` y `Escala`). El resto coincide dentro de 1e-14, como midió B2.
- **Salida 7** exige coordenadas con divisor n; con n-1 las columnas no sumarían 100.
- R devuelve las salidas 6, 7 y 11 con nombres de fila "1".."n" que D9 oculta; en J y P no se generan.

### 3.2 Salida 13: tabla completa (hoy rota en R)

Tabla larga con cuatro columnas, sección por sección (`Valor` numérico):

| Seccion | Parametro | Metrica | Valor |
|---|---|---|---|
| `Resumen` | `Observaciones` | `n` | n |
| `Resumen` | `Variables` | `p` | p |
| `ValoresPropios` | `Comp.k` | `ValorPropio`, `Varianza`, `Acumulado` | λ_k; λ_k/Σλ; acumulado (tres filas por componente) |
| `Cargas` | nombre de variable | `Comp.k` | `V_jk` (una fila por variable y componente) |
| `Centro` | nombre de variable | `Media` | `m_j` |
| `Escala` | nombre de variable | `DesvEstandar_n` | `s_n,j` |

R la construye en `R4XCL-AD-ACP.R` con un ayudante local (`.acp_tabla_completa`), sin `Extraer_outputs`. Orden: las secciones en el orden de la tabla; dentro de cada una, por componente y luego por variable.

### 3.3 Salida 14: informe visual

Reutiliza el helper existente de cada motor: R `.ml_html_report` (`R4XCL-RG-ML-Avanzado.R:1`), Julia `_ml_html_report` (`J4XCL-ML-Avanzado.jl:4`) y, en Python, el HTML que hoy está dentro de `ml_regression.ACP`, que se mueve sin cambios a `_acp_html_report` en `ad_acp.py`. Los tres escriben `C:/NEVEN/workspace/ml-report.html` y devuelven la ruta (así lo hace R en la línea 61-63). Contenido igual al de R: métricas `Componentes` = p, `VarPC1` = `round(λ_1/Σλ · 100, 2)`, `N`, `Variables`; barras `PC<k>` = `round(λ_k/Σλ, 4)` de **todos** los componentes; parámetros `Algoritmo = "ACP / PCA"`, `Componentes = p`, `Plataforma` = `"R / princomp"`, `"Julia / LinearAlgebra"` o `"Python / numpy"`. Esa salida se rediseñará cuando exista el visor nuevo (D11); aquí solo se alinea.

## 4. Bibliotecas

**Julia (decisión: `LinearAlgebra` + `Statistics`, biblioteca estándar).** `eigen(Symmetric(R))`, `mean`, `std(corrected=false)`, `cor`, `cov`. Ambas están en `sysimage_init.jl` (líneas 7-8) y `J4XCL-ML-Avanzado.jl` ya hace `using Statistics, Random, LinearAlgebra`. Los `.jl` de `functions` se leen al arrancar (`ReadScriptFile`), no se compilan dentro de `neven_julia.dll`. **No se reconstruye la sysimage** (INV-CJ-01/02 no se tocan) y no se agrega ningún paquete. Descartado `MultivariateStats`: no está en la sysimage ni en el entorno de NEVEN, obligaría a `Pkg.add` en cada instalación (o a reconstruir ~1 GB para evitar el arranque lento), y su `PCA` centra con n-1 y no aplica `fix_sign`, así que habría que reescribir el cálculo de todos modos para igualar a R.

**Python (decisión: solo `numpy`).** `numpy.linalg.eigh`, `mean`, `std(ddof=0)`, `corrcoef`, `cov`. `ml_regression.py` ya importa `numpy` en la línea 14 y la ACP actual hace `import sklearn` dentro de la función. Descartado `scikit-learn`: su `PCA` usa SVD con divisor n-1 y su propia regla de signo (`svd_flip`), distinta de la de R; igualar a R obligaría a post-procesar todo el resultado. Quitar `sklearn` de la ACP elimina una dependencia que fallaba si no estaba instalada. En la máquina de desarrollo hay `numpy 2.5.4`; la versión del Python embebido (`python3.dll`, Stable ABI) se confirma al desplegar.

## 5. Gráficos (3 y 12) y visor

`graficos-visor/diseno.md` no existe todavía, así que no se puede acordar la interfaz. Decisión:

- **J y P**: las salidas 3 y 12 devuelven `#NEVEN! J.ACP: la salida 3 (gráfico de correlaciones) requiere el visor de NEVEN, aún no disponible`. No se replica `BERT.graphics.device` ni se escribe PNG (D11).
- Se separa el cálculo de los datos del gráfico en dos funciones puras con prueba (`_acp_datos_biplot`: coordenadas de los dos primeros componentes, cargas escaladas, % de varianza; `_acp_datos_correlaciones`: la matriz `R`). Cuando el helper del visor exista, cablear 3 y 12 es agregar una llamada. No se inventa aquí una interfaz que `graficos-visor` está diseñando.
- **R**: sin cambio en 3 y 12 (siguen con `BERT.graphics.device`) hasta que `graficos-visor` los migre. La paridad numérica de 3 y 12 no aplica (no devuelven números). La paridad de catálogo queda completa en la ayuda (0 las lista) pero sin cálculo en J y P: es un incumplimiento temporal declarado de D10.
- Seguimiento: tarea corta posterior, "cablear 3 y 12 de J/P al visor", cuando `graficos-visor` termine.

## 6. Compatibilidad y migración

**Libros afectados.** Revisé 338 libros `.xlsx/.xlsm` (repositorio, `C:\NEVEN`, `F:\ordenar`; solo lectura, lectura directa del XML de las hojas). Solo uno usa estas funciones:

| Libro | Hoja | Celdas | Fórmula |
|---|---|---|---|
| `F:\ordenar\Ejemplos NEVEN\ML.xlsx` | `PCA` | `A4:A10`, `B4:B10`, `C4:C10` (matrices CSE) | `=_xll.P.ACP(IRIS.x,$B$2,$B$1)`, `=_xll.J.ACP(...)`, `=_xll.R.ACP(...)`; `IRIS.x = IRIS!$A$2:$D$151` (sin encabezado), `B1 = 0`, `B2 = 4` |

La columna R de ese libro ya cambió de significado con B2 (`R.ACP` pasó a ser `AD_ACP.C`: allí el 4 se lee como `Escala`). Ningún otro libro, `.md` de uso ni prueba referencia `J.ACP`/`P.ACP`. El texto de `ml_regression.py:8` (`=P.PCA(datos, n_componentes)`) es un comentario obsoleto. También citan `ACP` solo para R: `functions_catalog.json:362` (`"languages": ["r"]`), docs y `aliases.json` (alias `PCA` y `AD_ACP.C`, que son solo de R).

**Los nombres actuales no pueden convivir con la firma nueva**: el nombre `J.ACP` tiene una sola firma de Excel. Se propone (Q2):

1. **Compatibilidad por detección de la forma antigua, solo en `ACP`.** En la nueva firma la posición 2 es `SetDatosY`, que nunca puede ser un número escalar para la ACP (se ignora). Si llega un número ahí, la llamada es antigua y se enruta a la implementación anterior sin cambios, movida a `_acp_legado`:
   - J y P: `(datos, n_componentes, TipoOutput)` sin encabezado, salidas 0 a 5 con su significado actual.
   - R: `(SetDatosX, Escala, Filtro, TipoOutput, SetDatosPredecir)`; se reasignan `Escala←pos 2`, `Filtro←pos 3`, `TipoOutput←pos 4`, `SetDatosPredecir←pos 5` (8 líneas al inicio de `R.ACP`). Con esto `R4XL-ACP.xlsx` y `=R.AD_ACP.C(...)` siguen funcionando.
   - Un rango en la posición 2 o una celda omitida significan forma nueva. La detección no depende de contar argumentos.
   - Criterio de retiro: cuando `ML.xlsx` y `R4XL-ACP.xlsx` estén migrados, borrar los tres `_acp_legado` y la detección en una tarea aparte (D10: "mismo nombre = misma firma" se cumple en la práctica para llamadas nuevas; la ruta antigua es transitoria y está declarada).
2. **Migración de `ML.xlsx`** (la hace el autor; yo no escribo en `F:\ordenar`): borrar las tres matrices `A4:A10`, `B4:B10`, `C4:C10`, cambiar `IRIS.x` por un rango con encabezado (por ejemplo `IRIS!$A$1:$D$151`) y escribir `=P.ACP(IRIS!$A$1:$D$151,,,,,$B$1)`, `=J.ACP(...)`, `=R.ACP(...)` (matrices dinámicas, D8). `B2` (número de componentes) deja de usarse. Si no se migra, las columnas P y J seguirían funcionando por la ruta antigua, pero **sin encabezado en el rango**; la columna R ya está rota por B2 y se corrige con la fórmula nueva.
3. Alternativa descartada: cambiar el nombre de la antigua (`J.ACPResumen`, `J.ACP_v1`). Rompe el libro a la vez y repite el nombre que B2 rechazó por incoherente.

Documentación a actualizar: `CONTRATO_FUNCIONES.md` (ACP como función modelo, sección de ayudantes J/P), `Diccionario_Funciones.md`, `functions_catalog.json` (`languages` y firma), comentario de `ml_regression.py:8`. El catálogo de TaskPane/RAG no se modifica salvo esos.

## 7. Argumentos omitidos en Julia y Python (reutilizable)

Estado actual (medido en `argumentos-directos.md`): un hueco intermedio llega como `nothing` (Julia) o `None` (Python) y `Int(nothing)`/`int(None)` revientan; las celdas vacías referenciadas también llegan así. La Fase 2 (C++) los hará tomar el valor por defecto. Mientras tanto, y sin esperar a C++, se crea una capa común que cualquier función J/P puede usar. La ACP es su primer usuario.

Dos archivos nuevos, con ayudantes de nombre que empieza por `_` (no se publican como funciones de Excel):

- `src/libreria/JULIA/J4XCL-0-Contrato.jl` y `src/libreria/PYTHON/neven_contrato.py`. Nombres iguales en ambos: `_def(x, d)` (devuelve `d` si `x` es `nothing`/`Missing`/`None`), `_entero(x, d, nombre; minimo, maximo)`, `_matriz_con_encabezado(rango, nombre_arg)`, `_mascara_filtro(filtro, n)`, `_err(motor, proc, mensaje)`, `_ejecutar(motor, proc, f)`.
- `_ejecutar` envuelve el cuerpo de la función: un error de entrada (tipo `_NevenError` en Julia, `NevenError` en Python) se devuelve como texto `#NEVEN! <Motor>.<Proc>: <mensaje>` (una línea, máximo 300 caracteres, D5). Cualquier otra excepción se devuelve como `#NEVEN! <Motor>.<Proc>: error interno: <primera línea>` y además se escribe completa en `stderr` (nivel de log de ControlJulia/ControlPython). Así el mensaje real deja de perderse (`julia exception`, `#VALUE!`).
- El orden de carga entre archivos no importa: los ayudantes se resuelven al ejecutar la función, no al definirla. La ACP no usa más estado global que esos ayudantes.
- La capa sigue siendo válida cuando la Fase 2 haga que el hueco tome el defecto; entonces `_def` queda inofensivo.

## 8. Cambios por archivo

Todo bajo `src/` del worktree `.worktrees/acp-paridad`. Cada archivo vive en una sola ubicación (F1-3).

| Archivo | Cambio |
|---|---|
| `libreria/JULIA/J4XCL-0-Contrato.jl` (nuevo) | Ayudantes de la sección 7. |
| `libreria/JULIA/J4XCL-AD-ACP.jl` (nuevo) | `ACP` con las 7 posiciones, ayudantes `_acp_*`, `_acp_legado` (el código actual movido). |
| `libreria/JULIA/J4XCL-ML-Avanzado.jl` | Se quita la `ACP` (líneas 347-407). `_ml_html_report` se conserva (lo usan otras funciones). |
| `libreria/PYTHON/neven_contrato.py` (nuevo) | Ayudantes de la sección 7. |
| `libreria/PYTHON/ad_acp.py` (nuevo) | `ACP`, ayudantes `_acp_*`, `_acp_html_report`, `_acp_legado`, `register_function("ACP", ...)` con la ayuda de cada argumento en ≤ 255 caracteres (CF-13). |
| `libreria/PYTHON/ml_regression.py` | Se quita `ACP` (líneas 143-261) y su `register_function` (368-372); se corrige el comentario de la línea 8. |
| `libreria/R/R4XCL-AD-ACP.R` | Firma de 7 posiciones; ayuda (0) antes de leer datos; error `TipoOutput N no existe` en lugar de dejar `OutPut` sin definir; salida 13 con `.acp_tabla_completa`; detección de forma antigua; atributo `description` actualizado (≤ 255). Los argumentos `SetDatosY` se ignoran y `Categorica` se pasa a `R4XCL_INT_DATOS`. Sin cambios en 3, 12, 14 y 99. |
| `tests/` (nuevos) | `acp_golden.R` (genera los CSV de referencia), `data/acp/*.csv`, `test_acp_paridad.jl`, `test_acp_paridad.py`, `test_acp_paridad.R`. |
| `scripts/neven_lint.py` | Sin cambios previstos; se ejecuta con `--enforce` para comprobar que `ACP` pasa CF-03/04/13. |
| `docs/CONTRATO_FUNCIONES.md`, `docs/Contexto/Diccionario_Funciones.md`, `ControlPython/startup/functions_catalog.json` | Sección 6. |

No se modifica C++ (ControlR/ControlJulia/ControlPython), la sysimage ni `neven-languages.json`.

## 9. Validación de entradas

`TipoOutput`, `Escala` y `Categorica` llegan como `Float64`/`Int` desde Excel (5 llega como 5.0).

| Entrada | Obligatoria | Tipo y límites | Si falla |
|---|---|---|---|
| `SetDatosX` | sí, salvo `TipoOutput = 0` | arreglo 2D (o 1D si es una columna), al menos 2 filas (encabezado + 1 dato); si no es arreglo o está vacío, error. Fila 1 = encabezado. Todas las celdas de datos numéricas y finitas; la fila 1 no puede ser toda numérica (señal de rango sin encabezado) | `#NEVEN! J.ACP: SetDatosX debe incluir el encabezado en la primera fila (D4)`, o `... fila r, variable 'X': valor no numérico` |
| `SetDatosY` | no | si es un número escalar se activa la forma antigua (sección 6); en otro caso se ignora | |
| `Escala` | no | 0 o 1; `nothing` → 0 | `Escala debe ser 0 o 1` |
| `Categorica` | no | 0, 1 o 2; `nothing` → 0. En J y P cualquier texto en los datos produce error | `Categorica aún no está disponible en J.ACP; use solo columnas numéricas` |
| `Filtro` | no | una columna con encabezado: n+1 celdas. Celda vacía, no numérica o `NaN` cuenta como 0 (incluir), igual que R. Largo distinto de n+1 → error (R lo ignora en silencio: defecto conocido de `R4XCL_INT_FILTRAR`, a registrar aparte) | `Filtro debe tener la misma cantidad de filas que SetDatosX (con encabezado)` |
| `TipoOutput` | no | entero 0 a 14; `nothing` → 0; 99 no existe en J ni en P | `TipoOutput 17 no existe; use 0 para ver las salidas` |
| `SetDatosPredecir` | solo salida 11 | con encabezado; mismo número de columnas que `SetDatosX`; numérico y finito | `SetDatosPredecir debe tener las mismas columnas que SetDatosX` |
| Datos tras `Filtro` | | n ≥ 2 y n ≥ p; ninguna variable constante | `quedan n filas y p variables: se necesitan al menos tantas filas como variables`, `la variable 'X' es constante` |

## 10. Manejo de errores por operación

Todos los errores de entrada son recuperables: la función devuelve el texto en la celda y no se escribe en el log (el usuario ya lo ve). Los fallos internos se escriben en `stderr`.

| Operación | Condición | Tipo | Qué recibe el usuario | Log |
|---|---|---|---|---|
| Lectura de argumentos | huecos (`nothing`/`None`) | recuperable | valor por defecto | no |
| Lectura de `SetDatosX`, `Filtro`, `SetDatosPredecir` | forma, tipo, encabezado, texto, largo (sección 9) | recuperable | `#NEVEN! <M>.ACP: <mensaje>` | no |
| Ajuste | `n < p`, variable constante, `NaN` | recuperable | `#NEVEN! ...` | no |
| Descomposición propia | `LAPACKException` / `LinAlgError` | fatal para la llamada | `#NEVEN! <M>.ACP: fallo numérico en la descomposición propia` | `stderr`, completo |
| `TipoOutput` fuera de 0..14 | | recuperable | `TipoOutput N no existe; use 0 ...` | no |
| Salidas 3 y 12 en J/P | pendientes | recuperable | mensaje de la sección 5 | no |
| Salida 14 | no se puede escribir `C:/NEVEN/workspace/ml-report.html` | fatal para la llamada | `#NEVEN! <M>.ACP: no se pudo escribir el informe en <ruta>` | `stderr`, con la excepción |
| Cualquier otra excepción | bug | fatal para la llamada | `#NEVEN! <M>.ACP: error interno: <1.ª línea>` | `stderr`, traza completa |

R mantiene su mecanismo (D5 ya implementado en ControlR: `stop("mensaje")` produce `#NEVEN! R.ACP: ...`).

## 11. Invariantes y dueño de cada una

| Invariante | Dónde se impone | Por qué ahí |
|---|---|---|
| La fila 1 de todo rango es encabezado y se descarta una sola vez | `_matriz_con_encabezado` | un solo punto; las funciones de cálculo reciben matrices ya numéricas |
| `Filtro`: 0 incluye, distinto de 0 excluye; la máscara no incluye el encabezado | `_mascara_filtro` | es la regla corregida en `e3447f2`; no debe reimplementarse por función |
| Coordenadas con divisor n, covarianza con n-1, signo de `fix_sign` | `_acp_ajustar` (devuelve `m`, `s_n`, `λ`, `V`, `S`) | todas las salidas leen del mismo ajuste, así no divergen entre sí |
| Disposición con rótulos y esquina `""`, sin números de fila | `_acp_tabla` | los motores J/P no transportan `rownames`; se centraliza para que las 9 salidas con rótulos sean iguales |
| Formato de error D5 y máximo de 300 caracteres | `_ejecutar` / `_err` | evita mensajes distintos por función |
| Misma matemática en los tres motores | pruebas de paridad contra los CSV de R (sección 12) | es lo que D10 exige y lo único que lo comprueba |

## 12. Pruebas

Sin Excel, R, Julia ni Python embebidos de producción; con los intérpretes de la máquina.

- **Referencia**: `acp_golden.R` ejecuta las fórmulas de `AD_ACP.C` sobre `iris[,1:4]` (150 × 4) y sobre los datos de `acp_compare.R` (50 × 4, escalas 0,1 a 100, el caso del 1 %) y escribe un CSV por salida (1, 2, 4 a 11 y 13). Se versionan en `tests/data/acp/`.
- **Unitarias (Julia y Python)**: cada salida contra el CSV con tolerancia 1e-8; con `Escala = 1`; con `Filtro` (comparar con `princomp` sobre las filas incluidas); salida 11 con y sin datos nuevos; cada fila de la tabla de validación (sección 9) produce el texto esperado; `TipoOutput = 0` sin datos; `_acp_datos_biplot` y `_acp_datos_correlaciones`; `_def`/`_entero` con `nothing`/`None`; propiedades: filas del COS² suman 1, columnas de la contribución suman 100.
- **R**: `test_acp_paridad.R` carga `Interno-1/2/3.R` y `R4XCL-AD-ACP.R`; comprueba la firma de 7 posiciones, la detección de la forma antigua (reproduce los resultados de `R4XL-ACP.xlsx`), `TipoOutput 0` sin datos, 13 y el error por `TipoOutput` inexistente.
- **Compatibilidad**: la forma antigua de J y P reproduce los resultados de antes de la migración (se fija el resultado de la función movida con un caso).
- **De integración (pendiente de despliegue, manual en Excel)**: `=J.ACP(IRIS!A1:D151,,,,,k)` y `=P.ACP(...)` para k = 0 a 14 comparadas celda a celda con `=R.ACP(...)`; confirma que `Matrix{Any}` mixta (texto y números) y las listas mixtas de Python llegan bien a Excel. Esto último no está comprobado con `JlValueToVariable`/`PyObjectToVariable` más que por lectura del código; si falla, el único cambio sería convertir los rótulos a una columna aparte en J/P.
- `ctest` y el lint (`neven_lint.py --enforce`) deben seguir en verde.

## 13. Fuera de alcance y pendientes

- Cablear las salidas 3 y 12 al visor (depende de `graficos-visor`).
- `Categorica` en J y P (variables ficticias); número de componentes como parámetro.
- Alias `PCA` y `AD_ACP.C` en J y P (los aliases son solo de R hoy).
- Que `R4XCL_INT_FILTRAR` rechace un `Filtro` de largo incorrecto en lugar de ignorarlo.
- Que `R4XCL_INT_DATOS` avise cuando la primera fila es toda numérica (R la descarta sin avisar).
- Copia obsoleta de la `ACP` en `src/NEVEN-SIM/libreria/JULIA/J4XCL-ML-Avanzado.jl` (Q6).
- Despliegue a `C:\NEVEN\functions` y reinicio de Excel: lo prepara el paso siguiente; esta tarea no copia nada a producción ni toca `CHAT.md`.
- Paridad de las demás funciones: ACP es el modelo; los ayudantes de la sección 7 son lo reutilizable.

## 14. Resumen de la sysimage

**No hay que reconstruir `neven_julia.dll`**. Solo se agregan archivos `.jl`/`.py`/`.R` que se leen al iniciar los motores; las únicas bibliotecas de Julia son `LinearAlgebra` y `Statistics`, ya precompiladas en la sysimage.

## 15. Aprobación del autor (02-12-2026)

Aprobado sin enmiendas: Q1 C (7 posiciones en R, J y P), Q2 compatibilidad por detección, Q3 salidas 3 y 12 pendientes del visor en J y P, Q4 tabla larga en la salida 13, Q5 `Categorica` aceptada con error claro en J y P, Q6 `NEVEN-SIM` no se toca.

Coordinación con `graficos-visor`: ese workflow modifica en `R4XCL-AD-ACP.R` solo las ramas de `TipoOutput` 3, 12 y 99 y elimina `BERT.graphics.device`. Esta tarea no toca esas tres ramas en R. Antes del merge se rebasa sobre master y los conflictos se resuelven conservando ambos cambios.