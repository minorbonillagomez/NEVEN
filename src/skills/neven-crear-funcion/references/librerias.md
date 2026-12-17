# Evaluar las librerías antes de escribir la función

Este paso va **antes de escribir código**. Se hace con `scripts/evaluar_entorno.py` (solo lectura, sin red). Fuente de las restricciones: CF-08 del contrato (`src/docs/CONTRATO_FUNCIONES.md`, sección 9) y los instaladores de NEVEN `R.Instalar`, `P.Instalar` y `J.Instalar` (`C:\NEVEN\functions\R4XCL-UT-Paquetes.R`, `package_manager.py`, `J4XCL-UT-Paquetes.jl`). CF-15 es una regla de la biblioteca de NEVEN y no limita las funciones del usuario: el SKILL evalúa la disponibilidad de cada paquete de Julia, usa carga perezosa y deja la instalación al usuario.

## Procedimiento

1. Escribir la lista de librerías que el cálculo necesita **y** las alternativas con menos dependencias (una función propia con la biblioteca base casi siempre existe).
2. Ejecutar:
   ```
   python <carpeta del SKILL>\scripts\evaluar_entorno.py --paquetes R:MASS,car J:DataFrames,LinearAlgebra P:numpy
   ```
   (cada token es `Motor:paquete[,paquete]`; sin `--paquetes` solo informa los motores). La salida es JSON con, por motor: ejecutable, versión, y por paquete `instalado`, `version`, `permitido` y `regla`. En Julia, por paquete: `estado` (`stdlib`, `instalado` o `ausente`; `imagen` solo si existe `neven_julia.dll`), `version` y `permitido_nivel_superior`; el entorno es el de ControlJulia (`julia` sin fijar `JULIA_PROJECT`, con `-J neven_julia.dll` solo si ese archivo existe).
3. Decidir librería por librería con esta tabla:

| Situación | Decisión |
|---|---|
| Instalada y permitida | Usarla. Dentro de la función (R: `requireNamespace`; Python: `import` dentro de la función). Anotar versión en la nota de la función. |
| R o Python: no instalada, pero está en CRAN o PyPI | **Proponer al usuario instalarla** (ver abajo). Si no acepta, buscar alternativa con lo instalado o detenerse. |
| Julia: stdlib (`estado` = `stdlib`; también `imagen` si existe la imagen opcional) | Usarla con `using` en el nivel superior. |
| Julia: instalada en el entorno del usuario y fuera de la stdlib (`instalado`) | Usarla con carga perezosa dentro de la función (`Base.identify_package`, `Base.require`, `Base.invokelatest`; `motores.md`) y avisar de la latencia de la primera llamada (sin imagen, `using` de un paquete pesado cuesta segundos en cada sesión y, en un depot nuevo, la primera vez compila hasta minutos). Un `using` de nivel superior solo da un aviso en `verificar_funcion.py` (suma segundos a cada arranque de Excel). |
| Julia: ausente (`ausente`) | **El SKILL no instala.** Carga perezosa: la función devuelve el mensaje de paquete faltante. Decirle al usuario, en la conversación, el comando, cuánto tarda y ocupa, y que la instalación es suya (ver abajo). Si no quiere instalar: implementación propia con stdlib (como el integrador de `J.ResolverEDO`) o detenerse. Cambiar a R o Python solo si el usuario lo acepta. |
| Instalada pero el motor no es el mismo que usa NEVEN | Comprobar con `=R.Verificar("paquete")` / `=P.Verificar("paquete")` en Excel, o decir que no se pudo confirmar. No asumir. |
| El paquete no existe o la función exige algo no permitido (red, archivos, ejecutar comandos) | Detenerse y avisar. |

4. Escribir en la entrega la tabla de decisiones: librería, motor, estado, decisión.

## Cómo se instala un paquete de R o Python, con confirmación

Solo si el usuario lo acepta, y solo desde los repositorios oficiales (CRAN para R, PyPI para Python). Se le muestra el nombre exacto y el repositorio antes de ejecutar.

