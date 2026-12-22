# El sidecar JSON de una función de usuario

Fuente: contrato (`src/docs/CONTRATO_FUNCIONES.md`, sección 6 e INV-SJ de la ontología P2). El sidecar es el archivo `.json` que acompaña al código. No hace falta para que la función exista en Excel; sirve para la ayuda del Tab Ayuda y el asistente. El SKILL siempre crea uno, **propio de la función nueva**: nunca edita un sidecar existente ni `aliases.json`.

## Nombre del archivo y del `id`

- Archivo: `UC_<Procedimiento>_<Motor>.json`, con `<Motor>` = `R`, `Julia` o `Python`. Ejemplo: `UC_ResolverEDO_Julia.json`.
- `id`: igual al nombre del archivo sin la extensión (`UC_ResolverEDO_Julia`). **Único** entre todos los sidecars de `C:\NEVEN\functions` (INV-SJ-05; `verificar_funcion.py` lo comprueba).
- Familia fija: `"family": "UC"`, `"family_label": "Mis Funciones"` (la misma que usan `UC_EjemploBasico.json` y sus hermanos).

## Campos

| Campo | Valor | Regla |
|---|---|---|
| `id` | `UC_<Proc>_<Motor>` | único |
| `family` | `"UC"` | fijo |
| `family_label` | `"Mis Funciones"` | fijo |
| `name` | nombre legible, por ejemplo `"Resolver EDO (Julia)"` | libre |
| `description` | una o dos frases sobre qué calcula, con una llamada de ejemplo `=Motor.Proc(...)` | libre |
| `languages` | `["r"]`, `["julia"]` o `["python"]` | coincide con el motor del archivo |
| `function_name` | `"<Proc>"` | igual al nombre de la función |
| `function_name_xll` | `"<Proc>"` | **idéntico al nombre de la función en el código** (CF-05, INV-SJ-02) |
| `file` | `"usr_<Proc>.<ext>"` | **solo el nombre**, sin ruta (INV-SJ); es el archivo de código que se copia junto al sidecar |
| `categoria` | una de las 14 categorías, con su ortografía exacta (única excepción a la Regla D) | contrato 8 |
| `tipo_outputs` | lista `{"id": n, "label": "..."}` | el `id` 0 es la ayuda ("Ayuda: salidas disponibles") |
| `wikipedia_url` | opcional | si se pone, una URL real |

**No se incluye** `nevenx_positions`: es de `NevenX.R`, que una función nueva no usa (se llama con la forma directa `=R.Proc(...)`). `verificar_funcion.py` lo rechaza. Tampoco `variable_roles` ni `parameters` (son de Data Lab).

## Reglas de formato

- JSON válido, UTF-8 sin BOM. Regla D: sin tildes ni eñe en `name`, `description` y `label`; la única excepción es `categoria`.
- `function_name_xll` e `id` se comprueban contra el código y contra los sidecars existentes.
- `tipo_outputs` coincide con las salidas de `TipoOutput` de la función (mismas etiquetas que `attr(f, "tipo_outputs")` en R).

## Plantillas

`assets/plantillas/UC_Plantilla_R.json`, `UC_Plantilla_Julia.json` y `UC_Plantilla_Python.json`. Ejemplos completos: `assets/ejemplos/*/UC_*.json`.
