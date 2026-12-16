# Mediciones del piloto (a) Julia: `J.TrayectoriaEDO`

Solo valores medidos en esta sesión (Julia 1.12.6 con `-J C:\NEVEN\neven_julia.dll`, Windows). Evidencia: `salida_prueba_iter2.txt`, `salida_verificar_funcion.txt`, `salida_ejemplos.txt` y el extracto de la iteración 1 en `transcripcion.md`.

## ¿Pasó a la primera?
| Control | ¿A la primera? | Ejecuciones hasta pasar |
|---|---|---|
| Verificador del contrato (lint CF-01..CF-17 + simulador de registro estricto, `verificar_funcion.py --nuevos`) | Sí | 1 |
| Prueba contra referencia (`probar_TrayectoriaEDO.jl`, 25 comprobaciones) | No: falló 1 de 25 | 2 |
| Nombre libre (`verificar_funcion.py --nombre`) | Sí | 1 |

Iteraciones de corrección del código: 1 (causa: ámbito de la variable `f` en el analizador de ecuaciones, ver `transcripcion.md`). El verificador se ejecutó una sola vez, después de pasar la prueba.

## Diferencia numérica contra la referencia analítica
Integrador: Dormand-Prince 5(4) propio, `Tolerancia` = 1e-8 (relativa y absoluta). Diferencia máxima absoluta sobre toda la malla:

| Caso | Referencia | Intervalo, puntos | Diferencia máxima | Tolerancia de la prueba |
|---|---|---|---|---|
| Decaimiento `x' = -0.5 x`, x(0)=1 | `exp(-0.5 t)` | 0 a 10, 201 | 1.0164091790443308e-12 | 1e-6 |
| Oscilador, x (w = 2) | `cos(2t)` | 0 a 20, 401 | 6.760342996514623e-8 | 1e-6 |
| Oscilador, v (w = 2) | `-2 sin(2t)` | 0 a 20, 401 | 1.4099701073355675e-7 | 1e-6 |
| Forzado `x' = cos(t)`, x(1)=sin(1) | `sin(t)` | 1 a 8, 101 | 3.934717135445354e-12 | 1e-6 |

Los errores del oscilador son mayores porque el error global del integrador se acumula en 20 unidades de tiempo con `Tolerancia` 1e-8. La tolerancia de la prueba (1e-6) no se cambió entre iteraciones.

Con la malla de 6 puntos de `ejemplos-excel.md` (decaimiento, 0 a 10), la diferencia en t = 2 es 2.05e-9 (0.36787944322499444 contra `exp(-1)` = 0.36787944117144233).

## Otros datos medidos
- Comprobaciones de la prueba: 25 de 25 `OK`, 0 `FALLA`; código de salida del proceso de la prueba: 0.
- Casos de error: 15, todos devuelven `#NEVEN! J.TrayectoriaEDO: ...` en una línea de 300 caracteres o menos.
- Verificador: `RESULTADO: CUMPLE el contrato`; categoría que recibe Excel: Ecuaciones diferenciales; 11 argumentos; ayuda de cada argumento y de la función dentro de 255 caracteres (CF-13 ok).
- Tiempo de una llamada ya compilada (depredador-presa, 0 a 50, 501 filas): 0.0031 s (segunda llamada en la misma sesión; la primera incluye compilación y no se midió por separado).
- Tamaño del archivo de la función: 344 líneas (`Get-Content`).

## No medido
- Comportamiento dentro de Excel (aparición de la función, tildes en el cuadro fx, desbordamiento de la matriz): no se abrió Excel ni se copió nada a `C:\NEVEN`.
- Tiempo de la primera llamada (compilación) dentro de ControlJulia.
- Sistemas rígidos reales: el caso `x' = x^2` (explosión en t = 1) devuelve un error legible, pero no se probó un sistema rígido que converja.
