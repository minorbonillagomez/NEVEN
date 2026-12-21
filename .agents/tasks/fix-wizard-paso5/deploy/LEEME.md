# Paquete de despliegue fix-wizard-paso5
- `New-Manifest.ps1`: regenera `files\` y `manifest.json` (solo lee `C:\NEVEN`). Rehacer tras cualquier commit en src\.
- `Deploy-NEVEN.ps1 -DryRun | -Aprobado [-ConfirmoStudio] | -Rollback ...`: nunca detiene procesos; se niega con Excel abierto; con Studio vivo exige `-ConfirmoStudio`.
- Prohibido ejecutar `-Aprobado` sin autorizacion del autor; lo hace el orquestador con Excel cerrado.
