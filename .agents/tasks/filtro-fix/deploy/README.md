# Paquete de despliegue unificado: Fase 1 + arreglo del Filtro

Reemplaza a `.agents\tasks\contrato-fase1\deploy` (no desplegar ambos).

- Origen: punta de master `e3447f2` (Fase 1 `13f902c` + `R4XCL_INT_FILTRAR`), archivos del checkout principal (EOL del checkout, CRLF en los .R, igual que produccion).
- Estado de partida: C:\NEVEN\functions actual, sin la Fase 1. Los hashes de destino actuales estan en `manifest.json` (`destSha256Current`) y `postcheck.ps1 -Backup` confirma 27/27 iguales hoy.
- Contenido: 27 archivos en `files\` (15 .R, 1 .jl, 10 .json en functions, 1 `startup\functions_catalog.json`). 3 .R son nuevos en destino (ClusteringJerarquico, Econometria, Multivariadas). `R4XCL-0-Interno-1.R` incluye el arreglo del Filtro.
- Backup (nombre unico, no existe): `C:\NEVEN_backup_fase1_filtro_20261202-0733`
- Garantias de `Deploy-NEVEN.ps1`: exige `-Aprobado` (sin el, sale con error); se niega si Excel esta abierto o el backup ya existe; verifica hash de origen y de destino contra el manifiesto; backup verificado por hash antes de copiar; `.R` por ReadAllText/WriteAllText UTF-8 sin BOM, resto con `[System.IO.File]::Copy`; hash verificado tras cada copia; no toca `neven-config.json`.

## Dry-run (ejecutado, no modifica C:\NEVEN)

```
powershell -NoProfile -File .\Deploy-NEVEN.ps1 -DryRun       # exit 0, "DRY RUN completado: sin errores." (_dry_deploy.txt)
powershell -NoProfile -File .\Deploy-NEVEN.ps1               # exit 1, "Falta -Aprobado" (_sin_aprobado.txt)
powershell -NoProfile -File .\Rollback-NEVEN.ps1 -DryRun     # exit 0 (_dry_rb.txt)
powershell -NoProfile -File .\postcheck.ps1 -Backup          # exit 0, 27 archivos, 0 distintos (_postcheck_estado_actual.txt)
```

## Despliegue real (Excel cerrado)

```
cd F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\filtro-fix\deploy
powershell -NoProfile -File .\Deploy-NEVEN.ps1 -Aprobado
powershell -NoProfile -File .\postcheck.ps1                  # esperado: 27 archivos, 0 distintos
```

Despues: reiniciar Excel (las funciones nuevas se registran en xlAutoOpen) y el servidor HTTP si estaba en marcha.

## Rollback

```
powershell -NoProfile -File .\Rollback-NEVEN.ps1 -Aprobado
powershell -NoProfile -File .\postcheck.ps1 -Backup          # esperado: 27 archivos, 0 distintos
```

El rollback restaura desde el backup y borra los 3 .R que no existian antes.

## Regenerar

Si C:\NEVEN\functions cambia antes de desplegar, ejecutar `New-Manifest.ps1` (nuevo backup, nuevos hashes) y repetir el dry-run.