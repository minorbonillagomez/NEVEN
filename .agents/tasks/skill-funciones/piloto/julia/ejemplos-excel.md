# Ejemplos en Excel: `J.TrayectoriaEDO`

Los resultados salen de ejecutar la función en Julia con los mismos rangos (`salida_ejemplos.txt`). No se probaron en Excel: la función no se copió a `C:\NEVEN` (ver `mediciones.md`). En Excel con configuración regional en español el separador de argumentos es `;` en lugar de `,`.

Entrada: `SetDatosX` (posición 1) son las ecuaciones, una fila por variable con encabezado en la fila 1; `SetDatosY` (posición 2) son los parámetros con encabezado. Después van `Escala, Categorica, Filtro` (vacíos), `TipoOutput` (1), `SetDatosPredecir` (vacío), `TInicial`, `TFinal`, `Puntos`, `Tolerancia`.

## 0. Ayuda de las salidas (no lee datos)
```
=J.TrayectoriaEDO(,,,,,0)
```
| TipoOutput | Salida |
|---|---|
| 0 | Esta ayuda |
| 1 | Trayectoria: tiempo y valor de cada variable |

## 1. Decaimiento exponencial
Datos de prueba: `A1:C2` y `E1:F2`.

| | A | B | C | | E | F |
|---|---|---|---|---|---|---|
| 1 | Variable | Ecuación | Inicial | | Parámetro | Valor |
| 2 | x | -k*x | 1 | | k | 0.5 |

```
=J.TrayectoriaEDO(A1:C2,E1:F2,,,,1,,0,10,6)
```
Resultado:

| Tiempo | x |
|---|---|
| 0 | 1 |
| 2 | 0.36787944322499444 |
| 4 | 0.13533528537750894 |
| 6 | 0.049787070342492155 |
| 8 | 0.018315640703771233 |
| 10 | 0.006737948683662947 |

Referencia `exp(-0.5 t)`: 1, 0.36787944117144233, 0.1353352832366127, 0.049787068367863944, 0.01831563888873418, 0.006737946999085467.

## 2. Oscilador armónico (dos variables)
x' = v, v' = -w² x, con x(0) = 1, v(0) = 0 y w = 2.

| | A | B | C | | E | F |
|---|---|---|---|---|---|---|
| 1 | Variable | Ecuación | Inicial | | Parámetro | Valor |
| 2 | x | v | 1 | | w | 2 |
| 3 | v | -w^2*x | 0 | | | |

```
=J.TrayectoriaEDO(A1:C3,E1:F2,,,,1,,0,3,7)
```
Resultado:

| Tiempo | x | v |
|---|---|---|
| 0 | 1 | 0 |
| 0.5 | 0.5403023045819298 | -1.6829419667571266 |
| 1 | -0.41614683531087077 | -1.818594844368521 |
| 1.5 | -0.9899924891650375 | -0.28224001130408327 |
| 2 | -0.6536436134337411 | 1.5136049783698535 |
| 2.5 | 0.283662183993359 | 1.9178485243456675 |
| 3 | 0.9601702725761705 | 0.5588309826296038 |

Referencia `cos(2t)`: 1, 0.5403023058681398, -0.4161468365471424, -0.9899924966004454, -0.6536436208636119, 0.28366218546322625, 0.960170286650366.

## 3. Depredador y presa (Lotka-Volterra)
| | A | B | C | | E | F |
|---|---|---|---|---|---|---|
| 1 | Variable | Ecuación | Inicial | | Parámetro | Valor |
| 2 | presa | a*presa-b*presa*pred | 10 | | a | 1.1 |
| 3 | pred | -c*pred+d*presa*pred | 5 | | b | 0.4 |
| 4 | | | | | c | 0.4 |
| 5 | | | | | d | 0.1 |

```
=J.TrayectoriaEDO(A1:C3,E1:F5,,,,1,,0,2,5)
```
Resultado:

| Tiempo | presa | pred |
|---|---|---|
| 0 | 10 | 5 |
| 0.5 | 5.653100082247564 | 6.032654159803288 |
| 1 | 2.881093269264358 | 6.067427721382037 |
| 1.5 | 1.5577707979860704 | 5.52659797462958 |
| 2 | 0.9596037348867013 | 4.809397207304703 |

Para graficar: con `Puntos` = 501 y `TFinal` = 50 la fórmula devuelve 501 filas por 3 columnas; en Excel se selecciona el rango desbordado y se inserta un gráfico de dispersión con líneas (Tiempo en X).

## 4. Error legible
Con la ecuación `-k*x` y sin el parámetro `k`:
```
=J.TrayectoriaEDO(A1:C2,,,,,1,,0,1)
```
`#NEVEN! J.TrayectoriaEDO: el nombre 'k' de la ecuación '-k*x' no es una variable, un parámetro ni t`

## Escribir las ecuaciones
- Operadores `+ - * / ^`, paréntesis, números (`1e-3`), `t` (tiempo), `pi`, nombres de variables y de parámetros.
- Funciones: `sin cos tan asin acos atan sinh cosh tanh exp log sqrt abs` (un argumento), `min max atan2` (dos).
- Cualquier otro nombre, símbolo o función da un error `#NEVEN!`. El texto no se ejecuta como código.
