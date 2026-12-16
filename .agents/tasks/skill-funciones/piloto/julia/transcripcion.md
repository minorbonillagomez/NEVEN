# Piloto (a) Julia: transcripción resumida

Pedido (`prompt.md`, tal cual): "Quiero una función en Excel que resuelva un sistema de ecuaciones diferenciales que yo defina: le doy las condiciones iniciales, los parámetros y el intervalo de tiempo, y me devuelve la trayectoria (tiempo y valores de cada variable) para graficarla."

Se aplicó `src/skills/neven-crear-funcion/SKILL.md` (worktree `skill-funciones`) paso por paso. Archivos leídos por mandato del SKILL: `SKILL.md`, `references/contrato.md`, `references/motores.md`, `references/librerias.md`, `references/sidecar.md`, `references/excel.md`, `assets/plantillas/Plantilla.jl`, `assets/plantillas/UC_Plantilla_Julia.json`. **No se abrió** `assets/ejemplos/resolver-edo/` (contiene la misma función resuelta; ver hallazgo H1). No se copió nada a `C:\NEVEN`, no se ejecutó `Deploy-NEVEN.ps1`, no se tocaron `CHAT.md` ni `src\docs\Paper`.

## Paso 1. Entender el pedido
El SKILL manda preguntar al usuario. Como subagente no hay interlocutor, se registran los supuestos (aprobados por el pedido, no por una respuesta):
- Motor: Julia (el pedido es una EDO; `motores.md` "Qué motor elegir": ecuaciones diferenciales → Julia).
- Entradas: `SetDatosX` = ecuaciones (una fila por variable: Variable | Ecuación | Inicial), `SetDatosY` = parámetros (Parámetro | Valor, opcional). Parámetros propios desde la posición 8: `TInicial` (0), `TFinal` (obligatorio), `Puntos` (101), `Tolerancia` (1e-8).
- Salida: `TipoOutput 1` = tabla `Tiempo | variable 1 | variable 2 ...` para graficar en Excel (el SKILL no dibuja, `contrato.md` punto 9).
- Ya existe `J.EDO` (ecuaciones fijas), por eso la función nueva lee las ecuaciones como texto.

## Paso 2. Nombre
```
python scripts\verificar_funcion.py --nombre TrayectoriaEDO
NOMBRE LIBRE: TrayectoriaEDO (no existe en R, J ni P)
python scripts\verificar_funcion.py --nombre EDO
NOMBRE OCUPADO O NO VALIDO: EDO
  - ya existe J.EDO (Excel no distingue mayusculas)
```
Elegido `TrayectoriaEDO` (regex `^[A-Z][A-Za-z0-9]*$`, sin prefijo de familia, en español). No se usó `ResolverEDO` porque es el nombre del ejemplo del propio SKILL y el pilotaje debe resolver el pedido sin copiarlo.

## Paso 3. Evaluación de librerías
```
python scripts\evaluar_entorno.py --paquetes J:DifferentialEquations,OrdinaryDiffEq,LinearAlgebra,DataFrames
```
Salida real (extracto): Julia 1.12.6, sysimage `C:\NEVEN\neven_julia.dll`.

| librería | motor | estado | decisión |
|---|---|---|---|
| DifferentialEquations | Julia | no instalada; no permitida por CF-15 | No se usa. Julia no instala paquetes (`librerias.md`). |
| OrdinaryDiffEq | Julia | no instalada; no permitida por CF-15 | No se usa. |
| LinearAlgebra | Julia | instalada (stdlib), permitida | No hace falta: el integrador usa solo `Base`. |
| DataFrames | Julia | instalada, permitida | No hace falta: la salida es una `Matrix{Any}`. |

**Decisión: integrador Runge-Kutta propio** (Dormand-Prince 5(4), paso adaptativo, tolerancia relativa y absoluta configurable, salida en una malla uniforme de `Puntos` filas). Sin `using` de ningún paquete: el archivo solo usa `Base`. Las ecuaciones llegan como texto y no se ejecutan: un analizador propio (descenso recursivo) construye cierres a partir de una lista blanca (números, variables, parámetros, `t`, `pi`, `+ - * / ^`, y `sin cos tan asin acos atan sinh cosh tanh exp log sqrt abs min max atan2`). Sin `eval`, sin `parse(text=)`.

