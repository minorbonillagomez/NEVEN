# Plantilla de despliegue de NEVEN con guardia de autorizacion
Copiar esta carpeta a `.agents\tasks\<tarea>\deploy`, escribir `deploy-spec.json` (ejemplo en la cabecera de `New-Manifest.ps1`), revisar `$raizOk` y `$carpetasOk` en `Deploy-NEVEN.ps1` (solo lo que esa tarea debe tocar) y generar el manifiesto con `New-Manifest.ps1 -Task <tarea> -Worktree <ruta>`. No se reescriben los paquetes antiguos: solo los nuevos usan esta plantilla.
## Que hace la guardia
`Deploy-NEVEN.ps1 -Aprobado` (despliegue real) solo corre si existe `C:\NEVEN_autorizaciones\deploy-<tarea>.ok` con:
- el SHA-256 de este `manifest.json` (si se regenera el manifiesto, hay que autorizar otra vez),
- la misma `tarea` que declara el manifiesto,
- fecha de caducidad futura (30 minutos por defecto, maximo 60; un archivo con mas vida se rechaza).

Sin archivo, con otro hash, otra tarea o caducado, el script sale con codigo 3 y no toca nada. Tras un despliegue verificado borra el archivo (un solo uso). Si el despliegue falla a medias, el archivo queda hasta que caduque. Cada rechazo, despliegue y rollback real se anota en `C:\NEVEN_autorizaciones\deploy-log.txt`.
- `-DryRun` y `-Rollback -DryRun` nunca exigen autorizacion.
- `-Rollback -Aprobado` tampoco la exige: una emergencia no se bloquea. Solo puede restaurar archivos desde un backup cuyo `manifest.json` es identico al del paquete y con los hashes previos que el manifiesto registra, y deja `ROLLBACK-REAL` en el registro.
## Quien autoriza
Solo el orquestador, despues de que el autor apruebe ("Cerrado Excel"), de regenerar el manifiesto contra produccion actual y de un `-DryRun` limpio:
```
powershell -NoProfile -File F:\ANTIGRAVITY\2026\NEVEN\src\Install\Autorizar-Despliegue.ps1 -Task <tarea> -Manifest <ruta\deploy\manifest.json>
```
Imprime lo que autoriza (tarea, hash, commit, destino, numero de archivos, caducidad). `-Revocar` borra una autorizacion pendiente. **Los pasos de un workflow nunca ejecutan este script ni crean archivos en `C:\NEVEN_autorizaciones`.**
## `-DestRoot`: probar un despliegue completo sin tocar produccion
`-DestRoot <carpeta>` reubica los destinos del manifiesto (de `prodRoot` a esa carpeta). Reglas:
- `C:\NEVEN` y todo lo que cuelga de ella cuentan como produccion (se normalizan `..` y barras finales).
- En produccion la carpeta de autorizaciones es fija (`C:\NEVEN_autorizaciones`); `-AuthDir` y `-SimularProcesos` se rechazan.
- Con un `-DestRoot` de prueba, la autorizacion se sigue exigiendo, pero se busca en `-AuthDir` (por defecto una carpeta hermana de la raiz de prueba), de modo que una prueba la cree ella misma. Los procesos reales de la maquina no se miran: se simulan con `-SimularProcesos EXCEL,ControlR,studio`.
## Que impide la guardia y que no
Impide: un despliegue real por descuido, por un brief mal leido o por una prueba de "se niega con Excel abierto"; usar una autorizacion de otro manifiesto, de otra tarea, caducada o ya consumida; redirigir la autorizacion con `-AuthDir` o `-DestRoot` hacia produccion.
No impide: que un proceso con permisos de escritura sobre `C:\NEVEN_autorizaciones` cree el archivo el mismo (basta con calcular el hash del manifiesto), ni que copie archivos a `C:\NEVEN` sin usar este script, ni que edite el script. Es una barrera contra errores, no contra un paso decidido a saltarla. La proteccion real contra eso es la regla del brief (los pasos no escriben ahi), el registro `deploy-log.txt` y, si se quiere endurecer, permisos NTFS en `C:\NEVEN_autorizaciones` que solo concedan escritura a la cuenta del orquestador (no aplicado: no hay otra cuenta distinta en esta maquina).
