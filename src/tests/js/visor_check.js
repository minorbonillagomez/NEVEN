// NEVEN - Visor de graficos (D11). Carga src/TaskPane/visor.js en un contexto vm con un DOM
// simulado y un fetch simulado, y comprueba el comportamiento. Uso: node visor_check.js
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const assert = require('assert');

const SRC = fs.readFileSync(path.join(__dirname, '..', '..', 'TaskPane', 'visor.js'), 'utf8');
const DATALAB = fs.readFileSync(path.join(__dirname, '..', '..', 'TaskPane', 'datalab.js'), 'utf8');

function makeEl(tag) {
  const el = {
    tag: tag, style: {}, children: [], parentNode: null, className: '', textContent: '', listeners: {}, attrs: {},
    classList: { _s: new Set(), add(c) { this._s.add(c); }, remove(c) { this._s.delete(c); }, contains(c) { return this._s.has(c); } },
    get firstChild() { return this.children[0] || null; },
    appendChild(c) { c.parentNode = this; this.children.push(c); return c; },
    insertBefore(c, ref) {
      c.parentNode = this;
      const i = ref ? this.children.indexOf(ref) : -1;
      if (i < 0) this.children.push(c); else this.children.splice(i, 0, c);
      return c;
    },
    removeChild(c) { const i = this.children.indexOf(c); if (i >= 0) this.children.splice(i, 1); c.parentNode = null; return c; },
    addEventListener(t, fn) { (this.listeners[t] = this.listeners[t] || []).push(fn); },
    click() { (this.listeners.click || []).forEach((f) => f()); },
    querySelector(sel) {
      if (sel !== 'h4') return null;
      const stack = this.children.slice();
      while (stack.length) { const c = stack.shift(); if (c.tag === 'h4') return c; stack.push(...c.children); }
      return null;
    }
  };
  return el;
}

function countCards(env) { return env.byId['visor-cards'].children.length; }

function makeEnv(opts) {
  opts = opts || {};
  const byId = {};
  ['visor', 'visor-status', 'visor-empty', 'visor-cards'].forEach((id) => { byId[id] = makeEl('div'); });
  const log = { fetches: [], posts: [], toasts: [], confirms: [], built: [], tabClicks: 0, showAsTaskpane: 0, calcHandlers: [] };
  const tab = makeEl('div'); tab.click = function () { log.tabClicks++; };
  const server = { items: [], envs: {}, listStatus: 200, quitarStatus: 200 };
  const sandbox = {
    __NEVEN_VISOR_NO_AUTOSTART: true,
    document: {
      readyState: 'complete', hidden: false,
      getElementById(id) { return byId[id] || null; },
      createElement(t) { return makeEl(t); },
      querySelector(sel) { return sel === '.tab[data-tab="visor"]' ? tab : null; },
      addEventListener() {}
    },
    buildSlotElement(slot) {
      log.built.push(slot);
      const d = makeEl('div'); const h = makeEl('h4'); d.appendChild(h); d.slot = slot; return d;
    },
    fetch(url, init) {
      log.fetches.push(url);
      if (init && init.method === 'POST') {
        log.posts.push({ url: url, body: JSON.parse(init.body) });
        if (server.quitarStatus !== 200) {
          return Promise.resolve({ ok: false, status: server.quitarStatus, json: () => Promise.resolve({ status: 'error', message: 'No se pudo borrar' }) });
        }
        const q = JSON.parse(init.body).clave;
        server.items = server.items.filter((x) => x.clave !== q);
        return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ status: 'ok' }) });
      }
      if (url.indexOf('/api/visor/list') === 0) {
        return Promise.resolve({ ok: server.listStatus === 200, status: server.listStatus, json: () => Promise.resolve({ status: 'ok', items: server.items.map((e) => ({ clave: e.clave, hash: e.hash, tipo: e.tipo })) }) });
      }
      const m = /clave=([^&]+)/.exec(url);
      const clave = decodeURIComponent(m[1]);
      return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ status: 'ok', data: server.envs[clave] }) });
    },
    showToast(m) { log.toasts.push(m); },
    confirm(m) { log.confirms.push(m); return opts.confirm !== false; },
    setTimeout: setTimeout, clearTimeout: clearTimeout, Promise: Promise, Date: Date, Object: Object, Array: Array, JSON: JSON,
    Office: opts.office || undefined, Excel: opts.excel || undefined,
    console: console
  };
  sandbox.window = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox);
  return { sandbox, byId, log, server, api: sandbox.NEVENVisor, tab };
}

