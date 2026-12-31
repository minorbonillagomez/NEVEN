// NEVEN - Modo SQL del editor de Run Script: el selector de lenguaje ofrece SQL, cargar un ejemplo SQL
// deja el editor en ese modo y Ejecutar manda la consulta a /api/query (no al endpoint de scripts).
// Uso: node script_sql_mode_check.js   (codigo 0 = correcto). Requiere jsdom (npm global: %APPDATA%\npm\node_modules).
'use strict';
const fs = require('fs');
const path = require('path');
const assert = require('assert');
const { JSDOM } = require(process.env.APPDATA + '/npm/node_modules/jsdom');
const TP = path.join(__dirname, '..', '..', 'TaskPane');
const html = fs.readFileSync(path.join(TP, 'taskpane.html'), 'utf8');

// 1) Estructura: el selector de lenguaje ofrece SQL, de modo que el modo queda visible.
const dom = new JSDOM(html, { runScripts: 'outside-only', url: 'http://localhost:5555/taskpane.html' });
const win = dom.window;
const doc = win.document;
const sel = doc.getElementById('script-lang');
assert.ok(sel, 'falta #script-lang');
const valores = Array.prototype.map.call(sel.options, (o) => o.value);
assert.ok(valores.indexOf('sql') >= 0, 'el selector de lenguaje no ofrece sql: ' + valores);

// 2) Comportamiento: el editor de Run Script sin ejecutar el resto del HTML. Se evalua el tramo que
//    define los ejemplos y la ejecucion, mas datalab.js por buildSlotElement/renderSlotTable.
const INICIO = 'var _EXAMPLES = {';
const FIN = 'async function openRPivotRS';
const desde = html.indexOf(INICIO);
const hasta = html.indexOf(FIN);
assert.ok(desde > 0 && hasta > desde, 'no se encontro el tramo del editor de Run Script en taskpane.html');
const tramo = html.slice(desde, hasta);

const llamadas = [];
const respuesta = {
  status: 'ok',
  columns: ['categoria', 'n'],
  rows: [['A', '2'], ['B', '5']],
  total_rows: 2,
  page: 1,
  total_pages: 1
};
win.fetch = (u, opts) => {
  llamadas.push({ url: String(u), opts: opts || {} });
  return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(respuesta) });
};
// Dependencias que viven fuera del tramo evaluado.
win.API = 'http://localhost:5555';
win.API_BASE_RS = 'http://localhost:5555';
win.showToast = () => {};
win.showAlert = () => {};
win.showConfirm = () => Promise.resolve(true);
win._scriptDirty = false;
win._scriptLang = 'r';
win._scriptFileName = null;
win._scriptFilePath = null;
win._setScriptFile = () => {};
win._updateScriptBar = () => {};
win.filterFunctionsRS = () => {};
win.openRPivotRS = () => {};

win.eval(fs.readFileSync(path.join(TP, 'datalab.js'), 'utf8'));
assert.strictEqual(typeof win.buildSlotElement, 'function', 'datalab.js no expuso buildSlotElement');
win.eval(tramo);

const esperar = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  const ejemplos = doc.getElementById('script-examples');
  assert.ok(ejemplos.querySelector('option[value="sql_agrupado"]'), 'falta el ejemplo sql_agrupado');
  ejemplos.value = 'sql_agrupado';
  ejemplos.dispatchEvent(new win.Event('change'));
  await esperar(50);

  // El modo SQL queda activo y visible en el selector.
  assert.strictEqual(sel.value, 'sql', 'cargar un ejemplo SQL no deja el editor en modo SQL');
  assert.strictEqual(sel.options[sel.selectedIndex].textContent.trim(), 'SQL', 'el selector no muestra SQL');
  const codigo = doc.getElementById('script-input').value;
  assert.ok(/SELECT/i.test(codigo), 'el ejemplo SQL no se cargo en el editor');

  // Ejecutar manda la consulta al endpoint de consultas, no al de scripts.
  llamadas.length = 0;   // datalab.js pide su catalogo al cargarse; aqui solo importa Ejecutar
  doc.getElementById('btn-run-script').click();
  await esperar(100);
  assert.strictEqual(llamadas.length, 1, 'se esperaba una sola peticion: ' + JSON.stringify(llamadas.map((c) => c.url)));
  const url = llamadas[0].url;
  assert.ok(/\/api\/query$/.test(url), 'la consulta no fue al endpoint de consultas: ' + url);
  const cuerpo = JSON.parse(llamadas[0].opts.body);
  assert.ok(cuerpo.sql && /SELECT/i.test(cuerpo.sql), 'el cuerpo no lleva la consulta en el campo sql: ' + llamadas[0].opts.body);
  assert.strictEqual(cuerpo.code, undefined, 'el cuerpo no debe usar el campo code de los scripts');

  // El resultado se pinta con el renderer unico (buildSlotElement/renderSlotTable), sin tabla propia.
  const tabla = doc.querySelector('#script-table table.data-table');
  assert.ok(tabla, 'el resultado SQL no se pinto con renderSlotTable');
  const cabeceras = Array.prototype.map.call(tabla.querySelectorAll('thead th'), (th) => th.textContent);
  assert.deepStrictEqual(cabeceras, ['categoria', 'n'], 'cabeceras inesperadas: ' + cabeceras);
  const celdas = Array.prototype.map.call(tabla.querySelectorAll('tbody tr'), (tr) =>
    Array.prototype.map.call(tr.querySelectorAll('td'), (td) => td.textContent));
  assert.deepStrictEqual(celdas, [['A', '2'], ['B', '5']], 'filas inesperadas: ' + JSON.stringify(celdas));
  assert.ok(doc.getElementById('script-console').textContent.indexOf('2 filas') >= 0,
    'no se informa el total de filas de la consulta');

  console.log('OK script_sql_mode_check: selector con SQL, ejemplo en modo SQL y POST ' + url);
})().catch((e) => { console.error('FALLO', e.message); process.exit(1); });
