# Despliegue graficos-visor (Etapa 1)

Commit de origen: ver `commit` en `manifest.json` (rama `graficos-visor`, base `3082b98`). No incluye C++: no recompila el XLL ni ControlR.

| Archivo | Para qué |
|---|---|
| `files\` | Artefactos tal como quedarán en `C:\NEVEN` (20 archivos: 13 `.R`, `J4XCL-Visor.jl`, `neven_visor.py`, `startup.r`, `neven_http_server.py`, `datalab.js`, `visor.js`, `taskpane.html`) |
| `manifest.json` | Origen y destino, sha256 del artefacto, sha256 actual de producción, si producción difiere de la base, y la carpeta de backup |
| `New-Manifest.ps1` | Regenera `files\` y el manifiesto. Hay que volver a ejecutarlo si cambia el código o si cambia producción |
| `Deploy-NEVEN.ps1` | `-DryRun` simula; el real exige `-Aprobado`, se niega con Excel abierto o si el backup ya existe, hace un backup único verificado por hash, escribe los `.R` y `startup.r` en UTF-8 sin BOM, copia el resto con `[IO.File]::Copy` y ejecuta el postcheck |
| `Rollback-NEVEN.ps1` | Restaura desde el backup (`-DryRun`, `-Aprobado`) y verifica |
| `Verify-NEVEN.ps1` | Postcheck de hashes (`-Estado Desplegado` o `Original`). Solo lee |
| `Test-Sandbox.ps1` | Ensayo completo deploy, verify, rollback sobre una copia de `C:\NEVEN` en `%TEMP%`. Resultado en `sandbox-test.txt` |
| `VERIFICAR-EN-EXCEL.md` | Cómo comprobar en Excel el biplot y el gráfico de correlaciones de `R.ACP` y su regeneración |
| `dryrun-deploy.txt`, `dryrun-rollback.txt`, `postcheck-original.txt` | Salidas de los ensayos reales en seco |

## Producción difiere de la base en dos archivos

`C:\NEVEN\functions\R4XCL-AD-ACP.R` (ya tiene la firma nueva de `acp-paridad`) y `C:\NEVEN\startup\startup.r` (tiene la precarga de librerías deshabilitada). Copiar los archivos de la rama habría deshecho esos cambios. Por eso el artefacto de esos dos archivos es **producción más los cambios de la rama** (`git merge-file` con base, producción y rama; sin conflictos), y `New-Manifest.ps1` falla si hay un conflicto. El backup conserva la versión actual de producción.

## Orden

1. Cerrar Excel.
2. `.\Deploy-NEVEN.ps1 -DryRun` y revisar.
3. `.\Deploy-NEVEN.ps1 -Aprobado`.
4. Reiniciar NEVEN Studio (el servidor nuevo trae `/api/visor/*`) y abrir Excel.
5. Seguir `VERIFICAR-EN-EXCEL.md`.
6. Si algo falla: `.\Rollback-NEVEN.ps1 -Aprobado`.

## J4XCL-Visor.jl corregido (visor-julia-json, e8e9acb)
El `J4XCL-Visor.jl` de `files\functions` viene de la rama `visor-julia-json`, no de `graficos-visor`: ya no usa `JSON3`, que no está en el entorno de ControlJulia ni en la sysimage. Solo cambiaron ese artefacto, su `sourceSha256` y `worktreeSource` en `manifest.json`, y su fila en `New-Manifest.ps1`. El resto del paquete sigue igual.