function env(clave, hash, tipo, valor, titulo) {
  return { v: 1, clave: clave, titulo: titulo || clave, motor: 'R', proc: 'ACP', tipo: tipo || 'plotly', hash: hash,
    actualizado: '2026-12-02T12:00:00Z', valor: valor === undefined ? '<neven-plotly>e30=</neven-plotly>' : valor };
}
function publish(e, e1) { e.server.envs[e1.clave] = e1; const i = e.server.items.findIndex((x) => x.clave === e1.clave); if (i >= 0) e.server.items[i] = e1; else e.server.items.push(e1); }

const casos = [];
function caso(nombre, fn) { casos.push([nombre, fn]); }

caso('cada tipo se convierte en el slot que buildSlotElement sabe dibujar', () => {
  const e = makeEnv(); const c = e.api.envelopeToSlot;
  assert.deepStrictEqual([c(env('R.A.1', 'h', 'plotly')).type, c(env('R.A.1', 'h', 'html', '<p>')).type,
    c(env('R.A.1', 'h', 'image', 'data:image/png;base64,AA==')).type, c(env('R.A.1', 'h', 'pdf', '')).type,
    c(env('R.A.1', 'h', 'latex', 'x^2')).type], ['html', 'html', 'image', 'pdf', 'latex']);
  assert.strictEqual(c(env('R.A.9', 'h', 'pdf', '')).value, 'R.A.9');   // el pdf se pide por clave
  assert.strictEqual(c(env('R.A.1', 'h', 'rarisimo')).type, 'text');
});

caso('una clave nueva crea una tarjeta y trae la pestana al frente una sola vez', async () => {
  const e = makeEnv();
  publish(e, env('R.ACP.12.aaaaaaaa', 'h1', 'plotly', undefined, 'Biplot ACP'));
  await e.api.refresh();
  assert.strictEqual(countCards(e), 1);
  assert.strictEqual(e.log.built.length, 1);
  assert.strictEqual(e.log.built[0].label, 'Biplot ACP');
  assert.strictEqual(e.log.built[0].value.indexOf('<neven-plotly>'), 0);
  assert.strictEqual(e.log.tabClicks, 1);
  assert.strictEqual(e.byId['visor-empty'].style.display, 'none');
});

caso('una version nueva reemplaza la tarjeta sin duplicarla y sin traer la pestana otra vez', async () => {
  const e = makeEnv();
  publish(e, env('R.ACP.12.aaaaaaaa', 'h1', 'plotly'));
  await e.api.refresh();
  const tarjeta = e.byId['visor-cards'].children[0];
  publish(e, env('R.ACP.12.aaaaaaaa', 'h2', 'plotly', '<neven-plotly>bm9ldm8=</neven-plotly>'));
  await e.api.refresh();
  assert.strictEqual(countCards(e), 1);
  assert.strictEqual(e.byId['visor-cards'].children[0], tarjeta);     // misma tarjeta, contenido nuevo
  assert.strictEqual(e.log.built.length, 2);
  assert.strictEqual(e.log.built[1].value, '<neven-plotly>bm9ldm8=</neven-plotly>');
  assert.strictEqual(e.log.tabClicks, 1);
});