- Desde Excel, con NEVEN abierto: `=R.Instalar("MASS")` (acepta varios nombres separados por espacio) o `=P.Instalar("statsmodels")`. R instala con `install.packages(..., repos = "https://cloud.r-project.org")`; Python con `python -m pip install` (tiempo máximo de 120 s). Comprobar con `=R.Verificar("MASS")` o `=P.Verificar("statsmodels")`, o con `=R.Paquetes()`.
- Equivalente en consola, con el **mismo intérprete** que informa `evaluar_entorno.py`: `& "<Rscript.exe>" -e "install.packages('MASS', repos='https://cloud.r-project.org')"` o `& "<python.exe>" -m pip install statsmodels`. No usar otro intérprete: el paquete quedaría fuera del motor.
- Nunca se instala una dependencia de otra fuente (GitHub, URL, archivo local, repositorio de terceros), ni se descarga y ejecuta código de la red de ningún otro modo.
- Julia: el SKILL no instala (ver la sección siguiente).

Tras instalar, repetir `evaluar_entorno.py` para confirmar que el paquete aparece como instalado.

## Julia: instala el usuario, no el SKILL

NEVEN contempla la instalación de paquetes de R y Python (`R.Instalar`, `P.Instalar`) y no la de Julia. El SKILL **no instala paquetes de Julia, ni ejecuta `Pkg.add`, ni propone `J.Instalar` como vía del agente**: cada usuario resuelve la instalación en su propio Julia y asume su responsabilidad. El agente solo informa, en la conversación:

1. El paquete que falta y para qué lo necesita la función.
2. El comando, para ejecutar con Excel cerrado y el mismo Julia que usa NEVEN:
   `& "<julia.exe>" -e "using Pkg; Pkg.add(\"Paquete\")"` (la ruta de `julia.exe` la informa `evaluar_entorno.py`). Si existe `C:\NEVEN\neven_julia.dll` (imagen opcional), se antepone `-J C:\NEVEN\neven_julia.dll` para que el resolutor respete las versiones de la imagen. Después, reiniciar Excel.
3. Cuánto suele tardar y ocupar. Para `DifferentialEquations` u `OrdinaryDiffEq`, medido en la máquina de desarrollo: 10 a 14 minutos de descarga y precompilación, unos 1 GB en disco, y 35 a 44 s la primera vez que se carga (5 a 6 s en cada arranque posterior si se cargara en el nivel superior; por eso se usa carga perezosa). Un paquete pequeño tarda mucho menos.
4. Que la instalación y sus consecuencias son del usuario. Solo con la imagen opcional presente, un paquete que exija otra versión de alguno de los que trae la imagen lo rechaza `Pkg` con `package in sysimage!`; sin imagen no hay ese límite.

`=J.Instalar("Paquete")` existe en NEVEN. El agente puede mencionarlo como opción del usuario, solo para paquetes pequeños (la llamada de celda tiene un límite de 600 s y Excel queda bloqueado mientras instala), y no lo ejecuta ni lo da como camino principal. Tras instalar, el usuario puede comprobar con `=J.Verificar("Paquete")` y el agente puede repetir `evaluar_entorno.py`.

## Dependencias que no se piden al usuario

La función **no depende de paquetes solo para la prueba**. Un paquete de referencia (por ejemplo `MASS` o `car` para validar Box-Cox) solo vive en `probar_<Proc>.R`. Si no está, la prueba informa cuál falta y usa la otra referencia; si no hay ninguna referencia, la función no se declara terminada.

## Caso de la máquina de desarrollo (medido, 15-12-2026)

R 4.6.1 con MASS 7.3.65 y car 3.1.5, sin deSolve ni plotly. Julia 1.12.6: `DataFrames`, `Distributions`, `Roots` y `StaticArrays` instalados en el entorno del usuario; `Pluto` instalado por el autor (NEVEN no lo instala ni lo garantiza en otras máquinas); `DifferentialEquations`, `OrdinaryDiffEq`, `Optim` y `GLM` ausentes. Python 3.12.10 con numpy 2.5.4, sin statsmodels. Ver `assets/ejemplos/resolver-edo/referencia.md` y `assets/ejemplos/regresion-boxcox/referencia.md` para las salidas reales.
