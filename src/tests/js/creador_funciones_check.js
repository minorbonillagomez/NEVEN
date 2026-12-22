// NEVEN - Panel y tarjeta de "Crear funcion NEVEN" (INV-TF-07). Carga src/TaskPane/creador-funciones.js
// en un contexto vm con un DOM simulado que REGISTRA toda asignacion a innerHTML y falla si el modulo
// la usa. Tambien prueba que _markdownToHtml de datalab.js no deja pasar HTML del modelo.
// Uso: node creador_funciones_check.js (codigo 0 = todo bien)
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const assert = require('assert');

const TP = path.join(__dirname, '..', '..', 'TaskPane');
const SRC = fs.readFileSync(path.join(TP, 'creador-funciones.js'), 'utf8');

// ---- DOM simulado -------------------------------------------------------------------------
const log = { innerHTML: [], elementos: [] };
class Nodo {
  constructor(tag) {
    this.tag = tag; this.children = []; this.parentNode = null; this.attrs = {}; this.listeners = {};
    this._texto = ''; this.className = ''; this.disabled = false; this.value = ''; this.style = {};
    log.elementos.push(this);
  }
  set innerHTML(v) { log.innerHTML.push(String(v)); }
  get innerHTML() { return ''; }
  set textContent(v) { this.children = []; this._texto = String(v); }
  get textContent() { return this._texto + this.children.map((c) => c.textContent).join(''); }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  getAttribute(k) { return this.attrs[k]; }
  appendChild(c) { if (c.parentNode) c.parentNode.removeChild(c); c.parentNode = this; this.children.push(c); return c; }
  removeChild(c) { const i = this.children.indexOf(c); if (i >= 0) this.children.splice(i, 1); c.parentNode = null; return c; }
  replaceChild(nuevo, viejo) {
    const i = this.children.indexOf(viejo);
    if (i < 0) throw new Error('replaceChild: no es hijo');
    if (nuevo.parentNode) nuevo.parentNode.removeChild(nuevo);
    nuevo.parentNode = this; this.children[i] = nuevo; viejo.parentNode = null; return viejo;
  }
  addEventListener(t, fn) { (this.listeners[t] = this.listeners[t] || []).push(fn); }
  click() { if (this.disabled) return; (this.listeners.click || []).forEach((f) => f({ target: this })); }
  querySelectorAll(sel) {
    const m = sel.match(/^([a-z]+)\.([\w-]+)$/);
    const out = [];
    (function rec(n) {
      n.children.forEach((c) => {
        if (c.tag === m[1] && (c.className || '').split(' ').indexOf(m[2]) >= 0) out.push(c);
        rec(c);
      });
    })(this);
    return out;
  }
  todos() { const r = []; (function rec(n) { n.children.forEach((c) => { r.push(c); rec(c); }); })(this); return r; }
  botones(texto) { return this.todos().filter((n) => n.tag === 'button' && n.textContent.indexOf(texto) >= 0); }
  boton(texto) { const b = this.botones(texto); assert.ok(b.length >= 1, 'no hay boton: ' + texto); return b[0]; }
}
const documento = { createElement: (t) => new Nodo(t) };

function cargar() {
  const sandbox = { document: documento, Promise: Promise, console: console, Object: Object, JSON: JSON };
  sandbox.window = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox, { filename: 'creador-funciones.js' });
  return sandbox.NEVENCreador;
}
const eq = (a, b, m) => assert.strictEqual(JSON.stringify(a), JSON.stringify(b), m);
const tick = () => new Promise((r) => setImmediate(r));
async function vaciarCola() { for (let i = 0; i < 8; i++) await tick(); }

function estadoBase(extra) {
  return Object.assign({
    sesion: 'a'.repeat(32), paso: 'pedido', pasos: ['pedido', 'nombre', 'librerias', 'firma', 'archivos', 'prueba',
      'verificacion', 'instalacion'], aprobados: [], proc: null, motor: null, iteracion: 0, max_iteraciones: 3,
    nube: false, carpeta: null, archivos: {}, salidas: {}
  }, extra || {});
}
function apiFalsa(opts) {
  opts = opts || {};
  const calls = [];
  let estado = estadoBase(opts.estado);
  return {
    calls,
    info() { calls.push(['info']); return Promise.resolve({ status: 'ok', nube: !!opts.nube, aviso_nube: opts.nube ? 'Sus datos salen del equipo.' : '', max_iteraciones: 3 }); },
    post(accion, cuerpo) {
      calls.push([accion, cuerpo]);
      if (opts.respuestas && opts.respuestas[accion]) {
        const r = opts.respuestas[accion](cuerpo);
        if (r && r.estado) estado = r.estado;
        return Promise.resolve(Object.assign({ status: 'ok', estado: estado }, r));
      }
      return Promise.resolve({ status: 'ok', estado: estado });
    }
  };
}
const tarjetaHtml = (pq) => {
  const raiz = new Nodo('div'); const pre = new Nodo('pre'); const code = new Nodo('code');
  code.className = 'language-neven-funcion-paquete'; code.textContent = typeof pq === 'string' ? pq : JSON.stringify(pq);
  pre.appendChild(code); raiz.appendChild(pre); return raiz;
};
const paqueteBueno = (extra) => Object.assign({
  proc: 'MiFuncion', motor: 'Python', descripcion: 'Suma dos columnas',
  archivos: [{ nombre: 'usr_MiFuncion.py', contenido: 'x=1' }, { nombre: 'UC_MiFuncion_Python.json', contenido: '{}' },
    { nombre: 'probar_MiFuncion.py', contenido: 'y=2' }]
}, extra || {});

let casos = 0;
async function caso(nombre, fn) {
  log.innerHTML.length = 0;
  await fn();
  eq(log.innerHTML, [], nombre + ': el modulo asigno innerHTML');
  casos++;
  console.log('ok  ' + nombre);
}

