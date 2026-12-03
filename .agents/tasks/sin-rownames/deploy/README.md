# Despliegue unificado: ControlR.exe sin rownames + R4XCL-AD-ACP.R (racp-registro)
- ControlR.exe: commit `5289866` de la rama `sin-rownames`, copiado de `.worktrees\sin-rownames\src\Build\ControlR\Release\ControlR.exe` a `files\ControlR.exe` (ctest Release 473/473). Destino `C:\NEVEN\ControlR.exe`: hash actual 2B7D2BEA..., nuevo A0A82FE7...
- R4XCL-AD-ACP.R: copia byte a byte de `racp-registro\deploy\files\functions__R4XCL-AD-ACP.R` (sha256 3735A5B9..., igual al de su manifest, sin BOM). Destino `C:\NEVEN\functions\R4XCL-AD-ACP.R`.
- Nota: `racp-registro\deploy\deploy-real.log` muestra que ese .R ya se desplego el 2026-12-02 11:55 (backup `C:\NEVEN_backup_racp_registro_20261202-1103`). Hoy el destino ya tiene 3735A5B9..., asi que para el .R el despliegue es una reescritura identica; se incluye para que el paquete sea el unico punto de despliegue y de rollback.
- Hashes completos en `manifest.json`. Backup (nombre unico, no existe): `C:\NEVEN_backup_sin_rownames_20261202-121740`.
- `Deploy-NEVEN.ps1`: exige `-Aprobado`; se niega si EXCEL o algun ControlR.exe esta en ejecucion o si el backup ya existe; verifica hash de origen y destino contra el manifiesto; backup verificado por hash; el `.R` se escribe con ReadAllText/WriteAllText UTF-8 sin BOM y el `.exe` con File.Copy; verifica el hash tras copiar; no toca `neven-config.json`.
## Dry-run ejecutado (no modifica C:\NEVEN)
- `_dry_deploy.txt` (exit 0): avisa de que EXCEL y ControlR estan en ejecucion (en real se negaria); lista 2 backups y 2 copias.
- `_sin_aprobado.txt` (exit 1): sin `-Aprobado` se niega.
- `_dry_rb.txt` (exit 0): lista 2 restauraciones; avisa de que el backup aun no existe.
- `_postcheck_estado_actual.txt` (exit 1): .R OK, ControlR.exe distinto (esperado antes de desplegar).
- `_postcheck_backup_estado_actual.txt` (exit 0): 2 archivos, 0 distintos frente a los hashes previos.
## Despliegue real (Excel cerrado y sin ControlR.exe en ejecucion)
```
cd F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\sin-rownames\deploy
powershell -NoProfile -File .\Deploy-NEVEN.ps1 -Aprobado
powershell -NoProfile -File .\postcheck.ps1        # esperado: 2 archivos, 0 distintos
```
Despues abrir Excel. Comprobacion: `=R.ACP(<rango>; ...; 12)` sin llaves debe devolver solo los residuos, sin la columna 1..n. En `neven.log` no debe aparecer `ERR register function` para `R.ACP` ni `R.AD_ACP.C`.
## Rollback
```
powershell -NoProfile -File .\Rollback-NEVEN.ps1 -Aprobado
powershell -NoProfile -File .\postcheck.ps1 -Backup   # esperado: 2 archivos, 0 distintos
```
## Regenerar
Si algun destino cambia antes de desplegar, ejecutar `New-Manifest.ps1` (nuevo backup y hashes) y repetir el dry-run.