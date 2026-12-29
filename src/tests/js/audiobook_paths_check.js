// NEVEN - D13: la interfaz del Audiobook muestra la ruta completa de cada archivo que deja el servidor
// (M4B, Markdown del resultado y Markdown del Paso 1), con Copiar ruta (portapapeles + showToast) y
// Abrir carpeta (POST /api/open-folder con X-NEVEN-Token). Carga src/TaskPane/audiobook.js en un contexto
// vm con un DOM simulado, como audiobook_download_check.js.
// Uso: node audiobook_paths_check.js   (codigo 0 = todo bien)
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const assert = require('assert');

const SRC = fs.readFileSync(path.join(__dirname, '..', '..', 'TaskPane', 'audiobook.js'), 'utf8');

function makeEnv(opts) {
  opts = opts || {};
  const log = { fetches: [], toasts: [], clipboard: [] };
  const elements = {};
  function element(id) {
    if (!elements[id]) {
      elements[id] = new Proxy({ id: id }, {
        get(t, k) {
          if (k in t) return t[k];
          if (typeof k === 'symbol') return undefined;
          if (k === 'style') return (t.style = {});
          if (k === 'classList') return { add() {}, remove() {}, toggle() {}, contains() { return false; } };
          return function () {};
        }
      });
    }
    return elements[id];
  }
  const sandbox = {
    console: { log() {}, warn() {}, error() {} },
    document: {
      readyState: 'loading',
      addEventListener() {},
      getElementById: element,
      querySelector(sel) {
        if (sel === 'meta[name="neven-token"]') return { getAttribute: () => 'TOKEN-DE-PRUEBA' };
        return null;
      },
      createElement() { return { click() {} }; },
      body: { appendChild() {}, removeChild() {} }
    },
    navigator: {
      clipboard: {
        writeText(text) {
          if (opts.clipboardFails) return Promise.reject(new Error('denegado'));
          log.clipboard.push(text);
          return Promise.resolve();
        }
      }
    },
    location: { href: 'https://localhost:5555/taskpane.html' },
    Headers: Headers,
    Blob: Blob,
    URL: { createObjectURL() { return 'blob:x'; }, revokeObjectURL() {} },
    setTimeout() { return 1; },
    setInterval() { return 1; },
    clearInterval() {},
    fetch(url, init) {
      const headers = new Headers((init && init.headers) || {});
      log.fetches.push({ url: url, method: init && init.method, token: headers.get('X-NEVEN-Token'),
                         body: init && init.body ? JSON.parse(init.body) : null });
      return opts.fetchImpl ? opts.fetchImpl(url) : Promise.resolve({ ok: true, status: 200, json: async () => ({}) });
    }
  };
  sandbox.window = sandbox;
  sandbox.window.showToast = (m) => log.toasts.push(m);
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox, { filename: 'audiobook.js' });
  return { api: sandbox.NEVENAudiobook, log: log, el: element };
}

const M4B = 'C:\\NEVEN\\Audiobook-Outputs\\output\\Libro de prueba.m4b';
const MD = 'C:\\NEVEN\\Audiobook-Outputs\\output\\Libro de prueba.md';
const DRAFT = 'C:\\NEVEN\\Audiobook-Outputs\\output\\abc12345_Libro_draft.md';

function result(extra) {
  return Object.assign({ output_path: M4B, markdown_path: MD, title: 'T', author: 'A', chapters: 2, duration_seconds: 10 }, extra || {});
}

function caseShowsBothPaths() {
  const env = makeEnv();
  env.api.showResult(result());
  assert.strictEqual(env.el('audiobook-result-m4b-path').textContent, M4B, 'ruta completa del M4B');
  assert.strictEqual(env.el('audiobook-result-md-path').textContent, MD, 'ruta completa del Markdown');
  assert.strictEqual(env.el('audiobook-result-m4b-row').style.display, 'block');
  assert.strictEqual(env.el('audiobook-result-md-row').style.display, 'block');
  assert.deepStrictEqual(Object.assign({}, env.api.getState().paths), { draft: null, m4b: M4B, md: MD });
  console.log('ok  el resultado muestra la ruta completa del M4B y del Markdown');
}

function caseHidesMissingMarkdown() {
  const env = makeEnv();
  env.api.showResult(result({ markdown_path: null }));
  assert.strictEqual(env.el('audiobook-result-md-row').style.display, 'none', 'sin Markdown no hay fila');
  assert.strictEqual(env.el('audiobook-result-md-path').textContent, '');
  assert.strictEqual(env.el('audiobook-result-m4b-row').style.display, 'block');
  // un resultado sin ninguna ruta no deja filas de un resultado anterior
  env.api.showResult(result({ output_path: null, markdown_path: null }));
  assert.strictEqual(env.el('audiobook-result-m4b-row').style.display, 'none');
  console.log('ok  sin archivo informado no se muestra una fila inventada');
}

