# Despliegue UNIFICADO visor-quitar
Lleva C:\NEVEN desde su estado actual hasta la punta de la rama visor-quitar: paleta (7 archivos) + boton x que borra la tarjeta en el servidor + neven_http_server.py. Reemplaza al paquete visor-paleta. No se ha ejecutado nada contra C:\NEVEN.
## Pasos
1. Cerrar Excel (el script se niega a escribir si hay EXCEL.EXE).
2. Simulacion: `.\Deploy-NEVEN.ps1 -DryRun` (resultado en `dryrun.log`).
3. Desplegar: `.\Deploy-NEVEN.ps1 -Aprobado`. Backup en `C:\NEVEN_backup_yyyyMMdd-HHmmss-fff` (unico, ruta en `last-backup.txt`). Postcheck de hashes y BOM; limpia `__pycache__` de C:\NEVEN\startup y C:\NEVEN\taskpane.
4. **Reiniciar Studio (servidor HTTP)** y abrir Excel.
5. **Recargar el panel**: Ctrl+F5, o cerrar y volver a abrir el TaskPane. Sin esto el navegador puede servir los JS en cache.
6. Rollback: `.\Deploy-NEVEN.ps1 -Rollback -Aprobado [-BackupDir ruta]`. Restaura los archivos y borra plotly-palette.js (era nuevo).
## Reinicios
Studio: SI (cambian .R/.jl/.py y neven_http_server.py). Excel: SI. Panel: SI.
Archivos: ver `manifest.json` (sha256 de origen y hash actual del destino medido al preparar).

