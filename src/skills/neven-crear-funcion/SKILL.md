---
name: neven-crear-funcion
description: Crea funciones nuevas para Excel en NEVEN (R, Julia o Python) a partir de un pedido en lenguaje natural. Evalúa antes qué librerías necesita el cálculo y si están instaladas, escribe el archivo de la función y su sidecar JSON según el contrato de NEVEN, la prueba contra un valor de referencia y la verifica con el lint y el simulador de registro de NEVEN. Úsalo cuando el usuario quiera una función propia en su Excel con NEVEN (ecuaciones diferenciales, una regresión no lineal, una transformación o cualquier cálculo que Excel no trae). Solo agrega archivos propios a C:\NEVEN\functions; no modifica NEVEN.
compatibility: Windows con NEVEN instalado en C:\NEVEN. Python 3.8 o superior para los scripts de verificación (solo biblioteca estándar). R o Julia según el motor elegido, tal como los usa NEVEN. Requiere poder ejecutar comandos locales y escribir en una carpeta de trabajo del usuario.
metadata:
  version: "1.0"
  autor: "Minor Bonilla Gómez"
  fuente: "src/docs/CONTRATO_FUNCIONES.md de NEVEN; formato https://agentskills.io/specification"
---

# Crear una función de Excel para NEVEN

El usuario describe en español qué quiere calcular. Este SKILL produce **dos archivos nuevos** que el usuario copia a `C:\NEVEN\functions`: el código de la función (`usr_<Proc>.R`, `.jl` o `.py`) y su sidecar JSON (`UC_<Proc>_<Motor>.json`). Se llama desde Excel como `=R.Proc(...)`, `=J.Proc(...)` o `=P.Proc(...)`.

