---
inclusion: always
---
# NEVEN: flujo de trabajo del orquestador en Kiro

> Estado: **experimento reversible** aprobado por el autor el 25-12-2026 (puntos 1 a 3 del analisis de arnes).
> Para revertir: borrar este archivo (o `git revert` del commit que lo agrego). No modifica ninguna otra regla.
> Complementa `neven-project-context.md` y `neven-pre-cambios.md`; no las sustituye. Los cambios a este archivo los aprueba el autor.

## 1. Bloque fijo para los briefs de `run_workflow`

Todo brief de un workflow que toque NEVEN incluye, sin reescribirlo cada vez, estas restricciones:

- Los pasos NUNCA ejecutan `Deploy-NEVEN.ps1 -Aprobado`, ni copian o borran en `C:\NEVEN`, ni inician o detienen Excel, Studio o procesos `Control*`. El orquestador despliega despues de que el autor diga "Cerrado Excel".
- Los pasos NUNCA escriben en `.kiro\contexto\CHAT.md` ni editan archivos `.tex`, salvo lineas que el brief autorice de forma explicita.
- Sin `git push`. El trabajo va en un worktree bajo `F:\ANTIGRAVITY\2026\NEVEN_wt\`, en una rama nueva, con la base indicada por su hash.
- Paquete de despliegue en `.agents\tasks\<tarea>\deploy` (`Deploy-NEVEN.ps1 -DryRun|-Aprobado|-Rollback`, `New-Manifest.ps1`) contra los hashes actuales de produccion. Solo se ejecuta `-DryRun`.
- Reglas del proyecto: invariantes de la ontologia P1-P4, UTF-8 sin BOM (los `.ps1` que ya llevan BOM lo conservan), `.R` en ASCII, y NEVEN no instala paquetes de R, Python ni Julia.
- Integracion: rebase sobre la punta de master y `git merge --ff-only`. Si Kiro bloquea el rebase, el ff, mover archivos sin seguimiento o copiar a `src\docs\Paper`, el paso se detiene y reporta el comando exacto (ver seccion 2).

Campos obligatorios de cada brief: base (rama y hash), objetivo, hechos verificados con su evidencia, puntos abiertos marcados como tales, y criterio de "hecho". No se anaden soluciones que el autor no pidio.

## 2. Protocolo de merge

1. El paso prepara la rama y la deja lista; si una operacion es bloqueada, no la rodea. Reporta el comando.
2. El orquestador resuelve el bloqueo despues de comprobar el estado (`git status -sb`, `git log`):
   - Archivo sin seguimiento identico al de la rama: se mueve a `C:\NEVEN_backup_merge_<tarea>\` (compara `git hash-object` con `git rev-parse <rama>:<ruta>`).
   - Archivo sin seguimiento distinto: se copia al mismo respaldo, se verifica el hash y solo entonces se retira.
   - Si el rebase esta bloqueado y las ramas divergieron: `git merge --no-ff` (no reescribe historia).
3. Despues de cada merge a master, antes de desplegar un paquete, se regenera su manifiesto (`New-Manifest.ps1`) contra produccion actual. Un manifiesto generado antes de otro despliegue se considera obsoleto.
4. Se registra el hash resultante de master. El push solo se hace cuando el autor lo ordena.

## 3. Lecciones

`.kiro/contexto/LECCIONES.md` guarda una linea por incidente (causa y regla que lo evita). Antes de lanzar un workflow sobre un area con incidentes previos, el orquestador lee las lecciones relevantes. Tras un incidente nuevo, propone la linea al autor. Ningun agente edita este archivo de steering por su cuenta.
