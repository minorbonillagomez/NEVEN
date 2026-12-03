# Revision graficos-visor (D11)

Veredicto: APROBADO. No hay bloqueantes.

## Evidencia revisada
- Diff `master...HEAD` (1 commit, 890e19a, 35 archivos). No toca CHAT.md ni archivos de sin-rownames.
- Mensaje de commit: lint `--enforce` OK con CF-14 sin lista blanca, ctest 466/466, testthat R sin fallos, node visor_check OK, pytest con 4 fallos que tambien fallan en la base 3082b98 (TestEnabledLanguagesControlProcessLaunch). Lo no verificado queda declarado: Julia, rama plotly de R y Excel real. Se cubre con `deploy/VERIFICAR-EN-EXCEL.md`. No se re-ejecutaron suites.

## Requisitos
- Sin `BERT.graphics.device` en la libreria: grep en `src/libreria` y en los artefactos de `deploy/files` no devuelve coincidencias (solo quedan comentarios con rutas `BERT2` ajenas). `startup.r` ya no define `BERT.graphics.device` ni `NEVEN.last.plot`. La referencia en `Core/excel_api_functions.cc` es un filtro de ocultacion de nombres, no una definicion.
- Lint: CF-14 esta en `ENFORCED` y en `SIN_LISTA_BLANCA`, con lista blanca vacia y tests en `test_neven_lint_enforce.py`.
- R.ACP: TipoOutput 3 (mapa de calor de `cor(DT)`, Q5 del diseno), 12 y 99 (biplot) llaman a `.neven_visor` con clave estable por huella de columnas. Un recalculo con datos distintos cambia el hash y reescribe el mismo archivo, de modo que la tarjeta se reemplaza. `visor.js` refresca con `onCalculated` (ExcelApi 1.9) mas sondeo de respaldo.
- Servidor: `/api/visor/list|get|file` son de solo lectura, validan la clave con regex y comprueban la ruta con `commonpath`. No se vio recorrido de rutas.
- `taskpane.html`: `?v=` subido en `datalab.js` (20261202visor) y `visor.js` (nuevo, 20261202a). Esos son los dos JS cambiados.

## Despliegue (`deploy/`)
- `manifest.json`: 20 archivos. Comprobado hoy: el sha256 de origen coincide con cada artefacto y el sha256 de destino actual coincide con produccion en los 20.
- 18 artefactos son identicos al repo. `R4XCL-AD-ACP.R` y `startup.r` difieren a proposito: son produccion mas los cambios de la rama (fusion de tres vias), porque produccion ya tiene la firma de acp-paridad y la precarga deshabilitada. El manifiesto lo marca con `destMatchesBase=false` y `LEEME.md` lo documenta.
- `Deploy-NEVEN.ps1`: exige `-Aprobado`, se niega con Excel abierto y si el backup ya existe, verifica hashes del artefacto, hace backup unico verificado por hash, escribe `.R` y `startup.r` en UTF-8 sin BOM (rechaza artefactos con BOM), copia el resto con `[IO.File]::Copy`, ejecuta el postcheck de hashes y soporta `-DryRun`. No despliega `neven-config.json`. Existen `Rollback-NEVEN.ps1`, `Verify-NEVEN.ps1`, ensayo en sandbox y salidas de dry-run.

## Observacion no bloqueante
`R4XCL-FX-Aleatorios.R` (lineas 137 y 213) llama `hist(Aleatorios)` con `plot=TRUE`. Devuelve el objeto histograma y dibuja como efecto secundario en el dispositivo por defecto. El diseno no lo inventariaba y CF-14 no lo detecta. Es previo al cambio y no afecta a los criterios de terminado. Conviene incluirlo en la Etapa 2.
