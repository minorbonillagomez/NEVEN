# Revision controlpython-2d
Veredicto: APPROVED.
- PyObjectToVariable (movido a python_convert.cc) convierte list/tuple no vacia de filas list/tuple de escalares en arr rows x cols column-major (data[c*rows+r]); filas irregulares: cols = fila mas larga, huecos nil (documentado en codigo y commit). Plana, vacia, dict, listas mixtas y listas de dicts sin cambio.
- tolist()/to_numpy() opcional, con tests y limite de 2 saltos.
- 12 GTest cubren 3x3, plana, tuple, irregulares, vacia; rojo 6/12 sin el arreglo; ctest 454/454 (>=442) segun el commit e88e551.
- Ontologia sin cambios (sin invariante afectado). CHAT.md y C:\NEVEN no tocados (diff solo 6 archivos en src).
