# J.ResolverEDO: registro de cómo se creó

Función creada siguiendo `SKILL.md` paso a paso. Todo lo que sigue es salida real de la máquina de desarrollo (15-12-2026), no una estimación.

## Pedido

"Quiero una función que resuelva un sistema de ecuaciones diferenciales. Le doy las condiciones iniciales, los parámetros y las ecuaciones escritas como texto, el intervalo de tiempo y cuántos puntos quiero, y me devuelve la trayectoria."

## Paso 2. Nombre

`python scripts/verificar_funcion.py --nombre ResolverEDO` -> `NOMBRE LIBRE: ResolverEDO (no existe en R, J ni P)`. Existen `EDO` y `JM_EDO` (Julia, categoría "Ecuaciones diferenciales"): no chocan.

## Paso 3. Evaluación de librerías

`python scripts/evaluar_entorno.py --paquetes J:DifferentialEquations,OrdinaryDiffEq,Optim,LinearAlgebra,Statistics`:

| Librería | Motor | Estado | Decisión |
|---|---|---|---|
| DifferentialEquations | Julia 1.12.6 | `ausente` | No se usa: el SKILL no instala paquetes de Julia, y instalarlo cuesta 10 a 14 min y unos 1 GB |
| OrdinaryDiffEq | Julia | `ausente` | Igual: 10 a 14 min, unos 1 GB, primera carga de 35 a 44 s |
| Optim | Julia | `ausente` | No hace falta |
| LinearAlgebra, Statistics | Julia (biblioteca estándar) | `stdlib` | No hacen falta: el integrador usa solo la base |

Decisión: **integrador propio** Dormand-Prince 5(4) con paso adaptativo, sin `using` de ningún paquete. No es una prohibición: CF-15 es una regla del repositorio de NEVEN y no limita las funciones del usuario, que puede instalar `OrdinaryDiffEq` en su Julia. El integrador propio se elige para que cualquier lector reproduzca la función sin instalar nada. Si el usuario prefiere `OrdinaryDiffEq`, el flujo es: evaluar (`ausente`), avisarle del comando, el tiempo y el espacio, y que la instalación es suya; la función carga el paquete de forma perezosa (`Base.identify_package`, `Base.require`, `Base.invokelatest`) y, si falta, devuelve el mensaje de paquete faltante. El SKILL no instala ni ejecuta `J.Instalar`.

## Paso 4. Firma

`J.ResolverEDO(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir, Ecuaciones, TInicial, TFinal, NPuntos, Tolerancia)`, 12 argumentos. `SetDatosX` son las condiciones iniciales (nombres en la fila 1 y valores en la fila 2), `SetDatosY` los parámetros (mismo formato). `Escala`, `Categorica`, `Filtro` y `SetDatosPredecir` quedan reservados. `TipoOutput`: 0 ayuda, 1 trayectoria, 2 estado final, 3 diagnóstico. Categoría: Ecuaciones diferenciales.

## Paso 5. Decisiones de diseño

- **El texto de las ecuaciones no se ejecuta.** `Meta.parse` lo convierte en un árbol; una función recursiva valida cada nodo contra una lista blanca (números, `t`, `pi`, variables, parámetros, `+ - * / ^` y `sin cos tan exp log sqrt abs tanh`) y construye cierres con las operaciones permitidas. No hay `eval`. `run(...)`, una asignación, un símbolo desconocido o una función no listada dan un error `#NEVEN!`.
- Paso adaptativo con control de error por la diferencia entre los órdenes 5 y 4 (tolerancia absoluta y relativa iguales, 1E-8 por defecto), recortado para caer exactamente en cada instante de salida.
- Los errores devuelven `#NEVEN! J.ResolverEDO: <mensaje>` en una línea (D5).
- La categoría se registra en `Main._neven_categorias` desde el propio archivo (`references/motores.md`, Julia).

## Paso 7. Prueba contra referencia

`julia probar_ResolverEDO.jl` (con `-J C:\NEVEN\neven_julia.dll` solo si ese archivo existe) -> código de salida 0, `RESULTADO: todas las comprobaciones pasaron`. Referencias: soluciones analíticas.

| Caso | Referencia | Error máximo medido | Tolerancia |
|---|---|---|---|
| `y' = -k y`, `y(0) = 1`, `k = 0,5`, t en [0, 10], 101 puntos | `exp(-k t)` | 3,48E-11 | 1E-6 |
| Oscilador `x' = v`, `v' = -w² x`, `w = 2`, t en [0, 10], 1001 puntos | `x = cos(w t)` | 1,68E-11 | 1E-6 |
| Oscilador, velocidad | `v = -w sin(w t)` | 3,19E-11 | 1E-6 |
| `y' = cos(t) y`, `y(0) = 1`, t en [0, 2π], 201 puntos | `exp(sin t)` | 8,22E-12 | 1E-6 |

Además: 19 casos de error (función no permitida `foo`, `run(...)`, asignación, símbolo desconocido, de menos y de más ecuaciones, sin ecuaciones, `TFinal <= TInicial`, `TFinal` vacío, celda vacía, NaN, Inf, texto en un valor, `TipoOutput` inexistente, `NPuntos` no entero, tolerancia fuera de rango, nombre reservado, solución que explota `y' = y²` en [0, 2], rango sin encabezado) devuelven todos `#NEVEN! J.ResolverEDO: ...` en una línea de 300 caracteres como máximo. El caso `y' = y²` se detiene con "el paso se hizo demasiado pequeño en t = 1.0000000016967647" (la solución exacta explota en t = 1).

## Paso 8. Verificación del contrato

`python scripts/verificar_funcion.py --nuevos assets/ejemplos/resolver-edo --solo J` -> salida 0, `RESULTADO: CUMPLE el contrato (lint y simulador de registro)`. CF-01 a CF-05, CF-07 a CF-09 y CF-13 a CF-17 sin incumplimientos. Categoría que Excel recibirá: `Ecuaciones diferenciales`. Cuadro fx: 12 argumentos; descripción "Resuelve un sistema de ecuaciones diferenciales ordinarias con condiciones iniciales (Dormand-Prince 5(4) adaptativo) y devuelve la trayectoria en NPuntos instantes."

## Qué falló y se corrigió durante el piloto

- Primera ejecución de la prueba: advertencia de Julia por una variable `r` en un bucle del script de prueba (ámbito); se corrigió con `local res`. No afectaba a la función.
- Ninguna comprobación de la función falló en la primera ejecución.

## Lo que no se comprobó

Aparición de la función en Excel (no se abre Excel en esta tarea; ver `references/excel.md`) y presentación de las tildes del cuadro fx en Excel.
