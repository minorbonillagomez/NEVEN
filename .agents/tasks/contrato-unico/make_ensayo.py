"""Genera ensayo-huecos.xlsx (Fase 0 del contrato unico de NEVEN).

Datos sinteticos propios, sin libros con copyright. Cada caso es una columna de la hoja
'Ensayo': arriba la descripcion y los resultados esperados por hipotesis, abajo la formula
real como formula matricial (CSE) para que Excel no recorte el resultado a una celda.
"""
import os
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.formula import ArrayFormula
from openpyxl.utils import get_column_letter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ensayo-huecos.xlsx")

# ---------------- datos sinteticos ----------------
x1 = list(range(1, 13))
x2 = [2, 5, 3, 7, 4, 6, 8, 3, 9, 5, 7, 10]
noise = [0.4, -0.3, 0.2, -0.5, 0.6, -0.1, 0.3, -0.4, 0.1, 0.5, -0.2, -0.3]
y = [round(3 + 2 * a - 1.5 * b + e, 2) for a, b, e in zip(x1, x2, noise)]
filtro = [0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1]  # 0 = incluir, distinto de 0 = excluir
keep = [i for i, f in enumerate(filtro) if f == 0]
A = np.column_stack([np.ones(len(keep)), [x1[i] for i in keep], [x2[i] for i in keep]])
yy = np.array([y[i] for i in keep])
beta, *_ = np.linalg.lstsq(A, yy, rcond=None)
resid = [round(float(v), 4) for v in (yy - A @ beta)]
xp = [[13, 4], [14, 6], [15, 8]]

mlx = [[1.0, 1.2], [1.5, 0.8], [0.7, 1.4], [1.3, 1.9], [0.9, 0.6], [1.8, 1.1], [1.1, 1.6], [0.6, 0.9], [1.6, 1.5], [1.2, 0.7],
       [8.0, 8.3], [8.5, 7.8], [7.7, 8.4], [8.3, 8.9], [7.9, 7.6], [8.8, 8.1], [8.1, 8.6], [7.6, 7.9], [8.6, 8.5], [8.2, 7.7]]
mly = ["a"] * 10 + ["b"] * 10

wb = Workbook()
head = Font(bold=True, color="FFFFFF")
fill = PatternFill("solid", fgColor="305496")
wrap = Alignment(wrap_text=True, vertical="top")

# ---------------- LEEME ----------------
ws = wb.active
ws.title = "LEEME"
lines = [
    ("Ensayo de huecos en argumentos (Fase 0, contrato unico de NEVEN)", True),
    ("", False),
    ("Que se quiere saber", True),
    ("Cuando una formula deja un argumento intermedio vacio, por ejemplo =R.KNN(X,Y,,1), el motor puede (A) compactar los argumentos, de modo que el 1 pasa a ser el tercer argumento (K) y TipoOutput queda con su valor por defecto, o (B) conservar la posicion del hueco. Hoy es una inferencia del codigo, no una medicion.", False),
    ("", False),
    ("Como hacerlo (unos 5 minutos)", True),
    ("1. Abre este libro con Excel y NEVEN cargado, con R, Julia y Python activos. Calculo automatico. Si una celda de resultado esta vacia, pulsa Ctrl+Alt+F9.", False),
    ("2. Ve a la hoja 'Ensayo'. Cada columna es un caso. Las filas 6 a 8 dicen que veras en la celda de resultado (fila 12 hacia abajo) segun cada hipotesis. Las columnas con sufijo 'control' repiten el caso sin hueco, con los valores por defecto escritos.", False),
    ("3. Para cada columna escribe en la fila 9 la letra de la fila que coincide con lo que ves: A (compacta), B (no compacta, se aplica el valor por defecto), C (no compacta, la funcion recibe vacio/None/nothing/NA) u O (otro: copia el texto que ves).", False),
    ("4. Devuelve la hoja 'Ensayo' (o una captura) al orquestador. No hace falta guardar nada mas.", False),
    ("", False),
    ("Notas", True),
    ("- Los resultados son formulas matriciales de tamano fijo. Las celdas sobrantes muestran #N/A: es normal.", False),
    ("- Si ves #NOMBRE? en una columna, esa funcion no esta registrada en tu sesion: anotalo como O.", False),
    ("- Los controles (sin hueco) deben coincidir con la hipotesis B de su caso. Si un control falla, el caso con hueco no es concluyente.", False),
    ("- Las salidas esperadas se deducen del codigo de las funciones. Los datos son sinteticos (hoja 'Datos' y 'DatosML'); no proceden de ningun libro de texto.", False),
]
for i, (t, b) in enumerate(lines, 1):
    c = ws.cell(row=i, column=1, value=t)
    c.alignment = wrap
    if b:
        c.font = Font(bold=True)
