// NEVEN - Aplicador de paleta a graficos Plotly (plotly-palette.js) y su uso en _renderPlotlyJSON
// (datalab.js). Uso: node plotly_palette_check.js
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const assert = require('assert');
const TP = path.join(__dirname, '..', '..', 'TaskPane');
const P = require(path.join(TP, 'plotly-palette.js'));
const DATALAB = fs.readFileSync(path.join(TP, 'datalab.js'), 'utf8');
const PAL = { colors: ['#d7a538', '#4a9eff', '#50c878', '#ff6b6b'] };
const PAL2 = { colors: ['#440154', '#3b528b', '#21918c', '#5ec962', '#fde725'] };
const meta = (color, index) => ({ neven: index === undefined ? { color } : { color, index } });
function biplot() {
  return {
    data: [{ type: 'scatter', mode: 'markers', x: [1], y: [2], marker: { color: '#3498db', size: 7 }, meta: meta('categorical', 0) }],
    layout: { title: { text: 'Biplot' }, meta: { neven: { annotations: { color: 'categorical', index: 1 } } },
      annotations: [{ x: 1, y: 1, arrowcolor: '#e74c3c', font: { color: '#e74c3c', size: 12 }, text: 'a' }] }
  };
}
const casos = [];
function caso(n, f) { casos.push([n, f]); }
caso('categorico: puntos y flechas toman los colores 0 y 1 de la paleta', () => {
  const o = P.apply(biplot(), PAL);
  assert.strictEqual(o.data[0].marker.color, '#d7a538');
  assert.strictEqual(o.data[0].marker.size, 7);
  assert.strictEqual(o.layout.annotations[0].arrowcolor, '#4a9eff');
  assert.strictEqual(o.layout.annotations[0].font.color, '#4a9eff');
  assert.strictEqual(o.layout.annotations[0].font.size, 12);
  assert.deepStrictEqual(o.layout.colorway, PAL.colors);
});
caso('es pura: no modifica la figura de entrada y otra paleta da otro resultado', () => {
  const f = biplot(); const copia = JSON.stringify(f);
  const a = P.apply(f, PAL); const b = P.apply(f, PAL2);
  assert.strictEqual(JSON.stringify(f), copia);
  assert.notStrictEqual(a.data[0].marker.color, b.data[0].marker.color);
  assert.strictEqual(b.data[0].marker.color, '#440154');
});
caso('fixed y sin declarar conservan sus colores (alertas rojo/verde)', () => {
  const f = { data: [
    { type: 'bar', marker: { color: '#ff0000' }, meta: meta('fixed') },
    { type: 'bar', marker: { color: '#00ff00' } },
    { type: 'scatter', line: { color: '#123456' }, meta: { otra: 1 } }], layout: {} };
  const o = P.apply(f, PAL);
  assert.deepStrictEqual(o.data.map((t) => (t.marker || t.line).color), ['#ff0000', '#00ff00', '#123456']);
});
caso('categorico sin indice usa el orden entre las trazas categoricas, con vuelta al inicio', () => {
  const t = () => ({ type: 'scatter', line: { color: '#000' }, meta: meta('categorical') });
  const f = { data: [t(), { type: 'bar', marker: { color: '#fff' } }, t(), t(), t(), t()], layout: {} };
  const o = P.apply(f, PAL);
  assert.deepStrictEqual([0, 2, 3, 4, 5].map((i) => o.data[i].line.color),
    ['#d7a538', '#4a9eff', '#50c878', '#ff6b6b', '#d7a538']);
  assert.strictEqual(o.data[1].marker.color, '#fff');
});
caso('categorico no pisa colores por punto (arreglo) ni crea marker cuando ya hay line', () => {
  const f = { data: [{ type: 'scatter', marker: { color: [1, 2, 3] }, meta: meta('categorical', 0) },
    { type: 'scatter', line: { color: 'red' }, meta: meta('categorical', 1) },
    { type: 'bar', meta: meta('categorical', 2) }], layout: {} };
  const o = P.apply(f, PAL);
  assert.deepStrictEqual(o.data[0].marker.color, [1, 2, 3]);
  assert.strictEqual(o.data[1].line.color, '#4a9eff');
  assert.strictEqual(o.data[1].marker, undefined);
  assert.strictEqual(o.data[2].marker.color, '#50c878');
});
caso('secuencial: el mapa de calor recibe la escala de la paleta, de oscuro a claro', () => {
  const f = { data: [{ type: 'heatmap', z: [[1, 2], [3, 4]], colorscale: 'RdBu', meta: meta('sequential') }], layout: {} };
  const o = P.apply(f, PAL2);
  const cs = o.data[0].colorscale;
  assert.strictEqual(cs.length, 5);
  assert.deepStrictEqual([cs[0][0], cs[4][0]], [0, 1]);
  assert.strictEqual(cs[0][1], '#440154');
  assert.strictEqual(cs[4][1], '#fde725');
  const lum = (h) => parseInt(h.slice(1, 3), 16) * 0.2126 + parseInt(h.slice(3, 5), 16) * 0.7152 + parseInt(h.slice(5, 7), 16) * 0.0722;
  for (let i = 1; i < cs.length; i++) { assert.ok(lum(cs[i][1]) >= lum(cs[i - 1][1])); }
});
caso('secuencial: marker.colorscale solo cuando la traza ya colorea por valores', () => {
  const f = { data: [{ type: 'scatter', marker: { color: [1, 2, 3], colorscale: 'Viridis' }, meta: meta('sequential') },
    { type: 'scatter', marker: { color: '#abc' }, meta: meta('sequential') }], layout: {} };
  const o = P.apply(f, PAL2);
  assert.strictEqual(o.data[0].marker.colorscale.length, 5);
  assert.strictEqual(o.data[1].marker.colorscale, undefined);
  assert.strictEqual(o.data[1].colorscale, undefined);
});
caso('sin paleta o figura vacia no falla; JSON ya sin meta solo recibe colorway', () => {
  assert.deepStrictEqual(P.apply({ data: [] }, null), { data: [] });
  assert.deepStrictEqual(P.apply(undefined, PAL), { layout: { colorway: PAL.colors } });
  const o = P.apply({ data: [{ type: 'scatter', marker: { color: '#111' } }], layout: { title: 'x' } }, PAL);
  assert.strictEqual(o.data[0].marker.color, '#111');
  assert.strictEqual(o.layout.title, 'x');
});
function cargarRenderer() {
  const ini = DATALAB.indexOf('function _nevenThemedFig');
  const iniFn = DATALAB.indexOf('function _renderPlotlyJSON');
  const fin = DATALAB.indexOf('\r\n}\r\n', iniFn) !== -1 ? DATALAB.indexOf('\r\n}\r\n', iniFn) : DATALAB.indexOf('\n}\n', iniFn);
  assert.ok(ini > 0 && fin > ini);
  const trozo = DATALAB.slice(ini, fin) + '\n}\n';
  const calls = { newPlot: [], react: [] };
  let paleta = PAL;
  const wrapper = { style: {}, id: '', parentElement: null, appendChild() {} };
  const sandbox = {
    document: { createElement() { return { style: {}, appendChild() {}, addEventListener() {} }; }, getElementById() { return wrapper; } },
    Plotly: { newPlot(id, d, l) { calls.newPlot.push({ d, l }); }, react(id, d, l) { calls.react.push({ d, l }); }, downloadImage() {} },
    NEVENPlotlyPalette: P,
    ColorPalettes: { getCurrentPalette() { return paleta; } },
    atob: (s) => Buffer.from(s, 'base64').toString('binary'),
    setTimeout: (f) => { f(); return 0; }, window: null, JSON, Date, console
  };
  sandbox.window = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(trozo + '\nthis.render=_renderPlotlyJSON;', sandbox);
  return { sandbox, calls, setPaleta: (p) => { paleta = p; } };
}
const envuelto = (fig) => '<neven-plotly>' + Buffer.from(JSON.stringify(fig)).toString('base64') + '</neven-plotly>';
caso('_renderPlotlyJSON con themable dibuja tematizado y redibuja al cambiar la paleta', () => {
  const r = cargarRenderer();
  let redraw = null;
  r.sandbox.render(envuelto(biplot()), 'ACP.12', { themable: true, registerRedraw(fn) { redraw = fn; } });
  assert.strictEqual(r.calls.newPlot.length, 1);
  assert.strictEqual(r.calls.newPlot[0].d[0].marker.color, '#d7a538');
  assert.strictEqual(r.calls.newPlot[0].l.paper_bgcolor, '#373434');
  assert.strictEqual(typeof redraw, 'function');
  r.setPaleta(PAL2);
  redraw();
  assert.strictEqual(r.calls.react.length, 1);
  assert.strictEqual(r.calls.react[0].d[0].marker.color, '#440154');
  assert.strictEqual(r.calls.react[0].l.annotations[0].arrowcolor, '#3b528b');
  assert.strictEqual(r.calls.react[0].l.paper_bgcolor, '#373434');
  assert.strictEqual(r.calls.newPlot.length, 1);
});
caso('_renderPlotlyJSON sin themable (Data Lab) deja los colores como llegan', () => {
  const r = cargarRenderer();
  let registrado = false;
  r.sandbox.render(envuelto(biplot()), 'x', { registerRedraw() { registrado = true; } });
  r.sandbox.render(envuelto(biplot()), 'y');
  assert.strictEqual(r.calls.newPlot[0].d[0].marker.color, '#3498db');
  assert.strictEqual(r.calls.newPlot[1].d[0].marker.color, '#3498db');
  assert.strictEqual(r.calls.newPlot[0].l.colorway, undefined);
  assert.strictEqual(registrado, false);
});
let fallos = 0;
for (const [n, f] of casos) {
  try { f(); console.log('ok   - ' + n); } catch (e) { fallos++; console.log('FAIL - ' + n + '\n       ' + (e && e.stack || e)); }
}
if (fallos) { console.log(fallos + ' caso(s) fallaron'); process.exit(1); }
console.log('todos los casos pasaron (' + casos.length + ')');