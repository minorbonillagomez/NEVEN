# Revisión jp-acp-07-12

Veredicto: APROBADO. Sin bloqueos.

## Evidencia revisada
- Diff 7de83ed..e39c075: `LanguageManager::ConnectLanguages` reintenta (2 veces, 500 ms) y no reintenta si el hijo sigue vivo; cherry-pick de /guard:cf (A-06). No se tocó código Python/Julia/R.
- Causa raíz de J.*: el log copiado (`scratch/neven.log.copy`) muestra el 07-12 17:24:26-27 `Child process exited prematurely! Exit code: 1 ... Retries: 7` para Julia. `language_service.cc:791` hace `if (!connected_) return {};` en el mapeo, y `rj2xcl.cc:475-502` ejecuta ConnectLanguages antes de MapFunctions. El mecanismo es coherente con el código. La causa del exit 1 queda declarada INCONCLUSA y no se inventan mediciones. El informe lo dice, y también que el cambio corrige el síntoma y no demuestra la causa.
- /guard:cf descartado como causa: el fallo existe desde el 04-12 con el XLL anterior.
- Fallo 2: la copia del libro tiene encabezado en `DATOS!C1:F51`, y `neven_contrato.py:63-64` aplica la regla D4. No hay cambio de código, que es lo que pedía el encargo. El informe cita un aviso del usuario sobre la fórmula sin encabezado que no puedo comprobar en las fuentes, pero la conclusión no depende de él.
- Tests: 3 tests nuevos en `language_service_tests.cc` (reintento, tope de reintentos, sin reintento si conecta a la primera). Resultados registrados por el coder: suite 465 PASSED (informe) y 464 (mensaje del commit), antes del cherry-pick. Con A-06: 474/474 en su propio build. No se reejecutó nada.
- Deploy-NEVEN.ps1: tiene -DryRun, -Aprobado, -Rollback; rechaza si corre EXCEL.EXE (en dry-run solo avisa); backup `C:\NEVEN_backup_*` con SHA256SUMS.txt; manifest.json con hashes; `[System.IO.File]::Copy`; verifica hash destino; rechaza BOM y no-ASCII en .R/.jl/.json de origen (el manifest actual solo trae el XLL). El script no tiene BOM. El hash de `files/NEVEN64.xll` coincide con el manifest.
- Producción y bitácora: no hay evidencia de cambios en C:\NEVEN. CHAT.md figura modificado (mtime 17:30), pero esos deltas son del orquestador, anteriores a esta tarea; el último describe el lanzamiento del workflow.

## Riesgos no bloqueantes
- El reintento de 500 ms no está probado contra el fallo real (no se pudo reproducir). Si el segundo arranque inmediato también muere, J.* seguirá sin registrarse. El informe lo declara y da el paso de verificación en el log tras desplegar.
- Cada reintento reasigna `process_info_` sin cerrar el handle anterior (fuga mínima, solo en el camino de fallo).