## Paso 4. Firma
`TrayectoriaEDO(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir, TInicial, TFinal, Puntos, Tolerancia)`: 11 argumentos (máximo 16), las 7 fijas en orden. `Escala`, `Categorica`, `Filtro`, `SetDatosPredecir` reservados. Categoría "Ecuaciones diferenciales". `TipoOutput`: 0 ayuda, 1 trayectoria.

## Pasos 5 y 6. Código y sidecar
Archivos en `NEVEN-funciones/TrayectoriaEDO/` (carpeta de trabajo dentro del worktree, en lugar de `%USERPROFILE%\NEVEN-funciones\<Proc>\`; ver H3): `usr_TrayectoriaEDO.jl`, `UC_TrayectoriaEDO_Julia.json`. Auxiliares con prefijo `_trayectoriaedo_`; ayuda del cuadro fx por docstring con bloque `# Arguments`; errores `#NEVEN! J.TrayectoriaEDO: ...`; la categoría se declara en `Main._neven_categorias` como indica `motores.md`.

## Paso 7. Prueba contra referencia
`probar_TrayectoriaEDO.jl` (rangos `Matrix{Any}` con encabezado en la fila 1). Referencias analíticas, tolerancia 1e-6 (el integrador se fija en 1e-8; el error global se acumula con el intervalo, por eso 100 veces mayor):
1. decaimiento `x' = -k x`, k = 0.5, x(0)=1: `exp(-k t)`;
2. oscilador `x' = v, v' = -w² x`, w = 2: `cos(wt)` y `-w sin(wt)`;
3. forzado `x' = cos(t)`, x(1) = sin(1): `sin(t)` (comprueba `TInicial` ≠ 0 y el uso de `t`);
4. omitidos (`nothing`), `TipoOutput 0` sin datos y 15 casos de error.

Comando: `julia.exe -J C:\NEVEN\neven_julia.dll probar_TrayectoriaEDO.jl`.

### Iteración 1 (falló 1 de 25 comprobaciones)
Extracto real de la salida:
```
OK    decaimiento: dif max < 1e-6 dif max = 1.0164091790443308e-12
OK    oscilador: dif max x < 1e-6 dif max = 6.760342996514623e-8
OK    oscilador: dif max v < 1e-6 dif max = 1.4099701073355675e-7
FALLA forzado en t: devuelve matriz #NEVEN! J.TrayectoriaEDO: MethodError: no method matching (::var"#_trayectoriaedo_compilar##22#_trayectoriaedo_compilar##23")(::Float64)
RESULTADO: FALLAN 1: forzado en t: devuelve matriz
```
Causa raíz: en el analizador, las funciones internas (`expr`, `term`, `atomo`...) asignan a una variable local `f` y la función externa también terminaba con `f = expr()`. En Julia, una función interna que asigna a un nombre que existe en el ámbito envolvente modifica esa variable en lugar de crear una local. `f` quedó sobrescrita al llamar `cos(t)` y falló. Los casos de decaimiento y oscilador no usan funciones de la lista blanca, por eso pasaron. Corrección: renombrar la variable final a `raiz`. No se tocó ninguna tolerancia ni caso.

### Iteración 2 (25 de 25 pasan)
`salida_prueba_iter2.txt`. Código de salida del proceso medido con `System.Diagnostics.Process`: 0. Diferencias máximas contra la solución analítica: decaimiento 1.0164e-12, oscilador x 6.7603e-8 y v 1.4100e-7, forzado 3.9347e-12.

## Paso 8. Verificador del contrato
```
python scripts\verificar_funcion.py --nuevos ...\NEVEN-funciones\TrayectoriaEDO
```
Una sola ejecución: CF-01 a CF-05, CF-07, CF-08, CF-09, CF-13 a CF-17 `ok`; `categoria de J.TrayectoriaEDO en Excel: Ecuaciones diferenciales`; 11 argumentos; `RESULTADO: CUMPLE el contrato (lint y simulador de registro)` (`salida_verificar_funcion.txt`). No hizo falta iterar.

## Paso 9. Entrega
Ver `mediciones.md` y `ejemplos-excel.md`. No se copió a `C:\NEVEN`; el SKILL lo hace solo a pedido del usuario y con Excel cerrado. No se abrió Excel: aparición real y tildes del cuadro fx quedan sin comprobar (el SKILL lo declara).

## Hallazgos sobre el SKILL
- **H1. El SKILL contiene la solución del pedido.** `assets/ejemplos/resolver-edo/` resuelve exactamente este pedido (`J.ResolverEDO`) y `SKILL.md`, `motores.md` y `librerias.md` lo citan varias veces ("el integrador Dormand-Prince de `J.ResolverEDO`", "Ejemplo completo"). Un agente que lo lea copia en vez de resolver. Para este piloto no se abrió, así que el resultado mide el SKILL sin el ejemplo, y no es comparable con un agente que sí lo lea. Para el piloto de R (Box-Cox) ocurre lo mismo con `regresion-boxcox/`. Conviene medir con un pedido distinto de los ejemplos o con los ejemplos retirados.
- **H2. Falta un patrón de analizador seguro de ecuaciones fuera del ejemplo.** `motores.md` exige "se analiza y se valida contra una lista blanca" pero solo remite al ejemplo `resolver-edo/` para ver cómo. Sin abrirlo, el diseño del analizador (tokenizador, gramática, lista de funciones, errores) vino de conocimiento general del agente, no del SKILL. Se sugiere un párrafo en `motores.md` con la gramática mínima y la lista blanca.
- **H3. La carpeta de trabajo del SKILL es `%USERPROFILE%\NEVEN-funciones\<Proc>\`.** El pedido del piloto indicó el worktree, y `verificar_funcion.py --nuevos <carpeta>` acepta cualquier carpeta, así que no hubo problema. El SKILL no dice que la carpeta pueda ser otra.
- **H4. El paso 1 exige preguntar al usuario y no define qué hacer cuando no hay quién responda** (agente en modo automático o subagente). Se registraron supuestos. Conviene una línea: "si no se puede preguntar, declarar los supuestos en la entrega".
- **H5. Ámbito de variables en Julia.** El único fallo del piloto fue un error clásico de cierres anidados en Julia (variable compartida entre función interna y externa). `motores.md` sección Julia no lo menciona. El paso 7 lo detectó, así que el SKILL cumplió su función; un aviso de una línea ahorraría una iteración.
- **H6. Salida del verificador con otra codificación.** Al ejecutar `verificar_funcion.py` con la consola de Windows, la línea `fx de ...` imprimió `parßmetros` en lugar de `parámetros` (la consola usa cp850/cp1252). El archivo de la función tiene la tilde correcta (la prueba la imprime bien en UTF-8). Es una limitación de visualización del script, no del contrato. Se sugiere que el script fuerce UTF-8 en `sys.stdout` o avise de `chcp 65001`.
- **H7. Cómo capturar la salida de una prueba en PowerShell.** El paso 7 dice "guardar la salida de la prueba", pero en este entorno `& julia ... | ...` no devolvió texto y el código de salida solo se obtuvo con `System.Diagnostics.Process` y redirección a archivo. Es una particularidad del entorno de ejecución del agente, no del SKILL; se anota por si ayuda dar un comando de ejemplo en `excel.md` o `motores.md`.
- **H8. Lo que sí funcionó sin conocimiento extra:** `verificar_funcion.py --nombre`, `evaluar_entorno.py --paquetes J:...` (decide por sí solo que `DifferentialEquations` no es cargable), la plantilla, el docstring con `# Arguments`, el sidecar y el verificador (CUMPLE a la primera).
