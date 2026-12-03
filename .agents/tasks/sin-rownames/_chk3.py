import warnings; warnings.filterwarnings('ignore')
from openpyxl import load_workbook
for p,sh,rg in [(r"F:\ANTIGRAVITY\2026\NEVEN\src\Install\Dist\examples\Excel\BONILLA\R4XL-ArbolDecision.xlsx","ARBOLES DECISION","D1:I4"),(r"F:\ANTIGRAVITY\2026\NEVEN\src\Install\Dist\examples\Excel\BONILLA\R4XL-KMedias.xlsx","KMEANS","D1:H5"),(r"F:\ANTIGRAVITY\2026\NEVEN\src\Install\Dist\examples\Excel\BONILLA\R4XL-SVM.xlsx","Support Vector Machine","M1:N4"),(r"F:\ANTIGRAVITY\2026\NEVEN\.agents\tasks\contrato-unico\ensayo-huecos.xlsx","Ensayo","D11:F14")]:
    ws=load_workbook(p,data_only=True)[sh]
    print(p.split("\\")[-1])
    for row in ws[rg]: print("  ",[ (str(c.value)[:14] if c.value is not None else None) for c in row])