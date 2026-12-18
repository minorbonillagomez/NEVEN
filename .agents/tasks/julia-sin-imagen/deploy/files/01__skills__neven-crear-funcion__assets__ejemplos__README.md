# Ejemplos del SKILL neven-crear-funcion

Dos funciones que Excel no trae, creadas con el flujo de `SKILL.md`. Cada carpeta contiene el código (`usr_*`), el sidecar (`UC_*.json`), la prueba contra referencia (`probar_*`) y `referencia.md` con el registro del proceso. Todas las cifras de este documento salen de ejecuciones reales del 15-12-2026 y se reproducen con los comandos indicados. El texto de los pedidos es una propuesta de redacción para un usuario sin conocimientos de programación; el autor puede ajustarlo.

Comandos (desde `src/skills/neven-crear-funcion/`):

```
julia assets\ejemplos\resolver-edo\probar_ResolverEDO.jl   # con -J C:\NEVEN\neven_julia.dll solo si ese archivo existe
Rscript --vanilla assets\ejemplos\regresion-boxcox\probar_RegresionBoxCox.R
python scripts\verificar_funcion.py --nuevos assets\ejemplos\resolver-edo --solo J
python scripts\verificar_funcion.py --nuevos assets\ejemplos\regresion-boxcox --solo R
```

## 1. J.ResolverEDO: ecuaciones diferenciales (Julia)

### Pedido

> Necesito una función para Excel que resuelva un sistema de ecuaciones diferenciales. Quiero escribir las ecuaciones como texto, por ejemplo `v; -w^2*x` para un resorte, darle las condiciones iniciales y los parámetros en celdas, indicar desde qué momento hasta qué momento quiero la solución y cuántos puntos, y que me devuelva la tabla con el tiempo y cada variable. Excel solo no puede resolver esto.

### Qué hizo el SKILL

- Evaluó las librerías: `DifferentialEquations` y `OrdinaryDiffEq` están `ausentes` del Julia de la máquina de desarrollo. El SKILL no instala paquetes de Julia (instalarlos cuesta 10 a 14 minutos y unos 1 GB, y es decisión y responsabilidad del usuario). Decisión: integrador propio Dormand-Prince 5(4) con la biblioteca base. Sin instalar nada.
- El texto de las ecuaciones **no se ejecuta**: se analiza y se valida contra una lista blanca (números, `t`, `pi`, variables, parámetros, `+ - * / ^`, `sin cos tan exp log sqrt abs tanh`).
- Probó contra soluciones analíticas (error máximo 3E-11 con tolerancia exigida de 1E-6) y 19 casos de error.

### En Excel

Datos: `A1:B2` con `x`, `v` en la fila 1 y `1`, `0` en la fila 2 (condiciones iniciales); `D1:D2` con `w` y `2` (parámetro).

```
=J.ResolverEDO(A1:B2, D1:D2, , , , 1, , "v; -w^2*x", 0, 10, 11)
```

(En Excel con configuración regional que use `;` como separador de argumentos, se escriben punto y coma.) `TipoOutput 1` devuelve la trayectoria. Salida real (oscilador armónico, `x(0) = 1`, `v(0) = 0`, `w = 2`), con la solución analítica al lado:

| t | x | v | cos(2t) | -2 sen(2t) |
|---|---|---|---|---|
| 0 | 1 | 0 | 1 | 0 |
| 1 | -0,416147 | -1,818595 | -0,416147 | -1,818595 |
| 2 | -0,653644 | 1,513605 | -0,653644 | 1,513605 |
| 3 | 0,96017 | 0,558831 | 0,96017 | 0,558831 |
| 4 | -0,1455 | -1,978716 | -0,1455 | -1,978716 |
| 5 | -0,839071 | 1,088042 | -0,839072 | 1,088042 |
| 6 | 0,843854 | 1,073146 | 0,843854 | 1,073146 |
| 7 | 0,136737 | -1,981215 | 0,136737 | -1,981215 |
| 8 | -0,957659 | 0,575807 | -0,957659 | 0,575807 |
| 9 | 0,660317 | 1,501974 | 0,660317 | 1,501974 |
| 10 | 0,408082 | -1,82589 | 0,408082 | -1,825891 |