caso('sin cambio de hash no se baja ni se redibuja nada', async () => {
  const e = makeEnv();
  publish(e, env('R.X.1.bbbbbbbb', 'h1', 'html', '<p>x</p>'));
  await e.api.refresh();
  const gets = () => e.log.fetches.filter((u) => u.indexOf('/api/visor/get') === 0).length;
  assert.strictEqual(gets(), 1);
  await e.api.refresh(); await e.api.refresh();
  assert.strictEqual(gets(), 1);
  assert.strictEqual(e.log.built.length, 1);
});

caso('dos claves dan dos tarjetas y una clave que desaparece se quita', async () => {
  const e = makeEnv();
  publish(e, env('R.ACP.3.aaaaaaaa', 'h1', 'plotly'));
  publish(e, env('R.ACP.12.aaaaaaaa', 'h2', 'plotly'));
  await e.api.refresh();
  assert.strictEqual(countCards(e), 2);
  e.server.items = e.server.items.filter((x) => x.clave !== 'R.ACP.3.aaaaaaaa');
  await e.api.refresh();
  assert.strictEqual(countCards(e), 1);
});

caso('quitar una tarjeta la oculta hasta que el grafico cambie', async () => {
  const e = makeEnv();
  publish(e, env('R.Q.1.cccccccc', 'h1', 'html', '<p>1</p>'));
  await e.api.refresh();
  const card = e.byId['visor-cards'].children[0];
  const botones = card.children[0].children.filter((c) => c.tag === 'button');
  botones[1].click();                                   // el boton de quitar
  await new Promise((r) => setTimeout(r, 0));
  assert.strictEqual(countCards(e), 0);
  await e.api.refresh();
  assert.strictEqual(countCards(e), 0);                 // mismo hash: sigue oculta
  publish(e, env('R.Q.1.cccccccc', 'h2', 'html', '<p>2</p>'));
  await e.api.refresh();
  assert.strictEqual(countCards(e), 1);                 // hash nuevo: vuelve
});

caso('el x llama a POST /api/visor/quitar con la clave y borra la tarjeta al confirmarse', async () => {
  const e = makeEnv();
  publish(e, env('R.Q.2.dddddddd', 'h1', 'html', '<p>1</p>'));
  await e.api.refresh();
  const card = e.byId['visor-cards'].children[0];
  card.children[0].children.filter((c) => c.tag === 'button')[1].click();
  await new Promise((r) => setTimeout(r, 0));
  assert.deepStrictEqual(e.log.posts, [{ url: '/api/visor/quitar', body: { clave: 'R.Q.2.dddddddd' } }]);
  assert.strictEqual(countCards(e), 0);
  await e.api.refresh();
  assert.strictEqual(countCards(e), 0);                 // el servidor ya no la lista
});
caso('si el endpoint falla la tarjeta se queda, hay aviso y el sondeo no la duplica', async () => {
  const e = makeEnv();
  publish(e, env('R.Q.3.eeeeeeee', 'h1', 'html', '<p>1</p>'));
  await e.api.refresh();
  e.server.quitarStatus = 500;
  const card = e.byId['visor-cards'].children[0];
  card.children[0].children.filter((c) => c.tag === 'button')[1].click();
  await new Promise((r) => setTimeout(r, 0));
  assert.strictEqual(countCards(e), 1);
  assert.ok(/No se pudo quitar/.test(e.log.toasts[0]) && /No se pudo borrar/.test(e.log.toasts[0]));
  await e.api.refresh();
  assert.strictEqual(countCards(e), 1);                 // sigue una sola tarjeta
});
caso('Limpiar todo confirma y quita cada clave; si se cancela no llama al servidor', async () => {
  const e = makeEnv({ confirm: false });
  publish(e, env('R.Q.4.ffffffff', 'h1', 'html', '<p>1</p>'));
  publish(e, env('R.Q.5.ffffffff', 'h1', 'html', '<p>2</p>'));
  await e.api.refresh();
  await e.api.quitarTodo();
  assert.strictEqual(e.log.posts.length, 0);
  assert.strictEqual(countCards(e), 2);
  const e2 = makeEnv();
  publish(e2, env('R.Q.4.ffffffff', 'h1', 'html', '<p>1</p>'));
  publish(e2, env('R.Q.5.ffffffff', 'h1', 'html', '<p>2</p>'));
  await e2.api.refresh();
  await e2.api.quitarTodo();
  assert.strictEqual(e2.log.posts.length, 2);
  assert.strictEqual(countCards(e2), 0);
});
caso('servidor sin el endpoint (404) muestra el aviso de reiniciar Studio', async () => {
  const e = makeEnv();
  e.server.listStatus = 404;
  await e.api.refresh();
  assert.ok(/reinicie NEVEN Studio/.test(e.byId['visor-status'].textContent), e.byId['visor-status'].textContent);
  assert.strictEqual(countCards(e), 0);
});

