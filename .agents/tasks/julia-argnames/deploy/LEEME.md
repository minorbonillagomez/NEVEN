# Despliegue julia-argnames
Commit de origen: ver `commit` en `manifest.json` (rama `julia-argnames`, base `e8e9acb`). No incluye C++: no recompila el XLL ni ControlJulia.

| Archivo de producción | Origen | Para qué |
|---|---|---|
| `C:\NEVEN\functions\functions.jl` | `src/libreria/JULIA/functions.jl` | `NEVEN.ListFunctions` devuelve los nombres de parámetros y una descripción limpia de las funciones Julia |
| `C:\NEVEN\startup\datalab_handler.py` | `src/ControlPython/startup/datalab_handler.py` | Ruta Julia de DataLab |
| `C:\NEVEN\functions\J4XCL-Visor.jl` | `src/libreria/JULIA/J4XCL-Visor.jl` | Lo usa DataLab Julia para serializar. Lo despliega también `graficos-visor` |

## Solape con otros paquetes (aún sin desplegar)
- `graficos-visor` también despliega `J4XCL-Visor.jl` con el mismo contenido (sha256 `1B4E88...`). Este paquete lo trata como compartido: si producción ya tiene ese hash (porque `graficos-visor` se desplegó antes) lo omite sin copiarlo, y si no existe lo crea. El rollback no lo borra. El campo `destSha256AfterOther` del manifiesto guarda ese hash.
- `acp-sin-legado` (`J4XCL-AD-ACP.jl`, `ad_acp.py`) y `graficos-visor` (`datalab.js`, `neven_http_server.py`, `.R`, etc.) no comparten archivos con este paquete. Se pueden desplegar en cualquier orden.
- `functions.jl` y `datalab_handler.py` valen hoy lo mismo que en la base `e8e9acb` (`destMatchesBase = true`), por eso el artefacto es el archivo de la rama sin fusionar. Si alguien los cambia en producción antes de desplegar, `Deploy-NEVEN.ps1` se niega y hay que ejecutar `New-Manifest.ps1` (que fusiona producción con la rama).

## Archivos
| Archivo | Para qué |
|---|---|
| `files\` | Artefactos tal como quedarán en `C:\NEVEN` |
| `manifest.json` | Origen y destino, sha256 del artefacto, sha256 actual de producción, compartido con otro paquete |
| `New-Manifest.ps1` | Regenera `files\` y el manifiesto |
| `Deploy-NEVEN.ps1` | `-DryRun` simula; el real exige `-Aprobado`, se niega con Excel abierto, crea un backup de nombre único (`C:\NEVEN_backup_julia_argnames_<fecha>-<hora con segundos>_<6 hex>`, se niega si existe) verificado por hash, copia con `[IO.File]::Copy`, limpia `__pycache__` y ejecuta el postcheck. Guarda el backup en `backup-actual.txt` |
| `Rollback-NEVEN.ps1` | Restaura desde el backup (`-DryRun`, `-Aprobado`, `-Backup`) y verifica |
| `Verify-NEVEN.ps1` | Postcheck de hashes (`-Estado Desplegado` o `Original`). Solo lee |
| `Test-Sandbox.ps1` | Ensayo deploy, segundo deploy (debe negarse), rollback sobre una copia en `%TEMP%`; con `-ConVisorPrevio` simula que `graficos-visor` ya se desplegó. Resultado en `sandbox-test.txt` |
| `dryrun-deploy.txt`, `dryrun-rollback.txt`, `postcheck-original.txt` | Salidas reales en seco contra `C:\NEVEN` |

## Orden
1. Cerrar Excel.
2. `.\Deploy-NEVEN.ps1 -DryRun` y revisar.
3. `.\Deploy-NEVEN.ps1 -Aprobado`.
4. Reiniciar NEVEN Studio (`datalab_handler.py`) y abrir Excel (ControlJulia carga `functions.jl` al iniciar).
5. Comprobar en Excel: escribir `=J.ACP(` y abrir el asistente de funciones. Las casillas deben llamarse SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir, y la descripción debe ser una línea sin el bloque de código.
6. Comprobar DataLab: idioma Julia, función `AD_Descriptiva`, columnas numéricas. Requiere `J4XCL-Visor.jl` en `C:\NEVEN\functions` (lo deja este paquete).
7. Si algo falla: `.\Rollback-NEVEN.ps1 -Aprobado`.

Nota: `startup.jl` (en `C:\NEVEN\startup`) conserva su propio `ListFunctions` con el defecto original. No se usa mientras `functions.jl` esté cargado, que lo redefine.
