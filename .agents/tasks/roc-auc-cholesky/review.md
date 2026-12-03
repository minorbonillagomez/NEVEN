# ROC/AUC en R y factorizacion de Cholesky en R, Julia y Python

Agrega `MR_ROC` (curva ROC, AUC, Gini, Youden) y `MM_Cholesky`, `JM_Cholesky`, `PM_Cholesky` como funciones nuevas con sidecars, aliases y tests por lenguaje, sin tocar `MR_Binario.C`, `MM_Algebra.C`, el paper ni `neven_http_server.py`. El diff cumple las decisiones 1 a 7 del plan: nombres, entradas, salidas, errores explicitos sin simetrizar, ROC solo en R, familia `MT` documentada. Los resultados registrados en el commit son 40/40 en R, 12/12 en Julia y 20 pasados en Python.

Watch for: (1) la regresion completa de Python no se pudo cerrar, porque el runner se cuelga con Excel abierto; la evidencia es por archivo y el diff no toca codigo existente de Python (confirmed). (2) El calculo de la curva ROC es O(n x umbrales) (likely). (3) `Cholesky` solo resuelve como alias hacia la version R; JM/PM se invocan por nombre (confirmed, decision del plan).

**Verdict**: APPROVED

## High-level view

ROC y AUC viven en un archivo R nuevo. El AUC sale de rangos Mann-Whitney, la curva agrupa empates en un solo punto y las entradas invalidas devuelven `R4XCL_Error` en vez de resultados parciales. `MR_Binario.C` queda intacto.

Cholesky tiene tres implementaciones independientes. R usa `chol()`, Julia usa `cholesky(Symmetric(A))` y Python usa Banachiewicz sin numpy. Las tres validan cuadrada, NaN y simetria con tolerancia relativa 1e-8, y reportan no definida positiva como error. R devuelve encabezados `R4XCL_C*`; Julia y Python devuelven matrices sin encabezado, como fija la decision 4.

La integracion usa cuatro sidecars nuevos, cinco entradas en `.neven_aliases` y `aliases.json`, y la fila `MT` en `SIDECAR_FORMAT.md`. Los `.R` nuevos y `R4XCL-0-NevenX.R` son ASCII puro, sin BOM y con llaves balanceadas (14/14, 12/12, 49/49; verificado por lectura de bytes).

<details>
<summary>Issues (3)</summary>

1. **Curva ROC cuadratica** (likely) — `TP`/`FP` se calculan con `vapply` sobre cada umbral unico, O(n x u). Con decenas de miles de scores distintos sera lento. Reemplazar por `order()` + `cumsum` como describe el plan (item 1g); no bloquea.
2. **Filtro con largo distinto se ignora en silencio** (confirmed) — en `MR_ROC`, si `Filtro` no iguala el largo de Y tras recortar, no se aplica y no se avisa. Devolver `R4XCL_Error` o reportarlo en TipoOutput=9.
3. **Regresion Python parcial** (confirmed) — `scripts/run_python_tests.py` completo no termina con Excel abierto. Repetir con Excel cerrado antes del despliegue para confirmar que no hay fallos fuera de `python_baseline_failures.txt`.

</details>

<details>
<summary>Details</summary>

## Cobertura de las decisiones del plan

Las firmas, las salidas y los nombres de sidecar coinciden con el plan. `RG_ROC.json` declara a0, a1 y a4 con `tipo_outputs` 0,1,2,3,4,9. Los tres sidecars `MT_Cholesky_*` declaran salidas 0 a 4, y los de Julia y Python describen en `description` que la matriz va sin encabezado y TipoOutput al final. `aliases.json` agrega los cinco alias en `alias_to_function` y solo `MR_ROC` y `MM_Cholesky` en `function_to_aliases`, que es lo que pide el plan para no mostrar en el Tab Ayuda un alias que no funciona en Julia o Python. No hay cambios en `src/startup`, `MR_Binario.C`, `MM_Algebra.C`, el paper ni `CHAT.md`; nada se copia a `C:\NEVEN` (el paquete de despliegue vive fuera del repo).

## Curva ROC cuadratica en MR_ROC

El AUC usa rangos y es lineal-logaritmico. La curva, en cambio, calcula `TP` y `FP` con un `vapply` por umbral que recorre todo el vector (`sum(s >= u & y == 1)`). El plan pedia agrupar con `cumsum`. Los resultados son correctos y los empates producen un solo punto, pero el costo crece como n por el numero de scores distintos, y TipoOutput=2 y 3 pagan ese costo aunque solo necesiten el AUC. Calcular la curva solo cuando TipoOutput es 1 o 4 es una mejora barata.

## Filtro silencioso en MR_ROC

Si `Filtro` es un `data.frame` cuyo largo (sin encabezado) es menor que el de Y, el bloque no hace nada y no lo dice. Un usuario que selecciona un rango de filtro corto obtiene un AUC sobre todos los datos sin ninguna senal. TipoOutput=9 informa NA descartados pero no el filtro.

## Cobertura de pruebas

R cubre AUC de referencia 0.75, separacion perfecta, empates, encabezado, Youden, AUC contra doble bucle con 200 observaciones, Y no binaria, solo positivos, NA, ademas de L contra `chol()` y los errores de Cholesky. Incluye el dispatcher con alias `AUC`, `CurvaROC` y `cholesky`; el commit registra 0 omitidos. Julia verifica L, U, L*L' y los errores. Python compara con `numpy.linalg.cholesky`. `test_sidecars_roc_cholesky.py` valida unicidad de id, basename, id 0 en `tipo_outputs` y aliases.

Not tested: Cholesky de R, Julia y Python con matrices grandes o mal condicionadas; la carga real de `neven_linalg_functions.py` por ControlPython y de `JM_Cholesky` por ControlJulia (necesita Excel); `Filtro` en `MR_ROC` con largo distinto.

## Regresion de Python

El commit declara que 6_1, 7_5 y 7_6 se cuelgan por el pipe de produccion con Excel abierto, y que 6_5 (4 fallos) y 4_4 (9 fallos) dan resultados identicos a la base `c29b351`. El diff no modifica ningun archivo Python existente, asi que el riesgo de regresion es bajo. El criterio "sin fallos nuevos fuera de la linea base" queda respaldado por evidencia indirecta y no por una corrida completa.

</details>

<details>
<summary>File map</summary>

Sidecars `RG_ROC.json`, `MT_Cholesky_{R,Julia,Python}.json` nuevos. `aliases.json` y `R4XCL-0-NevenX.R` con 5 aliases. `SIDECAR_FORMAT.md` con la fila `MT`. `R4XCL-RG-ROC.R` y `R4XCL-MT-Cholesky.R` nuevos. `J4XCL-MT-Matematicas.jl` con `JM_Cholesky` agregado entre `JM_Algebra` y `JM_Calculo`. `neven_linalg_functions.py` nuevo. Tests: `test_mr_roc_cholesky.R`, `test_jm_cholesky.jl`, `test_pm_cholesky.py`, `test_sidecars_roc_cholesky.py`. Diff completo: `git diff master...HEAD` en el worktree.

</details>