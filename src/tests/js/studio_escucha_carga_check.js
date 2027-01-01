// NEVEN - Studio: la escucha de la hoja refleja varias ediciones seguidas (tambien las de igual longitud),
// unbind() da de baja los manejadores de Office.js, revincular no los apila, y el error de /api/load
// llega a la interfaz (Leer de Excel y recarga de la escucha). Office.js y fetch son dobles; no hay Excel.
// Uso: node studio_escucha_carga_check.js   (codigo 0 = correcto). Requiere jsdom (npm global: %APPDATA%\npm\node_modules).
'use strict';
const fs = require('fs');
const path = require('path');
const assert = require('assert');
const { JSDOM } = require(process.env.APPDATA + '/npm/node_modules/jsdom');
const html = fs.readFileSync(path.join(__dirname, '..', '..', 'TaskPane', 'taskpane.html'), 'utf8');
function tramo(ini, fin) {
  const a = html.indexOf(ini);
  const b = html.indexOf(fin, a);
  assert.ok(a > 0 && b > a, 'no se encontro el tramo ' + ini + ' .. ' + fin);
  return html.slice(a, b);
}
const dom = new JSDOM(html, { runScripts: 'outside-only', url: 'http://localhost:5555/taskpane.html' });
const win = dom.window;
const doc = win.document;
const esperar = (ms) => new Promise((r) => setTimeout(r, ms));
// ---- Doble de Office.js: una hoja con valores editables y registro de manejadores activos.
let valores = [['sl', 'sw', 'var', 'f'], [5.1, 3.5, 'Setosa', 1.0], [5.1, 3.5, 'Setosa', 1.0], [5.1, 3.5, 'Setosa', 1.0]];
let activos = [];
let altas = 0;
let bajas = 0;
let pendientesBaja = [];
function registro() {
  return {
    add(h) {
      altas++;
      activos.push(h);
      return { context: {}, remove() { pendientesBaja.push(h); } };
    }
  };
}
const hoja = {
  name: 'IRIS',
  load() {},
  onChanged: registro(),
  onCalculated: registro(),
  getRange() {
    return {
      load() {},
      get values() { return JSON.parse(JSON.stringify(valores)); },
      get rowCount() { return valores.length; },
      get columnCount() { return valores[0].length; }
    };
  }
};
const contexto = {
  workbook: {
    getSelectedRange() {
      return { load() {}, get values() { return JSON.parse(JSON.stringify(valores)); }, address: 'IRIS!A1:D4', columnCount: 4, rowCount: 4 };
    },
    worksheets: { getActiveWorksheet: () => hoja, getItem: () => hoja }
  },
  async sync() {
    pendientesBaja.forEach((h) => {
      const i = activos.indexOf(h);
      if (i >= 0) { activos.splice(i, 1); bajas++; }
    });
    pendientesBaja = [];
  }
};
win.Office = {};
win.Excel = {
  // Excel.run(fn) y Excel.run(contextoPrevio, fn), como en Office.js.
  async run(a, b) { return (typeof a === 'function' ? a : b)(contexto); }
};
win._officeReady = true;
const cambiar = () => activos.slice().forEach((h) => h({ address: 'IRIS!A2' }));
// ---- Carga del objeto real de taskpane.html.
win.eval(tramo('var _nevenDataBinding = {', '// Exponer globalmente'));
win.eval('window._nevenDataBinding = _nevenDataBinding;');
const B = win._nevenDataBinding;
assert.ok(B && typeof B.bindRange === 'function', 'no se evaluo _nevenDataBinding');
B._debounceMs = 20;
// ---- Doble de fetch y dependencias del handler "Leer de Excel".
const peticiones = [];
let respuestaLoad = { status: 'ok', rows_loaded: 3 };
win.fetch = (u, opts) => {
  peticiones.push({ url: String(u), body: opts && opts.body ? JSON.parse(opts.body) : null });
  return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(respuestaLoad) });
};
win.API = 'http://localhost:5555';
const avisos = [];
win.showToast = (t) => { avisos.push(String(t)); };
const previas = [];
win.showPreview = (cols, rows) => { previas.push(JSON.parse(JSON.stringify(rows))); };
win.populateGroupBy = () => {};
win.eval(tramo('// --- Leer de Excel', '// --- Pegar de Excel'));
const cargas = () => peticiones.filter((p) => /\/api\/load$/.test(p.url));
(async () => {
  // 1) Varias ediciones seguidas, todas de igual longitud, se reflejan una a una.
  doc.getElementById('btn-bridge-read').click();
  await esperar(80);
  assert.strictEqual(cargas().length, 1, 'Leer de Excel debia cargar una vez: ' + cargas().length);
  assert.strictEqual(activos.length, 2, 'Leer de Excel debia registrar onChanged y onCalculated: ' + activos.length);
  let esperadas = 1;
  for (const v of [5.2, 5.3, 5.4, 5.5]) {
    valores[1][0] = v;
    cambiar();
    await esperar(120);
    esperadas++;
    assert.strictEqual(cargas().length, esperadas, 'la edicion a ' + v + ' no se reflejo (cargas=' + cargas().length + ', esperadas=' + esperadas + ')');
    assert.strictEqual(cargas()[esperadas - 1].body.data[0][0], v, 'la recarga no lleva el valor nuevo ' + v);
  }
  // Caso del autor (31-12): columna F de las tres primeras filas de 1.0 a 2.0, 3.0 y 4.0, una tras otra.
  // Los tres valores miden lo mismo que el anterior: deben llegar los tres a la recarga y al repintado.
  const ediciones = [[1, 2.0], [2, 3.0], [3, 4.0]];
  for (const [fila, nuevo] of ediciones) {
    valores[fila][3] = nuevo;
    cambiar();
    await esperar(120);
    esperadas++;
    assert.strictEqual(cargas().length, esperadas, 'F' + (fila + 1) + ' de 1.0 a ' + nuevo + ' no llego a la recarga (cargas=' + cargas().length + ')');
    assert.strictEqual(cargas()[esperadas - 1].body.data[fila - 1][3], nuevo, 'la recarga no lleva F' + (fila + 1) + '=' + nuevo);
    assert.strictEqual(previas[previas.length - 1][fila - 1][3], nuevo, 'el repintado no muestra F' + (fila + 1) + '=' + nuevo);
  }
  const ult = cargas()[esperadas - 1].body.data;
  assert.deepStrictEqual([ult[0][3], ult[1][3], ult[2][3]], [2, 3, 4], 'la ultima recarga no tiene los tres cambios');
  // Una edicion que si cambia la longitud (4.0 -> 10.0) tambien se refleja.
  valores[3][3] = 10.0;
  cambiar();
  await esperar(120);
  esperadas++;
  assert.strictEqual(cargas().length, esperadas, 'la edicion que cambia la longitud no se reflejo');
  assert.strictEqual(previas[previas.length - 1][2][3], 10, 'el repintado no muestra F4=10');
  // Un evento sin cambio real no recarga.
  cambiar();
  await esperar(120);
  assert.strictEqual(cargas().length, esperadas, 'un evento sin cambio real no debe recargar');
  // Texto de igual longitud en otra celda.
  valores[2][2] = 'Setosb';
  cambiar();
  await esperar(120);
  esperadas++;
  assert.strictEqual(cargas().length, esperadas, 'el cambio de texto de igual longitud no se reflejo');
  // 2) El error de /api/load llega a la interfaz.
  const info = doc.getElementById('data-info');
  respuestaLoad = { status: 'error', message: 'Encabezados repetidos: \'var\'. Renombre las columnas.' };
  avisos.length = 0;
  valores[1][0] = 9.9;
  cambiar();
  await esperar(120);
  assert.ok(info.textContent.indexOf('Encabezados repetidos') >= 0, 'el error de la recarga no llego a data-info: ' + info.textContent);
  assert.ok(info.querySelector('.msg-error'), 'el error no usa la clase msg-error');
  assert.ok(avisos.length >= 1, 'el error de la recarga no mostro aviso');
  info.textContent = '';
  avisos.length = 0;
  doc.getElementById('btn-bridge-read').click();
  await esperar(80);
  assert.ok(info.textContent.indexOf('Encabezados repetidos') >= 0, 'el error de la primera carga no llego a data-info: ' + info.textContent);
  assert.ok(info.querySelector('.msg-error'), 'el error de la primera carga no usa msg-error');
  assert.ok(avisos.length >= 1, 'el error de la primera carga no mostro aviso');
  // Un fallo de red tambien se muestra.
  respuestaLoad = null;
  const fetchOk = win.fetch;
  win.fetch = () => Promise.reject(new Error('sin conexion'));
  info.textContent = '';
  doc.getElementById('btn-bridge-read').click();
  await esperar(80);
  assert.ok(info.textContent.indexOf('sin conexion') >= 0, 'el fallo de red no llego a data-info: ' + info.textContent);
  win.fetch = fetchOk;
  respuestaLoad = { status: 'ok', rows_loaded: 3 };
  // 3) unbind() da de baja los manejadores y revincular no los apila.
  await B.bindRange('IRIS!A1:D4', 'IRIS', () => {});
  assert.strictEqual(activos.length, 2, 'revincular apilo manejadores: activos=' + activos.length);
  await B.bindRange('IRIS!A1:D4', 'IRIS', () => {});
  assert.strictEqual(activos.length, 2, 'revincular dos veces apilo manejadores: activos=' + activos.length);
  await B.unbind();
  assert.strictEqual(activos.length, 0, 'unbind no dio de baja los manejadores: activos=' + activos.length);
  assert.strictEqual(B.isListening, false);
  const antes = cargas().length;
  cambiar();
  await esperar(120);
  assert.strictEqual(cargas().length, antes, 'tras unbind un cambio no debe recargar');
  console.log('OK studio_escucha_carga_check (altas=' + altas + ', bajas=' + bajas + ')');
})().catch((e) => { console.error('FALLO: ' + (e && e.message ? e.message : e)); process.exit(1); });