# Cómo verificar en Excel que el biplot y el gráfico de correlaciones de R.ACP salen en el visor

Se hace después de `Deploy-NEVEN.ps1 -Aprobado`, reiniciando NEVEN Studio y abriendo Excel de nuevo. Las funciones R nuevas (`R4XCL-0-Visor.R`) las carga el autoloader al iniciar, por eso hay que reiniciar Excel.

## 0. Preparación

1. Abra Excel y el panel de NEVEN. Debe verse una pestaña nueva **Visor** entre *Run Script* y *Audiolibros*. Con ella abierta, el texto de la pestaña es "Aun no hay graficos...".
2. En una hoja nueva escriba un rango de datos con encabezados, por ejemplo en `A1:D31`: encabezados `A`, `B`, `C`, `D` en la fila 1 y 30 filas de números en las filas 2 a 31 (por ejemplo `=ALEATORIO()` en `A2:A31`, `=A2*2+ALEATORIO()` en `B2:B31`, `=ALEATORIO()` en `C2:C31` y `=B2-C2` en `D2:D31`; luego copie y pegue como valores para que no cambien solos).
3. Cierre el panel de la pestaña Visor para la prueba 3 más adelante solo si lo indica el paso; no es necesario ahora.

## 1. El biplot (TipoOutput = 12)

1. En `F1` escriba `=R.ACP(A1:D31;0;;12)`. Con la firma actual de `R.ACP` (`SetDatosX, Escala, Filtro, TipoOutput, SetDatosPredecir`) el 12 va en la cuarta posición; si el asistente de fórmulas de Excel muestra `TipoOutput` en otra posición, use esa.
2. **Resultado esperado en la celda:** `Grafico en el visor: Biplot ACP`. Ya no aparece `Biplot Ejecutado`.
3. **Resultado esperado en el panel:** NEVEN trae al frente la pestaña **Visor** (solo la primera vez de esa clave) y muestra una tarjeta "Biplot ACP" con 30 puntos azules numerados y 4 flechas rojas rotuladas `A`, `B`, `C`, `D`. Los ejes se titulan `PC1 (xx.x%)` y `PC2 (xx.x%)`. El gráfico se puede ampliar con la rueda, tiene los botones PNG y SVG y *Enviar a Slide*.
4. Si la celda muestra `#NEVEN! R.ACP: ...`, el mensaje dice la causa (por ejemplo, un rango sin encabezado). No es un fallo del visor.

## 2. El gráfico de correlaciones (TipoOutput = 3)

1. En `F3` escriba `=R.ACP(A1:D31;0;;3)`.
2. **Celda:** `Grafico en el visor: Grafico de correlaciones`.
3. **Panel:** una segunda tarjeta con un mapa de calor 4 por 4 (azul a rojo, de -1 a 1) con el valor en cada celda. La diagonal vale 1,00. Ya no se necesita el paquete `PerformanceAnalytics`.
4. Ahora hay dos tarjetas, una por fórmula: el 3 y el 12 no se pisan.

## 3. Que se regeneren al cambiar los datos

1. Con el panel Visor visible, cambie un valor de la hoja, por ejemplo `B5` de su valor actual a `100`.
2. **Esperado:** en menos de 3 segundos el biplot y el mapa de correlaciones cambian dentro de **la misma tarjeta**. No se abre ventana nueva ni aparece una tarjeta duplicada. La celda `F1` mantiene el mismo texto.
3. Devuelva `B5` a su valor: los dos gráficos vuelven a como estaban.
4. Cierre el panel de NEVEN, cambie `B5` otra vez y vuelva a abrir el panel: muestra el último gráfico (el archivo persiste en `C:\NEVEN\bridge\visor`).
5. Cambie el **encabezado** de una columna (`D1` a `Total`): la clave cambia (depende de los nombres de columna), aparece una tarjeta nueva y la anterior se retira sola al pasar 12 gráficos o 7 días, o con el botón de cerrar de la tarjeta.

## 4. Qué mirar si algo no sale

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| No existe la pestaña Visor | El navegador del panel guardó `taskpane.html` o `datalab.js` en caché | Cierre y reabra el panel; los archivos llevan `?v=20261202visor`/`?v=20261202a`. Si sigue, reinicie NEVEN Studio |
| La pestaña dice "reinicie NEVEN Studio" | El servidor viejo sigue activo y no tiene `/api/visor/list` | Reinicie NEVEN Studio (`start_studio.py`) |
| La celda sigue diciendo `Biplot Ejecutado` | Excel conserva el R anterior | Cierre todos los Excel y ábralos de nuevo |
| La celda da `#NOMBRE?` | Excel no registró la función | Compruebe que `R4XCL-AD-ACP.R` está en `C:\NEVEN\functions` y reinicie Excel (no es un tema del visor) |
| La celda dice `Grafico en el visor: ...` pero no hay tarjeta | El helper escribió el archivo y el panel no lo lee | `Get-ChildItem C:\NEVEN\bridge\visor` debe listar `R.ACP.12.xxxxxxxx.json`. Si está, abra `https://localhost:5555/api/visor/list` en el navegador del panel: debe listar la clave |
| El gráfico no cambia al editar la hoja | La fórmula no se recalculó (cálculo manual) o los valores no cambiaron las puntuaciones | Pulse F9; compruebe el modo de cálculo |
| Error `no se pudo escribir ...` | El directorio `C:\NEVEN\bridge\visor` no admite escritura | Revise los permisos de `C:\NEVEN\bridge` (clase datos del plan `harden-instdir-acl`) |

## 5. Medición opcional (pasos 8 del diseño)

- Tiempo del helper por recálculo con 500 filas: en R, `system.time(.neven_visor(...))` debe quedar por debajo de 150 ms sobre el cómputo.
- Tamaño del JSON del biplot con 5000 observaciones: `(Get-Item C:\NEVEN\bridge\visor\R.ACP.12.*.json).Length`. Por encima de 2000 puntos el biplot usa `scattergl` y no rotula los puntos.

## 6. Otras fórmulas migradas (prueba rápida)

`=R.Pivot(A1:E11;1)`, `=R.Dashboard(A1:D6;1)`, `=R.D3(...;1)`, `=R.Esquisse(...;1)`, `=R.Map(...;1)`, `=R.GR_PlotlyView(A1:C7;;;"Test";1)` y `=R.GR_QuickPlot(...)` ya no devuelven una ruta ni necesitan `NEVEN.v(...)`: cada una deja su tarjeta en el visor y la celda dice `Grafico en el visor: <título>`. `R.MP_MapaISO03(...)` devuelve ese mismo texto en lugar de `TRUE`. Los ejemplos `R4XL-Mapas.xlsx`, `R4XL-TextMining.xlsx` y `R4XL-SeriesDeTiempo.xlsx` sirven de caso de prueba manual.
