# Revision julia-sin-imagen

Veredicto: CHANGES_REQUESTED (2 bloqueantes en docs; el resto cumple).

## Comprobado
- Archivos prohibidos: ninguno en `git diff master...HEAD --name-only` (julia_interface.cc, language_service.cc, PlutoManager.cc, excel_visibility.h, neven_http_server.py, taskpane.html, CHAT.md, src/docs/Paper). Sin C++.
- neven_lint.py: solo cambian el texto de CF-15 y comentarios; sin cambio de comportamiento.
- Cifras del aviso del instalador y del informe (5-6 s, ~10 min, 96-114/20-31/370-389 s, 3,3-3,6 s, 10,8-13,9 s, 1 GiB, ~770 MB, 0,7-0,9 s) coinciden con el encargo.
- Deploy-NEVEN.ps1: -DryRun/-Aprobado/-Rollback, rechazo con EXCEL.EXE en modo real, backup `NEVEN_backup_*`, manifest con hash previo (destSha256Current), `[IO.File]::Copy`, solo skills\, limpia `__pycache__`. El informe declara que -Aprobado nunca se ejecuto.
- El informe tiene seccion 7 "Que no se verifico" y la reserva sobre `Pkg.add` frente a `using`. Los textos propuestos del paper (C-010, C-069, C-058) estan.
- Los tests del SKILL (52 passed) vienen del registro del coder; no se repitieron.

## Bloqueantes
1. `src/docs/Latex/NEVEN_Paper.tex` l.110, 151, 252, 546 conserva "sysimage precompilada de 415MB", "eliminar el cold start (minutos)" y "reduce el tiempo de inicio a segundos". No es `src/docs/Paper`, esta bajo `src\docs`, y el encargo pide reescribir ahi las cifras de la imagen. El informe (seccion 8) lo deja por "decision del orquestador", que no esta en el encargo ni en los mensajes del autor. El informe ya trae el texto de reemplazo (l.110, 151, 252, 544, 546, 591).
   Correccion: aplicar esos textos en el .tex, o pedir al autor una excepcion explicita y registrarla.
2. `src/docs/ontologia/neven-core/graph_visualization.html` (nodo controljulia_exe) todavia dice "sysimage ... para eliminar el cold start de JIT (~2-5 min -> ~2 seg)". Se genera desde la ontologia P3, que si se corrigio, asi que el HTML quedo desfasado.
   Correccion: regenerarlo desde el YAML de P3 o corregir la descripcion de ese nodo.

## No bloqueante (informativo)
- `src/Core/src/basic_functions.cc:1309` dice "La sysimage elimina el retraso de 1-5 minutos". Es C++, fuera del alcance; conviene anotarlo como pendiente.
- Historicos que se dejan: Evaluaciones, Plan_trabajo, Requerimientos, Estado_de_las_cosas, fila del Manual_de_mantenimiento con nota fechada.
