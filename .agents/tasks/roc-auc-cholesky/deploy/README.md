# Despliegue ROC/AUC + Cholesky

Origen: rama `roc-auc-cholesky`. Los hashes de `manifest.json` corresponden a los archivos de `files\`.

1. Cerrar Excel.
2. Simulacion: `powershell -NoProfile -File deploy.ps1 -WhatIf`
3. Despliegue: `powershell -NoProfile -File deploy.ps1`
4. Reiniciar Excel y Studio.

El script hace backup en `C:\NEVEN_backup_<fecha>`, copia `.R` como UTF-8 sin BOM, el resto con `File.Copy`, y verifica el hash de cada destino.

Nota: en produccion `J4XCL-MT-Matematicas.jl` usa CRLF y el repo guarda LF; el contenido es el mismo salvo la funcion `JM_Cholesky` agregada. El despliegue reemplaza el archivo completo.