(async function main() {
  const M = cargar();

  await caso('el codigo fuente no usa APIs que interpretan HTML', async () => {
    ['innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function', 'srcdoc'].forEach((p) => {
      assert.ok(SRC.indexOf(p) < 0, 'el modulo contiene ' + p);
    });
  });

  await caso('tarjeta: HTML del modelo queda como texto', async () => {
    const raiz = tarjetaHtml(paqueteBueno({ descripcion: '<img src=x onerror=alert(1)>' }));
    assert.strictEqual(M.hidratarBloques(raiz, { document: documento }), 1);
    const todos = raiz.todos();
    assert.ok(todos.every((n) => n.tag !== 'img' && n.tag !== 'script'), 'se creo un elemento img/script');
    assert.ok(raiz.textContent.indexOf('<img src=x onerror=alert(1)>') >= 0, 'la descripcion debe verse como texto');
    assert.ok(raiz.querySelectorAll('code.language-neven-funcion-paquete').length === 0, 'el bloque se reemplazo');
  });

  await caso('tarjeta: proc con HTML o invalido deja el bloque inerte', async () => {
    for (const proc of ['<script>alert(1)</script>', 'a', 'Ab-c', 'A'.repeat(41), '']) {
      const raiz = tarjetaHtml(paqueteBueno({ proc: proc }));
      assert.strictEqual(M.hidratarBloques(raiz, { document: documento }), 0, proc);
      assert.strictEqual(raiz.querySelectorAll('code.language-neven-funcion-paquete').length, 1);
    }
  });

  await caso('tarjeta: JSON roto, gigante o de forma incorrecta no lanza excepcion', async () => {
    const casosMalos = ['{no es json', '', '[]', 'null', '"x"', 'x'.repeat(900000),
      JSON.stringify(paqueteBueno({ archivos: [] })), JSON.stringify(paqueteBueno({ motor: 'Perl' })),
      JSON.stringify(paqueteBueno({ archivos: [{ nombre: 'a', contenido: 'x'.repeat(200001) }, { nombre: 'b', contenido: '' }, { nombre: 'c', contenido: '' }] })),
      JSON.stringify(paqueteBueno({ archivos: [{ nombre: 5, contenido: '' }, { nombre: 'b', contenido: '' }, { nombre: 'c', contenido: '' }] }))];
    for (const t of casosMalos) {
      const raiz = tarjetaHtml(t);
      assert.strictEqual(M.hidratarBloques(raiz, { document: documento }), 0);
    }
    assert.strictEqual(M.hidratarBloques(null), 0);
    assert.strictEqual(M.hidratarBloques({}), 0);
  });

  await caso('tarjeta: no envia nada hasta el clic', async () => {
    const raiz = tarjetaHtml(paqueteBueno());
    let llamadas = 0;
    M.hidratarBloques(raiz, { document: documento, onPreparar: () => { llamadas++; return Promise.resolve({ mensaje: 'ok' }); } });
    await vaciarCola();
    assert.strictEqual(llamadas, 0, 'se llamo sin clic');
    raiz.boton('Preparar archivos').click();
    await vaciarCola();
    assert.strictEqual(llamadas, 1);
    assert.ok(raiz.textContent.indexOf('ok') >= 0);
  });

  await caso('panel: con perfil local no pide aviso y cada paso exige su clic', async () => {
    const api = apiFalsa({ nube: false });
    const cont = new Nodo('div'); let chat = 0;
    const p = M.crearPanel(cont, api, { document: documento, enviarAlChat: () => { chat++; } });
    await vaciarCola();
    eq(api.calls, [], 'no hay llamadas antes del primer clic');
    cont.boton('Crear función NEVEN').click();
    await vaciarCola();
    eq(api.calls.map((c) => c[0]), ['info', 'iniciar']);
    eq(api.calls[1][1], {}, 'sin aviso de nube no se envia acepta_nube');
    assert.ok(cont.textContent.indexOf('1. Pedido ← paso actual') >= 0);
    assert.strictEqual(p.sesion(), 'a'.repeat(32));
    // sin clic en "Aprobar" no se aprueba nada
    await vaciarCola();
    assert.ok(!api.calls.some((c) => c[0] === 'aprobar'));
    cont.todos().filter((n) => n.tag === 'textarea')[0].value = 'Una funcion';
    cont.boton('Aprobar el pedido').click();
    await vaciarCola();
    const ap = api.calls.filter((c) => c[0] === 'aprobar');
    assert.strictEqual(ap.length, 1);
    assert.strictEqual(ap[0][1].paso, 'pedido'); assert.strictEqual(ap[0][1].sesion, 'a'.repeat(32));
    assert.strictEqual(chat, 0, 'el panel no envia nada al chat por su cuenta');
  });

  await caso('nube: ningun envio ni chat antes de "Acepto"', async () => {
    const api = apiFalsa({ nube: true }); const cont = new Nodo('div'); let chat = 0;
    M.crearPanel(cont, api, { document: documento, enviarAlChat: () => { chat++; } });
    cont.boton('Crear función NEVEN').click();
    await vaciarCola();
    eq(api.calls.map((c) => c[0]), ['info'], 'solo se consulta info, no se inicia');
    assert.ok(cont.textContent.indexOf('Sus datos salen del equipo.') >= 0);
    cont.boton('Cancelar').click();
    await vaciarCola();
    eq(api.calls.map((c) => c[0]), ['info']);
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    cont.boton('Acepto').click(); await vaciarCola();
    eq(api.calls.map((c) => c[0]), ['info', 'info', 'iniciar']);
    eq(api.calls[2][1], { acepta_nube: true });
    assert.strictEqual(chat, 0);
  });

  await caso('prueba: no se ejecuta sin pasar por el modal y su clic final', async () => {
    const archivos = [{ nombre: 'usr_MiFuncion.py', contenido: 'print(1)', sha256: 'h1', bytes: 8 },
      { nombre: 'probar_MiFuncion.py', contenido: 'print(2)', sha256: 'h2', bytes: 8 }];
    const api = apiFalsa({ estado: { paso: 'prueba', aprobados: ['pedido', 'nombre', 'librerias', 'firma', 'archivos'], proc: 'MiFuncion', motor: 'Python', archivos: { a: 'h1' } },
      respuestas: { archivos: () => ({ archivos: archivos }) } });
    const cont = new Nodo('div');
    M.crearPanel(cont, api, { document: documento });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    cont.boton('Ejecutar prueba…').click(); await vaciarCola();
    assert.ok(!api.calls.some((c) => c[0] === 'test'), 'la prueba se envio al abrir el modal');
    assert.ok(cont.textContent.indexOf('print(1)') >= 0 && cont.textContent.indexOf('print(2)') >= 0, 'el modal muestra el codigo completo');
    cont.boton('Cancelar').click(); await vaciarCola();
    assert.ok(!api.calls.some((c) => c[0] === 'test'), 'cancelar no ejecuta');
    cont.boton('Ejecutar prueba…').click(); await vaciarCola();
    const finales = cont.botones('Ejecutar prueba').filter((b) => b.textContent === 'Ejecutar prueba');
    assert.strictEqual(finales.length, 1);
    finales[0].click(); await vaciarCola();
    const t = api.calls.filter((c) => c[0] === 'test');
    assert.strictEqual(t.length, 1);
    assert.strictEqual(t[0][1].confirmo_codigo, true);
    eq(t[0][1].sha256, { 'usr_MiFuncion.py': 'h1', 'probar_MiFuncion.py': 'h2' });
  });

  await caso('tope de correcciones deshabilita el boton', async () => {
    for (const [it, esperado] of [[0, false], [2, false], [3, true]]) {
      const api = apiFalsa({ estado: { paso: 'archivos', iteracion: it, proc: 'MiFuncion', motor: 'Python', aprobados: ['pedido', 'nombre', 'librerias', 'firma'] } });
      const cont = new Nodo('div'); let enviados = 0;
      M.crearPanel(cont, api, { document: documento, enviarAlChat: () => { enviados++; } });
      cont.boton('Crear función NEVEN').click(); await vaciarCola();
      const b = cont.boton('Pedir corrección al agente');
      assert.strictEqual(b.disabled, esperado, 'iteracion ' + it);
      b.click();
      assert.strictEqual(enviados, esperado ? 0 : 1);
      assert.ok(cont.textContent.indexOf('Correcciones: ' + it + ' de 3') >= 0);
    }
  });

  await caso('salidas del servidor y codigo se pintan como texto', async () => {
    const mala = '<script>alert(1)</script><img src=x onerror=alert(2)>';
    const api = apiFalsa({ estado: { paso: 'verificacion', proc: 'MiFuncion', motor: 'Python', aprobados: [], salidas: { verificacion: { rc: 1, salida: mala, tiempo_s: 1, agotado: false } } } });
    const cont = new Nodo('div');
    M.crearPanel(cont, api, { document: documento });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    assert.ok(cont.textContent.indexOf(mala) >= 0);
    assert.ok(cont.todos().every((n) => n.tag !== 'script' && n.tag !== 'img'));
  });

  await caso('cargarPaquete: exige sesion, paso correcto y mismo nombre/motor', async () => {
    const api = apiFalsa({ estado: { paso: 'archivos', proc: 'MiFuncion', motor: 'Python', aprobados: [] } });
    const cont = new Nodo('div');
    const p = M.crearPanel(cont, api, { document: documento });
    await assert.rejects(p.cargarPaquete(paqueteBueno()), /Inicie primero/);
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    await assert.rejects(p.cargarPaquete(paqueteBueno({ proc: 'Otra' })), /se llama/);
    await assert.rejects(p.cargarPaquete(paqueteBueno({ motor: 'R' })), /no coincide/);
    assert.ok(!api.calls.some((c) => c[0] === 'stage'));
    await p.cargarPaquete(paqueteBueno());
    assert.strictEqual(api.calls.filter((c) => c[0] === 'stage').length, 1);
  });

  await caso('crearApi convierte errores del servidor en excepciones', async () => {
    const api = M.crearApi((u, o) => Promise.resolve({ ok: false, status: 409, json: () => Promise.resolve({ status: 'error', code: 'x', message: 'no' }) }), 'http://h');
    await assert.rejects(api.post('aprobar', {}), /no/);
    const api2 = M.crearApi((u, o) => { assert.strictEqual(u, 'http://h/api/creador/info'); return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve({ status: 'ok', nube: false }) }); }, 'http://h');
    assert.strictEqual((await api2.info()).nube, false);
  });

  // ---- instalacion y rollback ----------------------------------------------------------------
  const previewBase = (extra) => Object.assign({
    status: 'ok', proc: 'MiFuncion', puede_instalar: true, excel_abierto: false, ya_existe: [], nonce: 'n'.repeat(32),
    archivos: [{ nombre: 'usr_MiFuncion.py', destino: 'C:\\NEVEN\\functions\\usr_MiFuncion.py', bytes: 10, sha256: 'a'.repeat(64) },
      { nombre: 'UC_MiFuncion_Python.json', destino: 'C:\\NEVEN\\functions\\UC_MiFuncion_Python.json', bytes: 20, sha256: 'b'.repeat(64) }],
    verificador: { rc: 0, salida: 'VERIFICADO', agotado: false }, prueba: { rc: 0, salida: 'PRUEBA OK', agotado: false },
    aviso_reinicio: 'Cierre Excel y vuelva a abrirlo: NEVEN registra las funciones solo al abrirlo.',
    aviso_no_reemplaza: 'No se reemplaza nada.', carpeta_respaldo: 'C:\\NEVEN\\backup'
  }, extra || {});
  const panelInstalacion = async (previewResp) => {
    const api = apiFalsa({
      estado: { paso: 'instalacion', proc: 'MiFuncion', motor: 'Python', carpeta: 'C:\\x',
        aprobados: ['pedido', 'nombre', 'librerias', 'firma', 'archivos', 'prueba', 'verificacion'] },
      respuestas: {
        'install/preview': () => previewResp,
        install: () => ({ id_instalacion: 'creador-20261217-100000-MiFuncion', proc: 'MiFuncion', respaldo: 'C:\\NEVEN\\backup\\creador-20261217-100000-MiFuncion',
          archivos: previewResp.archivos, aviso_reinicio: previewResp.aviso_reinicio, formulas_de_prueba: ['=P.MiFuncion(,,,,,0)'] }),
        rollback: () => ({ borrados: [] })
      }
    });
    const cont = new Nodo('div');
    M.crearPanel(cont, api, { document: documento });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    return { api, cont };
  };

  await caso('instalacion: el modal muestra todos los archivos y el aviso de reinicio; Instalar exige el nombre exacto', async () => {
    const { api, cont } = await panelInstalacion(previewBase());
    assert.ok(!api.calls.some((c) => c[0] === 'install/preview'), 'no se pide la vista previa sin clic');
    cont.boton('Preparar instalación').click(); await vaciarCola();
    const txt = cont.textContent;
    assert.ok(txt.indexOf('usr_MiFuncion.py') >= 0 && txt.indexOf('UC_MiFuncion_Python.json') >= 0);
    assert.ok(txt.indexOf('a'.repeat(64)) >= 0 && txt.indexOf('VERIFICADO') >= 0 && txt.indexOf('PRUEBA OK') >= 0);
    assert.ok(txt.indexOf('vuelva a abrirlo') >= 0 && txt.indexOf('No se reemplaza nada') >= 0);
    const inst = cont.boton('Instalar');
    const campo = cont.todos().filter((n) => n.tag === 'input').pop();
    assert.strictEqual(inst.disabled, true, 'deshabilitado sin nombre');
    campo.value = 'mifuncion'; (campo.listeners.input || []).forEach((f) => f());
    assert.strictEqual(inst.disabled, true, 'nombre incorrecto');
    inst.click(); await vaciarCola();
    assert.ok(!api.calls.some((c) => c[0] === 'install'), 'no se instala con el nombre mal');
    campo.value = 'MiFuncion'; (campo.listeners.input || []).forEach((f) => f());
    assert.strictEqual(inst.disabled, false);
    assert.ok(!api.calls.some((c) => c[0] === 'install'), 'aun no hay clic');
    inst.click(); await vaciarCola();
    const ins = api.calls.filter((c) => c[0] === 'install');
    assert.strictEqual(ins.length, 1);
    assert.strictEqual(ins[0][1].proc_escrito, 'MiFuncion'); assert.strictEqual(ins[0][1].nonce, 'n'.repeat(32));
    assert.ok(cont.textContent.indexOf('Función instalada: MiFuncion') >= 0 && cont.textContent.indexOf('vuelva a abrirlo') >= 0);
  });

  await caso('instalacion: con Excel abierto, sin nonce o con choque, Instalar sigue deshabilitado', async () => {
    for (const extra of [{ excel_abierto: true }, { nonce: '' }, { puede_instalar: false, ya_existe: ['usr_MiFuncion.R'] }]) {
      const { api, cont } = await panelInstalacion(previewBase(extra));
      cont.boton('Preparar instalación').click(); await vaciarCola();
      const inst = cont.boton('Instalar');
      const campo = cont.todos().filter((n) => n.tag === 'input').pop();
      campo.value = 'MiFuncion'; (campo.listeners.input || []).forEach((f) => f());
      assert.strictEqual(inst.disabled, true, JSON.stringify(extra));
      inst.click(); await vaciarCola();
      assert.ok(!api.calls.some((c) => c[0] === 'install'));
    }
    const { cont } = await panelInstalacion(previewBase({ excel_abierto: true }));
    cont.boton('Preparar instalación').click(); await vaciarCola();
    assert.ok(cont.textContent.indexOf('Excel está abierto') >= 0);
  });

  await caso('rollback: exige su propio clic de confirmacion', async () => {
    const { api, cont } = await panelInstalacion(previewBase());
    cont.boton('Preparar instalación').click(); await vaciarCola();
    const campo = cont.todos().filter((n) => n.tag === 'input').pop();
    campo.value = 'MiFuncion'; (campo.listeners.input || []).forEach((f) => f());
    cont.boton('Instalar').click(); await vaciarCola();
    cont.boton('Deshacer (rollback)').click(); await vaciarCola();
    assert.ok(!api.calls.some((c) => c[0] === 'rollback'), 'el primer clic solo pide confirmar');
    assert.ok(cont.textContent.indexOf('Se borrarán solo estos dos archivos') >= 0);
    cont.boton('Cancelar').click(); await vaciarCola();
    assert.ok(!api.calls.some((c) => c[0] === 'rollback'));
    cont.boton('Deshacer (rollback)').click(); await vaciarCola();
    cont.boton('Confirmar deshacer').click(); await vaciarCola();
    const rb = api.calls.filter((c) => c[0] === 'rollback');
    assert.strictEqual(rb.length, 1);
    assert.strictEqual(rb[0][1].confirmo_rollback, true);
    assert.strictEqual(rb[0][1].id_instalacion, 'creador-20261217-100000-MiFuncion');
    assert.ok(cont.textContent.indexOf('Instalación revertida') >= 0);
  });

  await caso('instalacion: rutas y hashes del servidor se pintan como texto', async () => {
    const mala = '<img src=x onerror=alert(1)>';
    const { cont } = await panelInstalacion(previewBase({ archivos: [{ nombre: 'a', destino: mala, bytes: 1, sha256: mala }], verificador: { rc: 0, salida: mala } }));
    cont.boton('Preparar instalación').click(); await vaciarCola();
    assert.ok(cont.textContent.indexOf(mala) >= 0);
    assert.ok(cont.todos().every((n) => n.tag !== 'img' && n.tag !== 'script'));
  });

  // ---- _markdownToHtml de datalab.js: no deja pasar HTML del modelo --------------------------
  await caso('_markdownToHtml escapa el HTML del asistente', async () => {
    const dl = fs.readFileSync(path.join(TP, 'datalab.js'), 'utf8');
    const a = dl.indexOf('function _markdownToHtml(md)');
    const b = dl.indexOf('// Task 8.22');
    assert.ok(a > 0 && b > a);
    const ctx = { console: console, btoa: (s) => Buffer.from(s, 'binary').toString('base64'), unescape: unescape, encodeURIComponent: encodeURIComponent };
    vm.createContext(ctx);
    vm.runInContext(dl.slice(a, b), ctx);
    const md = ctx._markdownToHtml;
    const mal = '<img src=x onerror=alert(1)>';
    const vectores = [mal, '# ' + mal, '- ' + mal, '| a |\n|---|\n| ' + mal + ' |', '**' + mal + '**', '$$' + mal + '$$', '$' + mal + '\\alpha$',
      '```js\n' + mal + '\n```', '```neven-funcion-paquete\n{"proc":"X","descripcion":"' + mal + '"}\n```', '`' + mal + '`'];
    vectores.forEach((v) => {
      const html = md(v);
      assert.ok(!/<img\b/i.test(html), 'img sin escapar en: ' + v + ' -> ' + html);
      assert.ok(!/<script\b/i.test(html));
    });
    const bloque = md('```neven-funcion-paquete\n{"proc":"X"}\n```');
    assert.ok(bloque.indexOf('class="language-neven-funcion-paquete"') >= 0, 'el bloque con guiones debe salir como <code>');
    assert.ok(bloque.indexOf('{"proc":"X"}') >= 0);
    assert.ok(md('x\n```neven-create-function\n{"a":1}\n```').indexOf('_renderCreateFunctionBlock') < 0);
  });

  // ---- regresion: paso 5 atascado (21-12). El agente contesto con una pregunta y sin bloque.
  function panelEnPaso5(extra, opts) {
    const api = apiFalsa(Object.assign({ estado: { paso: 'archivos', proc: 'Derivar', motor: 'R', aprobados: ['pedido', 'nombre', 'librerias', 'firma'] } }, extra || {}));
    const cont = new Nodo('div'); const toasts = []; const chat = [];
    const p = M.crearPanel(cont, api, Object.assign({ document: documento, avisar: (t) => toasts.push(t), enviarAlChat: (t) => chat.push(t) }, opts || {}));
    return { api, cont, toasts, chat, p };
  }
  await caso('paso 5 sin archivos: ningun boton queda muerto, todos responden con algo visible', async () => {
    const { api, cont, toasts, chat } = panelEnPaso5();
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    assert.ok(cont.textContent.indexOf('Todavía no hay archivos preparados') >= 0);
    for (const t of ['Ver el código completo', 'Aprobar los archivos']) {
      const b = cont.boton(t);
      assert.strictEqual(b.disabled, false, t + ' no debe estar deshabilitado sin explicacion');
      const n0 = toasts.length; b.click(); await vaciarCola();
      assert.strictEqual(toasts.length, n0 + 1, t + ' debe avisar por que no actua');
      assert.ok(!api.calls.some((c) => c[0] === 'archivos' || (c[0] === 'aprobar' && c[1].paso === 'archivos')), 'no debe llamar al servidor');
    }
    cont.boton('Pedir los archivos al agente').click(); await vaciarCola();
    assert.strictEqual(chat.length, 1);
    assert.ok(chat[0].indexOf('neven-funcion-paquete') >= 0);
    assert.ok(cont.textContent.indexOf('Petición enviada al agente') >= 0);
    cont.boton('Pedir corrección al agente').click(); await vaciarCola();
    assert.strictEqual(chat.length, 2);
  });
  await caso('paso 5: Preparar archivos de la ultima respuesta usa el bloque aunque no se haya pintado la tarjeta', async () => {
    const pq = paqueteBueno({ proc: 'Derivar', motor: 'R' });
    const { api, cont, toasts } = panelEnPaso5({ respuestas: { stage: () => ({ estado: estadoBase({ paso: 'archivos', proc: 'Derivar', motor: 'R', archivos: { 'usr_Derivar.R': 'h' } }) }) } },
      { ultimaRespuesta: () => 'Aqui va:\n```neven-funcion-paquete\n' + JSON.stringify(pq) + '\n```\n¿Algo mas?' });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    cont.boton('Preparar archivos de la última respuesta del agente').click(); await vaciarCola();
    const st = api.calls.filter((c) => c[0] === 'stage');
    assert.strictEqual(st.length, 1);
    assert.strictEqual(st[0][1].archivos.length, 3);
    assert.ok(cont.textContent.indexOf('Archivos preparados') >= 0);
  });
  await caso('paso 5: si la ultima respuesta solo trae codigo en prosa o una pregunta, avisa y no llama al servidor', async () => {
    for (const txt of ['¿Quieres que prepare estos archivos en la carpeta de trabajo?', '```r\nf <- function(x) D(x)\n```', '']) {
      const { api, cont, toasts } = panelEnPaso5({}, { ultimaRespuesta: () => txt });
      cont.boton('Crear función NEVEN').click(); await vaciarCola();
      cont.boton('Preparar archivos de la última respuesta del agente').click(); await vaciarCola();
      assert.ok(!api.calls.some((c) => c[0] === 'stage'));
      assert.ok(toasts.some((t) => t.indexOf('no trae el bloque') >= 0), 'sin aviso para: ' + txt);
    }
  });
  await caso('extraerPaquete: valida la estructura y no acepta cualquier JSON', async () => {
    const ok = paqueteBueno();
    assert.ok(M.extraerPaquete('x\n```neven-funcion-paquete\n' + JSON.stringify(ok) + '\n```'));
    assert.ok(M.extraerPaquete('```json\n' + JSON.stringify(ok) + '\n```'));
    assert.strictEqual(M.extraerPaquete('```neven-funcion-paquete\n{"proc":"X"}\n```'), null);
    assert.strictEqual(M.extraerPaquete(null), null);
  });
  await caso('Cancelar siempre funciona: servidor caido, sesion vencida o peticion en curso', async () => {
    for (const modo of ['caido', 'vencida', 'ocupado']) {
      const { api, cont, toasts, p } = panelEnPaso5();
      cont.boton('Crear función NEVEN').click(); await vaciarCola();
      const post0 = api.post;
      if (modo === 'caido') { api.post = (a, c) => a === 'cancelar' ? Promise.reject(new Error('red')) : post0(a, c); }
      if (modo === 'vencida') { api.post = (a, c) => { if (a !== 'cancelar') return post0(a, c); const e = new Error('Sesión desconocida o vencida.'); e.status = 404; return Promise.reject(e); }; }
      if (modo === 'ocupado') { api.post = (a, c) => a === 'cancelar' ? post0(a, c) : new Promise(() => {}); cont.boton('Pedir corrección al agente'); cont.boton('Aprobar los archivos').click(); cont.boton('Ver el código completo').click(); }
      const b = cont.boton('Cancelar y borrar la sesión');
      assert.strictEqual(b.disabled, false, modo);
      b.click(); await vaciarCola();
      assert.strictEqual(p.sesion(), null, modo + ': la sesion local debe borrarse');
      assert.ok(cont.botones('Crear función NEVEN').length === 1, modo + ': vuelve al inicio');
      assert.ok(toasts.length >= 1, modo + ': debe avisar');
    }
  });
  // ---- regresion v2 (21-12, segundo reporte): el chat corrompia el bloque antes de que existiera la tarjeta ----
  function mdReal() {
    const dl = fs.readFileSync(path.join(TP, 'datalab.js'), 'utf8');
    const a = dl.indexOf('function _markdownToHtml(md)'); const b = dl.indexOf('// Task 8.22');
    const ctx = { console: console, btoa: (s) => Buffer.from(s, 'binary').toString('base64'), unescape: unescape, encodeURIComponent: encodeURIComponent };
    vm.createContext(ctx); vm.runInContext(dl.slice(a, b), ctx); return ctx._markdownToHtml;
  }
  const des = (s) => s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&');
  await caso('_markdownToHtml no corrompe el codigo del bloque neven-funcion-paquete (R con $, \\n, \\alpha, $& y $\')', async () => {
    const md = mdReal();
    const codigos = [
      'usr_Derivar <- function(f, x0) {\n  df <- data.frame(a = 1)\n  df$b <- res$val\n  df$c = 2\n  (f(x0 + 1e-6) - f(x0 - 1e-6)) / 2e-6\n}\n',
      'cat("a\\nb\\n")\nx <- "\\alpha \\beta = 1"\ny <- "$&"; z <- "$\'"; w <- "$$ q $$"\n',
      '# pendiente \\(x\\) y \\[z\\]\nf <- function(x) x^2 # \\frac{d}{dx}\n'
    ];
    for (const codigo of codigos) {
      const pq = paqueteBueno({ proc: 'Derivar', motor: 'R', archivos: [{ nombre: 'usr_Derivar.R', contenido: codigo },
        { nombre: 'UC_Derivar_R.json', contenido: JSON.stringify({ a: 1 }, null, 2) }, { nombre: 'probar_Derivar.R', contenido: 'cat("OK\\n")\n' }] });
      for (const json of [JSON.stringify(pq), JSON.stringify(pq, null, 2)]) {
        const html = md('Listo.\n\n```neven-funcion-paquete\n' + json + '\n```\n\n¿Algo mas?');
        const m = html.match(/<code class="language-neven-funcion-paquete"[^>]*>([\s\S]*?)<\/code>/);
        assert.ok(m, 'sin <code> del bloque');
        const leido = M.leerPaquete(des(m[1]));
        assert.ok(leido, 'el JSON del bloque llego corrupto: ' + des(m[1]).slice(0, 200));
        assert.strictEqual(leido.archivos[0].contenido, codigo);
      }
    }
  });
  function bubbleEnPaso(paso, extra, opts) {
    const api = apiFalsa(Object.assign({ estado: { paso: paso, proc: 'Derivar', motor: 'R' } }, extra || {}));
    const cont = new Nodo('div'); const toasts = []; const chat = [];
    const p = M.crearPanel(cont, api, Object.assign({ document: documento, avisar: (t) => toasts.push(t), enviarAlChat: (t) => chat.push(t) }, opts || {}));
    return { api, cont, toasts, chat, p };
  }
  await caso('revisarRespuesta: sin bloque en el paso de archivos avisa por que y ofrece pedirlo', async () => {
    const { cont, chat, p } = bubbleEnPaso('archivos');
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    const bubble = new Nodo('div');
    const r = M.revisarRespuesta(bubble, 'Escribí los archivos en C:\\Users\\x\\NEVEN-funciones\\Derivar.', { document: documento, panel: p });
    assert.strictEqual(r, 'sin_bloque');
    assert.ok(bubble.textContent.indexOf('no trae el bloque neven-funcion-paquete') >= 0);
    bubble.boton('Pedir los archivos al agente').click(); await vaciarCola();
    assert.strictEqual(chat.length, 1);
    assert.ok(chat[0].indexOf('neven-funcion-paquete') >= 0);
  });
  await caso('revisarRespuesta: bloque roto se distingue de bloque ausente', async () => {
    const { cont, p } = bubbleEnPaso('archivos');
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    const bubble = new Nodo('div');
    assert.strictEqual(M.revisarRespuesta(bubble, '```neven-funcion-paquete\n{"proc": "X", "archivos": [\n```', { document: documento, panel: p }), 'invalido');
    assert.ok(bubble.textContent.indexOf('incompleto o no es un JSON válido') >= 0);
  });
  await caso('revisarRespuesta: bloque valido sin tarjeta pintada agrega la tarjeta; con tarjeta no duplica; fuera del paso no avisa', async () => {
    const pq = paqueteBueno({ proc: 'Derivar', motor: 'R' });
    const texto = 'Aqui:\n```neven-funcion-paquete\n' + JSON.stringify(pq) + '\n```';
    const a = bubbleEnPaso('archivos'); a.cont.boton('Crear función NEVEN').click(); await vaciarCola();
    const b1 = new Nodo('div');
    assert.strictEqual(M.revisarRespuesta(b1, texto, { document: documento, panel: a.p }), 'tarjeta_agregada');
    assert.strictEqual(b1.querySelectorAll('div.neven-creador-tarjeta').length, 1);
    assert.strictEqual(M.revisarRespuesta(b1, texto, { document: documento, panel: a.p }), 'tarjeta');
    assert.strictEqual(b1.querySelectorAll('div.neven-creador-tarjeta').length, 1);
    const f = bubbleEnPaso('firma'); f.cont.boton('Crear función NEVEN').click(); await vaciarCola();
    const b2 = new Nodo('div');
    assert.strictEqual(M.revisarRespuesta(b2, 'Hola', { document: documento, panel: f.p }), 'nada');
    assert.strictEqual(b2.children.length, 0);
    const sin = bubbleEnPaso('archivos');                    // sin sesion iniciada: chat normal, no se toca
    assert.strictEqual(M.revisarRespuesta(new Nodo('div'), 'Hola', { document: documento, panel: sin.p }), 'nada');
  });
  await caso('stage rechazado (422 r_no_ascii): el panel y el toast dicen el motivo, sigue sin archivos y la correccion va prellenada', async () => {
    const motivo = 'El archivo usr_Derivar.R tiene 2 carácter(es) no ASCII en las líneas 3, 7. Ejemplos: «é» en la línea 3, columna 12 (se escribe \\u00e9).';
    const { api, cont, toasts, chat, p } = bubbleEnPaso('archivos');
    const postOriginal = api.post.bind(api);
    api.post = (accion, cuerpo) => {
      if (accion === 'stage') { api.calls.push([accion, cuerpo]); const e = new Error(motivo); e.code = 'r_no_ascii'; e.status = 422; return Promise.reject(e); }
      return postOriginal(accion, cuerpo);
    };
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    const raiz = new Nodo('div');
    M.hidratarBloques(tarjetaHtml(paqueteBueno({ proc: 'Derivar', motor: 'R' })), { document: documento });
    const tarj = tarjetaHtml(paqueteBueno({ proc: 'Derivar', motor: 'R' })); raiz.appendChild(tarj);
    M.hidratarBloques(raiz, { document: documento });
    raiz.boton('Preparar archivos').click(); await vaciarCola();
    assert.ok(toasts.some((t) => t.indexOf('líneas 3, 7') >= 0 && t.indexOf('No se prepararon archivos') >= 0), 'el toast debe traer el motivo: ' + toasts.join('|'));
    assert.ok(cont.textContent.indexOf('El servidor no guardó los archivos propuestos') >= 0);
    assert.ok(cont.textContent.indexOf('columna 12') >= 0, 'el panel debe mostrar el motivo');
    assert.ok(cont.textContent.indexOf('Todavía no hay archivos preparados') >= 0, 'sigue sin archivos, sin fingir lo contrario');
    assert.ok(raiz.textContent.indexOf('líneas 3, 7') >= 0, 'la tarjeta tambien muestra el motivo');
    const b = cont.botones('Pedir corrección al agente');
    assert.strictEqual(b.length, 2, 'uno del rechazo y el de siempre');
    b[0].click(); await vaciarCola();
    assert.strictEqual(chat.length, 1);
    assert.ok(chat[0].indexOf(motivo) >= 0, 'la peticion al agente lleva el motivo exacto');
    assert.ok(chat[0].indexOf('neven-funcion-paquete') >= 0);
    assert.strictEqual(api.calls.filter((c) => c[0] === 'stage').length, 1, 'no se reescribe ni se reintenta en silencio');
  });
  await caso('stage rechazado: en el tope de correcciones el boton explica y no envia', async () => {
    const motivo = 'El archivo usr_Derivar.R tiene 1 carácter(es) no ASCII en las líneas 1.';
    const { api, cont, chat, toasts, p } = bubbleEnPaso('archivos', { estado: { paso: 'archivos', proc: 'Derivar', motor: 'R', iteracion: 3 } });
    api.post = (accion) => { if (accion === 'stage') { const e = new Error(motivo); e.code = 'r_no_ascii'; return Promise.reject(e); } return Promise.resolve({ status: 'ok', estado: estadoBase({ paso: 'archivos', proc: 'Derivar', motor: 'R', iteracion: 3 }) }); };
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    await p.cargarPaquete(paqueteBueno({ proc: 'Derivar', motor: 'R' })).then(null, () => null); await vaciarCola();
    cont.botones('Pedir corrección al agente')[0].click(); await vaciarCola();
    assert.strictEqual(chat.length, 0);
    assert.ok(toasts.some((t) => t.indexOf('tope de 3 correcciones') >= 0));
  });
  const conPaqueteCA = { 'usr_Derivar.R': 'a'.repeat(64), 'UC_Derivar_R.json': 'b'.repeat(64), 'probar_Derivar.R': 'c'.repeat(64) };
  const sinStage = (api) => api.calls.filter((c) => c[0] === 'stage').length;
  // ---- Convertir a ASCII (wizard-convert-ascii): rechazo r_no_ascii -> vista previa -> aprobar -> stage ok
  await caso('convertir a ASCII: rechazo, mismo contenido avisa, vista previa con diff, aprobar prepara y el panel lo muestra', async () => {
    const motivo = 'El archivo usr_Derivar.R tiene 2 carácter(es) no ASCII en las líneas 1, 3.';
    const pq = paqueteBueno({ proc: 'Derivar', motor: 'R' });
    const diff = [{ archivo: 'usr_Derivar.R', linea: 1, antes: '# descripción', despues: '# descripcion' },
                  { archivo: 'usr_Derivar.R', linea: 3, antes: 'stop("inválido")', despues: 'stop("inv\\u00e1lido")' }];
    let aceptar = false;
    const api = apiFalsa({ estado: { paso: 'archivos', proc: 'Derivar', motor: 'R', aprobados: ['pedido', 'nombre', 'librerias', 'firma'] },
      respuestas: {
        'convertir/preview': () => ({ diff: diff, token: 't'.repeat(64), lineas: 2, archivos: ['usr_Derivar.R'] }),
        'convertir/aprobar': () => { aceptar = true; return { sha256: {}, estado: estadoBase({ paso: 'archivos', proc: 'Derivar', motor: 'R', iteracion: 1, archivos: conPaqueteCA }) }; }
      } });
    const orig = api.post.bind(api);
    api.post = (accion, cuerpo) => {
      if (accion === 'stage') { api.calls.push([accion, cuerpo]); const e = new Error(motivo); e.code = 'r_no_ascii'; e.status = 422; return Promise.reject(e); }
      if (accion === 'archivos') { api.calls.push([accion, cuerpo]); return Promise.resolve({ status: 'ok', estado: estadoBase({ paso: 'archivos', proc: 'Derivar', motor: 'R', iteracion: 1, archivos: conPaqueteCA }),
        archivos: [{ nombre: 'usr_Derivar.R', bytes: 10, sha256: 'a'.repeat(64), contenido: 'stop("inv\\u00e1lido")' }] }); }
      return orig(accion, cuerpo);
    };
    const cont = new Nodo('div'); const toasts = []; const chat = [];
    const respuesta = '```neven-funcion-paquete\n' + JSON.stringify(pq) + '\n```';
    M.crearPanel(cont, api, { document: documento, avisar: (t) => toasts.push(t), enviarAlChat: (t) => chat.push(t), ultimaRespuesta: () => respuesta });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    assert.strictEqual(cont.botones('Convertir a ASCII').length, 0, 'sin rechazo no se ofrece');
    cont.boton('Preparar archivos de la última respuesta del agente').click(); await vaciarCola();
    assert.strictEqual(cont.botones('Convertir a ASCII').length, 1, 'tras el 422 r_no_ascii aparece la accion');
    assert.ok(cont.textContent.indexOf('Es el mismo contenido') < 0, 'la primera vez no hay aviso de repeticion');
    // 4: otra vez Preparar sobre la MISMA respuesta
    cont.boton('Preparar archivos de la última respuesta del agente').click(); await vaciarCola();
    assert.ok(cont.textContent.indexOf('Es el mismo contenido que el servidor ya rechazó') >= 0);
    assert.ok(cont.textContent.indexOf('Convertir a ASCII') >= 0 && cont.textContent.indexOf('Pedir corrección al agente') >= 0);
    assert.ok(toasts.some((t) => t.indexOf('Es el mismo contenido') >= 0));
    // el texto que va al agente sigue siendo solo el motivo del servidor
    cont.botones('Pedir corrección al agente')[0].click(); await vaciarCola();
    assert.ok(chat[0].indexOf('Es el mismo contenido') < 0 && chat[0].indexOf(motivo) >= 0);
    // vista previa: nada se aprueba ni se prepara todavia
    const stages = sinStage(api);
    cont.boton('Convertir a ASCII').click(); await vaciarCola();
    const pv = api.calls.filter((c) => c[0] === 'convertir/preview');
    assert.strictEqual(pv.length, 1); assert.strictEqual(pv[0][1].archivos.length, 3);
    assert.ok(cont.textContent.indexOf('# descripción') >= 0 && cont.textContent.indexOf('# descripcion') >= 0, 'muestra antes y despues');
    assert.ok(cont.textContent.indexOf('línea 3') >= 0 && cont.textContent.indexOf('inv\\u00e1lido') >= 0);
    assert.ok(cont.textContent.indexOf('Nada se escribió todavía') >= 0);
    assert.strictEqual(api.calls.filter((c) => c[0] === 'convertir/aprobar').length, 0, 'sin aprobar no se prepara');
    assert.strictEqual(sinStage(api), stages);
    // descartar y volver a pedir
    cont.boton('Descartar la conversión').click(); await vaciarCola();
    assert.strictEqual(cont.botones('Aprobar la conversión y preparar archivos').length, 0);
    cont.boton('Convertir a ASCII').click(); await vaciarCola();
    cont.boton('Aprobar la conversión y preparar archivos').click(); await vaciarCola();
    const ap = api.calls.filter((c) => c[0] === 'convertir/aprobar');
    assert.strictEqual(ap.length, 1); assert.strictEqual(ap[0][1].token, 't'.repeat(64)); assert.ok(aceptar);
    assert.strictEqual(cont.botones('Convertir a ASCII').length, 0, 'el rechazo ya no esta');
    assert.ok(cont.textContent.indexOf('Archivos preparados. Revise el código completo y apruebe.') >= 0);
    assert.ok(toasts.some((t) => t.indexOf('Archivos preparados con la conversión') >= 0));
    cont.boton('Ver el código completo').click(); await vaciarCola();
    assert.ok(cont.textContent.indexOf('usr_Derivar.R · 10 bytes') >= 0 && cont.textContent.indexOf('stop("inv\\u00e1lido")') >= 0);
    assert.ok(!cont.boton('Aprobar los archivos').disabled);
  });
  await caso('convertir a ASCII: error del servidor (conversion incompleta) se muestra y no queda vista previa', async () => {
    const pq = paqueteBueno({ proc: 'Derivar', motor: 'R' });
    const api = apiFalsa({ estado: { paso: 'archivos', proc: 'Derivar', motor: 'R', aprobados: ['pedido', 'nombre', 'librerias', 'firma'] } });
    const orig = api.post.bind(api);
    api.post = (accion, cuerpo) => {
      if (accion === 'stage') { api.calls.push([accion, cuerpo]); const e = new Error('r'); e.code = 'r_no_ascii'; return Promise.reject(e); }
      if (accion === 'convertir/preview') { api.calls.push([accion, cuerpo]); const e = new Error('No se puede convertir solo: usr_Derivar.R tiene «ñ» en la línea 1'); e.code = 'conversion_incompleta'; return Promise.reject(e); }
      return orig(accion, cuerpo);
    };
    const cont = new Nodo('div'); const toasts = [];
    const p = M.crearPanel(cont, api, { document: documento, avisar: (t) => toasts.push(t), enviarAlChat: () => {} });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    await p.cargarPaquete(pq).then(null, () => null); await vaciarCola();
    cont.boton('Convertir a ASCII').click(); await vaciarCola();
    assert.ok(toasts.some((t) => t.indexOf('No se puede convertir solo') >= 0));
    assert.strictEqual(cont.botones('Aprobar la conversión y preparar archivos').length, 0);
    assert.strictEqual(cont.botones('Pedir corrección al agente').length >= 1, true);
  });
  // ---- bucle de revision (wizard-revision-loop) -----------------------------------------------
  const conPaquete = { 'usr_Derivar.R': 'a'.repeat(64), 'UC_Derivar_R.json': 'b'.repeat(64), 'probar_Derivar.R': 'c'.repeat(64) };
  const textoConBloque = (pq) => 'Aquí va el paquete corregido:\n```neven-funcion-paquete\n' + JSON.stringify(pq) + '\n```';
  await caso('revision: en prueba, verificacion y archivos con archivos hay Preparar de la ultima respuesta y Cambiar nombre o libreria', async () => {
    for (const paso of ['archivos', 'prueba', 'verificacion', 'instalacion']) {
      const { cont } = bubbleEnPaso(paso, { estado: { paso: paso, proc: 'Derivar', motor: 'R', archivos: conPaquete } });
      cont.boton('Crear función NEVEN').click(); await vaciarCola();
      assert.strictEqual(cont.botones('Preparar archivos de la última respuesta del agente').length, 1, paso);
      assert.strictEqual(cont.botones('Cambiar nombre o librería').length, 1, paso);
      assert.ok(cont.textContent.indexOf('Reescrituras: 0 de 3') >= 0, paso);
    }
  });
  await caso('revision: Preparar de la ultima respuesta en prueba pasa por stage con el mismo nombre (restage)', async () => {
    const pq = paqueteBueno({ proc: 'Derivar', motor: 'R' });
    const { api, cont } = bubbleEnPaso('prueba', { estado: { paso: 'prueba', proc: 'Derivar', motor: 'R', archivos: conPaquete } },
      { ultimaRespuesta: () => textoConBloque(pq) });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    cont.boton('Preparar archivos de la última respuesta del agente').click(); await vaciarCola();
    assert.deepStrictEqual(api.calls.filter((c) => c[0] !== 'info' && c[0] !== 'iniciar').map((c) => c[0]), ['stage']);
  });
  // ---- wizard-name-authority: el nombre de la sesion manda ------------------------------------
  const sinRenombrarNiStage = (api) => api.calls.filter((c) => c[0] === 'renombrar' || c[0] === 'stage').length;
  await caso('nombre: un paquete con otro nombre se rechaza, no renombra ni prepara y ofrece pedirlo con el nombre vigente', async () => {
    const pq = paqueteBueno({ proc: 'Nueva', motor: 'R' });
    const { api, cont, chat, p } = bubbleEnPaso('prueba', { estado: { paso: 'prueba', proc: 'Derivar', motor: 'R', archivos: conPaquete } });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    await assert.rejects(p.cargarPaquete(pq), (e) => e.code === 'nombre_distinto' && /se llama Derivar/.test(e.message));
    assert.strictEqual(sinRenombrarNiStage(api), 0);
    assert.strictEqual(p.estado().proc, 'Derivar');
    assert.ok(cont.textContent.indexOf('trae el nombre Nueva') >= 0 && cont.textContent.indexOf('se llama Derivar') >= 0);
    assert.strictEqual(cont.botones('Confirmar el cambio de nombre').length, 0, 'ya no hay confirmacion de renombre');
    cont.boton('Pedir los archivos con el nombre Derivar').click(); await vaciarCola();
    assert.strictEqual(chat.length, 1);
    assert.ok(chat[0].indexOf('«Derivar»') >= 0 && chat[0].indexOf('Nueva') >= 0 && /cambios que acordamos/.test(chat[0]));
    assert.strictEqual(sinRenombrarNiStage(api), 0);
  });
  await caso('nombre: desde la tarjeta del chat con otro nombre aparece Pedir los archivos con el nombre X y nada se renombra', async () => {
    const pq = paqueteBueno({ proc: 'Nueva', motor: 'R' });
    const { api, chat } = (() => {
      const api = apiFalsa({ estado: { paso: 'verificacion', proc: 'Derivar', motor: 'R', archivos: conPaquete } });
      const cont = new Nodo('div'); const chat = [];
      M.crearPanel(cont, api, { document: documento, avisar: () => {}, enviarAlChat: (t) => chat.push(t) });
      cont.boton('Crear función NEVEN').click();
      return { api, chat };
    })();
    await vaciarCola();
    const raiz = new Nodo('div'); raiz.appendChild(tarjetaHtml(pq)); M.hidratarBloques(raiz, { document: documento });
    raiz.boton('Preparar archivos').click(); await vaciarCola();
    assert.ok(raiz.textContent.indexOf('se llama Derivar') >= 0);
    assert.strictEqual(sinRenombrarNiStage(api), 0);
    raiz.boton('Pedir los archivos con el nombre Derivar').click(); await vaciarCola();
    assert.strictEqual(chat.length, 1);
    assert.ok(chat[0].indexOf('Derivar') >= 0);
  });
  await caso('nombre: secuencia 92dee1e4 (sesion PruebaDerivar6, paquete PruebaDerivar4) se rechaza y con el nombre correcto se prepara', async () => {
    const api = apiFalsa({ estado: { paso: 'archivos', proc: 'PruebaDerivar6', motor: 'R' } });
    const cont = new Nodo('div'); const chat = [];
    const p = M.crearPanel(cont, api, { document: documento, avisar: () => {}, enviarAlChat: (t) => chat.push(t) });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    const viejo = paqueteBueno({ proc: 'PruebaDerivar4', motor: 'R' });
    await assert.rejects(p.cargarPaquete(viejo), (e) => e.code === 'nombre_distinto');
    assert.strictEqual(sinRenombrarNiStage(api), 0);
    assert.strictEqual(p.estado().proc, 'PruebaDerivar6');
    cont.boton('Pedir los archivos con el nombre PruebaDerivar6').click(); await vaciarCola();
    assert.ok(chat[0].indexOf('PruebaDerivar6') >= 0 && chat[0].indexOf('PruebaDerivar4') >= 0);
    const bueno = paqueteBueno({ proc: 'PruebaDerivar6', motor: 'R' });
    await p.cargarPaquete(bueno); await vaciarCola();
    assert.deepStrictEqual(api.calls.filter((c) => c[0] === 'stage' || c[0] === 'renombrar').map((c) => c[0]), ['stage']);
    assert.strictEqual(cont.textContent.indexOf('trae el nombre PruebaDerivar4'), -1, 'el aviso se limpia al preparar');
  });
  await caso('nombre: el servidor rechaza los nombres de archivo (nombre_no_permitido) y se ofrece pedirlos con el nombre vigente', async () => {
    const api = apiFalsa({ estado: { paso: 'archivos', proc: 'Derivar', motor: 'R' } });
    const original = api.post.bind(api);
    api.post = (a, c) => (a === 'stage'
      ? (api.calls.push([a, c]), Promise.reject(Object.assign(new Error('Esta sesión se llama Derivar: los archivos deben llamarse exactamente x'), { code: 'nombre_no_permitido' })))
      : original(a, c));
    const cont = new Nodo('div'); const chat = [];
    const p = M.crearPanel(cont, api, { document: documento, avisar: () => {}, enviarAlChat: (t) => chat.push(t) });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    await assert.rejects(p.cargarPaquete(paqueteBueno({ proc: 'Derivar', motor: 'R' })), (e) => e.code === 'nombre_no_permitido');
    await vaciarCola();
    cont.boton('Pedir los archivos con el nombre Derivar').click(); await vaciarCola();
    assert.strictEqual(chat.length, 1);
  });
  await caso('identico: stage que devuelve los mismos archivos se informa y ofrece pedir que apliquen los cambios', async () => {
    const pq = paqueteBueno({ proc: 'Derivar', motor: 'R' });
    const api = apiFalsa({ estado: { paso: 'prueba', proc: 'Derivar', motor: 'R', archivos: conPaquete },
      respuestas: { stage: () => ({ estado: estadoBase({ paso: 'prueba', proc: 'Derivar', motor: 'R', archivos: conPaquete, stage_identico: true }) }) } });
    const cont = new Nodo('div'); const chat = [];
    const p = M.crearPanel(cont, api, { document: documento, avisar: () => {}, enviarAlChat: (t) => chat.push(t) });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    const r = await p.cargarPaquete(pq); await vaciarCola();
    assert.strictEqual(r.identico, true);
    assert.ok(/mismos archivos/.test(r.mensaje));
    assert.ok(cont.textContent.indexOf('devolvió los mismos archivos') >= 0);
    cont.boton('Pedir que aplique los cambios').click(); await vaciarCola();
    assert.ok(chat[0].indexOf('idénticos') >= 0 && chat[0].indexOf('Derivar') >= 0);
  });
  await caso('identico: un stage distinto no muestra el aviso de identico', async () => {
    const { cont, p } = bubbleEnPaso('archivos', { estado: { paso: 'archivos', proc: 'Derivar', motor: 'R' } });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    const r = await p.cargarPaquete(paqueteBueno({ proc: 'Derivar', motor: 'R' })); await vaciarCola();
    assert.strictEqual(r.identico, false);
    assert.strictEqual(cont.textContent.indexOf('mismos archivos'), -1);
  });
  await caso('prueba fallida: la salida de la prueba de referencia se ve en el panel y se ofrece como correccion prellenada', async () => {
    const falla = { paso: 'prueba', proc: 'PruebaDerivar4', rc: 1, salida: 'Error: la derivada de x^2 dio 3 y se esperaba 2x', agotado: false, iteracion: 2 };
    const { cont, chat } = bubbleEnPaso('archivos', { estado: { paso: 'archivos', proc: 'PruebaDerivar5', motor: 'R', archivos: conPaquete, ultima_falla: falla } });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    assert.ok(cont.textContent.indexOf('Última prueba de referencia fallida') >= 0);
    assert.ok(cont.textContent.indexOf('la derivada de x^2 dio 3') >= 0);
    const ta = cont.todos().filter((n) => n.tag === 'textarea' && n.attrs.placeholder === 'Qué quiere corregir (opcional)')[0];
    assert.ok(ta && ta.value.indexOf('la derivada de x^2 dio 3') >= 0, 'la correccion llega prellenada');
    cont.boton('Pedir corrección con esta salida').click(); await vaciarCola();
    assert.ok(chat[0].indexOf('la derivada de x^2 dio 3') >= 0 && chat[0].indexOf('PruebaDerivar5') >= 0);
  });
  await caso('prueba fallida: con la salida vigente no se repite el bloque', async () => {
    const falla = { paso: 'prueba', proc: 'Derivar', rc: 1, salida: 'boom', agotado: false, iteracion: 1 };
    const { cont } = bubbleEnPaso('prueba', { estado: { paso: 'prueba', proc: 'Derivar', motor: 'R', archivos: conPaquete, ultima_falla: falla,
      salidas: { prueba: { rc: 1, salida: 'boom', tiempo_s: 1, agotado: false } } } });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    assert.strictEqual(cont.textContent.indexOf('Última prueba de referencia fallida'), -1);
    assert.ok(cont.textContent.indexOf('boom') >= 0);
  });
  await caso('revision: un motor distinto se sigue rechazando sin llamar al servidor', async () => {
    const { api, cont, p } = bubbleEnPaso('prueba', { estado: { paso: 'prueba', proc: 'Derivar', motor: 'R', archivos: conPaquete } });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    await assert.rejects(p.cargarPaquete(paqueteBueno({ proc: 'Derivar', motor: 'Python' }), { confirmoRenombre: true }), /motor.*no coincide/);
    await assert.rejects(p.cargarPaquete(paqueteBueno({ proc: 'Otra', motor: 'Julia' }), { confirmoRenombre: true }), /motor.*no coincide/);
    assert.strictEqual(api.calls.filter((c) => c[0] === 'renombrar' || c[0] === 'stage').length, 0);
  });
  await caso('revision: Renombrar valida el nombre, llama renombrar y deja el panel en archivos', async () => {
    const api = apiFalsa({ estado: { paso: 'prueba', proc: 'Derivar', motor: 'R', archivos: conPaquete },
      respuestas: { renombrar: (c) => ({ estado: estadoBase({ paso: 'archivos', proc: c.proc, motor: 'R', reescrituras: 1 }) }) } });
    const cont = new Nodo('div'); const toasts = [];
    M.crearPanel(cont, api, { document: documento, avisar: (t) => toasts.push(t), enviarAlChat: () => {} });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    cont.boton('Cambiar nombre o librería').click(); await vaciarCola();
    const campoNuevo = () => cont.todos().filter((n) => n.tag === 'input' && n.attrs.placeholder === 'NuevoNombre')[0];   // el panel se repinta tras cada aviso
    assert.ok(campoNuevo(), 'falta el campo del nombre nuevo');
    campoNuevo().value = 'nombre malo';
    cont.boton('Renombrar').click(); await vaciarCola();
    assert.strictEqual(api.calls.filter((c) => c[0] === 'renombrar').length, 0);
    assert.ok(toasts.some((t) => t.indexOf('empezar con mayúscula') >= 0 || t.indexOf('empiece') >= 0 || t.indexOf('mayúscula') >= 0));
    campoNuevo().value = 'Derivar';
    cont.boton('Renombrar').click(); await vaciarCola();
    assert.strictEqual(api.calls.filter((c) => c[0] === 'renombrar').length, 0);
    campoNuevo().value = 'DerivarPracma';
    cont.boton('Renombrar').click(); await vaciarCola();
    const r = api.calls.filter((c) => c[0] === 'renombrar');
    assert.strictEqual(r.length, 1); assert.strictEqual(r[0][1].proc, 'DerivarPracma');
    assert.ok(cont.textContent.indexOf('5. Archivos ← paso actual') >= 0);
    assert.ok(cont.textContent.indexOf('Reescrituras: 1 de 3') >= 0);
    assert.ok(toasts.some((t) => t.indexOf('se liberó Derivar') >= 0));
  });
  await caso('revision: Volver a Librerias / Firma / Nombre llaman volver con el destino y olvidan lo del diseno viejo', async () => {
    for (const [boton, destino] of [['Volver a Librerías', 'librerias'], ['Volver a Firma y motor', 'firma'], ['Volver al Nombre', 'nombre']]) {
      const api = apiFalsa({ estado: { paso: 'verificacion', proc: 'Derivar', motor: 'R', archivos: conPaquete },
        respuestas: { volver: (c) => ({ estado: estadoBase({ paso: c.a, proc: c.a === 'nombre' ? null : 'Derivar', motor: null, reescrituras: 1 }) }) } });
      const cont = new Nodo('div');
      M.crearPanel(cont, api, { document: documento, avisar: () => {}, enviarAlChat: () => {} });
      cont.boton('Crear función NEVEN').click(); await vaciarCola();
      cont.boton('Cambiar nombre o librería').click(); await vaciarCola();
      cont.boton(boton).click(); await vaciarCola();
      assert.strictEqual(api.calls.filter((c) => c[0] === 'volver').length, 0, 'antes de confirmar no se llama');
      cont.boton('Confirmar y volver').click(); await vaciarCola();
      const v = api.calls.filter((c) => c[0] === 'volver');
      assert.strictEqual(v.length, 1, boton); assert.strictEqual(v[0][1].a, destino);
      assert.ok(cont.textContent.indexOf('← paso actual') >= 0);
      assert.strictEqual(cont.botones('Renombrar').length, 0, 'el formulario se cierra');
    }
  });
  await caso('revision: Renombrar rechazado por el servidor muestra el motivo y no cambia el panel', async () => {
    const api = apiFalsa({ estado: { paso: 'prueba', proc: 'Derivar', motor: 'R', archivos: conPaquete } });
    const original = api.post.bind(api);
    api.post = (a, c) => (a === 'renombrar'
      ? (api.calls.push([a, c]), Promise.reject(Object.assign(new Error('El nombre Ocupada no esta libre: ya existe el archivo C:\\NEVEN\\functions\\usr_Ocupada.R'), { code: 'nombre_ocupado' })))
      : original(a, c));
    const cont = new Nodo('div');
    M.crearPanel(cont, api, { document: documento, avisar: () => {}, enviarAlChat: () => {} });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    cont.boton('Cambiar nombre o librería').click(); await vaciarCola();
    cont.todos().filter((n) => n.tag === 'input' && n.attrs.placeholder === 'NuevoNombre')[0].value = 'Ocupada';
    cont.boton('Renombrar').click(); await vaciarCola();
    assert.ok(cont.textContent.indexOf('C:\\NEVEN\\functions\\usr_Ocupada.R') >= 0);
    assert.ok(cont.textContent.indexOf('3. Librerías') >= 0 && cont.textContent.indexOf('6. Prueba de referencia ← paso actual') >= 0);
  });
  await caso('revision: con el tope de correcciones el aviso manda a Cambiar nombre o libreria; con ambos topes manda a cancelar', async () => {
    const a = bubbleEnPaso('prueba', { estado: { paso: 'prueba', proc: 'Derivar', motor: 'R', iteracion: 3, reescrituras: 1, archivos: conPaquete } });
    a.cont.boton('Crear función NEVEN').click(); await vaciarCola();
    assert.ok(a.cont.textContent.indexOf('Cambiar nombre o librería') >= 0 && a.cont.textContent.indexOf('quedan 2 reescrituras') >= 0);
    assert.strictEqual(a.cont.botones('Cambiar nombre o librería')[0].disabled, false);
    const b = bubbleEnPaso('prueba', { estado: { paso: 'prueba', proc: 'Derivar', motor: 'R', iteracion: 3, reescrituras: 3, archivos: conPaquete } });
    b.cont.boton('Crear función NEVEN').click(); await vaciarCola();
    assert.ok(b.cont.textContent.indexOf('tope de correcciones y de reescrituras') >= 0);
    b.cont.boton('Cambiar nombre o librería').click(); await vaciarCola();
    assert.strictEqual(b.cont.botones('Renombrar').length, 0, 'sin reescrituras el formulario no se abre');
    assert.ok(b.cont.textContent.indexOf('tope de 3 reescrituras') >= 0);
  });
  await caso('revision: volver con paquete pide confirmar y dice cuantas reescrituras quedan; cancelar no gasta; sin paquete no pide', async () => {
    const api = apiFalsa({ estado: { paso: 'verificacion', proc: 'Derivar', motor: 'R', reescrituras: 1, archivos: conPaquete } });
    const cont = new Nodo('div');
    M.crearPanel(cont, api, { document: documento, avisar: () => {}, enviarAlChat: () => {} });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    cont.boton('Cambiar nombre o librería').click(); await vaciarCola();
    cont.boton('Volver a Librerías').click(); await vaciarCola();
    assert.ok(cont.textContent.indexOf('consume 1 reescritura: quedan 2 de 3 y después de esta quedarán 1') >= 0);
    cont.boton('Cancelar').click(); await vaciarCola();
    assert.strictEqual(api.calls.filter((c) => c[0] === 'volver').length, 0);
    assert.strictEqual(cont.textContent.indexOf('consume 1 reescritura'), -1);
    const sin = apiFalsa({ estado: { paso: 'archivos', proc: 'Derivar', motor: 'R', archivos: {} },
      respuestas: { volver: (c) => ({ estado: estadoBase({ paso: c.a, proc: 'Derivar', motor: null }) }) } });
    const c2 = new Nodo('div');
    M.crearPanel(c2, sin, { document: documento, avisar: () => {}, enviarAlChat: () => {} });
    c2.boton('Crear función NEVEN').click(); await vaciarCola();
    c2.boton('Cambiar nombre o librería').click(); await vaciarCola();
    c2.boton('Volver a Librerías').click(); await vaciarCola();
    assert.strictEqual(sin.calls.filter((c) => c[0] === 'volver').length, 1, 'sin paquete no cuesta y no pide confirmar');
  });
  await caso('revision: si el servidor no pudo borrar la carpeta vieja, el panel y el toast muestran la ruta y se ofrece quitarla', async () => {
    const ruta = 'C:\\NEVEN\\staging\\Derivar';
    const toasts2 = [];
    const api = apiFalsa({ estado: { paso: 'prueba', proc: 'Derivar', motor: 'R', archivos: conPaquete },
      respuestas: {
        renombrar: () => ({ libre: true, estado: estadoBase({ paso: 'archivos', proc: 'Otra', motor: 'R', reescrituras: 1, huerfanas: [ruta] }) }),
        limpiar: () => ({ estado: estadoBase({ paso: 'archivos', proc: 'Otra', motor: 'R', reescrituras: 1, huerfanas: [] }) })
      } });
    const cont = new Nodo('div');
    M.crearPanel(cont, api, { document: documento, avisar: (t) => toasts2.push(t), enviarAlChat: () => {} });
    cont.boton('Crear función NEVEN').click(); await vaciarCola();
    cont.boton('Cambiar nombre o librería').click(); await vaciarCola();
    cont.todos().filter((n) => n.tag === 'input' && n.attrs.placeholder === 'NuevoNombre')[0].value = 'Otra';
    cont.boton('Renombrar').click(); await vaciarCola();
    assert.ok(toasts2.some((t) => t.indexOf(ruta) >= 0 && t.indexOf('No se pudo borrar la carpeta de preparación anterior') >= 0));
    assert.ok(cont.textContent.indexOf(ruta) >= 0);
    cont.boton('Quitar carpetas sobrantes').click(); await vaciarCola();
    assert.strictEqual(api.calls.filter((c) => c[0] === 'limpiar').length, 1);
    assert.strictEqual(cont.botones('Quitar carpetas sobrantes').length, 0);
    assert.ok(toasts2.some((t) => t.indexOf('Carpetas sobrantes quitadas') >= 0));
  });  console.log('\n' + casos + ' casos OK');
})().catch((e) => { console.error('FALLA:', e && e.stack || e); process.exit(1); });
