---
inclusion: always
---
# NEVEN: flujo de trabajo del orquestador en Kiro

> Estado: **experimento reversible** aprobado por el autor el 25-12-2026; ampliado el 26-12-2026 con las reglas 1, 3, 4, 5 y 10 de la retrospectiva (`.agents\tasks\retrospectiva-chat\informe.md`, seccion 3).
> Para revertir: `git revert` de los commits que tocan este archivo, o borrarlo. No modifica ninguna otra regla.
> Complementa `neven-project-context.md` y `neven-pre-cambios.md`; no las sustituye. Los cambios a este archivo los aprueba el autor.

## 1. Bloque fijo para los briefs de `run_workflow`

Todo brief de un workflow que toque NEVEN incluye, sin reescribirlo cada vez, estas restricciones:

- Los pasos NUNCA ejecutan `Deploy-NEVEN.ps1 -Aprobado`, ni copian o borran en `C:\NEVEN`, ni inician o detienen Excel, Studio o procesos `Control*`. El orquestador despliega despues de que el autor diga "Cerrado Excel".
- Los pasos NUNCA escriben en `.kiro\contexto\CHAT.md` ni editan archivos `.tex`, salvo lineas que el brief autorice de forma explicita.
- Sin `git push`. El trabajo va en un worktree bajo `F:\ANTIGRAVITY\2026\NEVEN_wt\`, en una rama nueva, con la base indicada por su hash.
- **Codigo solo en el worktree.** Los pasos no commitean `.agents\tasks\` ni escriben codigo fuera de su worktree; los artefactos (informes, paquetes, veredictos) se escriben una sola vez y el orquestador los commitea despues del merge.
- Paquete de despliegue en `.agents\tasks\<tarea>\deploy` (`Deploy-NEVEN.ps1 -DryRun|-Aprobado|-Rollback`, `New-Manifest.ps1`) contra los hashes actuales de produccion. Solo se ejecuta `-DryRun`.
- Reglas del proyecto: invariantes de la ontologia P1-P4, UTF-8 sin BOM (los `.ps1` que ya llevan BOM lo conservan), `.R` en ASCII, y NEVEN no instala paquetes de R, Python ni Julia.
- Integracion: rebase sobre la punta de master y `git merge --ff-only`. Si Kiro bloquea el rebase, el ff, mover archivos sin seguimiento o copiar a `src\docs\Paper`, el paso se detiene y reporta el comando exacto (ver seccion 2).
- **Trampas de herramienta.** Usar rutas absolutas: `C:\Program Files\R\R-4.6.1\bin\Rscript.exe`, `C:\Users\Minor Bonilla G\.julia\juliaup\julia-1.12.6+0.x64.w64.mingw32\bin\julia.exe` y `C:\Users\Minor Bonilla G\AppData\Local\Programs\Python\Python312\python.exe`. Contar con un script y declarar el patron y la poblacion contada. Hacer `Test-Path` antes de concluir que algo no existe. No usar `if/else` en una sola linea. Verificar `git add --` con `git status` antes del commit.

Campos obligatorios de cada brief: base (rama y hash), objetivo, hechos verificados con su evidencia, puntos abiertos marcados como tales, y criterio de "hecho". No se anaden soluciones que el autor no pidio.

## 2. Protocolo de merge

1. El paso prepara la rama y la deja lista; si una operacion es bloqueada, no la rodea. Reporta el comando.
2. Antes del `ff`, el orquestador comprueba colisiones: `git status --short` en el checkout principal y archivos sin seguimiento que la rama tambien contiene. Resuelve el bloqueo despues de comprobar el estado (`git status -sb`, `git log`):
   - Archivo sin seguimiento identico al de la rama: se mueve a `C:\NEVEN_backup_merge_<tarea>\` (compara `git hash-object` con `git rev-parse <rama>:<ruta>`).
   - Archivo sin seguimiento distinto: se copia al mismo respaldo, se verifica el hash y solo entonces se retira.
   - Si el rebase esta bloqueado y las ramas divergieron: `git merge --no-ff` (no reescribe historia).
3. Despues de cada merge a master, antes de desplegar un paquete, se regenera su manifiesto (`New-Manifest.ps1`) contra produccion actual. Un manifiesto generado antes de otro despliegue se considera obsoleto.
4. Se registra el hash resultante de master. El push solo se hace cuando el autor lo ordena.

## 3. Bucles de revision

- Si un bucle se pausa en el limite de iteraciones y su archivo de veredicto (`verdict.json` o `review.json`) dice `"verdict":"APPROVED"`, el orquestador lo cierra con `update_status completed` y avisa al autor; no pregunta. Si dice `CHANGES_REQUESTED`, expone los hallazgos y pregunta.
- Al planear un bucle, `max` = iteraciones esperadas + 1.

## 4. Comunicacion con el autor

- **Hecho frente a hipotesis.** Los mensajes al autor y las lineas de log marcan `HECHO (comando)` o `HIPOTESIS (como se comprueba)`. Una causa no reproducida es hipotesis.
- El progreso de un workflow se afirma solo despues de `inspect_workflow`; no desde la notificacion de un paso. Un workflow se aborta solo tras dos mediciones separadas en el tiempo.
- **Informe de estado antes de pedir una prueba:** desplegado si/no, commit, N de N hashes iguales al manifiesto, Studio reiniciado, `?v=` del TaskPane subido, lineas `ERR register function` en `neven.log` (0 esperado).

## 5. Lecciones

`.kiro/contexto/LECCIONES.md` guarda una linea por incidente (causa y regla que lo evita). Antes de lanzar un workflow sobre un area con incidentes previos, el orquestador lee las lecciones relevantes. Tras un incidente nuevo, propone la linea al autor. Ningun agente edita este archivo de steering por su cuenta. `CHAT.md` y su historial no se cargan como contexto de los pasos; la retrospectiva del 26-12 fue una lectura unica.

## 6. Guardia deploy.ok (aprobada por el autor el 28-12-2026)

- Todo paquete de despliegue nuevo se crea a partir de `src\Install\deploy-template\` (`Deploy-NEVEN.ps1`, `New-Manifest.ps1`, `LEEME.md`). Los paquetes anteriores a la plantilla siguen como estaban.
- Secuencia del orquestador para un despliegue real: el autor dice "Cerrado Excel" -> regenerar el manifiesto (`New-Manifest.ps1`) contra produccion actual -> `-DryRun` -> `src\Install\Autorizar-Despliegue.ps1 -Task <tarea> -Manifest <ruta\manifest.json>` -> `Deploy-NEVEN.ps1 -Aprobado [-Items ...]` -> verificar los hashes de TODOS los destinos del manifiesto.
- La autorizacion vive en `C:\NEVEN_autorizaciones\deploy-<tarea>.ok`, vale para ese manifiesto exacto, caduca (30 min por defecto) y es de un solo uso. Si el despliegue no ocurre, revocarla con `-Revocar`.
- Los pasos de un workflow NUNCA ejecutan `Autorizar-Despliegue.ps1` ni crean ese archivo por otra via.
- Limites conocidos: autorizacion al portador, no ligada a items ni al hash del script; `%TEMP%` no se revisa como junction; pwsh 7 sin probar.