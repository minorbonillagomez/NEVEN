# Revisión acp-paridad (commit 18ce07b)

Veredicto: APROBADO. No quedan bloqueantes.

## Evidencia

- **Firma y catálogo.** `R4XCL-AD-ACP.R` pasa a `SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir`. La salida 0 devuelve la ayuda antes de leer datos. Un `TipoOutput` fuera de 0..14 (y distinto de 99) da error claro. La salida 13 usa `.acp_tabla_completa`, que sustituye a `Extraer_outputs`, función que no existía. La forma antigua se detecta por un escalar numérico en la posición 2, como indica el diseño (Q2). Las ramas 3, 12, 14 y 99 no cambian.
- **J y P.** `J4XCL-AD-ACP.jl` y `ad_acp.py` usan LinearAlgebra/Statistics y numpy, tal como pide el diseño. Las salidas 3 y 12 quedan pendientes del visor (Q3) y `Categorica` con texto da error claro (Q5). No hay cambios en C++, en la sysimage ni en `NEVEN-SIM`. `ACP` se quita de `J4XCL-ML-Avanzado.jl` y de `ml_regression.py`.
- **Python.** `register_function("ACP")` está en `ad_acp.py` con ayudas de argumento de 255 caracteres o menos. Según el commit, el lint `--enforce` pasa, CF-13 incluido.
- **Pruebas de paridad.** Hay tres pruebas con CSV de referencia generados por R (`tests/data/acp`: iris 150x4 y sintético 50x4, 44 casos) y tolerancia 1e-8:
  - `test_acp_paridad.R`: 0 fallos.
  - `test_acp_paridad.jl`: 145 pruebas, 88 casos de paridad contra R, 0 fallos.
  - `test_acp_paridad.py`: 57 pruebas de ACP, 0 fallos. Las 65 de la ejecución incluyen las de lint.
  - También constan en el commit 4 suites de R, `neven_lint --enforce` y los tests de lint.
- **Documentación.** `functions_catalog.json` pasa a `languages: [r, julia, python]` y el ejemplo de `R.ACP` usa 7 posiciones. `CONTRATO_FUNCIONES.md` y `Diccionario_Funciones.md` están actualizados.
- **Deploy.**
  - `deploy/files/` tiene 8 artefactos. Los SHA256 de `manifest.json` coinciden con los archivos de `deploy/files/` y con los del worktree.
  - `Deploy-NEVEN.ps1` cumple lo pedido:
    - Exige `-Aprobado` salvo en `-DryRun`.
    - Se niega a correr con Excel abierto. En `-DryRun` solo avisa.
    - Hace un solo respaldo y se niega a sobrescribirlo.
    - `-Rollback` restaura los archivos y borra los que no existían.
    - Verifica el hash de origen y destino, y comprueba que los `.R` no tengan BOM.
    - `-DryRun` no escribe nada.
  - Los 4 archivos de producción que se sobrescriben son idénticos a la base `3082b98` (comparados con CRLF normalizado). El despliegue no pierde cambios locales de producción.
  - El diff no toca `C:\NEVEN`, `CHAT.md`, `.worktrees/sin-rownames` ni `.worktrees/graficos-visor`. La copia a producción queda solo en el script, sin ejecutar.

## Notas no bloqueantes

- `Install/functions/R4XCL-AD-ACP.json` no cambia. Su `nevenx_positions` (`a3` = Escala) no coincide con las 7 posiciones. Ese campo solo lo usa el despliegue antiguo `=NevenX.R()` y el desfase ya existía con la firma de 5 posiciones. Queda fuera de esta tarea.
- Este revisor no ejecutó las suites. Se tomaron los resultados registrados en el mensaje del commit.
