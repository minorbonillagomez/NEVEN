# Revision Fase 0 contrato unico

Veredicto: APPROVED. Sin bloqueantes.

Evidencia:
- Rama contrato-fase0 (8f48b56), un commit sobre master e88e551 (merge-base = master). El diff solo contiene altas: 28 ficheros en src/libreria, src/scripts/neven_lint.py y src/tests/test_neven_lint.py. Ningun archivo de ROC/AUC ni Cholesky modificado (ninguna modificacion, solo altas).
- Hash sha256 de los 28 ficheros del arbol de trabajo del worktree comparado con C:\NEVEN\functions: 28 de 28 iguales. Ningun .R con BOM. Ocho .R tienen bytes no ASCII (acentos); estan preservados sin cambios y declarados en fase0.md/CF-07, como exige el encargo (no cambiar contenido).
- Checkout principal: sin cambios de esta rama (master sigue en e88e551; los M en .kiro/contexto son previos y ajenos al commit). No hay evidencia de escrituras en C:\NEVEN.
- Lint: linea-base.md/.json presentes; incluyen exactamente 8 sidecars y 28 aliases fantasma; CF-01..CF-12 con conteos cumplen/no cumplen y listas. Modo informe (rc=0).
- Ensayo: ensayo-huecos.xlsx abre con openpyxl; hojas LEEME, Datos, DatosML, Ensayo; 8 formulas matriciales (R, J, P) con hueco y control, hipotesis A/B/C por columna; datos sinteticos.
- fase0.md presente con hashes, linea base, uso del ensayo y propuesta de Fase 1.
- Verificacion registrada en el commit: test_neven_lint 1 passed; suite completa por ficheros sin fallos nuevos (fallos preexistentes identicos en e88e551). Aceptado sin repetir.