ws.column_dimensions["A"].width = 120

# ---------------- Datos ----------------
wd = wb.create_sheet("Datos")
for j, h in enumerate(["Y", "X1", "X2", "Filtro"], 1):
    wd.cell(row=1, column=j, value=h)
for i in range(12):
    wd.cell(row=i + 2, column=1, value=y[i])
    wd.cell(row=i + 2, column=2, value=x1[i])
    wd.cell(row=i + 2, column=3, value=x2[i])
    wd.cell(row=i + 2, column=4, value=filtro[i])
wd["F1"], wd["G1"] = "X1", "X2"
for i, (a, b) in enumerate(xp):
    wd.cell(row=i + 2, column=6, value=a)
    wd.cell(row=i + 2, column=7, value=b)
wd["I1"] = "Y: A1:A13 (con encabezado). X: B1:C13. Filtro: D1:D13 (0 = incluir, 1 = excluir; excluye las filas 4, 7, 10 y 13 de la hoja). Predecir: F1:G4."

wm = wb.create_sheet("DatosML")
for i in range(20):
    wm.cell(row=i + 1, column=1, value=mlx[i][0])
    wm.cell(row=i + 1, column=2, value=mlx[i][1])
    wm.cell(row=i + 1, column=3, value=mly[i])
wm["E1"] = "X: A1:B20, etiquetas: C1:C20. Sin encabezado (KNN no descarta la primera fila)."

# ---------------- Ensayo ----------------
we = wb.create_sheet("Ensayo")
we["A1"] = "Ensayo de huecos: una columna por caso. Escribe en la fila 9 A, B, C u O."
we["A1"].font = Font(bold=True)
labels = {2: "Caso", 3: "Motor", 4: "Que prueba", 5: "Formula", 6: "A) Si COMPACTA veras",
          7: "B) Si NO compacta y aplica el defecto veras", 8: "C) Si NO compacta y pasa vacio (None/nothing/NA) veras",
          9: "TU RESPUESTA (A, B, C u O)", 11: "RESULTADO (formula real)"}
for r, t in labels.items():
    c = we.cell(row=r, column=1, value=t)
    c.font = head
    c.fill = fill
    c.alignment = wrap