caso('un fallo al dibujar una tarjeta no rompe las demas', async () => {
  const e = makeEnv();
  let n = 0;
  e.sandbox.buildSlotElement = function (slot) { n++; if (n === 1) throw new Error('boom'); const d = makeEl('div'); d.appendChild(makeEl('h4')); return d; };
  publish(e, env('R.M.1.dddddddd', 'h1', 'html', '<p>'));
  await e.api.refresh();
  assert.strictEqual(countCards(e), 1);
  assert.ok(/No se pudo dibujar el grafico: boom/.test(e.byId['visor-cards'].children[0].children[1].children[0].textContent));
});

caso('office.js: con ExcelApi 1.9 se registra onCalculated; sin soporte solo queda el sondeo', async () => {
  let registrados = 0;
  const excel = { run(fn) { const ctx = { workbook: { worksheets: { onCalculated: { add(h) { registrados++; } } } }, sync() { return Promise.resolve(); } }; return Promise.resolve(fn(ctx)); } };
  const con = makeEnv({ office: { context: { requirements: { isSetSupported: (n, v) => n === 'ExcelApi' && v === '1.9' } } }, excel: excel });
  assert.strictEqual(con.api.hookOffice(), true);
  await new Promise((r) => setTimeout(r, 10));
  assert.strictEqual(registrados, 1);
  const sin = makeEnv({ office: { context: { requirements: { isSetSupported: () => false } } }, excel: excel });
  assert.strictEqual(sin.api.hookOffice(), false);
  assert.strictEqual(makeEnv().api.hookOffice(), false);
});

caso('el antirrebote junta varios eventos de calculo en una sola consulta', async () => {
  const e = makeEnv();
  e.api.scheduleRefresh(); e.api.scheduleRefresh(); e.api.scheduleRefresh();
  await new Promise((r) => setTimeout(r, 450));
  assert.strictEqual(e.log.fetches.filter((u) => u.indexOf('/api/visor/list') === 0).length, 1);
});

