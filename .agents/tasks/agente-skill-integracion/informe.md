# Informe: SKILL neven-crear-funcion en el agente de Studio (etapas 1 y 2) y cierre de A-10

Rama `feat/agente-skill-integracion` en `F:\ANTIGRAVITY\2026\NEVEN_wt\agente-skill-integracion`, HEAD `5a6e7ea` tras el rebase sobre master `9c51cb9` (sección 10; antes base `9c75373`, HEAD `2e8e5f7`), árbol limpio. Sin push. No se tocó `C:\NEVEN`, ni Studio, ni Excel; no se llamó a ningún LLM real (LLM falso con `requests.post` parcheado, `FakePipe`, subprocess falso); no se leyeron claves; no se tocó CHAT.md, el paper, `julia_interface.cc`, `language_service.cc`, `PlutoManager.cc` ni `excel_visibility.h`. Nunca se ejecutó `Deploy-NEVEN.ps1 -Aprobado` contra `C:\NEVEN`.

## 0. Estado del despliegue (decisión del autor, 18-12): integrar y desplegar ahora
El autor decidió integrar y desplegar esta rama aunque el SKILL va en el siguiente paper (no se toca ningún `.tex`/`.bib`). La advertencia anterior sobre la Chart Gallery (Run bloqueado para R/Python/Julia por la sandbox) quedó resuelta con la D reducida (commit `0357236`, ahora rebasado): la galería permite ver, copiar e insertar en Run Script, y oculta Run para R/Python/Julia (prueba manual c, sección 10.6). El paquete `deploy\` se regeneró contra producción actual (sección 10). **No se ha ejecutado `-Aprobado`.**
## 1. Qué cambió (commits de `9c75373..HEAD`)

| Commit | Contenido |
|---|---|
| `f6616aa` | Creador (F1-1..F1-6): `startup\creador_funciones.py` (nuevo), `skill_loader.py` (4 funciones nuevas, API vieja intacta), `neven_http_server.py` (key del bridge y `prompt_id` validados, contexto y RAG delimitados, `/api/functions/create` retirado, endpoints `/api/creador/*`, modo creación en `/api/ai/chat`), `Install\prompts\creador_funciones.txt`, `catalog_loader.py` (ya no propone crear funciones ni `neven-install`), 4 archivos de pruebas, `tests\conftest.py` |
| `355a971` | A-10: `startup\sandbox_guard.py` (puerto de `SandboxVerifier.cc` e `InputSanitizer.cc`), `_handle_script` (403/503), `datalab_handler.py` (`validar_entradas`, escape de comillas en R y SQL), `scripts\medir_sandbox.py`, 181 pruebas |
| `4ff1310` | `TaskPane\creador-funciones.js` (panel y tarjeta), `taskpane.html` (panel en Data IA, sesión en el chat, se quita el bloque inline que nunca corría), `datalab.js` (se quita `neven-create-function`, fallback de KaTeX escapado, valla con guiones), `creador_funciones_check.js`, `test_creador_cliente_f1.py` |
| `869ea25` | Ontología P2 (INV-SB-02 corregida, INV-SB-11, INV-SB-12) y P3 (INV-TF-07), `SECURITY.md`, hash del LEEME del vendor |
| `6672619`, `ce7e96f` | Pruebas robustas frente a los sondeos del Package Manager Service; `medir_sandbox.py` con lectura y opciones |
| `0357236` | Chart Gallery D reducida (ver 0). También corrige «Insertar en el editor», que apuntaba a `#script-code` (no existe; es `#script-input`) |
| `1601b77` | Etapa 2: `instalar`, `revertir`, `preparar_instalacion`; endpoints `install/preview`, `install`, `rollback`; modal de instalación y de rollback; `test_creador_instalacion_f2.py` (48) y 4 casos node nuevos |
| `0e134e4` | Ontología INV-SB-10, `SECURITY.md` (instalación), `CHANGELOG.md` |

Hallazgos que el plan no preveía: (a) el bloque inline `_onCreateFunction` estaba dentro de `<script src="datalab.js">` y el navegador ignora ese cuerpo: nunca corría; (b) el fallback de KaTeX de `_markdownToHtml` insertaba el LaTeX del asistente sin escapar (HTML del modelo llegaba a `innerHTML`); corregido y probado; (c) `src\Ejemplos` no existe (los ejemplos están en `src\libreria\EJEMPLOS`); (d) `/api/rpivot` no recibe código del cliente (arma el R con filas de DuckDB y `max_rows`), por eso no se le aplicó `check_code`; (e) el servidor es `HTTPServer` de un solo hilo: dos peticiones HTTP no se solapan, el candado de instalación protege contra llamadas desde hilos.

## 2. Decisiones del autor y dónde quedaron

1. Retirar `/api/functions/create` y `neven-create-function`: hecho (responde 404; `test_functions_create_ya_no_existe_y_no_escribe`).
2. Carga B del SKILL: `skill_loader.get_skill_description/load_skill_full/load_skill_reference/build_skill_catalog_line`; descripción siempre; SKILL.md completo y referencia del paso solo en modo creación; `max_tokens ≥ 8000` y `timeout ≥ 180` solo ahí.
3. Carpeta de preparación `%USERPROFILE%\NEVEN-funciones\<Proc>\` con marcador de sesión.
4. Sobrescritura nunca: apertura exclusiva (`'xb'`) y rechazo si existe `usr_<Proc>.*` o `UC_<Proc>_*` en cualquier mayúscula.
5. Prueba de referencia: solo tras `archivos` (código completo), `confirmo_codigo` y hashes iguales; subprocess de lista, sin shell, carpeta temporal, límite 120 s (Julia 300 s), entorno mínimo.
6. A-10: aplicado a `/api/r|python|julia` y Data Lab; **sin excepciones**; casos legítimos bloqueados listados (sección 4).
7. Perfil de nube: aviso y `acepta_nube` obligatorio (cliente y servidor); perfil local sin aviso.
8. AgentService (5556): no se tocó.
9. Julia: categoría en memoria `Main._neven_categorias`: no requirió cambios aquí.
10. Restos del piloto en la raíz: no se tocaron.
11. Etapa 3: no se midió nada para el paper; guía en la sección 6.

## 3. Pruebas medidas

Comandos desde `...\src`, `PYTHONDONTWRITEBYTECODE=1`, `NEVEN_TEST_TIMEOUT=120`. Crudos en `raw\` (línea base) y `raw-fase1\`, `raw-fase2\` (esta entrega).

| Suite | Línea base `9c75373` (`raw\`) | Final HEAD `0e134e4` (`raw-fase2\`) |
|---|---|---|
| pytest | 1118 recogidos: 1108 passed, 4 failed, 6 skipped | `python -m pytest -q --tb=short --continue-on-collection-errors -p no:cacheprovider --deselect "TaskPane/tests/test_http_server_7_5.py::TestFunctionsEmptyForStoppedEngines"` (`run-fase2.ps1`): **1495 passed, 3 failed, 20 skipped, 7 deselected**, 529 s |
| node | 4 ficheros exit 0 | 5 ficheros exit 0 (`creador_funciones_check.js` 17 casos) |
| lint | `--enforce OK` | `--enforce OK`, exit 0 |

Fallos y causas:
- Final, 3 fallos: `test_http_server_6_1.py::...::test_julia_returns_503`, `test_http_server_6_5.py::TestNoPipeClientReturns503::test_julia_no_factory_503` y `::TestBrokenPipeReconnect::test_successful_reconnect_returns_result`. Pasan al correrlos solos (`23 passed, 10 skipped`) y habían pasado en la corrida completa anterior (`raw-fase1\`). Dependen de que haya o no un ControlJulia vivo con pipe real: durante la medición Studio y Excel relanzaban motores (PIDs de ControlJulia cambiaron entre corridas). No los atribuyo al código nuevo, pero no pude demostrarlo en una máquina sin motores.
- Deselected 7: la clase `TestFunctionsEmptyForStoppedEngines` (`test_http_server_7_5.py`) se cuelga con motores reales abiertos; comprobé que se cuelga igual en `9c75373` sin mis cambios (código de salida 3).
- Corrida anterior (`raw-fase1\`, HEAD `ce7e96f`): 1453 passed, 1 failed (`test_property_8_slots_always_serializable`, `FailedHealthCheck` de hypothesis por lentitud; solo da 20 passed), 15 skipped, 7 deselected.
- De la línea base: el fallo del LEEME del vendor quedó corregido; los 3 de `test_audiobook_server_prod01.py` (netstat y codificación de consola) pasaron en estas corridas pero dependen del entorno y no los toqué.

Pruebas nuevas (cuenta por archivo): `test_creador_inyeccion_f1` 31, `test_creador_flujo_f1` 79, `test_creador_seguridad_f1` 33, `test_skill_loader_b_f1` 24, `test_sandbox_guard` 109, `test_sandbox_http_a10` 72, `test_creador_cliente_f1` 12, `test_creador_instalacion_f2` 48, más `creador_funciones_check.js`.

Paquete de despliegue (`deploy\`; salidas en `dryrun.log`, `rollback-dryrun.log`, `test-deploy-temp.log`, `snap-antes.txt`, `snap-despues.txt`):
- `New-Manifest.ps1` rc 0: 38 archivos a desplegar (34 `replace`, 4 `copy`), 6 omitidos por ser idénticos.
- `Deploy-NEVEN.ps1 -DryRun` rc 0 y `-Rollback -DryRun` rc 0; comparación de hash de `C:\NEVEN\{startup,taskpane,prompts,skills\neven-crear-funcion}` antes y después: 0 diferencias y sin carpeta `C:\NEVEN_backup_*` nueva. Con Studio vivo avisa y no lo detiene; con Excel abierto avisa (en real se niega).
- `test-deploy-temp.ps1` (copia temporal con rutas cambiadas, nunca `C:\NEVEN`): sin parámetros rc 1; Excel simulado rc 1; Studio simulado sin `-ConfirmoStudio` rc 1; `-DryRun` no cambia nada; despliegue real rc 0 con hash correcto de los 38 y backup fiel; segundo despliegue rechazado; `-Rollback -Aprobado` deja la copia idéntica por hash al estado previo; rollback tras editar un archivo desplegado se niega.
- Producción coincide con `master` salvo fin de línea en los 34 archivos a reemplazar (prod mezcla LF y CRLF; `prodEqualsBase` compara normalizando); el SKILL desplegado hoy es la versión previa de `master`.

No pude medir: el comportamiento dentro de Excel, del SKILL con un LLM real, y la interfaz con WebView2 (el panel se probó con un DOM simulado en node).

## 4. Medición de la sandbox (A-10)

`python scripts\medir_sandbox.py` → `sandbox-medicion.md`: **3 484 casos, 774 bloqueados**, sin excepciones. Tras reescribir el texto de 6 ejemplos (sección 9): **768 bloqueados** (`sandbox-medicion-post.md`); la tabla de abajo es la medición original.

| Fuente | Casos | Bloqueados |
|---|---:|---:|
| ejemplos `libreria\EJEMPLOS` | 25 | 7 |
| snippets de Run Script | 6 | 0 |
| códigos de pruebas existentes (×3 lenguajes) | 90 | 0 |
| parámetros de texto de Data Lab | 117 | 0 |
| galería (anyplot): R / Julia / Python | 325 / 325 / 2 596 | 325 / 325 / 117 |

Run Script, Data Lab y Data IA: 0 bloqueados. Reglas más frecuentes en la galería: `library()`, `Sys.getenv`, `ENV`, `importlib`, `do.call`, `os.chdir`, `shutil`. No verifiqué si la galería ejecuta hoy con éxito esos scripts.

Los 7 ejemplos de `libreria\EJEMPLOS` (`ejemplos-bloqueados.md`; los 6 de comentarios ya se corrigieron, hoy solo queda `quarto_functions.py`): en 6 el texto que dispara la regla está en un comentario o docstring (la sandbox no distingue); solo `Python\quarto_functions.py` tiene una llamada real a `subprocess.run`.

| Ejemplo | Regla | Propuesta (aplicada salvo `quarto_functions.py`) |
|---|---|---|
| `Benchmarks\benchmark_latencia.R` | `source()` (comentario línea 2) | cambiar el comentario; esa celda ya la bloquea el XLL |
| `Benchmarks\benchmark_latencia.py` | `exec()` (comentario línea 2) | igual |
| `Julia\excel-scripting.jl` | acento grave (comentario línea 49) | usar comillas |
| `Notebooks\excel_dashboard.jl`, `excel_data.jl` | acento grave en docstring | usar comillas; son notebooks de Pluto (coordinar con ese trabajo) |
| `R\excel-scripting.r` | `paste` + `sys`/`shell` en un comentario | reescribir la frase |
| `Python\quarto_functions.py` | `subprocess` real | sin excepción; dejarlo como referencia, no como ejemplo de Run Script |

No hay una excepción segura para comentarios (la sandbox no analiza sintaxis). Con las 6 ediciones de texto quedaría bloqueado solo `quarto_functions.py`.

## 5. Límites honestos

- La sandbox es una lista de bloqueo sobre texto, no un sandbox completo (misma advertencia que el `.cc`); un atacante decidido puede evadirla. Por HTTP se aplica la lista del lenguaje y no la de los tres a la vez (desviación deliberada documentada en `SECURITY.md`).
- El SKILL no se probó con un LLM real; el modo creación, el prompt y el protocolo `neven-funcion-paquete` solo se probaron con respuestas simuladas.
- El verificador no revalida funciones ya instaladas; `install/preview` lo repite sobre los archivos de la sesión.
- El comportamiento en Excel (registro de la función tras reiniciar, `=R.Proc(,,,,,0)`) no se probó.
- «Excel cerrado» se decide con `tasklist`; si no se puede ejecutar, se asume abierto.
- `catalog_loader.py` también se despliega (el plan no lo preveía); sin él el chat seguiría ofreciendo `neven-install`.
- Sin `sandbox_guard.py` junto a `datalab_handler.py`, Data Lab y `/api/r|python|julia` fallan cerrado (503).

## 6. Guía corta para pilotear en el futuro paper (decisión 11; aquí no se midió nada)

Qué registrar por sesión: modelo y perfil (`GET /api/creador/info` devuelve `proveedor`, `modelo`, `nube`; no devuelve claves), tokens (`tokens_used` de cada respuesta de `/api/ai/chat`), correcciones (`estado.iteracion` de 0 a 3), pasos aprobados (`estado.aprobados`), código de salida y tiempo del verificador y de la prueba (`resultado.rc`, `tiempo_s` de `verify` y `test`) y los archivos finales (`estado.archivos` con sha256).

Dónde sale cada dato: respuestas JSON de `/api/creador/*` y `/api/ai/chat`; el log del servidor (`[Creador] instalada ...`, `[Sandbox] ... bloqueado`); la carpeta de preparación `%USERPROFILE%\NEVEN-funciones\<Proc>\` con `.neven-sesion.json`; el respaldo `C:\NEVEN\backup\creador-<fecha>-<Proc>\manifest.json`.

Entre ensayos: «Cancelar y borrar la sesión» (`/cancelar`), un nombre libre nuevo, y `rollback` de la instalación anterior con Excel cerrado (borra la carpeta de preparación a mano si se quiere repetir el mismo nombre: el servidor se niega con `carpeta_ajena`). Comparar con `piloto\*\mediciones.md` del trabajo skill-funciones usando las mismas columnas. No se ha medido nada con el agente de Studio.

## 7. Pruebas manuales en Excel y Studio (solo cuando el autor autorice el despliegue)

1. Esperar la decisión del autor sobre la galería (sección 0) y regenerar el manifiesto.
2. Con Excel cerrado: `deploy\Deploy-NEVEN.ps1 -DryRun`; revisar el aviso de Studio.
3. El orquestador, con autorización: `Deploy-NEVEN.ps1 -Aprobado -ConfirmoStudio`, y reiniciar Studio. Recargar el TaskPane (Ctrl+F5).
4. Data IA: botón «Crear función NEVEN». Con perfil de nube debe salir el aviso y no enviarse nada hasta «Acepto»; con perfil local no hay aviso.
5. Escribir un pedido pequeño, aprobar; comprobar nombre libre; evaluar librerías; elegir motor; pedir al agente los archivos; pulsar «Preparar archivos» en la tarjeta del chat; «Ver el código completo»; aprobar; «Ejecutar prueba…» (el modal muestra el código); verificador; aprobar.
6. «Preparar instalación»: el modal lista los dos archivos con sha256. Con Excel abierto, «Instalar» queda deshabilitado. Cerrar Excel, «Volver a comprobar», teclear el nombre, «Instalar». Ver el aviso de reinicio.
7. Abrir Excel y escribir `=R.<Proc>(,,,,,0)` (o `J.`/`P.`): debe mostrar la ayuda.
8. Volver a Studio: «Deshacer (rollback)» con Excel cerrado; abrir Excel y comprobar que la función ya no está.
9. Comprobar que Run Script (`1+1`, `summary(dataset)`), Data Lab y Data IA siguen funcionando.
10. Bloqueo de sandbox: en Run Script pegar `system('calc')` en R; el servidor responde 403 `sandbox_bloqueado` con el motivo. Qué texto muestra la pantalla de Run Script con ese 403 no se probó.
11. Galería: según la decisión del autor.

## 8. Cómo revertir el despliegue

`Deploy-NEVEN.ps1 -Rollback -Aprobado -ConfirmoStudio` (con Excel cerrado; restaura los archivos reemplazados (31 en el manifiesto actual) desde `C:\NEVEN_backup_<fecha>\`, borra los 4 nuevos (creador_funciones.py, sandbox_guard.py, creador-funciones.js, creador_funciones.txt) si siguen idénticos y limpia `startup\__pycache__`; se niega si alguno cambió después). Luego reiniciar Studio y Excel. Una función instalada por el agente se revierte desde el panel o a mano (borrar `usr_<Proc>.*` y `UC_<Proc>_*` de `C:\NEVEN\functions`; el respaldo queda en `C:\NEVEN\backup`).

## 9. Correcciones de la revisión final (cinco hallazgos)
Commit `2e8e5f7` sobre `0e134e4`. Las decisiones las tomó el orquestador por delegación del autor. Pruebas de cierre (motores y Excel cerrados; ver abajo): pytest completo **1539 passed, 1 skipped, 7 deselected, 0 failed** (555 s, mismo comando y mismo `--deselect` que en la sección 3); node, 5 ficheros exit 0; `neven_lint.py --enforce` OK.
| # | Hallazgo | Estado | Qué se hizo |
|---|---|---|---|
| 1 | `/api/save_script` escribe y sobrescribe en `functions\` sin respaldo ni Excel; INV-SB-10 decía que `install` era el único camino | Corregido | Decisión: no se quita la función (es la acción manual del editor Run Script). INV-SB-10, el docstring de `creador_funciones.py`, `SECURITY.md` y `CHANGELOG.md` dicen ahora que `install` es el ÚNICO camino para funciones propuestas por el agente y que `save_script` es la acción manual del usuario. Nuevo `creador_funciones.respaldar_antes_de_guardar`: si el destino está en `functions\` y ya existe, copia el archivo a `backup\guardar-<fecha>-<n>\` con `manifest.json` (SHA-256 del contenido anterior) antes de escribir; si no puede respaldar, no guarda (500). La semántica con Excel abierto no cambió (se guarda igual; hay prueba). El editor sigue funcionando: la respuesta solo suma `respaldo` y `respaldo_sha256`. Los respaldos `guardar-*` no son aceptados por el rollback del creador (prueba). 7 pruebas nuevas. |
| 2 | Tres fallos de `test_http_server_6_1`/`6_5` sin demostrar | Demostrado, sin cambio de código | Con Excel, Studio y los motores cerrados, `TaskPane/tests/test_http_server_6_1.py` + `6_5.py` completos: **33 passed en la rama (`0e134e4`) y 33 passed en un worktree temporal de `9c75373`**; resultado idéntico. No se vuelve a observar el fallo, que apareció en la corrida con un ControlJulia vivo (y con un `ControlJulia` de otro trabajo, de `F:\temp\neven-etapa0`, vivo al empezar esta tarea, que terminó antes de correr las pruebas). No reproduje el fallo con un motor vivo (no se iniciaron motores), así que la causa «ControlJulia vivo» sigue siendo la explicación probable pero no una medición; lo que sí está medido es que sin motores la rama y `9c75373` pasan igual. No había otro pytest ni Studio en marcha. Crudos: `raw-fase3\` no existe (se corrió en consola); resultados en el commit. |
| 3 | Rollback con `proc` vacío hacía coincidir `uc_` con cualquier `UC_*` | Corregido | `revertir` exige que `proc` del manifiesto cumpla `PROC_RE` y sea igual al sufijo del `id_instalacion`; si no, 409 `manifiesto_invalido` antes de tocar nada. Prueba con `""`, `"mifuncion"`, `"Otra"`, `"Mi*"`, `"Mi Funcion"`, `None`, `5`, `"M"` y manifiesto sin `proc`: no borra nada ni escribe `rollback.json`; con el `proc` correcto sigue revirtiendo. |
| 4 | Verificador sin timeout propio y procesos huérfanos | Corregido | `verificar_funcion.correr_simulador` usa `Popen` con límite propio (`TIMEOUT_SIMULADOR_S` = 100 s, menor que los 120 s de Studio) y, al agotarse, `taskkill /F /T` del árbol. El mismo tratamiento en `creador_funciones._runner_real` (verificador y prueba de referencia): antes `subprocess.run` mataba solo al padre. Pruebas con procesos reales: un padre que lanza un nieto de 300 s se interrumpe a los 3 s y el nieto muere (simulador y runner); sin agotarse, conserva rc y salida. `test_runner_real_usa_lista_sin_shell` se adaptó de `subprocess.run` a `Popen` con las mismas aserciones. No se probó con `Rscript` ni `julia` reales. |
| 5 | La confirmación por clic no es una garantía criptográfica (SEC-04) | Documentado | `SECURITY.md` (sección de instalación): el token está en el HTML del origen 5555, cualquier HTML o JavaScript de ese origen podría llamar a `install/preview` e `install`; el clic no prueba que el usuario lo hizo. Mitigaciones listadas: nonce de un solo uso, nombre tecleado, Excel cerrado, sin sobrescritura, texto como `textContent` y delimitado, pasos aprobados en el servidor. Se cierra con SEC-04. |
Ejemplos bloqueados por la sandbox: se reescribió el texto (no la sandbox, sin excepciones) de 6 de los 7: `Benchmarks\benchmark_latencia.R` y `.py` (el comentario ya no llama a `source(`/`exec(`; además esas instrucciones ya no funcionaban), `Julia\excel-scripting.jl` (comillas en vez de acento grave), `Notebooks\excel_dashboard.jl` y `excel_data.jl` (acentos graves y bloques con ``` sustituidos por comillas y bloques con sangría; en `excel_data.jl` había más acentos graves de los que listaba `ejemplos-bloqueados.md`; son notebooks de Pluto y no se abrieron en Pluto), `R\excel-scripting.r` (frase del comentario). `Python\quarto_functions.py` no se tocó: su `subprocess.run` real queda bloqueado por la sandbox si se pega en Run Script; se usa la función Quarto de NEVEN. Medición: 774 → 768 bloqueados; en `libreria\EJEMPLOS` quedan 1 de 25.
Corridas (motores y Excel cerrados; sin otro pytest en marcha):
| Corrida | Resultado |
|---|---|
| Rama, completa, antes de adaptar el test del runner | 1537 passed, 2 failed (`test_runner_real_usa_lista_sin_shell`, que mockeaba `subprocess.run`, y `test_busy_port_makes_the_server_exit_with_a_visible_error`, tiempo agotado de 40 s en el servidor de audiolibros), 1 skipped |
| `9c75373`, completa, mismo comando | 1109 passed, 1 failed (`test_leeme_lista_los_hash`, ya corregido en la rama), 1 skipped, 7 deselected |
| Rama `2e8e5f7`, completa | **1539 passed, 1 skipped, 7 deselected, 0 failed** |
| `test_creador_flujo_f1` + `test_audiobook_server_prod01` aislados | 117 passed (el de audiolibros pasa solo; es sensible a la carga y al entorno, no lo toqué) |
| `6_1` + `6_5` rama / `9c75373` | 33 passed / 33 passed |
`7_5 TestFunctionsEmptyForStoppedEngines` sigue deseleccionado como en las corridas anteriores; no se volvió a comprobar sin motores.
El manifiesto de `deploy\` se regeneró con `New-Manifest.ps1` sobre `2e8e5f7` (rc 0, 38 archivos: 34 `replace`, 4 `copy`, 6 omitidos por idénticos; solo cambia `verificar_funcion.py` entre los archivos desplegados, y `creador_funciones.py` y `neven_http_server.py`). Los ejemplos de `libreria\EJEMPLOS` no forman parte del paquete. No se ejecutó `Deploy-NEVEN.ps1` en ningún modo contra `C:\NEVEN` en esta vuelta, no se copió nada a `C:\NEVEN`, no se inició ni paró Studio ni Excel. La advertencia de la sección 0 (galería) sigue vigente.
## 10. Rebase sobre master 9c51cb9, verificación, revisión y paquete de despliegue (18-12)
### 10.1 Resultado del rebase
Rama original HEAD `2e8e5f7` (base `9c75373`, 10 commits). Resultado: 10 commits sobre master `9c51cb9` más 1 commit de ajuste de prueba. HEAD final de la rama: `5a6e7ea`. Sin push.
Conflictos y resolución (detalle en `rebase-conflictos.md`):
1. `src/skills/neven-crear-funcion/scripts/vendor/LEEME.md` (commit de ontología P2/P3 y hash del LEEME). Master trae hashes nuevos de `excel_visibility.h`, `listar_funciones_excel.py`, `neven_lint.py` y `neven_lint_allowlist.json`; la rama traía los anteriores. Se tomó el lado de master y se recalcularon los hashes de los 7 archivos vendor; el recálculo no cambió ninguna línea (ya coincidían, los 7 son byte-idénticos a sus originales).
2. `scripts/verificar_funcion.py`, `correr_simulador`. Master pasa siempre `--sysimage` (con `""` si la imagen opcional no existe) y usaba `subprocess.run`; la rama añadió límite propio (`TIMEOUT_SIMULADOR_S`), `Popen` con grupo de procesos y `matar_arbol`. Se conservaron ambos: la línea `--sysimage` de master seguida del bloque Popen/timeout de la rama.
3. Consecuencia semántica sin conflicto de texto: `test_verificador_pasa_la_imagen_al_simulador_solo_si_existe` (de master) simulaba `subprocess.run`; el código combinado usa `Popen`. Se adaptó la prueba con una clase falsa de `Popen`, con la misma comprobación (`--sysimage ""` sin imagen, ruta con imagen). Es el commit `5a6e7ea`.
Auto-merge revisado sin solapes: `neven-ontology-p3.yaml`, `evaluar_entorno.py`, `references/librerias.md` y los aliases de `neven_http_server.py`.
### 10.2 Verificación
Build en `F:\ANTIGRAVITY\2026\NEVEN_wt\build-agente` (fuera del repo). Las ramas no cambian C++. Para configurar se copiaron `.lib/.exp` ignorados por git a `src/ControlR/lib` y `src/ControlJulia/lib`; no se tocó `C:\NEVEN`.
| Comprobación | Resultado |
|---|---|
| `ctest -C Release` | 527/527 pasan |
| `python src/scripts/neven_lint.py` | exit 0 |
| `node --check` (chart-gallery.js, creador-funciones.js, datalab.js, lang/en.js, lang/es.js, tests/js/creador_funciones_check.js) | OK |
| pytest `src/tests` + `src/TaskPane/tests`, corrida completa antes del ajuste | 1525 passed, 6 skipped, 2 failed |
| `test_verificador_pasa_la_imagen...` | Fallaba por el punto 3 de 10.1; corregido. Pasa (57 passed junto con `test_verificador_timeout_f2`) |
| `test_creador_flujo_f1.py::test_modo_creacion_sube_max_tokens_y_timeout_solo_ahi` | Falló en la corrida completa (lectura de socket, 662 s, bajo carga); el archivo solo: 79 passed. Se considera intermitente por carga; no se reejecutó con Studio detenido |
Pruebas omitidas (6 skipped) y fallidas: ninguna se omitió ni se deseleccionó por el Studio vivo en el puerto 5555 (según `rebase-conflictos.md`: «No se salto ninguna prueba por Studio en 5555»). Los 6 skipped son los que el propio código de pruebas marca como omitidos; el registro no los desglosa. El pendiente es la reejecución completa con Studio detenido, que no se hizo en esta tarea.
### 10.3 Revisión independiente
Veredicto: **APPROVED**, sin bloqueadores (`rebase-review.md`). Revisó el flujo de instalación y rollback (token, Host/Origin, nonce de un solo uso, hashes iguales a la vista previa, nombre tecleado, Excel cerrado, sin sobrescritura, confinamiento a `usr_<Proc>.ext` y `UC_<Proc>_<Motor>.json`), la coherencia de las resoluciones de conflicto, la codificación (sin BOM en los archivos cambiados) y que el diff no incluye `.tex`/`.bib`. Observación no bloqueante: el fallo intermitente citado arriba.
### 10.4 Paquete de despliegue regenerado
`deploy\New-Manifest.ps1` se ejecutó sobre `5a6e7ea` contra los hashes actuales de `C:\NEVEN` (que ya incluyen lo desplegado por `fix-referencias-lint-pluto` y `julia-sin-imagen`). Resultado: **35 archivos a desplegar (31 replace, 4 copy), 9 omitidos por ser idénticos a producción**. Ningún archivo marcó «producción difiere de master». `neven_julia_OLD.dll` no se tocó (tamaño y fecha iguales antes y después; el paquete no la menciona). Alcance: `startup\`, `taskpane\` (con `lang\`), `prompts\` y `skills\neven-crear-funcion\`. No toca `neven-config.json`, `aliases.json`, `startup.r`, binarios ni `functions\`.
| Ejecución | Resultado |
|---|---|
| `Deploy-NEVEN.ps1 -DryRun` (`deploy\dryrun.log`) | exit 0, «DRY RUN completado: sin errores» |
| `Deploy-NEVEN.ps1 -Rollback -DryRun` (`deploy\rollback-dryrun.log`) | exit 0, «DRY RUN completado: sin errores» |
Avisos del DryRun (esperables, no son errores): `EXCEL.EXE` estaba en ejecución (en real el script se negaría) y había un Studio vivo (python, servidor de Studio). Tras los DryRun no se creó ningún directorio de respaldo. No se ejecutó `-Aprobado`, no se copió nada a `C:\NEVEN`, no se iniciaron ni pararon Excel, Studio ni procesos Control*.
Los archivos `snap-*.txt` y `test-deploy-temp.log` de `deploy\` son de la corrida anterior y no se regeneraron.
### 10.5 Studio DEBE reiniciarse después del despliegue
Los `.py` de `startup\` (`neven_http_server.py`, `creador_funciones.py`, `sandbox_guard.py`, `skill_loader.py`, `datalab_handler.py`, `catalog_loader.py`) se cargan al arrancar el servidor. Sin reiniciar Studio seguirá corriendo el código anterior, aunque los archivos ya estén copiados. Pasos: cerrar Excel, `Deploy-NEVEN.ps1 -Aprobado -ConfirmoStudio`, reiniciar Studio, abrir Excel y recargar el TaskPane (Ctrl+F5).
### 10.6 Pasos de prueba manual para el autor
**(a) El chat de Data IA usa el SKILL para proponer una función `usr_` nueva, la muestra para aprobación, escribe solo tras aprobarla y la función queda registrada en Excel**
1. Con Excel cerrado, desplegar y reiniciar Studio (10.5). Abrir Excel y el panel de Studio, pestaña Data IA.
2. Pulsar «Crear función NEVEN». Con perfil de nube debe aparecer el aviso y no se envía nada hasta pulsar «Acepto»; con perfil local no hay aviso.
3. Pedir una función pequeña (por ejemplo, una regresión Box-Cox en R). Comprobar que el agente propone un nombre libre, evalúa librerías y pide elegir motor.
4. Pedir los archivos. Pulsar «Preparar archivos» en la tarjeta del chat y «Ver el código completo»; debe mostrar `usr_<Proc>.R` y `UC_<Proc>_R.json`. Comprobar que todavía no existe nada en `C:\NEVEN\functions`.
5. Aprobar, ejecutar la prueba de referencia y el verificador, y aprobar el resultado.
6. «Preparar instalación»: el modal lista los dos archivos con sha256. Con Excel abierto, «Instalar» debe estar deshabilitado. Cerrar Excel, «Volver a comprobar», teclear el nombre de la función y pulsar «Instalar». Solo entonces deben aparecer los archivos en `C:\NEVEN\functions`.
7. Abrir Excel y escribir `=R.<Proc>(,,,,,0)`: debe mostrar la ayuda. Probar la función con datos y comprobar que aparece en el asistente de funciones.
**(b) El rollback funciona**
1. En Studio, con Excel cerrado, abrir «Deshacer (rollback)» de la función instalada y confirmar.
2. Comprobar que `usr_<Proc>.*` y `UC_<Proc>_*` desaparecieron de `C:\NEVEN\functions` y que el respaldo sigue en `C:\NEVEN\backup`.
3. Abrir Excel: la función ya no debe estar disponible.
4. Para deshacer el despliegue completo: `Deploy-NEVEN.ps1 -Rollback -Aprobado -ConfirmoStudio` con Excel cerrado, y reiniciar Studio y Excel.
**(c) En la Chart Gallery, Run está oculto para R/Python/Julia**
1. Abrir la Chart Gallery en el TaskPane (Ctrl+F5 antes).
2. Elegir un gráfico de R, uno de Python y uno de Julia: no debe aparecer el botón Run. Deben seguir disponibles ver código, copiar e insertar en Run Script.
3. «Insertar en el editor» debe poner el código en Run Script (`#script-input`). Pulsar Run allí con `1+1` y `summary(dataset)` debe seguir funcionando.