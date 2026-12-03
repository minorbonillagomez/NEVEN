"""Genera ensayo-huecos-v2.xlsx: verificacion tras el fix r-named-args (hueco = defecto)."""
import os, re
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_ensayo.py"), encoding="utf-8").read()
# reutiliza datos y formulas de make_ensayo.py hasta la definicion de cases
head = src.split("wb = Workbook()")[0]
ns = {"__file__": os.path.abspath(__file__)}
exec(head, ns)
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.formula import ArrayFormula
from openpyxl.utils import get_column_letter
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ensayo-huecos-v2.xlsx")
wb = Workbook()
wrap = Alignment(wrap_text=True, vertical="top")
hf = Font(bold=True, color="FFFFFF"); fill = PatternFill("solid", fgColor="305496")
ws = wb.active; ws.title = "LEEME"
lines = [
 ("Verificacion del fix r-named-args (hueco = defecto)", True), ("", False),
 ("Que cambio", True),
 ("Antes, en R, =R.KNN(X,Y,,1) compactaba los argumentos: el 1 llegaba como K y TipoOutput quedaba en su defecto, por eso K no tenia efecto. Ahora cada argumento se pasa por nombre y un hueco toma el valor por defecto de la funcion R. Si R falla, la celda muestra '#NEVEN! R.<funcion>: <mensaje de R>'.", False), ("", False),
 ("Como verificar (formulas matriciales, CSE)", True),
 ("1. Cierra Excel, ejecuta el despliegue y abre este libro con NEVEN cargado. Calculo automatico; si una celda queda vacia, Ctrl+Alt+F9.", False),
 ("2. En la hoja 'Ensayo', cada caso tiene una celda de resultado (fila 12) y un rango debajo. Para recalcular o reescribir una formula: selecciona TODO el rango del caso (desde la fila 12 hasta el final indicado en la fila 10), pulsa F2 en la primera celda, escribe o pega la formula y confirma con Ctrl+Mayus+Enter. Excel mostrara llaves { } alrededor de la formula. Solo Enter no sirve: recorta el resultado a una celda.", False),
 ("3. Compara con la fila 6 (resultado esperado). Escribe OK o NO en la fila 8. Si no coincide, copia el texto que ves en la fila 9.", False),
 ("4. El caso R1 debe ser identico a R1 control, y R2 identico a R2 control. Sobran celdas con #N/A: es normal.", False), ("", False),
 ("Prueba extra de K", True),
 ("Cambia K en el caso 'R3 K=1' y en 'R1 control' (K=5): con el fix el resultado de KNN debe poder cambiar (Accuracy LOO-CV distinta o igual solo por los datos). Si ambos muestran 'K=5', el fix no esta activo.", False),
]
for i,(t,b) in enumerate(lines,1):
    c = ws.cell(row=i,column=1,value=t); c.alignment=wrap
    if b: c.font=Font(bold=True)
ws.column_dimensions["A"].width = 120
wd = wb.create_sheet("Datos")
for j,h in enumerate(["Y","X1","X2","Filtro"],1): wd.cell(row=1,column=j,value=h)
for i in range(12):
    for j,v in enumerate([ns["y"][i],ns["x1"][i],ns["x2"][i],ns["filtro"][i]],1): wd.cell(row=i+2,column=j,value=v)
wd["F1"],wd["G1"]="X1","X2"
for i,(a,b) in enumerate(ns["xp"]):
    wd.cell(row=i+2,column=6,value=a); wd.cell(row=i+2,column=7,value=b)
wd["I1"]="Y: A1:A13 (con encabezado). X: B1:C13. Filtro: D1:D13. Predecir: F1:G4."
wm = wb.create_sheet("DatosML")
for i in range(20):
    wm.cell(row=i+1,column=1,value=ns["mlx"][i][0]); wm.cell(row=i+1,column=2,value=ns["mlx"][i][1]); wm.cell(row=i+1,column=3,value=ns["mly"][i])
we = wb.create_sheet("Ensayo")
we["A1"]="Una columna por caso. Formula matricial: seleccionar el rango completo y Ctrl+Mayus+Enter."; we["A1"].font=Font(bold=True)
labels={2:"Caso",3:"Formula",4:"Que prueba",6:"RESULTADO ESPERADO tras el fix",8:"Coincide? (OK / NO)",9:"Si NO: texto que ves",10:"Rango a seleccionar para CSE",11:"RESULTADO (formula real)"}
for r,t in labels.items():
    c=we.cell(row=r,column=1,value=t); c.font=hf; c.fill=fill; c.alignment=wrap
XR,YR="DatosML!$A$1:$B$20","DatosML!$C$1:$C$20"
res = "Columna de 8 residuos (cabecera R4XCL_Residuos): " + "; ".join(str(v) for v in ns["resid"])
knn5 = "'=== KNN (K=5) -- Metricas ===', 'Accuracy LOO-CV: ...%', 'N: 20', 'Variables: 2', 'Clases: a, b'. Mismo texto que el control."
cases=[
 ("R1","=R.KNN(%s,%s,,1)"%(XR,YR),8,"Hueco en K (3a posicion). Debe tomar K=5 y TipoOutput=1.",knn5),
 ("R1 control","=R.KNN(%s,%s,5,1)"%(XR,YR),8,"Sin hueco, defecto escrito.",knn5),
 ("R3 K=1","=R.KNN(%s,%s,1,1)"%(XR,YR),8,"K explicito = 1.","'=== KNN (K=1) -- Metricas ===' y el resto igual en estructura. El encabezado debe decir K=1, no K=5."),
 ("R2","=R.MR_Lineal(Datos!$A$1:$A$13,Datos!$B$1:$C$13,,,Datos!$D$1:$D$13,,,12)",30,"Huecos en 3, 4, 6 y 7; Filtro en 5; TipoOutput=12 en 8.",res),
 ("R2 control","=R.MR_Lineal(Datos!$A$1:$A$13,Datos!$B$1:$C$13,0,0,Datos!$D$1:$D$13,Datos!$F$1:$G$4,1,12)",30,"Sin huecos, defectos escritos.",res+". Igual que R2."),
]
for k,(cid,f,rows,what,exp) in enumerate(cases):
    col=k+2; L=get_column_letter(col); we.column_dimensions[L].width=48
    for r,v in {2:cid,3:f[1:],4:what,6:exp,10:"%s12:%s%d"%(L,L,11+rows)}.items():
        we.cell(row=r,column=col,value=v).alignment=wrap
    we.cell(row=2,column=col).font=Font(bold=True)
    for r in (8,9): we.cell(row=r,column=col).fill=PatternFill("solid",fgColor="FFF2CC")
    we[L+"12"]=ArrayFormula("%s12:%s%d"%(L,L,11+rows),f)
we.column_dimensions["A"].width=34
for r in (3,4,6): we.row_dimensions[r].height=110
we.freeze_panes="B2"; wb.calculation.fullCalcOnLoad=True
wb.save(OUT); print("guardado",OUT)
