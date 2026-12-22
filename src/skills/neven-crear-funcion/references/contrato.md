# Contrato de funciones de NEVEN: resumen operativo

Fuente: `src/docs/CONTRATO_FUNCIONES.md` del repositorio de NEVEN (secciones 1, 2, 3, 4, 8, 9 y 13). Este resumen contiene lo que una función de usuario necesita. Si el texto de esta carpeta y el contrato difieren, manda el contrato.

Los documentos `COMO_AGREGAR_FUNCIONES.md`, `AGENT_INSTRUCTIONS.md` y `SIDECAR_FORMAT.md` que pueden existir en `C:\NEVEN\functions` describen la forma anterior (`=NEVEN.R("MR_...")`, `nevenx_positions`, alias en `NevenX.R`). **No se siguen.** El contrato los sustituye (sección 5, 6, 7 y CF-12).

## 1. Forma oficial (sección 1)

```
=Motor.Procedimiento(SetDatosX, SetDatosY, Escala, Categorica, Filtro, TipoOutput, SetDatosPredecir, [extras desde la posición 8])
```

`Motor` es `R`, `J` o `P`. El nombre del procedimiento cumple `^[A-Z][A-Za-z0-9]*$` (CF-16): inicial mayúscula, solo letras y dígitos, sin guion bajo, sin punto, sin prefijo de familia (`AD_`, `MR_`, `ST_`, `MM_`, `JM_`, `JML_`, `JO_`, `JC_`, `DB_`, `DS_`, `FX_`, `GR_`, `MP_`, `TM_`, `UT_`, `UC_`, `RG_`, `PM_`) y sin sufijo. Nombre corto y en español (D6).

| Pos. | Argumento | Contenido | Valor por defecto |
|---|---|---|---|
| 1 | `SetDatosX` | Rango de las variables explicativas, con encabezado en la primera fila | obligatorio |
| 2 | `SetDatosY` | Rango de la variable dependiente, con encabezado | `NULL` / `nothing` / `None` |
| 3 | `Escala` | 1 centra y escala los datos, 0 no | 0 |
| 4 | `Categorica` | 1 pregunta qué columnas son numéricas, 2 las detecta sola, 0 detecta sola si hay texto | 0 |
| 5 | `Filtro` | Rango de una columna con encabezado: 0 incluye la fila, distinto de 0 la excluye | `NULL` / `nothing` / `None` |
| 6 | `TipoOutput` | Qué devuelve la función. **0 devuelve la ayuda con las salidas disponibles** | **0** en funciones nuevas |
| 7 | `SetDatosPredecir` | Rango con encabezado de observaciones nuevas, solo para las salidas de predicción | `NULL` / `nothing` / `None` |
| 8 en adelante | extras propios | Parámetros propios (`K`, `Nivel`, `TFinal`...). Máximo 16 argumentos en total (CF-09) | según la función |

## 2. Reglas D1 a D9 (sección 2)

- **D1** El centrado y escalado se llama `Escala`.
- **D2** `SetDatosX` va primero y `SetDatosY` segundo.
- **D3** Las 7 posiciones están siempre reservadas, aunque la función no use alguna (la deja con su valor por defecto y la ignora; en la ayuda dice "No se usa en esta funcion (reservado)"). Los parámetros propios van desde la posición 8, nunca antes.
- **D4** Los rangos llevan siempre encabezado en la primera fila. Si la función necesita la matriz pura, **la propia función descarta esa fila**. El usuario no tiene que recordar excepciones.
- **D5** Los errores se devuelven en la celda como `#NEVEN! <Motor>.<Procedimiento>: <mensaje>`.
- **D8** NEVEN asume matrices dinámicas de Excel 365/2021+ (desbordamiento automático). Las fórmulas se escriben sin llaves ni Ctrl+Mayús+Enter.
- **D9** ControlR no envía a Excel los nombres de fila que son enteros positivos consecutivos (`"1".."n"`). Si la función necesita mostrar la numeración, la devuelve como columna explícita con encabezado.

Dos funciones con el mismo nombre en distintos motores hacen lo mismo. Excel no distingue mayúsculas de minúsculas en los nombres.