XR, YR = "DatosML!$A$1:$B$20", "DatosML!$C$1:$C$20"
res_txt = "8 residuos (cabecera R4XCL_Residuos y 8 valores): " + "; ".join(str(v) for v in resid)
cases = [
    dict(id="R1", motor="R", rows=8,
         what="R.KNN(X,Y,,1): hueco en K (posicion 3), TipoOutput=1 en la 4.",
         f=f"=R.KNN({XR},{YR},,1)",
         A="Lista de ayuda: '=== KNN (K=1) -- Outputs Disponibles ===' y [0]..[5].",
         B="'=== KNN (K=5) -- Metricas ===', 'Accuracy LOO-CV: ...%', 'N: 20', 'Variables: 2', 'Clases: a, b'.",
         C="Error (por ejemplo de class::knn.cv) o texto de error de R."),
    dict(id="R1 control", motor="R", rows=8, what="Mismo caso sin hueco, defecto escrito.",
         f=f"=R.KNN({XR},{YR},5,1)", A="(no aplica)",
         B="Igual que R1-B: '=== KNN (K=5) -- Metricas ===' ...", C="(no aplica)"),
    dict(id="R2", motor="R", rows=30,
         what="R.MR_Lineal(Y,X,,,Filtro,,,12): huecos en 3, 4, 6 y 7; Filtro en 5, TipoOutput=12 (residuos) en 8. Es el patron de los libros de ejemplo.",
         f="=R.MR_Lineal(Datos!$A$1:$A$13,Datos!$B$1:$C$13,,,Datos!$D$1:$D$13,,,12)",
         A="No es la columna de residuos: aparece el resumen del modelo (texto), un error, o valores distintos (Filtro llega como Categorica y 12 como Escala; TipoOutput queda en 1).",
         B=res_txt, C="Error de R (Categorica/Escala/Constante vacios) o un resultado que no es la columna de 8 residuos."),
    dict(id="R2 control", motor="R", rows=30, what="Mismo caso sin huecos: Categorica=0, Escala=0, Predecir con rango, Constante=1.",
         f="=R.MR_Lineal(Datos!$A$1:$A$13,Datos!$B$1:$C$13,0,0,Datos!$D$1:$D$13,Datos!$F$1:$G$4,1,12)", A="(no aplica)",
         B=res_txt, C="(no aplica)"),
    dict(id="J1", motor="Julia", rows=24,
         what="J.JML_KNN(X,Y,,1): hueco en K (posicion 3).",
         f=f"=J.JML_KNN({XR},{YR},,1)",
         A="Lista de ayuda de 5 lineas: '[01] Clasificacion KNN', '[02] Precision por clase', ... (K=1, TipoOutput=0).",
         B="'Accuracy: ...%' y lineas 'Obs 1: real=a pred=a OK' (K=3, el defecto de la funcion).",
         C="Texto de error de Julia (Int(nothing) / MethodError) o #VALOR!."),
    dict(id="J1 control", motor="Julia", rows=24, what="Mismo caso sin hueco.",
         f=f"=J.JML_KNN({XR},{YR},3,1)", A="(no aplica)",
         B="Igual que J1-B: 'Accuracy: ...%' y lineas 'Obs i: real=.. pred=..'.", C="(no aplica)"),
    dict(id="P1", motor="Python", rows=12,
         what="P.KNN(X,Y,,1): hueco en K (posicion 3).",
         f=f"=P.KNN({XR},{YR},,1)",
         A="'=== KNN (K=1) ... Metricas ===' seguido de Accuracy, Precision, Recall, F1, N: 20 (K=1, TipoOutput=1).",
         B="'=== KNN (K=5) ... Metricas ===' seguido de Accuracy, Precision, ... (K=5, el defecto).",
         C="Texto de error de Python (int(None): TypeError) o #VALOR!."),
    dict(id="P1 control", motor="Python", rows=12, what="Mismo caso sin hueco.",
         f=f"=P.KNN({XR},{YR},5,1)", A="(no aplica)",
         B="Igual que P1-B: 'KNN (K=5) ... Metricas'.", C="(no aplica)"),
]
for k, cs in enumerate(cases):
    col = k + 2
    L = get_column_letter(col)
    we.column_dimensions[L].width = 46
    vals = {2: cs["id"], 3: cs["motor"], 4: cs["what"], 5: cs["f"][1:], 6: cs["A"], 7: cs["B"], 8: cs["C"]}
    for r, v in vals.items():
        c = we.cell(row=r, column=col, value=v)
        c.alignment = wrap
    we.cell(row=2, column=col).font = Font(bold=True)
    we.cell(row=9, column=col).fill = PatternFill("solid", fgColor="FFF2CC")
    ref = f"{L}12:{L}{11 + cs['rows']}"
    we[f"{L}12"] = ArrayFormula(ref, cs["f"])
we.column_dimensions["A"].width = 34
for r in (4, 6, 7, 8):
    we.row_dimensions[r].height = 105
we.row_dimensions[5].height = 60
we.freeze_panes = "B2"

wb.calculation.fullCalcOnLoad = True
wb.save(OUT)
print("guardado", OUT)
print("residuos esperados R2:", resid)
