# Rama julia-sin-imagen rebasada sobre master: imagen de Julia opcional, paper y grafo corregidos

Revisión independiente de `480da01...519ef0d` (worktree `NEVEN_wt_julia-sin-imagen`). El rebase deja la imagen de Julia (`neven_julia.dll`) como optimización opcional: el instalador ya no la construye por defecto, el SKILL `neven-crear-funcion` solo usa `-J` si el archivo existe, `functions.jl` importa `REPL` para conservar la ayuda `fx`, y la documentación pasa a cifras medidas. Los dos bloqueos de la ronda anterior están resueltos: el paper recibe exactamente los cambios del autor y el grafo P3 se regenera con el generador del proyecto. Los resultados de pruebas se tomaron de los mensajes de commit (ctest 527/527, pytest 772 passed 1 skipped, lint `--enforce` OK); no se reejecutaron.

Watch for: (1) `functions.jl` con `import REPL` no está en el paquete de despliegue y producción no lo tiene (confirmed); hoy no afecta porque la imagen presente carga REPL, pero el paso manual "ayuda fx de J.*" no valida el cambio de la rama. (2) `informe.md` conserva secciones de la ronda anterior que ahora son falsas (confirmed). (3) `Install-NEVEN.ps1` gana un BOM UTF-8 no mencionado (confirmed).

**Verdict**: APPROVED

## High-level view

El paper cambia solo las seis líneas aprobadas (110, 151, 252, 544, 546, 591), con el texto literal de `decisiones-autor-paper-18-12.md`, UTF-8 sin BOM y 662 fines de línea CRLF sin mezcla. Ningún otro `.tex` se toca. El grafo `graph_visualization.html` es idéntico byte a byte (SHA-256 `509E83A3...`) al que produce `generate_visualization.py` sobre los YAML actuales; el cambio de 16 a 17 componentes viene del YAML de master.

La resolución de conflictos conserva ambas intenciones. Las copias `vendor/` coinciden con sus originales (7 de 7) y los hashes de `LEEME.md` son correctos. Los cambios de fix-referencias-lint-pluto en `neven_lint.py`, `listar_funciones_excel.py`, la lista blanca y `excel_visibility.h` están intactos: de los cuatro, solo `neven_lint.py` cambia en el diff, y únicamente en comentarios y texto de CF-15.

Ningún script de despliegue ni del instalador borra o recomienda borrar `C:\NEVEN\neven_julia.dll`. `Deploy-NEVEN.ps1` rechaza destinos `.dll`, comprueba tamaño y fecha antes y después, y el DryRun termina con "sin errores" y la imagen intacta (1 122 110 372 bytes, igual al archivo actual).

El paquete de despliegue coincide con producción hoy: los 12 `destSha256Current` y los 12 `sourceSha256` coinciden con los archivos reales, y los 12 fuentes equivalen al worktree ignorando fin de línea. El manifiesto se generó contra el commit `519ef0d` (HEAD actual).

<details>
<summary>Issues (5)</summary>

1. **functions.jl fuera del despliegue (confirmed)**: `import REPL` no está en producción ni en el paquete, y `deploy/LEEME.md` lo declara pendiente. Desplegarlo en un paso aparte antes de retirar la imagen de cualquier máquina, y no usar la ayuda `fx` como prueba de la rama mientras tanto.
2. **informe.md con secciones obsoletas (confirmed)**: la cabecera dice HEAD `8e00f0c` y 7 commits sobre `0bf6f6f`; la sección 8 dice que `NEVEN_Paper.tex` conserva "415 MB" en las seis líneas y propone otro texto; la sección 6 lista el paper como pendiente; hay dos secciones numeradas 7. Marcar las secciones 1, 5 (paper de `src\docs\Paper`) y 8 como superseded o corregirlas para que no contradigan la ronda 2.
3. **deploy/LEEME.md con commit antiguo (confirmed)**: cita el commit `8e00f0c`, mientras el manifiesto es de `519ef0d`. Actualizar la referencia.
4. **BOM nuevo en Install-NEVEN.ps1 (confirmed)**: el archivo pasa de empezar con `<#` a `EF BB BF`; no figura en el commit ni en el informe. Probablemente benigno (PowerShell 5.1 lo lee mejor con BOM), pero confirmar que fue intencional.
5. **Paso 4 de las pruebas en Excel (confirmed)**: con la imagen presente y sin `functions.jl` desplegado, la presencia de ayuda `fx` en J.* no distingue el estado de la rama del estado actual. El informe lo reconoce a medias; añadir una prueba sin imagen (renombrar la dll con Excel cerrado, restaurar después) si se quiere validar `import REPL` en producción.

</details>

<details>
<summary>Details</summary>

### Paper: seis líneas, sin desvíos

El diff de `NEVEN_Paper.tex` es 4 inserciones y 6 eliminaciones. Las líneas 110, 151, 252 y 591 reciben el texto aprobado (la 252 con cifras y la 591 con la opción B), y las filas 544 y 546 se eliminan. Se comparó carácter a carácter con la tabla del archivo de decisiones. El conteo de `---` es igual antes y después (2), así que no se añaden em-dashes. La única aparición restante de "sysimage" es la etiqueta de la fila 589 (`Post-Julia sysimage`), que la decisión del autor conserva. No quedan menciones de 415 MB.

### Resolución de conflictos y vendor

`vendor/LEEME.md` cambia solo las dos filas de `neven_lint.py` y `neven_lint_allowlist.json`. La lista blanca no aparece en el diff de la rama, así que el nuevo hash corrige un valor desfasado de master, como dice el commit `12f7dea`, y coincide con el archivo real. `functions.jl`, CF-15 y P3 (INV-CJ-04 más arranque `jl_init()` sin imagen) mantienen las dos intenciones. Los YAML de `neven-core` cargan con `yaml.safe_load`.

### Despliegue

El alcance es solo `C:\NEVEN\skills\neven-crear-funcion\` (12 reemplazos, 19 omitidos por idénticos). Que `functions.jl` quede fuera es una decisión documentada, pero deja un riesgo: si el instalador se reconstruye y alguien usa una máquina sin imagen antes de desplegar `functions.jl`, todas las J.* pierden la descripción y la ayuda por argumento (los tres ejecutados del commit `76eb6b1` muestran `description='nothing'` sin el import).

### Informe y pasos manuales

La sección 7 "Ronda 2" lista los conflictos, los dos bloqueos, la verificación y seis pasos manuales: estado 3/3, `J.ACP`, ayuda `fx`, SKILL con paquete instalado y ausente, y comprobación de que la imagen sigue en su lugar. Cubre lo pedido. El resto del documento se escribió antes del rebase y contradice la ronda 2 (ver issue 2).

### Pruebas

Los resultados provienen de los mensajes de commit y no se reejecutaron. No se probó el instalador en una máquina limpia ni el SKILL sin imagen en un Julia real de producción; el commit lo reconoce.

</details>

<details>
<summary>Archivos</summary>

Ver `git -C F:\ANTIGRAVITY\2026\NEVEN_wt_julia-sin-imagen diff 480da014039be1c00b86d88d93dffc32b800cc7e...HEAD`. Incluye también los dos commits de pdfs-referencias (21 PDFs en `src/libreria/DOCUMENTACION/R`, `.gitignore`, `.gitattributes`, instalador), que están en master `b7db86c`, posterior a 480da01.

</details>
