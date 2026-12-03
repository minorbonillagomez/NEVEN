# Despliegue visor-paleta (master 265cb64, base 3dba1ea)

No se ha ejecutado nada contra C:\NEVEN. Excel estaba abierto al preparar esto.

## Pasos
1. Cerrar Excel (el script se niega a escribir si hay EXCEL.EXE).
2. Simulacion: `.\Deploy-NEVEN.ps1 -DryRun` (resultado en `dryrun.log`).
3. Desplegar: `.\Deploy-NEVEN.ps1 -Aprobado`. Backup en `C:\NEVEN_backup_yyyyMMdd-HHmmss-fff` (fuera de git; ruta en `last-backup.txt`). Postcheck de hashes (y ausencia de BOM en .R) al final.
4. Reiniciar Studio (servidor HTTP) y abrir Excel.
5. Recargar el panel (Ctrl+F5 / cerrar y reabrir el TaskPane): taskpane.html sube `?v=` a `20261203palette` (datalab.js, visor.js) y `20261203a` (plotly-palette.js, archivo nuevo).
6. Rollback: `.\Deploy-NEVEN.ps1 -Rollback -Aprobado [-BackupDir ruta]`. Restaura los archivos y borra plotly-palette.js (era nuevo).

## Reinicios
- Studio: SI. Cambian R4XCL-0-Visor.R, J4XCL-Visor.jl y neven_visor.py, que los motores cargan al arrancar.
- Excel: SI (reabrir). Los motores R/Julia/Python lo cargan al iniciar.
- Panel: SI, recargar. Sin recarga el navegador puede servir los JS en cache.
- neven_http_server.py y sidecars JSON no cambiaron: no se despliegan.

Archivos: ver `manifest.json` (sha256 de origen, destino y hash actual del destino).