(Seis decimales; la diferencia de 1E-6 en `t = 5` y `t = 10` es de redondeo de la tabla.) `TipoOutput 3` devuelve el diagnóstico del integrador: 198 pasos aceptados, 2 rechazados, razón máxima error/tolerancia 0,882 y 1201 evaluaciones de la función, para `NPuntos = 11` y la tolerancia por defecto de 1E-8.

Errores: `=J.ResolverEDO(A1:B2,D1:D2,,,,1,,"v; -foo(x)",0,10,11)` devuelve `#NEVEN! J.ResolverEDO: ecuación 2: la operación 'foo' con 1 argumento(s) no está permitida; use + - * / ^ sin cos tan exp log sqrt abs tanh`. Con una sola ecuación para dos variables: `#NEVEN! J.ResolverEDO: hay 1 ecuaciones y 2 variables en SetDatosX; deben coincidir`.

## 2. R.RegresionBoxCox: regresión con transformación de Box-Cox (R)

### Pedido

> Quiero una función que estime una regresión en la que la variable que explico necesita una transformación de Box-Cox. Que busque el mejor valor de lambda por máxima verosimilitud, me dé su intervalo de confianza al nivel que yo elija, y me devuelva los coeficientes del modelo con la variable ya transformada. Que me avise si la variable tiene ceros o negativos.

### Qué hizo el SKILL

- Evaluó las librerías: la función usa solo R base (`stats`). `MASS` 7.3.65 y `car` 3.1.5 están instaladas y se usan solo como referencia en la prueba. No se instaló nada.
- Probó contra `MASS::boxcox`, `car::powerTransform`, `car::testTransform` y `lm()` en tres conjuntos de datos: la estimación de lambda coincide a 4E-4 con `MASS` (rejilla de 0,001) y a 2E-6 con `car`; el perfil de verosimilitud difiere de `MASS` solo en una constante (rango 1E-12); coeficientes y errores estándar coinciden con `lm()` a 1E-8.
- Hallazgo del piloto: el intervalo de `car::powerTransform` es de Wald, no de razón de verosimilitudes; no se compara con el de la función (ver `regresion-boxcox/referencia.md`).

### En Excel

Datos: `cars` de R (50 filas) con `dist` en `A1:A51` (encabezado en `A1`) y `speed` en `B1:B51`.

```
=R.RegresionBoxCox(B1:B51, A1:A51, , , , 1)
```

Salida real de `TipoOutput 1`:

| Indicador | Valor |
|---|---|
| Lambda (estimación) | 0,4305987 |
| Límite inferior | 0,2203769 |
| Límite superior | 0,6696120 |
| Nivel de confianza | 0,95 |
| Log-verosimilitud en lambda | -126,7292 |
| Estadístico RV contra lambda = 0 | 17,42178 |
| Valor p contra lambda = 0 | 2,993754E-05 |
| Estadístico RV contra lambda = 1 | 17,80471 |
| Valor p contra lambda = 1 | 2,447772E-05 |
| N | 50 |
| El rango de búsqueda limita el resultado (1:Sí, 0:No) | 0 |

`TipoOutput 2` (coeficientes del modelo con `dist` transformada):

| Variable | Estimación | Error estándar | t | Valor p |
|---|---|---|---|---|
| (Intercepto) | 1,0466220 | 0,7553264 | 1,385655 | 0,1722571 |
| speed | 0,5064258 | 0,0464379 | 10,905442 | 1,374952E-14 |

`car::testTransform` da, para los mismos datos, un estadístico de razón de verosimilitudes de 17,42178 contra lambda = 0 y 17,80471 contra lambda = 1. Con `=R.RegresionBoxCox(B1:B51,A1:A51,,,,3)` se obtiene el perfil de verosimilitud (101 valores de lambda) para dibujar la curva con el gráfico de Excel. `=R.RegresionBoxCox(,,,,,0)` devuelve la lista de salidas.

## Lo que no se comprobó

- La aparición de las funciones en Excel y la presentación de las tildes del cuadro fx: requieren abrir Excel (ver `references/excel.md`). Las pruebas llaman a las funciones desde Julia y R con rangos construidos como los entrega Excel, sin pasar por el complemento.
- Las salidas de las tablas anteriores son las de la prueba; la hoja de Excel puede mostrar otro formato numérico.
