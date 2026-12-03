p = r"F:\ANTIGRAVITY\2026\NEVEN\.worktrees\contrato-fase1\src\docs\SIDECAR_FORMAT.md"
raw = open(p, "rb").read().decode("utf8")
eol = "\r\n" if "\r\n" in raw else "\n"
t = raw.replace("\r\n", "\n")

def rep(old, new):
    global t
    assert old in t, old
    t = t.replace(old, new, 1)

rep("# Formato de Archivos Sidecar JSON para Funciones NevenX\n",
    "# Formato de Archivos Sidecar JSON\n\n> La parte de `NevenX` de este documento está sustituida por `CONTRATO_FUNCIONES.md` (secciones 1, 6 y 7): la forma oficial de llamar una función es `=Motor.Procedimiento(...)` y el sidecar es opcional. Este documento sigue describiendo los campos del sidecar para Data Lab.\n")
rep("| **XLL-callable** | Ejecutable desde celdas Excel con `=NEVEN.R()` | `function_name_xll`, `nevenx_positions` |",
    "| **XLL-callable** | Ejecutable desde celdas Excel con `=R.Nombre()` | `function_name_xll` (y `nevenx_positions` solo para `=NevenX.R()`) |")
rep("Nombre usado en `=NEVEN.R(\"nombre\", ...)` |", "Nombre corto exacto de la función de Excel (`=R.nombre(...)`). Debe existir como función en el código |")
rep("| `nevenx_positions` | object | **REQUERIDO** para XLL. Mapeo de posiciones a0, a1, ... a9 |",
    "| `nevenx_positions` | object | Opcional. Solo para llamadas por `=NevenX.R(\"nombre\", ...)` (compatibilidad). Mapeo de posiciones a0, a1, ... a9 |")
rep("Mapea las posiciones de argumentos en la formula Excel `=NEVEN.R(\"funcion\", a0, a1, ..., TipoOutput)`.",
    "Mapea las posiciones de argumentos en la formula Excel `=NevenX.R(\"funcion\", a0, a1, ..., TipoOutput)`. Las funciones nuevas no lo necesitan: se llaman directamente con la forma oficial del contrato.")
rep("## Detalle: `nevenx_positions` (Solo XLL-callable)", "## Detalle: `nevenx_positions` (solo para `=NevenX.R()`)")
open(p, "wb").write(t.replace("\n", eol).encode("utf8"))
print("ok")