async function caseCopyPath() {
  const env = makeEnv();
  env.api.showResult(result());
  await env.api.copyPath('m4b');
  await env.api.copyPath('md');
  assert.deepStrictEqual(env.log.clipboard, [M4B, MD], 'se copia la ruta completa');
  assert.ok(env.log.toasts.some(m => m.indexOf('Ruta copiada') === 0 && m.indexOf(M4B) > 0), String(env.log.toasts));
  console.log('ok  Copiar ruta: portapapeles y toast con la ruta');
}

async function caseCopyFailureShowsPath() {
  const env = makeEnv({ clipboardFails: true });
  env.api.showResult(result());
  await env.api.copyPath('m4b');
  assert.ok(env.log.toasts.some(m => m.indexOf('No se pudo copiar') === 0 && m.indexOf(M4B) > 0), String(env.log.toasts));
  console.log('ok  si el portapapeles falla, el toast muestra la ruta');
}

async function caseOpenFolder() {
  const env = makeEnv({ fetchImpl: async () => ({ ok: true, status: 200,
    json: async () => ({ success: true, folder: 'C:\\NEVEN\\Audiobook-Outputs\\output' }) }) });
  env.api.showResult(result());
  await env.api.openFolder('m4b');
  const f = env.log.fetches.filter(x => x.url.indexOf('/api/open-folder') > 0);
  assert.strictEqual(f.length, 1);
  assert.strictEqual(f[0].url, 'http://localhost:5557/api/open-folder');
  assert.strictEqual(f[0].method, 'POST');
  assert.strictEqual(f[0].token, 'TOKEN-DE-PRUEBA', 'lleva X-NEVEN-Token');
  assert.deepStrictEqual(f[0].body, { path: M4B });
  assert.ok(env.log.toasts.some(m => m.indexOf('Carpeta abierta') === 0 && m.indexOf('Audiobook-Outputs\\output') > 0), String(env.log.toasts));
  console.log('ok  Abrir carpeta: POST /api/open-folder con la ruta y el secreto');
}

async function caseOpenFolderError() {
  const env = makeEnv({ fetchImpl: async () => ({ ok: false, status: 404, json: async () => ({ error: 'Archivo no encontrado' }) }) });
  env.api.showResult(result());
  await env.api.openFolder('md');
  assert.ok(env.log.toasts.some(m => m.indexOf('No se pudo abrir la carpeta') === 0 && m.indexOf('Archivo no encontrado') > 0),
            String(env.log.toasts));
  console.log('ok  Abrir carpeta: el motivo del error llega al usuario');
}

async function caseDraftPathOfStep1() {
  const env = makeEnv();
  env.api.setPath('draft', DRAFT);  // lo que hace extractToMarkdown con extractData.markdown_path
  assert.strictEqual(env.el('audiobook-md-path').textContent, DRAFT);
  assert.strictEqual(env.el('audiobook-md-path-row').style.display, 'block');
  await env.api.copyPath('draft');
  assert.deepStrictEqual(env.log.clipboard, [DRAFT]);
  await env.api.openFolder('draft');
  assert.deepStrictEqual(env.log.fetches[0].body, { path: DRAFT });
  env.api.setPath('draft', null);
  assert.strictEqual(env.el('audiobook-md-path-row').style.display, 'none');
  console.log('ok  el Markdown del Paso 1 muestra su ruta, se copia y se abre');
}

async function caseDraftSlotAndNothingToDo() {
  const env = makeEnv();
  await env.api.copyPath('draft');
  await env.api.openFolder('draft');
  assert.strictEqual(env.log.fetches.length, 0, 'sin ruta no hay peticion');
  assert.strictEqual(env.log.clipboard.length, 0);
  assert.ok(env.log.toasts.some(m => m === 'No hay ruta para copiar'));
  assert.ok(env.log.toasts.some(m => m === 'No hay carpeta para abrir'));
  console.log('ok  sin ruta: aviso, sin peticion ni copia');
}

(async () => {
  caseShowsBothPaths();
  caseHidesMissingMarkdown();
  await caseCopyPath();
  await caseCopyFailureShowsPath();
  await caseOpenFolder();
  await caseOpenFolderError();
  await caseDraftPathOfStep1();
  await caseDraftSlotAndNothingToDo();
  console.log('todos los casos pasaron');
})().catch(e => { console.error('FALLO:', e && e.stack || e); process.exit(1); });
