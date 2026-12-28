// NEVEN - Boton Galeria de graficos siempre visible en Data Studio (sin datos cargados).
// Uso: node chart_gallery_visible_check.js   (codigo 0 = correcto). Requiere jsdom (npm global: %APPDATA%\npm\node_modules).
'use strict';
const fs = require('fs');
const path = require('path');
const assert = require('assert');
const { JSDOM } = require(process.env.APPDATA + '/npm/node_modules/jsdom');
const TP = path.join(__dirname, '..', '..', 'TaskPane');

// 1) Estructura: el boton no cuelga de ningun contenedor oculto y esta en la pestana Data Studio.
const dom = new JSDOM(fs.readFileSync(path.join(TP, 'taskpane.html'), 'utf8'));
const doc = dom.window.document;
const btn = doc.getElementById('btn-chart-gallery');
assert.ok(btn, 'falta #btn-chart-gallery');
assert.strictEqual(btn.getAttribute('onclick'), 'ChartGallery.show()');
assert.ok(btn.querySelector('[data-i18n="chartGallery.gallery"]'), 'falta data-i18n chartGallery.gallery');
assert.ok(!btn.closest('#quickchart-card'), 'el boton sigue dentro de quickchart-card');
assert.ok(btn.closest('#data-studio'), 'el boton no esta en la pestana Data Studio');
for (let n = btn; n && n.nodeType === 1; n = n.parentElement) {
  assert.ok(!/display\s*:\s*none/i.test(n.getAttribute('style') || ''), 'ancestro oculto: ' + (n.id || n.tagName));
}
assert.strictEqual(doc.querySelectorAll('#btn-chart-gallery').length, 1, 'id duplicado');
assert.ok(/display\s*:\s*none/.test(doc.getElementById('quickchart-card').getAttribute('style')), 'quickchart-card debe seguir oculto sin datos');

// 2) Con la galeria cargada y sin datos: explorar el catalogo, ver el codigo y "Usar mis datos" avisa.
const win = new JSDOM('<!DOCTYPE html><body></body>', { runScripts: 'outside-only', url: 'http://localhost:5555/taskpane.html' }).window;
const llamadas = [];
const chart = { id: 'bar', name: { es: 'Barras', en: 'Bar' }, implementations: { javascript: { echarts: {} } } };
win.fetch = (u) => {
  const p = String(u).replace('http://localhost:5555', '');
  llamadas.push(p);
  let body = {};
  if (p.startsWith('/api/charts/bar/code')) body = { code: 'option = {};' };
  else if (p.startsWith('/api/charts/bar')) body = { chart };
  else if (p.startsWith('/api/charts/stats')) body = { total_charts: 1 };
  else if (p.startsWith('/api/charts')) body = { charts: [{ id: 'bar', name: 'Barras' }] };
  else if (p.startsWith('/api/user-charts')) body = { charts: [] };
  return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(body) });
};
const toasts = [];
win.showToast = (m) => toasts.push(m);
win.eval(fs.readFileSync(path.join(TP, 'chart-gallery.js'), 'utf8'));
const esperar = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  assert.ok(!win._nevenCurrentData, 'la prueba exige que no haya datos cargados');
  win.ChartGallery.show();
  await esperar(150);
  const modal = win.document.querySelector('.chart-gallery-overlay, .chart-gallery-modal, [class*="chart-gallery"]');
  assert.ok(modal, 'no se creo el modal de la galeria');
  const tarjetas = win.document.querySelectorAll('.chart-gallery-card');
  assert.strictEqual(tarjetas.length, 1, 'el catalogo debe listar graficos sin datos cargados');
  tarjetas[0].onclick();
  await esperar(150);
  const impl = win.document.querySelector('.chart-gallery-impl-btn');
  assert.ok(impl, 'el detalle debe ofrecer implementaciones');
  impl.onclick();
  await esperar(150);
  assert.strictEqual(win.document.querySelector('.chart-gallery-code code').textContent, 'option = {};');
  assert.ok(win.document.querySelector('.btn-copy'), 'falta el boton Copiar');
  const usar = win.document.querySelector('.btn-use-data');
  if (usar && usar.onclick) {
    await usar.onclick();
    assert.ok(toasts.length >= 1 && /datos|noDataAvailable/i.test(toasts[toasts.length - 1]), 'Usar mis datos debe avisar que faltan datos: ' + toasts);
  }
  assert.ok(!llamadas.some((c) => /data|dataset|duckdb/i.test(c.replace('/api/charts', ''))), 'el catalogo no debe pedir datos: ' + llamadas);
  console.log('OK chart_gallery_visible_check: boton visible, catalogo y codigo sin datos; avisos: ' + JSON.stringify(toasts));
})().catch((e) => { console.error('FALLO', e.message); process.exit(1); });