## 3. Argumentos omitidos (sección 3)

Un argumento omitido es un hueco en la fórmula, por ejemplo `=R.Proc(X,Y,,,Filtro,1)`.

| Motor | Hueco o celda vacía referenciada | Qué hacer en la función |
|---|---|---|
| R | Toma el valor por defecto de la firma (ControlR omite el hueco y llama con argumentos por nombre). Una celda vacía referenciada llega como `NULL` | Valor por defecto en la firma y, para los extras numéricos, tratar también `NULL` |
| Julia | Llega `nothing` en su posición | `K = isnothing(K) ? 5 : K` en cada parámetro opcional |
| Python | Llega `None` | `K = 5 if K is None else int(K)` en cada parámetro opcional |

## 4. Errores (sección 4)

Una línea y máximo 300 caracteres. El mensaje dice qué dato o parámetro falló y cómo corregirlo (`SetDatosX (posición 1) debe incluir el encabezado en la primera fila`), no el nombre de una variable interna.

- **R**: solo `stop("mensaje")`. ControlR arma `#NEVEN! R.Proc: mensaje`. No se devuelve `data.frame(R4XCL_Error = ...)`.
- **Julia y Python**: la función captura la excepción y devuelve el texto `#NEVEN! J.Proc: mensaje` o `#NEVEN! P.Proc: mensaje` (hasta que NEVEN lo haga solo).

## 5. TipoOutput 0 y la lista de salidas

`TipoOutput = 0` devuelve una tabla `TipoOutput` / `Salida` con las salidas disponibles (la fila 0 es "Esta ayuda"), **sin leer datos**: debe funcionar aunque `SetDatosX` esté vacío. Un `TipoOutput` fuera del catálogo da un error `#NEVEN!` que remite a `TipoOutput = 0`.

## 6. Las 14 categorías (sección 8)

La categoría es metadato (cuadro fx, Tab Ayuda). Se escribe exactamente así. Es la única excepción a la Regla D (sin tildes ni eñe), porque el valor debe coincidir con el registro:

Análisis de datos · Regresión · Series de tiempo · Álgebra lineal · Cálculo numérico · Ecuaciones diferenciales · Optimización · Aprendizaje automático · Manejo de datos · Gráficos y mapas · Probabilidad y simulación · Minería de texto · Sistema y utilidades · Ejemplos

Dónde se declara: R `attr(f, "category")` (con `\uXXXX`); Julia en la tabla `Main._neven_categorias` (ver `motores.md`); Python tercer argumento de `register_function`; y en todos los casos en el sidecar (`categoria`).

## 7. Ayuda del cuadro fx (sección 13, CF-13, CF-17)

Al pulsar el botón fx, Excel muestra la descripción de la función, el nombre de cada argumento y una ayuda por argumento. Reglas:

- Descripción de la función: de **3 a 30 palabras**, no genérica, **253 caracteres como máximo** (límite de `xlfRegister` 255), una línea.
- Cada argumento: **nombre propio** (nunca `a`, `x`, `x1..xn`, `args`, `kwargs`, `Parametro`, `ParametroN`) y **ayuda no vacía de 253 caracteres como máximo**. Con más de 255, Excel rechaza el registro y la función da `#NOMBRE?` (CF-13).
- Los nombres de los argumentos unidos con `, ` caben en 255 caracteres. Máximo 16 argumentos.
- R: `attr(f, "description")` es una lista con `Detalle` y una etiqueta por parámetro, con el nombre exacto y en el orden de `formals`. Julia: docstring con una frase y un bloque `# Arguments` con una viñeta ``- `Nombre`: texto`` por parámetro. Python: `register_function(nombre, descripcion, categoria, [{"name":..., "description":...}])`.
- **Ortografía (Regla D)**: sin tildes ni eñe en las ayudas, descripciones, comentarios y mensajes; la eñe se escribe `nh` y no se usan `¿` ni `¡`. `ortografia_ayuda.py` sigue detectando palabras sin tilde, pero el verificador lo reporta como aviso (`palabra_sin_tilde`, `signo_sin_apertura`) y no bloquea. Las 14 categorías son la excepción y se escriben exactas (en `.R` con `\uXXXX`).
- Convención de los textos repetidos: `SetDatosX` "Variables ... (rango con encabezado en la fila 1)"; `Escala` "Escalar los datos. 1:Si, 0:No (0:Default)"; `Filtro` "Una columna con encabezado. 0:Incluir registro, distinto de 0:Excluir registro"; reservado: "No se usa en esta funcion (reservado)"; `TipoOutput` lista corta "0:Ayuda, 1:..., 2:..." y remite a `TipoOutput = 0` para el detalle; valores por defecto "(4:Default)".

