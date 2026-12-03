# Despliegue cholesky-a0 (posicion de la matriz de MM_Cholesky)
Archivos (hashes en `manifest.json`, copias en `files\`): `R4XCL-0-NevenX.R`, `MT_Cholesky_R.json`, `MT_Cholesky_Julia.json`, `MT_Cholesky_Python.json` -> `C:\NEVEN\functions`.
1. Cerrar Excel (el script se niega si esta abierto).
2. Simulacion: `powershell -NoProfile -File Deploy-NEVEN.ps1 -WhatIf`
3. Despliegue: `powershell -NoProfile -File Deploy-NEVEN.ps1`
4. `powershell -NoProfile -File Postcheck-NEVEN.ps1` (solo hashes).
5. Abrir Excel (reinicia ControlR, que recarga el dispatcher y los sidecars). Reiniciar Studio: no es necesario para esta correccion (no se toca `neven_http_server.py`); solo si Studio lista funciones desde sidecars ya cargados, reiniciarlo muestra la descripcion nueva.
Prueba en Excel: matriz con encabezado en A1:C1 y datos en A2:C4; `=NevenX.R("Cholesky",A1:C4,,1)` debe devolver L = [[2,0,0],[6,1,0],[-8,5,3]].
Rollback: `Rollback-NEVEN.ps1` (usa el backup mas reciente).
Backup: `C:\NEVEN_backup_cholesky-a0_<fecha>_<sufijo>`.