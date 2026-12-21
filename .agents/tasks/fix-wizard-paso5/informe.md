# Informe: paso 5 «Archivos» del asistente «Crear función NEVEN» atascado (21-12)

## Resumen

Sintoma: en Data IA, paso 5, ningun boton parecia responder y el agente cerro con la pregunta «¿Quieres que prepare estos archivos...?» sin tarjeta «Preparar archivos».

Causa raiz (verificada en codigo y reproducida con jsdom, sin Excel):

1. **El agente no entrego el bloque estructurado.** La UI solo prepara archivos desde la tarjeta que nace de un bloque ```` ```neven-funcion-paquete ````. El prompt decia como entregar el bloque pero no prohibia terminar con una pregunta de permiso. Sin bloque no hay tarjeta, `stage` nunca se llama y el estado del servidor queda con `archivos: {}`. Esto no es un fallo del backend: el log de Studio (`C:\NEVEN\neven_http.log`, escribe con normalidad hasta 21-12 11:22) no muestra errores, y `/health`, `/api/creador/info` y los estaticos responden 200 en produccion; produccion y repo son identicos (hash SHA-256 de `creador-funciones.js`, `taskpane.html`, `creador_funciones.py`, `neven_http_server.py`).
2. **El panel dejaba botones muertos o mudos sin camino de salida** (`src/TaskPane/creador-funciones.js`, antes del arreglo):
   - «Ver el código completo» y «Aprobar los archivos» se deshabilitaban (`disabled`) sin decir por que.
   - Unica instruccion visible: «pulse «Preparar archivos» en su tarjeta del chat», sin tarjeta no habia nada que pulsar y ninguna otra via.
   - «Pedir corrección al agente» solo anadia un mensaje al chat que esta **debajo** del panel; no daba ninguna confirmacion en el panel y, sin `enviarAlChat`, no hacia nada.
   - «Cancelar y borrar la sesión» dependia de que el servidor respondiera: `seguro(self.cancelar())` tragaba cualquier error y el panel solo se limpiaba tras un `POST /cancelar` exitoso. Con sesion vencida (404), servidor ocupado o red caida, el panel quedaba intacto sin mensaje. Ademas, mientras `S.ocupado` estaba activo, «Cancelar» tambien se deshabilitaba.
3. **Factor agravante (no corregido aqui, ver pendientes):** `neven_http_server.py` usa `http.server.HTTPServer` (un hilo, linea 5674). Mientras `/api/ai/chat` espera a Azure (decenas de segundos), cualquier otra peticion del panel queda en cola; el panel aparecia congelado, incluido «Cancelar». No pude confirmar que fue lo que ocurrio el 21-12 (el log no registra peticiones ni duracion), por eso se mitiga en el cliente (aviso «Esperando la respuesta del servidor…» y cancelacion local inmediata) y se deja como hipotesis.

Hipotesis descartadas con evidencia: error JS al cargar (jsdom: solo errores esperados fuera de Excel, `Office is not defined` y `localStorage` de origen opaco; el panel se crea y cada paso 1-4 aprueba), problema de binding de manejadores (todos los `click` quedan registrados), nonce/endpoints de instalacion (no se llega al paso 8), logging roto (escribe hasta 21-12 11:22).

## Reproduccion (sin Excel)

`.agents/tasks/fix-wizard-paso5/repro_jsdom.js` carga `taskpane.html` en jsdom con `fetch` simulado, abre la pestana IA, recorre pasos 1-4 y pulsa cada boton del paso 5.
- Antes: «Ver el código completo» y «Aprobar los archivos» `[disabled]`; sin confirmacion visible en el panel al pulsar «Pedir corrección».
- Despues: seis botones activos; los dos que no pueden actuar avisan por que; hay «Pedir los archivos al agente» y «Preparar archivos de la última respuesta del agente».

## Arreglo

- `src/TaskPane/creador-funciones.js`
  - Paso 5 sin archivos: mensaje claro «Todavía no hay archivos preparados…» y dos acciones: **Pedir los archivos al agente** (pide el bloque sin preguntar) y **Preparar archivos de la última respuesta del agente** (nueva `extraerPaquete`: busca el bloque en el texto de la respuesta y lo valida con `leerPaquete`; luego `cargarPaquete`→`stage`, mismo camino y mismas validaciones que la tarjeta; si no hay bloque, avisa).
  - Botones que no pueden actuar ya no se deshabilitan en silencio: quedan pulsables (`aria-disabled`, clase `neven-creador-inactivo`) y muestran el motivo con `showToast` y en una linea dentro del panel. El tope de correcciones sigue deshabilitando de verdad.
  - «Pedir corrección» y «Pedir los archivos» confirman en el panel que la peticion salio y donde aparecera la respuesta.
  - «Cancelar y borrar la sesión» siempre activo; limpia el panel primero y luego avisa al servidor; si falla (404, red), avisa por toast y el panel igual vuelve al inicio.
  - Aviso «Esperando la respuesta del servidor…» mientras hay una peticion en curso.
- `src/TaskPane/taskpane.html`: pasa `avisar` (showToast) y `ultimaRespuesta` (ultimo mensaje del asistente) al panel; sube `?v=20261221paso5` para romper cache de WebView2.
- `src/Install/prompts/creador_funciones.txt` y `PREAMBULO_RESPALDO` en `src/startup/creador_funciones.py`: el bloque se entrega en la misma respuesta en que se pide; prohibido terminar con «¿quieres que prepare los archivos?».
- Sin cambios en endpoints ni en invariantes: el agente sigue sin escribir nada; cada paso lo aprueba el usuario (INV-SB-10/12, INV-TF-07). Reutiliza `showToast`; no se uso `innerHTML` (la prueba node lo verifica).

## Pruebas

- `node src/tests/js/creador_funciones_check.js`: 22 casos OK (17 previos + 5 de regresion: paso 5 sin botones muertos, preparar desde la ultima respuesta, respuesta sin bloque/pregunta, `extraerPaquete`, Cancelar con servidor caido/sesion vencida/peticion en curso).
- `pytest src/tests/test_creador_paso5_f3.py`: 3 casos (el prompt exige el bloque en la misma respuesta; paso 5 sin `stage` no permite ver ni aprobar; cancelar dos veces da 404 sin romper el servidor).
- `pytest src/tests -k "creador or taskpane or prompt or skill"`: 356 passed. Los otros 4 checks node de `tests/js`: OK.

## Despliegue (lo hace el autor, no este cambio)

Archivos a copiar a `C:\NEVEN` con `[System.IO.File]::Copy()`: `TaskPane\creador-funciones.js`, `TaskPane\taskpane.html`, `startup\creador_funciones.py`, `prompts\creador_funciones.txt` (Install\prompts en el repo). Reiniciar Studio (carga el modulo y el prompt) y recargar el taskpane.

## Pasos de prueba manual para el autor

1. Con Studio reiniciado, abrir Data IA y «Crear función NEVEN».
2. Repetir el pedido: «una funcion que derive una funcion que el usuario pasa como parametro». Aprobar pedido, nombre, librerias, firma y motor (pasos 1-4 ✓).
3. En el paso 5 pida los archivos en el chat. Debe aparecer la tarjeta «Función propuesta por el agente» con «Preparar archivos»; pulsarla. Si el agente solo pregunta, pulse «Pedir los archivos al agente» o, si ya los escribio, «Preparar archivos de la última respuesta del agente».
4. Con los archivos preparados: «Ver el código completo» → «Aprobar los archivos» → pasos 6-8 (prueba, verificador, instalacion con Excel cerrado).
5. Antes de preparar, pulse «Ver el código completo» y «Aprobar los archivos»: debe salir un aviso con el motivo, no silencio. «Pedir corrección al agente» debe confirmar en el panel.
6. «Cancelar y borrar la sesión» debe volver al boton inicial en cualquier paso, aun con el servidor ocupado.

## Pendientes / recomendaciones

- Cambiar `HTTPServer` por `ThreadingHTTPServer` (o equivalente) para que una llamada larga al LLM no congele `/api/creador/*`. Toca INV-SB y el estado global del servidor (`_config`, DuckDB), por eso no se hizo aqui; requiere decision del autor.
- Registrar en el log una linea por peticion `/api/creador/*` (hoy solo se registran errores), para poder diagnosticar la proxima vez.