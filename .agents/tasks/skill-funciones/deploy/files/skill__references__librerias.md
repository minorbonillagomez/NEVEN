# Evaluar las librerías antes de escribir la función

Este paso va **antes de escribir código**. Se hace con `scripts/evaluar_entorno.py` (solo lectura, sin red). Fuente de las restricciones: CF-08 y CF-15 del contrato (`src/docs/CONTRATO_FUNCIONES.md`, sección 9) y los instaladores de NEVEN `R.Instalar`, `P.Instalar` y `J.Instalar` (`C:\NEVEN\functions\R4XCL-UT-Paquetes.R`, `package_manager.py`, `J4XCL-UT-Paquetes.jl`).

## Procedimiento

1. Escribir la lista de librerías que el cálculo necesita **y** las alternativas con menos dependencias (una función propia con la biblioteca base casi siempre existe).
2. Ejecutar:
   ```
   python <carpeta del SKILL>\scripts\evaluar_entorno.py --paquetes R:MASS,car J:DataFrames,LinearAlgebra P:numpy
   ```
   (cada token es `Motor:paquete[,paquete]`; sin `--paquetes` solo informa los motores). La salida es JSON con, por motor: ejecutable, versión, y por paquete `instalado`, `version`, `permitido` y `regla`.
3. Decidir librería por librería con esta tabla:

| Situación | Decisión |
|---|---|
| Instalada y permitida | Usarla. Dentro de la función (R: `requireNamespace`; Python: `import` dentro de la función). Anotar versión en la nota de la función. |
| R o Python: no instalada, pero está en CRAN o PyPI | **Proponer al usuario instalarla** (ver abajo). Si no acepta, buscar alternativa con lo instalado o detenerse. |
| Julia: no instalada o fuera de la lista CF-15 | **No se instala.** Alternativa: implementación propia con stdlib (como el integrador de `J.ResolverEDO`) o paquetes del entorno (`DataFrames`, `Distributions`). Si no hay alternativa razonable, detenerse y avisar. Cambiar a R o Python solo si el usuario lo acepta. |
| Instalada pero el motor no es el mismo que usa NEVEN | Comprobar con `=R.Verificar("paquete")` / `=P.Verificar("paquete")` en Excel, o decir que no se pudo confirmar. No asumir. |
| El paquete no existe o la función exige algo no permitido (red, archivos, ejecutar comandos) | Detenerse y avisar. |

4. Escribir en la entrega la tabla de decisiones: librería, motor, estado, decisión.

## Cómo se instala un paquete (R o Python), con confirmación

Solo si el usuario lo acepta, y solo desde los repositorios oficiales (CRAN para R, PyPI para Python). Se le muestra el nombre exacto y el repositorio antes de ejecutar.

- Desde Excel, con NEVEN abierto: `=R.Instalar("MASS")` (acepta varios nombres separados por espacio) o `=P.Instalar("statsmodels")`. R instala con `install.packages(..., repos = "https://cloud.r-project.org")`; Python con `python -m pip install` (tiempo máximo de 120 s). Comprobar con `=R.Verificar("MASS")` o `=P.Verificar("statsmodels")`, o con `=R.Paquetes()`.
- Equivalente en consola, con el **mismo intérprete** que informa `evaluar_entorno.py`: `& "<Rscript.exe>" -e "install.packages('MASS', repos='https://cloud.r-project.org')"` o `& "<python.exe>" -m pip install statsmodels`. No usar otro intérprete: el paquete quedaría fuera del motor.
- Nunca se instala una dependencia de otra fuente (GitHub, URL, archivo local, repositorio de terceros), ni se descarga y ejecuta código de la red de ningún otro modo.
- Julia: no se instala (ver tabla).

Tras instalar, repetir `evaluar_entorno.py` para confirmar que el paquete aparece como instalado.

## Dependencias que no se piden al usuario

La función **no depende de paquetes solo para la prueba**. Un paquete de referencia (por ejemplo `MASS` o `car` para validar Box-Cox) solo vive en `probar_<Proc>.R`. Si no está, la prueba informa cuál falta y usa la otra referencia; si no hay ninguna referencia, la función no se declara terminada.

## Caso de la máquina de desarrollo (medido, 15-12-2026)

R 4.6.1 con MASS 7.3.65 y car 3.1.5, sin deSolve ni plotly. Julia 1.12.6: `DataFrames` y `Distributions` presentes y permitidos; `DifferentialEquations`, `OrdinaryDiffEq`, `Optim`, `GLM`, `Roots`, `StaticArrays` ausentes. Python 3.12.10 con numpy 2.5.4, sin statsmodels. Ver `assets/ejemplos/resolver-edo/referencia.md` y `assets/ejemplos/regresion-boxcox/referencia.md` para las salidas reales.
