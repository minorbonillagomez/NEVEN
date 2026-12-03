# Runner único de tests de Python y recuento de especificaciones (B-02, B-21)

Cierra la Fase 0 con dos scripts: `run_python_tests.py` envuelve el pytest configurado en `pytest.ini` y `conftest.py`, y `count_spec_status.py` cuenta por script las casillas de las 27 especificaciones. El runner separa los 14 fallos de la base de los nuevos y los imprime en cada ejecución. El recuento de especificaciones reproduce los 207 de deuda real (`--expect 207`, rc=0). El coder registró ctest Release con 428 de 428 pasados y el runner con 479 recogidos, 465 pasados, 14 esperado-fallo, 0 nuevos y 0 saltados. No volví a ejecutar las suites.

Watch for: (1) el runner devuelve 0 si pytest termina interrumpido o sin recoger tests (probable, ver Issues 1); (2) los 207 salen de una tabla de clasificación escrita en el script, no de una regla derivada de los ficheros (confirmado); (3) 4 tests de `resolve_languages` se reescribieron al contrato de motores opcionales ya fusionado (confirmado, aceptable).

**Verdict**: APPROVED

## High-level view

B-02 reutiliza pytest y añade encima un envoltorio. `pytest.ini` usa el modo importlib porque hay dos `test_rag_queries.py` homónimos, y `conftest.py` define un `register_function` vacío en builtins para poder importar los módulos de ControlPython fuera del host. La lista de la base (`python_baseline_failures.txt`) contiene 14 ids, que el runner cuenta e imprime como esperado-fallo. Son los fallos que corresponden a B-03, que no se tocó. Los saltados y xfail se listan con su motivo y el recuento es 0.

B-21 clasifica cada especificación en una tabla del script y suma las casillas abiertas por grupo. Los totales coinciden con el plan: 207 de deuda, 43 implementadas sin cerrar, 50 ajenas, 28 superadas. Las 133 de NEVEN-SIM y enterprise quedan marcadas como "decisión de alcance pendiente", sin resolver la decisión (C-10). El script sale con 1 si aparece una especificación sin clasificar.

La rama no toca R, sidecars, YAML de ontología, CMake, C++, NEVEN-SIM ni hallazgos de seguridad. No hay credenciales, y el coder no hizo push ni merge. Los invariantes de p1..p4 no aplican a estos cambios.

<details>
<summary>Issues (4)</summary>

1. **Salida 0 sin tests o con interrupción** (likely) — `run_python_tests.py` solo trata los códigos 3 y 4 de pytest como fallo interno. Con código 2 (interrumpido) o 5 (nada recogido) puede devolver 0 con un recuento falso. Hacer que devuelva 2 si rc no es 0 ni 1, o si el total es 0.
2. **Tabla de clasificación fija** (confirmed) — los 207 son la suma de lo que la tabla `STATUS` etiqueta como deuda real, tomada de las notas de la auditoría. El script comprueba el recuento de casillas, no la clasificación. Indicar en el manual que añadir una especificación obliga a editar la tabla (el script ya falla si falta).
3. **Cuatro tests reescritos** (confirmed) — `test_start_studio_4_1.py` ahora espera conjunto vacío donde antes esperaba todos los motores. Coincide con el ciclo de motores opcionales ya fusionado, y el mensaje del primer commit decía "pendiente de decisión". Confirmar con el usuario que no queda duda sobre ese contrato.
4. **BOM eliminado del manual** (confirmed) — `Manual_de_mantenimiento.md` perdió el BOM de la línea 1, sin relación con el cambio. Es inocuo si el visor lee UTF-8, pero conviene restaurarlo o confirmarlo.

</details>

<details>
<summary>Details</summary>

### Cobertura del recuento y de lo oculto

Fallados y errores se imprimen con id y categoría. Cubre skip en setup y en call, xfail y xpass, y los fallos de colección (`--continue-on-collection-errors`). Los 14 de la base no se ocultan: cada ejecución los lista como `[esperado-fallo]`, y los que ya no fallan salen como `[obsoleto]`. La cuenta 465 + 14 = 479 es coherente. Falta un job de CI, que el plan menciona en B-02 pero el encargo no exige.

### Salida del runner

```
pytest.main -> Collector (outcomes por nodeid)
  -> bad = failed+error ; known = bad ∩ baseline ; new = bad − baseline
  -> rc 1 si new (o --strict y bad) ; 0 en otro caso
```

El hueco está en rc 2 y 5 de pytest, que no se tratan (Issue 1).

### conftest.py

Inyecta un `register_function` nulo en builtins, solo bajo pytest. Un test que dependa del registro real no lo detectaría, pero en la base esos tests ya no podían importar los módulos.

### Reescritura de tests de resolve_languages

Los cuatro tests pasan de "recurre a todos los motores" a "conjunto vacío con aviso". Esto sigue el comportamiento fusionado en `1c00254` y `8802c3c` (motores opcionales), no un cambio de código del coder. Los 14 que quedan siguen asignados a B-03.

</details>

<details>
<summary>File map</summary>

Diff completo: `git -C f:/ANTIGRAVITY/2026/NEVEN_wt_fase0 diff master...HEAD`

- `src/scripts/run_python_tests.py`: runner con recuento y separación base/nuevos.
- `src/scripts/count_spec_status.py`: recuento de especificaciones con `--json` y `--expect`.
- `src/pytest.ini`, `src/conftest.py`: configuración de pytest y stub de `register_function`.
- `src/tests/python_baseline_failures.txt`: 14 ids esperado-fallo.
- `src/docs/Contexto/Manual_de_mantenimiento.md`: comandos documentados (y BOM eliminado).
- `src/TaskPane/tests/test_start_studio_4_1.py`: 4 tests al contrato de motores opcionales.

</details>