## 8. Qué mide el lint y qué se exige a una función de usuario (sección 9)

`scripts/verificar_funcion.py` corre `neven_lint.py` sobre un repositorio espejo y filtra a la función nueva.

| Regla | Qué comprueba | ¿Se exige? |
|---|---|---|
| CF-01 | Nombre público único por motor (y sin chocar con un alias) | sí |
| CF-02 | Las 7 posiciones fijas en orden; extras desde la 8 | sí |
| CF-03 | `TipoOutput` existe con valor por defecto 0 | sí |
| CF-04 | Descripción, categoría y `tipo_outputs` (y registro en Python) | sí |
| CF-05 | `function_name_xll` del sidecar existe como función en el código | sí |
| CF-06 | El destino de cada alias existe | no: el SKILL no crea alias |
| CF-07 | `.R`: ASCII sin BOM y llaves balanceadas | sí |
| CF-08 | `.R`: sin `library()` ni `require()` en el nivel superior | sí |
| CF-09 | Máximo 16 argumentos | sí |
| CF-10 | La función está versionada en `src/libreria` | no: una función de usuario no está en el repositorio |
| CF-11 | El nombre aparece en un test del repositorio | no: lo sustituye la prueba contra referencia del SKILL |
| CF-12 | Documentos del repositorio sin `NEVEN.R("Nombre")` | no aplica |
| CF-13 | Cada texto de ayuda de 255 caracteres como máximo | sí |
| CF-14 | Sin dispositivos gráficos (`png(`, `pdf(`, `ggsave(`, `savefig(`...) fuera del visor | sí |
| CF-15 | Julia: lista cerrada de paquetes de la biblioteca de NEVEN (`src/libreria/JULIA`) | no: es una regla del repositorio. Para una función de usuario la sustituye la revisión `PAQUETES` (estado de cada paquete de Julia: `using` de nivel superior de un paquete ausente es un error, de uno instalado fuera de la stdlib es un aviso; se recomienda la carga perezosa) |
| CF-16 | Nombre `^[A-Z][A-Za-z0-9]*$` sin prefijo de familia | sí |
| CF-17 | Ayuda del cuadro fx completa (punto 7) | sí |

Además el simulador de registro (`simular_registro.py --estricto`) reproduce el texto que Excel recibe (`pxFunctionHelp`, `pxArgumentText`) y marca nombre genérico, ayuda vacía o genérica, más de 255 caracteres, falta del relleno del último argumento y ortografía.

## Falsos positivos de seguridad
La revisión `SEGURIDAD` busca patrones prohibidos fuera de comentarios. Los patrones de credenciales (`password`, `secret`, `api_key`, `credential`) se buscan también dentro de cadenas, por lo que una función legítima que use esas palabras (por ejemplo una columna llamada "secret") se rechaza. Es una decisión de prudencia: se renombra el texto. La revisión no detecta llamadas indirectas (`do.call("system", ...)`, `getattr`); por eso el control principal es la revisión del código por el agente.

## 9. Gráficos

Este SKILL no crea funciones que dibujen. CF-14 prohíbe abrir dispositivos gráficos o escribir archivos de imagen, y publicar en el visor de NEVEN exige ayudantes de NEVEN (sección 11 del contrato) que quedan fuera del alcance. Si el usuario pide un gráfico, la función devuelve los datos para construirlo (por ejemplo `TipoOutput 3` con el perfil de verosimilitud) y Excel dibuja la curva.
