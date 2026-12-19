# Informe: fallo testthat en test_contrato_envoltorios.R

## Causa
La prueba "los aliases de aliases.json y de la tabla R coinciden..." exige que cada destino de alias exista como funcion (`exists(destino, mode="function")`). Solo carga los .R listados al inicio del fichero, que no incluyen `R4XCL-0-UT-Ayuda.R`. Tras el renombre R.UT_Referencias -> R.Referencias (8d989e6), el alias `UT_Referencias` apunta a `Referencias` (aliases.json:61, .neven_aliases R4XCL-0-NevenX.R:266), que se define en UT-Ayuda.R:4 (`UT_Referencias <- Referencias` en :76). El codigo es consistente; la prueba estaba desfasada.

## Cambio
Solo la prueba: `"Referencias"` anadido a la lista existente de destinos que viven en ficheros que la prueba no carga (src/tests/test_contrato_envoltorios.R, 1 linea). Sin cambios en codigo de produccion; nada copiado a C:\NEVEN. El renombre se mantiene. El fichero sigue en ASCII/UTF-8 sin BOM.

## Verificacion
Mismo metodo que el paso del paper (apply\run_tt.ps1: `Rscript tests-paper\tt.R <fichero>` por fichero desde src, R 4.6.1, suma de totales). Salidas en `testthat\`.

- Antes: files=16 tests=163 expect=1154 failed=1 error=0 skipped=14
- Despues: files=16 tests=163 expect=1153 failed=0 error=0 skipped=14
  (una expectativa menos: el destino `Referencias` ya no se comprueba con `exists`).
- pytest src/tests/test_skill_neven_crear_funcion.py: 52 passed.
- pytest test_aliases_paridad.py, test_alias_mayusculas.py, test_neven_lint.py: 10 passed (Python 3.12.10).

## Commit
eff0dfd (fix); el informe va en un commit docs posterior
