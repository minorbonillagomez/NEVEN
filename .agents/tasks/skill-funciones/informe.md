# Informe: SKILL `neven-crear-funcion` (creación de funciones de Excel con el agente de IA del usuario)

Rama `skill-funciones`, worktree `F:\ANTIGRAVITY\2026\NEVEN-wt\skill-funciones`. No se copió nada a `C:\NEVEN`, no se ejecutó `Deploy-NEVEN.ps1` (solo `-DryRun` y una copia temporal con rutas cambiadas), no se tocó `src\docs\Paper` ni `CHAT.md`.

## 1. Diseño del SKILL

**Alcance (decisiones del autor, `decisiones-autor.md`).** El SKILL solo agrega funciones a `C:\NEVEN\functions`, como lo haría el usuario a mano. No modifica NEVEN. Antes de escribir código evalúa qué librerías necesita la función y si están instaladas. Es un SKILL estándar, sin adaptadores para otras herramientas.

**Formato.** Sigue la especificación Agent Skills (https://agentskills.io/specification, consultada el 16-12-2026): carpeta con `SKILL.md` y frontmatter YAML; `name` igual a la carpeta (`neven-crear-funcion`, minúsculas y guiones, hasta 64 caracteres); `description` de 1 a 1024 caracteres que dice qué hace y cuándo usarlo; `compatibility` hasta 500; `metadata` solo con claves y valores de texto (`version`, `autor`, `fuente`); carpetas opcionales `scripts/`, `references/` y `assets/`; carga progresiva (metadatos, cuerpo de `SKILL.md`, recursos a pedido); cuerpo de menos de 500 líneas (`SKILL.md` tiene 154) y referencias a un nivel de profundidad. La nota del autor atribuye el estándar a Anthropic; esa atribución no se verificó aquí, solo el contenido de la especificación.

**Contenido** (`src/skills/neven-crear-funcion/`):

| Parte | Función |
|---|---|
| `SKILL.md` | Seis límites que no admiten excepción y nueve pasos: entender el pedido, elegir el nombre libre, evaluar librerías, fijar la firma, escribir el código con plantilla, escribir el sidecar, probar contra una referencia, verificar el contrato, entregar |
| `references/` | `contrato.md`, `motores.md`, `librerias.md`, `sidecar.md`, `excel.md`: el contrato de funciones (`src/docs/CONTRATO_FUNCIONES.md`) condensado, con restricciones por motor |
| `assets/plantillas/` | Plantillas R, Julia y Python con sus sidecars |
| `assets/ejemplos/` | Dos ejemplos resueltos (`J.ResolverEDO`, `R.RegresionBoxCox`) con prueba contra referencia |
| `scripts/evaluar_entorno.py` | Solo lectura. Localiza R, Julia y Python que usa NEVEN y dice si cada paquete está instalado. En Julia informa por paquete el estado (`imagen`, `stdlib`, `instalado` o `ausente`) y la versión, con `julia -J neven_julia.dll` sin fijar `JULIA_PROJECT`, el mismo entorno que ControlJulia |
| `scripts/verificar_funcion.py` | Arma un repositorio espejo temporal con `C:\NEVEN\functions` más el archivo nuevo, corre el lint (CF-01 a CF-17, sin CF-15, que sustituye la revisión `PAQUETES` de Julia) y el simulador de registro en modo estricto, y filtra el resultado a la función nueva. Comprueba además el sidecar, la colisión de nombre y una revisión de patrones prohibidos (`SEGURIDAD`) |
| `scripts/vendor/` | Copias exactas de `neven_lint.py`, `simular_registro.py` y sus dependencias, porque producción no las trae |

**Decisiones de diseño relevantes.** (a) El SKILL escribe borradores y la prueba en `%USERPROFILE%\NEVEN-funciones\<Proc>\` y solo copia a `C:\NEVEN\functions` los dos archivos finales, sin reemplazar nada. (b) Los tres documentos antiguos de `C:\NEVEN\functions` (`COMO_AGREGAR_FUNCIONES.md`, `AGENT_INSTRUCTIONS.md`, `SIDECAR_FORMAT.md`) están desactualizados respecto del contrato y el SKILL ordena no seguirlos. (c) En Julia, ni el SKILL ni NEVEN instalan paquetes (decisión del autor del 16-12-2026, subsección siguiente). Medido en la máquina de desarrollo con `evaluar_entorno.py`: `DifferentialEquations`, `OrdinaryDiffEq`, `Optim` y `GLM` están `ausentes`; `Roots` y `StaticArrays` están en la imagen; `Pluto` está `instalado` fuera de la imagen. (d) La prueba contra un valor de referencia es obligatoria (propuesta del orquestador que el autor no objetó; conviene que el autor la confirme). (e) La revisión `SEGURIDAD` detecta usos directos de lo prohibido; no ve llamadas indirectas por nombre en texto, de modo que el control principal es la revisión del código por el agente.

### Paquetes de Julia: lo que instala el usuario y lo que hace el SKILL

Decisión del autor (16-12-2026, `decisiones-autor.md`): NEVEN y el SKILL no instalan paquetes de Julia, nunca. La instalación y su responsabilidad son del usuario. La investigación `paquetes-julia\informe.md` mostró que la sysimage no restringe nada (ControlJulia usa el entorno y el depot del usuario) y que CF-15 es una regla de la biblioteca distribuida de NEVEN, no un límite del motor. Por eso se corrigió la afirmación anterior de que `DifferentialEquations` está prohibido.

- **Evaluar.** `evaluar_entorno.py` da el estado de cada paquete: `imagen` y `stdlib` se usan con `using` en el nivel superior; `instalado` (fuera de la imagen) y `ausente` se cargan de forma perezosa dentro de la función con `Base.identify_package`, `Base.require` y `Base.invokelatest`.
- **Avisar.** Si el paquete falta, la función devuelve `#NEVEN! J.Proc: Falta el paquete X. Instálelo en su Julia (consola con Excel cerrado: julia -J <ruta>\neven_julia.dll -e "using Pkg; Pkg.add(\"X\")") y reinicie Excel.` El agente le dice al usuario, en la conversación, el comando, cuánto suele tardar y ocupar (`DifferentialEquations` u `OrdinaryDiffEq`: 10 a 14 min, unos 1 GB, primera carga de 35 a 44 s, según `paquetes-julia\informe.md`) y que la instalación es suya. No ejecuta el comando ni propone `J.Instalar` como vía propia; lo menciona como opción del usuario solo para paquetes pequeños.
- **Verificar.** `verificar_funcion.py` ya no exige CF-15 a funciones de usuario (queda en `EXCLUIDAS`) y agrega la revisión `PAQUETES`: `using` de nivel superior de un paquete ausente es un error; de uno instalado fuera de la imagen es un aviso que recomienda la carga perezosa; la carga perezosa de un paquete ausente es un aviso. Los patrones prohibidos de `Pkg.` se mantienen.
- **Asimetría.** En R y Python la instalación sí está contemplada en NEVEN (`R.Instalar`, `P.Instalar`) y el SKILL la propone con confirmación del usuario. En Julia la resuelve el usuario. Debe mencionarse en el paper (decisión 3 del autor).
- **Contrato y lint.** `CONTRATO_FUNCIONES.md` (fila CF-15 y una nota sobre librerías) distingue la biblioteca de NEVEN de las funciones de usuario. El comentario de `neven_lint.py` explica que el motivo de CF-15 es la portabilidad; el comportamiento del lint no cambió.
- **Pendiente de la investigación** (no implementado aquí): D4 (respuesta desfasada en el pipe tras un `timeout waiting for Julia response`), D5 y D6 (autor: OK, y Pluto embebido en el TaskPane como evaluación futura).

## 2. Piloto

En cada piloto un agente aplicó `SKILL.md` paso a paso sin abrir `assets/ejemplos/` (que contiene funciones análogas). No había interlocutor humano: los supuestos del paso 1 quedaron registrados en cada `transcripcion.md`. Fuente de todas las cifras: `piloto\julia\mediciones.md` y `piloto\r\mediciones.md`, y las salidas `salida_*.txt` que las respaldan.

### Prompts exactos

Julia (`piloto\julia\prompt.md`):

> Quiero una función en Excel que resuelva un sistema de ecuaciones diferenciales que yo defina: le doy las condiciones iniciales, los parámetros y el intervalo de tiempo, y me devuelve la trayectoria (tiempo y valores de cada variable) para graficarla.

R (`piloto\r\prompt.md`):

> Tengo una columna de resultados que siempre es positiva y está muy sesgada, y varias columnas explicativas. Quiero una función en Excel que estime la regresión con transformación Box-Cox: que busque sola el mejor lambda por máxima verosimilitud y me devuelva el lambda con su intervalo de confianza, los coeficientes y sus errores estándar.

### Resultado

| | Julia: `J.TrayectoriaEDO` | R: `R.RegresionBoxCoxMV` |
|---|---|---|
| Motor y versión | Julia 1.12.6 con `-J C:\NEVEN\neven_julia.dll` | R 4.6.1; MASS 7.3.65, car 3.1.5 |
| Librerías decididas | Ninguna (Dormand-Prince 5(4) propio con `Base`); `DifferentialEquations` y `OrdinaryDiffEq` están `ausentes` y el SKILL no instala paquetes de Julia (el integrador propio evita una instalación de 10 a 14 min y 1 GB) | Solo R base (`stats`); MASS y car solo como referencia en la prueba |
| Verificador del contrato a la primera | Sí (1 ejecución, `CUMPLE`) | Sí (1 ejecución, `CUMPLE`) |
| Prueba contra referencia a la primera | No: falló 1 de 25 comprobaciones; pasó en la ejecución 2 (25 de 25) | No: 3 ejecuciones (52 OK, 0 FALLA en la tercera) |
| Iteraciones de corrección | 1, en el código de la función (ámbito de la variable `f` en el analizador de ecuaciones) | 2, ambas en el script de prueba; el código de la función no cambió tras su primera ejecución |
| Nombre libre a la primera | Sí | Sí (`RegresionBoxCox` también estaba libre, se descartó por ser el del ejemplo del SKILL) |
| Casos de error probados | 15, todos con mensaje `#NEVEN! J.TrayectoriaEDO: ...` de hasta 300 caracteres | 17, todos con mensaje de una línea de hasta 300 caracteres |
| Categoría que recibe Excel (simulador) | Ecuaciones diferenciales | Regresión |
| Argumentos | 11 | 10 |

**Diferencia contra la referencia, Julia** (tolerancia de integración 1e-8; tolerancia de la prueba 1e-6, sin cambios entre iteraciones):

| Caso | Referencia | Diferencia máxima |
|---|---|---|
| Decaimiento, 0 a 10, 201 puntos | `exp(-0.5 t)` | 1.0164e-12 |
| Oscilador, x, 0 a 20, 401 puntos | `cos(2t)` | 6.7603e-08 |
| Oscilador, v, 0 a 20, 401 puntos | `-2 sin(2t)` | 1.4100e-07 |
| Forzado `x' = cos(t)`, 1 a 8, 101 puntos | `sin(t)` | 3.9347e-12 |

Tiempo de una llamada ya compilada (depredador-presa, 0 a 50, 501 filas): 0.0031 s. La primera llamada incluye compilación y no se midió por separado.

**Diferencia contra la referencia, R** (tolerancias: lambda frente a MASS 1e-3, paso de la malla de MASS; límites 2e-3; lambda frente a car 1e-3; coeficientes, errores y valor p frente a `lm(bcPower)` 1e-8):

| Caso | lambda vs MASS | lambda vs car | coeficientes, errores, valor p vs `lm` |
|---|---|---|---|
| Simulado log-normal, n = 150, 3 variables, nivel 0.95 (lambda 0.07494125) | 5.88e-05 | 5.13e-07 | 0 |
| `cars`, `dist ~ speed` (lambda 0.43059867) | 4.01e-04 | 1.83e-06 | 0 |
| mtcars filas 1 a 20, `hp ~ wt + qsec` (lambda 0.5342507465) | 2.5e-04 | 7.4e-08 | iguales a 10 cifras |

La diferencia con MASS proviene de su malla de 0.001; frente a car, que optimiza igual que la función, es de 1e-6 o menos. Para el caso simulado, los límites del intervalo difieren de MASS en 5.95e-07 (inferior) y 1.25e-06 (superior).

**No medido:** el comportamiento dentro de Excel (aparición, tildes del cuadro fx, desbordamiento de la matriz) en ambos pilotos; el tiempo de la primera llamada en ControlJulia; el tiempo de ejecución en R; un sistema rígido que converja.

**Sesgo del diseño del piloto.** Los agentes no leyeron los ejemplos del SKILL, de modo que se mide el SKILL sin ellos. Un agente que los lea puede copiarlos; el resultado de ese caso no se midió.

## 3. Carencias halladas y estado

Procedencia: H = hallazgos de los agentes del piloto (`transcripcion.md`); R = revisión del SKILL (`skill-review.json`, veredicto APPROVED con cinco observaciones). No existe `review.json` en esta tarea.

| Carencia | Estado |
|---|---|
| R1. `SKILL.md` decía que el verificador comprueba lo prohibido, pero `SEGURIDAD` no ve llamadas indirectas (`do.call("system", ...)`, `getattr`) | Corregido: el texto dice que detecta usos directos y que el control principal es la revisión del agente; también en `references/contrato.md` |
| R2. El simulador carga el archivo en el motor aunque `SEGURIDAD` haya marcado errores | Corregido en `verificar_funcion.py`: con errores de `SEGURIDAD` no corre el simulador y deja un aviso. Verificado solo por lectura y por las pruebas existentes (32 pasan); no se escribió un caso de prueba nuevo para esta rama |
| R3. `Plantilla.jl` y `usr_ResolverEDO.jl` escriben su entrada en `Main._neven_categorias` (memoria del motor); la categoría real en Excel no está probada | Pendiente de decisión del autor: ¿cabe en "no modificar NEVEN"? Alternativa que mantiene el comportamiento: omitir la línea y dejar la categoría "Julia" (descrito en `motores.md`). Los pilotos Julia usan la escritura en memoria |
| R4. Falsos positivos de credenciales dentro de cadenas | Documentado en `references/contrato.md` |
| R5. Sin piloto ni prueba de referencia en Python (solo pasó la plantilla `.py`) | Pendiente |
| H-J1 y H-R1. Los ejemplos del SKILL contienen la solución del pedido y `--nombre` daba por libre `RegresionBoxCox` | Parcial: `--nombre` rechaza ahora los nombres de `assets/ejemplos/` y `motores.md` dice que el ejemplo no se copia. El sesgo de medición queda declarado arriba |
| H-J2. Falta un patrón de analizador seguro de ecuaciones fuera del ejemplo | Parcial: párrafo en `motores.md` con el criterio (descenso recursivo, lista blanca, sin ejecutar texto); no hay gramática completa |
| H-J3 y H-R3. La carpeta de trabajo del SKILL es `%USERPROFILE%\NEVEN-funciones\<Proc>\`, aunque `--nuevos` acepta cualquier carpeta | No corregido (los pilotos usaron una carpeta del worktree sin problema) |
| H-J4. El paso 1 manda preguntar y no dice qué hacer sin interlocutor | Corregido: se declaran los supuestos al entregar |
| H-J5. Error de ámbito de variables en cierres anidados de Julia (causó la única iteración sobre código) | Corregido: aviso en `motores.md` |
| H-J6 y H-R7. La consola de Windows deforma las tildes de la salida del verificador | Parcial: nota de `chcp 65001` y `PYTHONUTF8=1` en `SKILL.md`; el script no fuerza la codificación |
| H-J7. Captura de la salida de una prueba en PowerShell | No corregido (depende del entorno del agente) |
| H-R2. El paso 7 no explica cómo cargar `usr_<Proc>.R` desde la prueba ni la forma exacta del rango | No corregido; se resuelve leyendo el ejemplo |
| H-R4. `R4XCL_INT_DATOS*` se ofrecen sin advertir que `Escala` también escala Y y que `Categorica` abre diálogos | No corregido |
| H-R5. El contrato no dice qué hacer con un `SetDatosY` obligatorio cuando el valor por defecto es `NULL` | No corregido (se validó dentro de la función) |
| H-R6. El SKILL no orienta decisiones estadísticas (borde del rango de lambda, errores condicionales, tolerancia frente a una malla) | No corregido |
| H-R8. Un caso de error puede pasar por un fallo del propio script de prueba | Corregido: el paso 7 pide comprobar que falla por el mensaje de validación esperado |

Ejecutado tras las correcciones: `python -m pytest src\tests\test_skill_neven_crear_funcion.py -q` (32 pasan); `verificar_funcion.py --nuevos` sobre `TrayectoriaEDO` y `RegresionBoxCoxMV` (`CUMPLE`, código 0); `--nombre RegresionBoxCox` (ocupado, código 1) y `--nombre TrayectoriaEDO` (libre, código 0). Los pilotos no se repitieron: las correcciones no cambian las funciones ni sus pruebas, por lo que las mediciones de la sección 2 siguen vigentes.

Ejecutado tras el cambio de paquetes de Julia (16-12-2026): `python -m pytest src\tests\test_neven_lint.py src\tests\test_neven_lint_enforce.py src\tests\test_skill_neven_crear_funcion.py src\tests\test_registro_reglas.py src\tests\test_simular_registro.py -q` (176 pasan, 1 se omite); `python src\scripts\neven_lint.py --repo-root . --enforce` (OK, sin violaciones nuevas); `verificar_funcion.py --nuevos` (`CUMPLE`, código 0) sobre `TrayectoriaEDO`, `RegresionBoxCoxMV` y las plantillas R, Julia y Python. Las pruebas nuevas usan un paquete ficticio (`PaqueteFicticioNEVENXYZ`) y `Distributions` de la imagen; ninguna instala nada. Una de ellas corre en Julia con `-J neven_julia.dll` el patrón de carga perezosa de la plantilla con el paquete ficticio y comprueba el texto exacto del mensaje de paquete faltante (una línea, menos de 300 caracteres). El piloto Julia no cambió: no usa paquetes fuera de la base, así que sus pruebas de la sección 2 siguen vigentes; solo se regeneró `piloto\julia\salida_verificar_funcion.txt`, que ahora muestra CF-15 como no exigido.

## 4. Cómo aparece la función en Excel

Basado en `references/excel.md` y no probado en Excel. Excel solo registra funciones durante `xlAutoOpen` (`rj2xcl.cc`, INV-CORE-01). El orden es cerrar Excel, copiar los dos archivos a `C:\NEVEN\functions`, abrir Excel. Hay una vigilancia de carpeta que recarga archivos y llama a `UpdateFunctions` fuera de `xlAutoOpen`; una línea de `neven.log` (28-09-2026 19:30:58) muestra errores de registro tras un `Hot-reload triggered`. Es un indicio, no una prueba, y por eso el SKILL no depende de ese camino.

- Se invoca con el prefijo del motor: `=J.TrayectoriaEDO(...)`, `=R.RegresionBoxCoxMV(...)`. Las siete primeras posiciones son fijas: `SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir`. Los parámetros propios van desde la posición 8.
- `TipoOutput = 0` devuelve la ayuda de las salidas sin leer datos: `=J.TrayectoriaEDO(,,,,,0)`.
- En el cuadro fx (botón Insertar función) aparecen la descripción y la ayuda de cada argumento (hasta 255 caracteres cada una; el verificador lo comprueba con CF-13). El simulador informa la categoría: Ecuaciones diferenciales (Julia) y Regresión (R).
- Los resultados que son tablas se derraman en la hoja (se requiere Excel 365 o 2021 con matrices dinámicas). Los errores salen como texto `#NEVEN! ...`.
- Con configuración regional en español el separador de argumentos es `;`.

## 5. Ejemplos de fórmulas

Los valores salen de ejecutar la función en su motor con rangos como los entrega Excel (`salida_ejemplos.txt`), no de Excel.

**`J.TrayectoriaEDO`**, decaimiento `x' = -k x` (`A1:C2` con `Variable | Ecuación | Inicial` y `x | -k*x | 1`; `E1:F2` con `Parámetro | Valor` y `k | 0.5`):

```
=J.TrayectoriaEDO(A1:C2,E1:F2,,,,1,,0,10,6)
```

| Tiempo | x | exp(-0.5 t) |
|---|---|---|
| 0 | 1 | 1 |
| 2 | 0.36787944322499444 | 0.36787944117144233 |
| 10 | 0.006737948683662947 | 0.006737946999085467 |

Oscilador con dos variables (`x | v | 1` y `v | -w^2*x | 0`, `w = 2`): `=J.TrayectoriaEDO(A1:C3,E1:F2,,,,1,,0,3,7)` devuelve `Tiempo | x | v`; en t = 1, x = -0.41614683531087077 y v = -1.818594844368521. Error legible: sin el parámetro `k`, `=J.TrayectoriaEDO(A1:C2,,,,,1,,0,1)` devuelve `#NEVEN! J.TrayectoriaEDO: el nombre 'k' de la ecuación '-k*x' no es una variable, un parámetro ni t`.

**`R.RegresionBoxCoxMV`**, con mtcars filas 1 a 20 (`wt` en A, `qsec` en B, `hp` en C, encabezados en la fila 1):

```
=R.RegresionBoxCoxMV(A1:B21, C1:C21, , , , 1)      lambda e intervalo
=R.RegresionBoxCoxMV(A1:B21, C1:C21, , , , 2)      coeficientes y errores estándar
=R.RegresionBoxCoxMV(A1:B21, C1:C21, , , , 3)      perfil de verosimilitud (101 filas)
=R.RegresionBoxCoxMV(A1:B21, C1:C21, , , , 1, , 0.9)   nivel 0.90
```

| Salida 1 | Valor |
|---|---|
| Lambda | 0.5342507465 |
| Intervalo (95 %) | -0.1406168046 a 1.2278984267 |
| Observaciones | 20 |

Salida 2: `(Intercepto)` 37.511903087 (error 7.7205956943); `wt` 4.221689430 (0.5669453342); `qsec` -1.545225135 (0.3766327437). Con 20 observaciones el intervalo es amplio y contiene 0 y 1. Error: sin `SetDatosY`, `#NEVEN! R.RegresionBoxCoxMV: SetDatosY es obligatorio: indique la columna de resultados (positiva) con encabezado en la primera fila.`

## 6. Borrador para el apartado del paper

Redactado en inglés para el manuscrito. No se escribió en `src\docs\Paper`. Sigue `ai-artifact-prevention`: sin guiones largos, sin campos `note`, sin superlativos. Los números salen de las secciones 2 y 3; hay que revisarlos de nuevo si cambian.

> **Agent Skill for user-defined functions**
>
> NEVEN functions follow a written contract (naming, argument positions, error format, help text for the Excel function dialog). We packaged that contract as an Agent Skill~\cite{AgentSkills}, a folder with a `SKILL.md` file, reference documents, templates and scripts that an AI agent loads on demand. The user describes in natural language what the function should compute. The agent chooses the engine, checks which libraries are installed and allowed, writes a code file and a JSON sidecar, tests the function against an independent reference, and runs NEVEN's own lint and registration simulator on the result. The Skill only adds new files to the functions folder and does not modify NEVEN.
>
> We tested the Skill with two requests that native Excel formulas do not cover. The first request, in Spanish, was: ``Quiero una función en Excel que resuelva un sistema de ecuaciones diferenciales que yo defina: le doy las condiciones iniciales, los parámetros y el intervalo de tiempo, y me devuelve la trayectoria (tiempo y valores de cada variable) para graficarla.'' The agent chose Julia. Because the packages DifferentialEquations and OrdinaryDiffEq were not installed in the Julia of the test machine, and installing them takes 10 to 14 minutes and about 1 GB, it wrote an adaptive Dormand-Prince 5(4) integrator that parses the equations as text without evaluating them as code. Against analytical solutions (exponential decay, harmonic oscillator, a forced equation) the largest absolute difference was $1.4\times10^{-7}$, with the test tolerance set at $10^{-6}$.
>
> The second request asked for a regression with a Box-Cox transformation, with lambda chosen by maximum likelihood, its confidence interval, and the coefficients with standard errors. The agent wrote the function in base R and used \texttt{MASS::boxcox} and \texttt{car::powerTransform} only as references. On the \texttt{cars} data, lambda differed by $4.0\times10^{-4}$ from MASS (whose grid step is 0.001) and by $1.8\times10^{-6}$ from car. Coefficients, standard errors and p-values matched \texttt{lm} on the transformed response to within $10^{-8}$.
>
> The Skill never installs Julia packages. For a package the function needs, it checks whether the package is in the system image, installed in the user's Julia, or missing. A function that depends on a missing package loads the package lazily and, if it is absent, returns a one-line message asking the user to install it in their own Julia. In the conversation, the agent tells the user the command, the typical installation time and size, and that the installation is the user's responsibility. For example, a variant of the first request that uses OrdinaryDiffEq would follow this flow: evaluate, warn, and let the user install. In R and Python, NEVEN supports package installation (\texttt{R.Instalar}, \texttt{P.Instalar}) and the Skill proposes it with the user's confirmation; in Julia the user handles it.
>
> Both functions passed the contract verifier on the first run. The reference tests failed once for the Julia function, because of a variable-scoping error in the equation parser, and needed two corrections of the test script for the R function. In Excel the user calls them as \texttt{=J.TrayectoriaEDO(...)} and \texttt{=R.RegresionBoxCoxMV(...)}, and each returns a table intended to spill into the sheet; this behavior was not yet tested in Excel. Limitations: the agents had no human to ask, so their assumptions were recorded instead of confirmed; the tests ran in each engine and not inside Excel; and no pilot was run for Python.

Pendiente antes de usarlo: el autor debe confirmar la clave `AgentSkills` en la bibliografía (especificación en https://agentskills.io/specification) y que las dos pruebas dentro de Excel (sección 7) coinciden con lo que dice el texto. Palabras: unas 500.

## 7. Pruebas manuales en Excel para el autor

Con el paquete `deploy\` aprobado y aplicado (sección 8), Excel cerrado antes de copiar.

1. Abrir Excel y esperar a que NEVEN termine de cargar. Escribir `=J.TrayectoriaEDO(,,,,,0)` y `=R.RegresionBoxCoxMV(,,,,,0)`: deben devolver la tabla de salidas, no `#¿NOMBRE?`.
2. Escribir `=J.TrayectoriaEDO(` y pulsar fx: comprobar la descripción, que cada argumento tenga ayuda y que las tildes y la ñ se vean bien. Repetir con `=R.RegresionBoxCoxMV(`.
3. En el cuadro Insertar función, buscar por categoría: `J.TrayectoriaEDO` debe aparecer en "Ecuaciones diferenciales" y `R.RegresionBoxCoxMV` en "Regresión". Si la de Julia aparece en "Julia", anotarlo: es el hallazgo R3.
4. Decaimiento (sección 5): `=J.TrayectoriaEDO(A1:C2,E1:F2,,,,1,,0,10,6)`. Comparar con `exp(-0.5*t)` escrito en otra columna; debe coincidir a 1e-8 aproximadamente.
5. Oscilador y depredador-presa de `piloto\julia\ejemplos-excel.md`. Con `Puntos` = 501 y `TFinal` = 50, seleccionar el rango derramado e insertar un gráfico de dispersión con líneas.
6. Error: la fórmula sin el parámetro `k` debe mostrar el texto `#NEVEN! ...` de una línea, sin romper la hoja.
7. Cambiar una celda de entrada (por ejemplo `k`) y comprobar que el resultado se recalcula.
8. Cargar mtcars filas 1 a 20 y probar las cuatro fórmulas de `R.RegresionBoxCoxMV` de la sección 5. Los valores deben coincidir con los de la sección 5 a las cifras mostradas.
9. Con un valor cero o negativo en `hp`, debe salir `SetDatosY debe ser positiva...`. Con `Filtro` (columna con 0 en las filas incluidas) debe equivaler a usar solo esas filas.
10. Con el resultado desbordado, escribir algo en una celda del área: Excel debe mostrar `#¿DESBORDAMIENTO?` (`#SPILL!`) como con cualquier función de matriz.
11. Cerrar y abrir Excel de nuevo: las dos funciones deben seguir apareciendo y las ya existentes (`R.RegresionLineal`, `J.KMedias`, `P.Cholesky`) no deben cambiar.
12. Ejecutar `Deploy-NEVEN.ps1 -Rollback -Aprobado` si algo falla y comprobar que las demás funciones siguen igual.
13. Probar el SKILL con un agente real: cargar `C:\NEVEN\skills\neven-crear-funcion`, hacer un pedido nuevo (por ejemplo una media móvil exponencial), copiar sus dos archivos con Excel cerrado y comprobar que aparece. Esta prueba no está hecha.

## 8. Paquete de despliegue

`.agents\tasks\skill-funciones\deploy\`: `Deploy-NEVEN.ps1`, `New-Manifest.ps1`, `manifest.json` y `files\` (35 archivos: 4 de `functions\` y 31 de `skills\neven-crear-funcion\`). Estilo de los `Deploy-NEVEN.ps1` anteriores (por ejemplo `tildes-ayuda`).

- Parámetros `-DryRun`, `-Aprobado`, `-Rollback`; sin uno de los dos primeros se niega.
- Se niega si `EXCEL.EXE` corre (en `-DryRun` solo avisa); nombra los motores de Studio vivos y no los detiene.
- Solo escribe en `C:\NEVEN\functions` (los dos `usr_*` y los dos `UC_*.json`) y en `C:\NEVEN\skills\neven-crear-funcion\` (ruta propuesta en `plan.md` sección 3). Cualquier otro destino, o un destino con `..`, se rechaza.
- No sobrescribe: se niega si un destino existe (el manifiesto lo marca y se revisa de nuevo al ejecutar) y copia con `[System.IO.File]::Copy(origen, destino, $false)`.
- Backup `C:\NEVEN_backup_skill_<fecha>`: como todo es nuevo no hay archivos que respaldar; guarda `manifest.json`, `manifest.sha256` y `functions_antes.txt` (hash de cada archivo previo de `functions\`). El manifiesto trae el sha256 de cada origen, que se comprueba antes y después de copiar.
- `-Rollback` borra solo lo desplegado y solo si su hash sigue siendo el del manifiesto; no borra la carpeta `skills` si no queda vacía de otros archivos.
- Comprobación de BOM solo para el código de `functions\` (INV-NX-01). `scripts/evaluar_entorno.py` del SKILL lleva BOM; es inofensivo para Python y no se comprueba.
- Pruebas hechas: `-DryRun` y `-Rollback -DryRun` contra `C:\NEVEN` real (sin errores, no modificaron nada); y en una copia temporal con rutas cambiadas (`%TEMP%\deploytest_skill`, ya eliminada): despliegue real de los 35 archivos, rechazo del segundo despliegue, rechazo por destino existente (archivo previo intacto), rechazo de un destino fuera de alcance y rollback que dejó el árbol como al inicio (solo el archivo previo y la carpeta `skills` vacía). En el `-DryRun` real no apareció ningún aviso de Excel ni de Studio.
- Antes de aplicar el manifiesto en real, regenerarlo con `New-Manifest.ps1` si cambió algo en el worktree o en `C:\NEVEN`.

El SKILL también necesita que el usuario lo cargue en su agente (copiar la carpeta al directorio de skills del agente o apuntarlo a `C:\NEVEN\skills\neven-crear-funcion`). El instalador (`Build-Setup.ps1`, `Install-NEVEN.ps1`) no menciona `skills`; decidir si lo copia.