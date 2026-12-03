# Propuesta: ROC/AUC (R) y Cholesky (R, Julia, Python)

Rutas relativas a `F:\ANTIGRAVITY\2026\NEVEN\.worktrees\roc-auc-cholesky\src` (el repo usa `src/`; la tabla "Copia al repositorio" de las reglas esta desfasada).

## Hallazgos que cambian el alcance

1. **Cholesky ya existe en R sin nombre propio.** `MM_Algebra.C` (`libreria/R/R4XCL-MT-AlgebraLineal.R`, TipoOutput=1) hace `chol(DT)`. Devuelve la triangular SUPERIOR (R'R = A). No tiene sidecar ni alias. Una matriz no definida positiva da el error crudo de `chol()`.
   - Julia: `JM_Algebra` (12 salidas: LU, QR, SVD...) NO tiene Cholesky.
   - Python: no hay algebra lineal.
   - ROC/AUC no existe en ningun .R/.jl/.py (solo menciones en scripts RAG/ontologia).
2. **`_function_aliases` ya no existe** en `startup/neven_http_server.py`. El servidor lee `Install/functions/aliases.json` (lineas ~4291-4342, clave `function_to_aliases`). Los aliases se tocan en:
   - `.neven_aliases` en `libreria/R/R4XCL-0-NevenX.R` (linea 205).
   - `Install/functions/aliases.json`: `alias_to_function` y `function_to_aliases`.
3. **Julia y Python no tienen tabla de aliases.** `nevenx_dispatch` en `startup/startup.jl` y `startup/startup.py` busca por nombre exacto, con argumentos posicionales. Un alias solo funciona en `NevenX.R`.
4. **Rutas reales:** R en `libreria/R/`, sidecars en `Install/functions/`, Julia en `libreria/JULIA/`, Python en `libreria/PYTHON/`, tests en `tests/` (testthat `.R`, pytest `.py`).
5. **`JM_Algebra` esta definida dos veces** (`libreria/JULIA/functions.jl` y `J4XCL-MT-Matematicas.jl`) y el AutoLoader carga todos los `.jl`. La funcion Julia nueva va en UN solo archivo.
6. **Entorno:** Rscript 4.6.1 (`C:\Program Files\R\R-4.6.1\bin`) con testthat y jsonlite; pROC NO instalado. Julia 1.12.6, Python 3.12.10, numpy 2.5.4, pytest 8.4.2. No hay runner de tests Julia en el repo.

## Propuesta ROC/AUC (solo R)

| Punto | Propuesta | Evidencia |
|---|---|---|
| Funcion | `MR_ROC` en `libreria/R/R4XCL-RG-ROC.R` | Patron `MR_2SLS` (`R4XCL-RG-2SLS.R`), `MR_Binario.C` |
| Aliases | `ROC`, `AUC`, `CurvaROC` (sin distincion de mayusculas) | `.neven_aliases` no tiene colision |
| Entrada | a0 `SetDatosY` = etiquetas reales 0/1; a1 `SetDatosX` = probabilidad/score predicho (una columna cada uno, con encabezado); a4 `Filtro` opcional | `MR_Binario.C` TipoOutput=2 produce las probabilidades; INV-LR-01 (primera fila = header) |
| Salidas | 0 ayuda; 1 tabla curva (`R4XCL_Umbral`, `R4XCL_FPR`, `R4XCL_TPR`); 2 AUC escalar; 3 resumen (AUC, Gini=2*AUC-1, N, positivos, negativos); 4 umbral de Youden; 9 info de ejecucion | INV-LR-03 (data.frame con prefijo `R4XCL_`), INV-SJ-03 (id 0 obligatorio) |
| Calculo | R base. AUC por rangos (Mann-Whitney, empates = 0.5). Sin `library()` top-level | pROC no instalado; INV-LR-02 |
| Errores | `data.frame(R4XCL_Error = "MR_ROC: ...")`: Y no binaria, score no numerico, largos distintos, sin positivos o sin negativos tras quitar NA. Filas NA se eliminan y se informa el conteo en TipoOutput=9 | patron `MR_2SLS` |
| Grafico | No incrustado; la tabla TipoOutput=1 se grafica con un grafico nativo de Excel | `AD_ACP.C` tiene TipoOutput=99 incrustado, pero agrega superficie |
| Sidecar | `Install/functions/RG_ROC.json`: id `RG_ROC`, family `RG`, `function_name_xll` `MR_ROC`, file `R4XCL-RG-ROC.R`, `nevenx_positions` a0/a1/a4, tipo_outputs con id 0 | `RG_2SLS.json`, `docs/SIDECAR_FORMAT.md` |
| Julia/Python | NO | Solo se pidio R |

## Propuesta Cholesky

| | R | Julia | Python |
|---|---|---|---|
| Nombre | `MM_Cholesky` | `JM_Cholesky` | `PM_Cholesky` |
| Archivo | `libreria/R/R4XCL-MT-Cholesky.R` | `libreria/JULIA/J4XCL-MT-Matematicas.jl` (solo ahi) | `libreria/PYTHON/neven_linalg_functions.py` (nuevo) |
| Llamada | `=NevenX.R("Cholesky",,A1:C4,1)` | `=NevenX.J("JM_Cholesky",A1:C3,1)` | `=NevenX.P("PM_Cholesky",A1:C3,1)` |
| Matriz | con encabezado (como `MM_Algebra.C`) | sin encabezado (como `JM_Algebra`) | sin encabezado |
| Calculo | `t(chol(A))` | `cholesky(Symmetric(A)).L` | Python puro (Cholesky-Banachiewicz), sin numpy |

- Prefijos `MM_`/`JM_` siguen `MM_Algebra.C`/`JM_Algebra`; `PM_` es convencion nueva (Python hoy no usa prefijos: `ai_call`, `quarto_render`). Nombres distintos porque `aliases.json` usa `function_name_xll` como clave unica.
- Aliases: `Cholesky`, `Choleski` -> `MM_Cholesky` (solo `NevenX.R`). En `aliases.json` tambien se registran los de `JM_`/`PM_` para el Tab Ayuda.
- Salidas, iguales en los 3 lenguajes: 0 ayuda; 1 L (triangular inferior); 2 U = L' (equivale a `chol()` de R); 3 L*L' (verificacion); 4 max|A - L*L'|.
- Convencion: L inferior (Julia `.L`, numpy y el paper usan L).
- Errores: no simetrica (tolerancia relativa 1e-8), no cuadrada o no definida positiva. R devuelve `R4XCL_Error`; Julia y Python devuelven `"Error: ..."` (como `JM_Algebra`). Sin correccion silenciosa (ni simetrizar ni ridge).
- Sidecars: `MT_Cholesky_R.json`, `MT_Cholesky_Julia.json`, `MT_Cholesky_Python.json`.
- `MM_Algebra.C` no se modifica (su TipoOutput=1 sigue como esta).

## Tests y valores de referencia

- AUC: y=(0,0,1,1), score=(0.1,0.4,0.35,0.8) -> **0.75**.
- Cholesky: A=[[4,12,-16],[12,37,-43],[-16,-43,98]] -> **L=[[2,0,0],[6,1,0],[-8,5,3]]**.
- R: testthat `tests/test_mr_roc_cholesky.R` (patron `test_rg_econometrico.R`), con `Rscript`.
- Python: pytest `tests/test_pm_cholesky.py`, contrastando contra numpy.
- Julia: script `tests/test_jm_cholesky.jl`, ejecutado con `julia` (no hay runner).
- Cada test incluye un caso no definido positivo.

## Preguntas (con recomendacion)

1. **Nombres y aliases.** Recomiendo `MR_ROC` (aliases `ROC`, `AUC`, `CurvaROC`) y `MM_Cholesky`/`JM_Cholesky`/`PM_Cholesky` (aliases `Cholesky`, `Choleski`). Motivo: siguen los prefijos existentes. ¿Aceptas o prefieres otros nombres (p. ej. `FactorizacionCholesky`)?
2. **Entrada ROC.** Recomiendo Y real en a0 y probabilidad en a1, ambos con encabezado. Motivo: es la salida de `MR_Binario.C` TipoOutput=2 y el mapeo estandar del dispatcher. ¿Conforme?
3. **Salidas ROC.** Recomiendo 1 tabla de curva, 2 AUC, 3 resumen con Gini, 4 Youden, 9 info. ¿Quieres ademas un grafico incrustado (TipoOutput=99 como `AD_ACP.C`)? Recomiendo NO por ahora.
4. **Cholesky.** Recomiendo L inferior y salidas 1 a 4; R con encabezado, Julia/Python sin el, como sus funciones de algebra existentes. ¿Conforme?
5. **Errores.** Recomiendo error explicito (sin simetrizar ni regularizar) ante matriz no simetrica/no definida positiva/no cuadrada y etiquetas no binarias en ROC. ¿Conforme?
6. **ROC/AUC solo en R.** Recomiendo mantenerlo solo en R, como pediste. ¿Confirmas?
7. **Familia del sidecar Cholesky.** Recomiendo familia nueva `MT` (Matematicas), que coincide con el prefijo de archivo `R4XCL-MT-*`. `SIDECAR_FORMAT.md` no la lista, asi que habria que agregarla. Alternativa: `AD`. ¿Cual?
8. **Despliegue.** Recomiendo que el plan incluya un paso final aparte de copia a `C:\NEVEN\functions` y `C:\NEVEN\startup`, con Excel cerrado, backup y hashes verificados. Alternativa: dejar solo el repo listo y desplegar despues. ¿Cual?