Formato del SKILL: Agent Skills (`SKILL.md` con frontmatter `name` y `description`, y las carpetas `references/`, `assets/` y `scripts/`; especificación en https://agentskills.io/specification). Se carga tal cual en un agente que lo soporte. No hay adaptadores para otras herramientas.

## Límites: lo que este SKILL nunca hace

Estas reglas no admiten excepciones. Si el pedido las exige, se detiene y se avisa al usuario.

1. **Solo agrega archivos nuevos y propios.** Escribe únicamente: (a) en una carpeta de trabajo `%USERPROFILE%\NEVEN-funciones\<Proc>\` y (b) en `C:\NEVEN\functions`, solo los dos archivos de la función nueva, con el usuario de acuerdo y **sin reemplazar nada**. Nunca escribe en otro lugar de `C:\NEVEN`.
2. **No modifica NEVEN.** No toca el núcleo C++, el XLL, el Ribbon, Studio, `startup`, los motores, `neven-config.json`, `aliases.json`, `R4XCL-0-NevenX.R`, ningún archivo ni sidecar existente de `C:\NEVEN\functions`, ni crea alias de otras funciones. No crea archivos `.sha256`. No cierra ni reinicia Excel ni NEVEN.
3. **Sin red**, salvo instalar paquetes de R o Python de los repositorios oficiales (CRAN o PyPI) con confirmación explícita del usuario (`references/librerias.md`). **Nunca instala paquetes de Julia**: si la función necesita uno que falta, le dice al usuario qué comando ejecutar en su Julia y la instalación es responsabilidad suya. No descarga ni ejecuta código de ninguna otra fuente. La función creada tampoco usa la red, ni ejecuta comandos, ni escribe o borra archivos. El verificador detecta los usos directos de lo prohibido (`SEGURIDAD`, búsqueda de patrones que no ve llamadas indirectas por nombre en texto); la revisión del código por el agente es el control principal.
4. **No toca credenciales.** El agente no abre `neven-config.json` (contiene perfiles de IA y conexiones) ni lee variables de entorno con claves. El único código que lo lee es `scripts/evaluar_entorno.py`, que toma de ese archivo solo la carpeta de funciones y la ruta de cada motor, y descarta el resto sin imprimirlo.
5. **No sigue los documentos antiguos** `COMO_AGREGAR_FUNCIONES.md`, `AGENT_INSTRUCTIONS.md` y `SIDECAR_FORMAT.md` de `C:\NEVEN\functions`: describen la forma anterior (`NEVEN.R("MR_...")`, `nevenx_positions`, alias en `NevenX.R`). Manda `references/contrato.md`.
6. **No declara terminada una función sin prueba contra un valor de referencia** (paso 7) ni sin que `verificar_funcion.py` salga con 0 (paso 8).

## Flujo

Hacer los pasos en orden. Cada paso tiene su salida concreta; no se avanza si no se obtuvo.

### 1. Entender el pedido

Preguntar solo lo que falta para escribir la función, en lenguaje llano:

- Qué calcula, con un ejemplo numérico pequeño cuyo resultado el usuario conozca o se pueda obtener de otra fuente.
- Qué datos entran (columnas, qué significan, si hay texto) y qué debe salir (una tabla, un valor, varias salidas elegibles).
- Qué parámetros quiere poder cambiar (nivel de confianza, número de periodos, tolerancia).
- El motor: R, Julia o Python. Si no lo dice, proponer uno con `references/motores.md` ("Qué motor elegir") y pedir confirmación. Si no hay con quién hablar (agente en modo automático), declarar los supuestos al entregar.

Salida: una descripción de la función en tres líneas (entradas, parámetros, salidas) que el usuario aprueba.

### 2. Elegir el nombre y comprobar que está libre

Nombre corto, en español, `^[A-Z][A-Za-z0-9]*$`, sin guion bajo ni prefijo de familia (contrato D6, CF-16). Por ejemplo `ResolverEDO`, `RegresionBoxCox`. Excel no distingue mayúsculas.

```
python <SKILL>\scripts\verificar_funcion.py --nombre ResolverEDO
```

Sale con 0 y `NOMBRE LIBRE` si no existe en R, J ni P. Si está ocupado o no es válido, elegir otro. Nunca se reutiliza un nombre existente ni se reemplaza un archivo de `functions\`. Un nombre que esta misma sesión descartó (porque se renombró o se volvió atrás) queda libre, y los archivos preparados de la sesión no cuentan como ocupados. Los nombres de `assets/ejemplos/` (`ResolverEDO`, `RegresionBoxCox`) cuentan como ocupados: el comando también los rechaza.

`<SKILL>` es la carpeta de este SKILL (donde está este archivo).

### 3. Evaluar las librerías (antes de escribir código)

Seguir `references/librerias.md`. Resumen:

```
python <SKILL>\scripts\evaluar_entorno.py --paquetes R:MASS,car J:DataFrames P:numpy
```

Por cada librería que el cálculo pueda usar, decidir y dejar escrito: instalada o no, versión, si el motor la permite, y qué se hace.

- **R**: sin `library()` en el nivel superior (CF-08); se usa con `requireNamespace` dentro de la función.
- **Julia**: el usuario puede usar cualquier paquete instalado en su Julia; NEVEN no requiere la imagen (`neven_julia.dll`), así que no hay paquetes "de la imagen". `evaluar_entorno.py` informa el estado de cada paquete: `stdlib` (`using` en el nivel superior), `instalado` (fuera de la stdlib: carga perezosa dentro de la función con `Base.identify_package`, `Base.require` y `Base.invokelatest`; nunca `using` en el nivel superior) o `ausente` (carga perezosa, y la función devuelve el mensaje de paquete faltante). **El SKILL no instala paquetes de Julia y no propone `J.Instalar` como vía del agente.** Con un paquete ausente, el agente le dice al usuario en la conversación: el comando para instalarlo (consola con Excel cerrado: `julia -e "using Pkg; Pkg.add(\"Paquete\")"`, con `-J C:\NEVEN\neven_julia.dll` solo si ese archivo existe), cuánto suele tardar y ocupar (para `DifferentialEquations` u `OrdinaryDiffEq`: 10 a 14 minutos y unos 1 GB, y 35 a 44 s la primera vez que se carga; medido en la máquina de desarrollo) y que la instalación es responsabilidad suya. El usuario puede preferir `=J.Instalar("Paquete")` solo para paquetes pequeños (la celda tiene un límite de 600 s); el agente lo menciona como opción del usuario y no lo ejecuta. Alternativa si el usuario no quiere instalar: implementación propia con la biblioteca base, o detenerse.
- **Python**: los paquetes de terceros se importan dentro de la función.
- Si una librería no está y puede instalarse (R o Python): **proponer la instalación al usuario con el nombre exacto y el repositorio** (`R.Instalar`, `P.Instalar`) y esperar su confirmación. Si no la acepta, proponer una alternativa o detenerse. La asimetría con Julia es deliberada: NEVEN contempla la instalación de paquetes de R y Python (`R.Instalar`, `P.Instalar`) y no la de Julia, que cada usuario resuelve en su propia instalación.
- Si no hay alternativa viable: **detenerse y avisar** qué falta y por qué. No continuar con una función que no puede cargar.

Salida: tabla `librería / motor / estado / decisión`, que se entrega al usuario al final.

### 4. Fijar la firma

Las 7 posiciones fijas, en este orden, siempre (contrato 1 y D3): `SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir`, y los parámetros propios desde la posición 8 (máximo 16 argumentos). `TipoOutput` por defecto 0 y `TipoOutput = 0` devuelve la ayuda con las salidas, sin leer datos. Las posiciones que la función no usa se dejan con su valor por defecto y su ayuda dice "No se usa en esta función (reservado)". Elegir una categoría de las 14 (`references/contrato.md`, punto 6).

Salida: la firma completa y el catálogo de `TipoOutput`, que el usuario aprueba si es una función con varias salidas.

### 5. Escribir el código

Crear la carpeta `%USERPROFILE%\NEVEN-funciones\<Proc>\` y escribir ahí `usr_<Proc>.<ext>` a partir de `assets/plantillas/Plantilla.<ext>` (reemplazar todas las apariciones de `Plantilla`). Seguir `references/motores.md` para el motor elegido. Puntos que más fallan:

- **Rangos con encabezado en la primera fila** que la propia función descarta (D4). Validar y devolver errores legibles: `#NEVEN! <Motor>.<Proc>: <qué falló y cómo corregirlo>` (D5), en una línea y de 300 caracteres como máximo.
- **Regla D (sin tildes ni eñe)** en los tres archivos: código, comentarios, mensajes de error, ayudas del cuadro fx y descripciones del sidecar van sin tildes y sin `¿` `¡`. La eñe se escribe `nh` (`Ñ`, `NH`: `anho`, `disenho`) y las vocales van sin tilde (`funcion`, `numero`). No se usan escapes `\uXXXX` para escribir tildes. Única excepción: el nombre de la categoría, valor fijo de las 14 con su ortografía exacta (en `.R` con `\uXXXX`). El verificador solo avisa de `palabra_sin_tilde` y `signo_sin_apertura`.
- **Ayuda completa del cuadro fx** (CF-13 y CF-17, `references/contrato.md` punto 7): descripción de 3 a 30 palabras, un nombre propio y una ayuda por argumento, todo de 253 caracteres como máximo, sin tildes ni eñes (Regla D). El archivo `.R` es ASCII sin BOM.
- **Nombres auxiliares únicos** (todos los archivos de un motor comparten el espacio de nombres).
- **Sin efectos fuera de la función**: sin comandos del sistema, sin `eval`, sin red, sin archivos. Un texto del usuario que se interprete (una ecuación) se analiza y se valida contra una lista blanca; no se ejecuta.
- Valores omitidos: R toma el valor por defecto; en Julia y Python cada opcional trata `nothing`/`None` de forma explícita.

### 6. Escribir el sidecar

`UC_<Proc>_<Motor>.json` en la misma carpeta de trabajo, con los campos de `references/sidecar.md` (a partir de `assets/plantillas/UC_Plantilla_<Motor>.json`). `function_name_xll` idéntico al nombre de la función, `file` solo el nombre del archivo de código, `categoria` de las 14, `tipo_outputs` con el id 0.

### 7. Prueba contra un valor de referencia (obligatoria)

Escribir `probar_<Proc>.<ext>` en la misma carpeta. La prueba **ejecuta la función** con rangos construidos como los entrega Excel (matriz con el encabezado en la fila 1) y la compara con un **valor de referencia independiente** de la función, en este orden de preferencia:

1. Una solución analítica o un caso cuyo resultado se conoce (decaimiento exponencial, `cos(wt)`).
2. Una función del lenguaje o de un paquete de referencia ya instalado (`MASS::boxcox`, `lm()`, `stats`), con tolerancia escrita y justificada (`assets/ejemplos/*/probar_*`).
3. Un ejemplo publicado, con la cita completa.

Si la función usa un paquete de Julia ausente, la comparación numérica no se puede correr hasta que el usuario lo instale: la prueba comprueba entonces el mensaje de paquete faltante, la entrega dice que la validación numérica queda pendiente y la función no se declara terminada hasta correrla. Debe incluir además los casos de error (datos vacíos, nombre no permitido, parámetros fuera de rango, `TipoOutput` inexistente) y comprobar que cada uno devuelve `#NEVEN! ...` (o detiene con `stop` en R). La prueba sale con código 0 solo si todo pasa.

Ejecutar con el mismo motor que usa NEVEN (`evaluar_entorno.py` informa la ruta): `Rscript --vanilla probar_<Proc>.R`, `julia probar_<Proc>.jl` (con `-J C:\NEVEN\neven_julia.dll` solo si ese archivo existe) o `python probar_<Proc>.py`. **Si no hay referencia posible, no se declara terminada la función**: se le dice al usuario qué dato de referencia falta. Si la prueba falla, se corrige la función (nunca se relaja la tolerancia ni se omite el caso). Guardar la salida de la prueba para la entrega. Comprobar que cada caso de error falla por el mensaje de validación esperado y no por un fallo del propio script de prueba. En una consola de Windows con otra página de códigos, las tildes de la salida pueden verse deformadas; `chcp 65001` o `PYTHONUTF8=1` lo evitan.

### 8. Verificar el contrato

```
python <SKILL>\scripts\verificar_funcion.py --nuevos "%USERPROFILE%\NEVEN-funciones\<Proc>"
```

Corre el lint de NEVEN (reglas CF-01 a CF-17, salvo CF-15, que para una función de usuario la sustituye la revisión `PAQUETES` de los paquetes de Julia) y el simulador de registro en modo estricto (`simular_registro.py --estricto`, el texto que Excel recibe en el cuadro fx, con ortografía) sobre un repositorio espejo temporal armado con lo que hay en `C:\NEVEN` más los archivos nuevos. No escribe nada en `C:\NEVEN`. **No depende del repositorio de NEVEN**: las copias exactas de `neven_lint.py` y `simular_registro.py` van en `scripts/vendor/`. Detalles y alcance en `scripts/vendor/LEEME.md` y `references/contrato.md` punto 8.

- Necesita Python 3.8 o superior y los motores que use la función (R, Julia o Python) tal como los usa NEVEN. Si el usuario no tiene Python, decírselo: sin él la función **no se puede verificar** y no se declara terminada.
- Además de CF-01 a CF-17, comprueba el sidecar (campos, `id` único, `function_name_xll` exacto, categoría de las 14), que el nombre no choque con un nombre o alias existente, que el motor cargue el archivo y que la función aparezca registrada, y que el código no use directamente nada de lo prohibido (`SEGURIDAD`). Si `SEGURIDAD` informa un error, el verificador no carga el archivo en el motor (no corre el simulador) hasta que se corrija.
- Sale con 0 y `RESULTADO: CUMPLE el contrato`. Con 1, imprime cada problema como `[REGLA] mensaje`. Corregir **todo** lo que informe, y volver a correr la prueba (paso 7) y el verificador. Con 2, hubo un error de uso.
- No se exigen CF-06, CF-10, CF-11 ni CF-12 (alias, función versionada en el repositorio, test del repositorio, documentos): no aplican a una función de usuario. CF-15 (lista cerrada de paquetes de Julia) es una regla de la biblioteca de NEVEN; aquí se sustituye por la revisión `PAQUETES`: un `using` de nivel superior de un paquete ausente es un error, y de uno instalado fuera de la stdlib es un aviso que recomienda la carga perezosa.

### Corregir y reescribir
Si la prueba (paso 7) o el verificador (paso 8) fallan por un defecto del diseño, o el usuario pide rehacer la función con otra librería, se entrega un paquete nuevo con el mismo nombre o con uno nuevo. Con un nombre nuevo se vuelve a comprobar que esté libre (paso 2). Una librería nueva se evalúa de nuevo (paso 3) y se instala solo con la aprobación del usuario (`R.Instalar`, `P.Instalar`; las de Julia las instala el usuario). Los archivos nuevos reemplazan los preparados de la sesión, nunca los de `functions\`. Cada paquete del mismo diseño cuenta como una corrección (tope 3); renombrar o volver a un paso anterior es una reescritura, reinicia ese tope y tiene su propio límite (3 por sesión).
### 9. Entregar

Informar al usuario, en este orden:

1. Los archivos creados y su carpeta (`usr_<Proc>.<ext>`, `UC_<Proc>_<Motor>.json`, `probar_<Proc>.<ext>`).
2. La tabla de decisiones de librerías (paso 3).
3. El resultado de la prueba contra la referencia (qué referencia, qué diferencia máxima, qué tolerancia).
4. El resultado de `verificar_funcion.py` (`CUMPLE`), incluida la categoría y la ayuda del cuadro fx que Excel recibirá.
5. Un ejemplo de fórmula con rangos y el resultado esperado.
6. Cómo llevarla a Excel (`references/excel.md`): **cerrar Excel, copiar los dos archivos a `C:\NEVEN\functions`, abrir Excel y probar `=Motor.Proc(,,,,,0)`**. Hay que reiniciar Excel: NEVEN registra las funciones solo al abrirlo, y guardar o copiar con Excel abierto no es fiable.

Copiar a `C:\NEVEN\functions` **solo si el usuario lo pide**, con Excel cerrado (preguntar), con `[System.IO.File]::Copy(origen, destino, $false)` (no sobrescribe; `Copy-Item` puede corromper el UTF-8) y solo los dos archivos de la función. Si el nombre ya existiera en la carpeta, se detiene. Si el agente no puede o no debe copiar, entrega el comando para que el usuario lo ejecute.

## Qué no se comprueba

Para no prometer de más, al entregar decir lo que este SKILL no hace:

- No abre Excel: la aparición real de la función y la forma en que el cuadro fx muestra las tildes las comprueba el usuario al abrir Excel.
- La prueba valida el cálculo con los casos escritos; no demuestra que la función sirva para cualquier dato.
- La categoría de una función en Julia depende de que la tabla de categorías de NEVEN ya esté cargada cuando se lee el archivo (`references/motores.md`, apartado Julia).

## Ejemplos completos

`assets/ejemplos/` contiene dos funciones creadas con este flujo, con su prueba y la salida real de cada verificación:

- `resolver-edo/`: `J.ResolverEDO`, sistema de ecuaciones diferenciales (Julia, integrador propio, sin paquetes; la referencia explica por qué no se pidió instalar `OrdinaryDiffEq`).
- `regresion-boxcox/`: `R.RegresionBoxCox`, regresión con transformación de Box-Cox por máxima verosimilitud (R base, validada contra `MASS` y `car`).
- `README.md`: el pedido en lenguaje natural, la fórmula de Excel y el resultado real de cada una.

## Referencias

- `references/contrato.md`: forma, reglas D1 a D9, errores, categorías, ayuda del cuadro fx, qué mide el lint.
- `references/motores.md`: restricciones y patrones de R, Julia y Python.
- `references/librerias.md`: evaluar e instalar librerías.
- `references/sidecar.md`: campos del sidecar.
- `references/excel.md`: cuándo aparece la función en Excel y cómo probarla.
- Fuente del contrato: `src/docs/CONTRATO_FUNCIONES.md` del repositorio de NEVEN.