caso('paleta: los graficos plotly piden tematizarse y se redibujan al cambiar la paleta, sin volver a Excel', async () => {
  const e = makeEnv();
  let escucha = null;
  e.sandbox.ColorPalettes = { onPaletteChange(fn) { escucha = fn; return () => {}; } };
  const redibujos = { plotly: 0, html: 0 };
  e.sandbox.buildSlotElement = function (slot) {
    e.log.built.push(slot);
    if (slot.registerRedraw) { slot.registerRedraw(() => { redibujos.plotly++; }); }
    const d = makeEl('div'); d.appendChild(makeEl('h4')); return d;
  };
  publish(e, env('R.ACP.12.aaaaaaaa', 'h1', 'plotly'));
  publish(e, env('R.X.1.bbbbbbbb', 'h2', 'html', '<p>x</p>'));
  e.api.start();                                        // se suscribe y hace el primer sondeo
  assert.strictEqual(typeof escucha, 'function');
  await new Promise((r) => setTimeout(r, 50));
  const plotly = e.log.built.find((s) => s.name === 'R.ACP.12.aaaaaaaa');
  const html = e.log.built.find((s) => s.name === 'R.X.1.bbbbbbbb');
  assert.strictEqual(plotly.themable, true);
  assert.strictEqual(html.themable, undefined);
  assert.strictEqual(html.registerRedraw, undefined);
  const gets = e.log.fetches.filter((u) => u.indexOf('/api/visor/get') === 0).length;
  escucha();
  assert.strictEqual(redibujos.plotly, 1);
  assert.strictEqual(e.log.fetches.filter((u) => u.indexOf('/api/visor/get') === 0).length, gets);
  assert.strictEqual(e.log.built.length, 2);            // no se vuelve a construir la tarjeta
});
// --- Renderers nuevos de buildSlotElement (datalab.js), con un DOM minimo ---
function cargarRenderers() {
  const ini = DATALAB.indexOf('var _SLOT_IMAGE_RE');
  const fin = DATALAB.indexOf('// =====', DATALAB.indexOf('function _renderSlotLatex'));
  const trozo = DATALAB.slice(ini, fin === -1 ? undefined : fin);
  const calls = { katex: [], math: [] };
  const sandbox = {
    document: { createElement: makeEl },
    katex: { render(s, el, o) { calls.katex.push([s, o]); el.rendered = true; } },
    renderMathInElement(el, o) { calls.math.push(o); },
    encodeURIComponent, String, RegExp
  };
  vm.createContext(sandbox);
  vm.runInContext(trozo + '\nthis.img=_renderSlotImage;this.pdf=_renderSlotPdf;this.latex=_renderSlotLatex;', sandbox);
  return { sandbox, calls };
}

caso('buildSlotElement: image acepta solo data URI de imagen', () => {
  const { sandbox } = cargarRenderers();
  const ok = sandbox.img('data:image/png;base64,AAAA', 'ACP 3');
  assert.strictEqual(ok.children[0].tag, 'img');
  assert.strictEqual(ok.children[0].src, 'data:image/png;base64,AAAA');
  assert.strictEqual(ok.children[1].children[0].download, 'ACP_3.png');
  const mal = sandbox.img('javascript:alert(1)', 'x');
  assert.strictEqual(mal.children.length, 0);
  assert.ok(/Imagen no valida/.test(mal.textContent));
  assert.ok(/Imagen no valida/.test(sandbox.img('data:text/html;base64,AAAA', 'x').textContent));
  assert.strictEqual(sandbox.img('data:image/svg+xml;base64,PHN2Zy8+', 'm').children[1].children[0].download, 'm.svg');
});

caso('buildSlotElement: pdf pide el archivo por clave y rechaza claves raras', () => {
  const { sandbox } = cargarRenderers();
  const ok = sandbox.pdf('R.Doc.1', 'doc');
  assert.strictEqual(ok.children[0].src, '/api/visor/file?clave=R.Doc.1');
  assert.strictEqual(ok.children[0].attrs.sandbox, undefined);
  assert.ok(/PDF no valido/.test(sandbox.pdf('../x', 'doc').textContent));
});

caso('buildSlotElement: latex usa katex, o renderMathInElement si hay signos $', () => {
  const { sandbox, calls } = cargarRenderers();
  sandbox.latex('x^2 + y^2');
  assert.strictEqual(calls.katex.length, 1);
  assert.strictEqual(calls.katex[0][1].displayMode, true);
  const mixto = sandbox.latex('El valor $x^2$ es');
  assert.strictEqual(calls.math.length, 1);
  assert.strictEqual(mixto.textContent, 'El valor $x^2$ es');
});

(async () => {
  let fallos = 0;
  for (const [nombre, fn] of casos) {
    try { await fn(); console.log('ok   - ' + nombre); }
    catch (e) { fallos++; console.log('FAIL - ' + nombre + '\n       ' + (e && e.stack || e)); }
  }
  if (fallos) { console.log(fallos + ' caso(s) fallaron'); process.exit(1); }
  console.log('todos los casos pasaron (' + casos.length + ')');
  process.exit(0);                                      // el caso de paleta arranca el sondeo (timers vivos)
})();
