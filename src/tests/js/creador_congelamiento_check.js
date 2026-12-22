// NEVEN - Congelamiento del panel "Crear funcion NEVEN" (FEAT-004). Mide el trabajo sincrono del cliente y
// comprueba que una peticion que nunca responde no deja el panel ocupado para siempre.
// Uso: node creador_congelamiento_check.js           (codigo 0 = todo dentro de presupuesto)
//      NEVEN_REPRO=1 node creador_congelamiento_check.js   (solo imprime tiempos, no falla por presupuesto)
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const assert = require('assert');
const SRC = fs.readFileSync(path.join(__dirname, '..', '..', 'TaskPane', 'creador-funciones.js'), 'utf8');
const REPRO = !!process.env.NEVEN_REPRO;

class Nodo {
  constructor(tag) { this.tag = tag; this.children = []; this.parentNode = null; this.attrs = {}; this.listeners = {};
    this._texto = ''; this.className = ''; this.disabled = false; this.value = ''; this.style = {}; Nodo.creados++; }
  set innerHTML(v) { throw new Error('innerHTML'); }
  set textContent(v) { this.children = []; this._texto = String(v); }
  get textContent() { return this._texto + this.children.map((c) => c.textContent).join(''); }
  setAttribute(k, v) { this.attrs[k] = String(v); }
  appendChild(c) { if (c.parentNode) c.parentNode.removeChild(c); c.parentNode = this; this.children.push(c); return c; }
  removeChild(c) { const i = this.children.indexOf(c); if (i >= 0) this.children.splice(i, 1); c.parentNode = null; return c; }
  addEventListener(t, fn) { (this.listeners[t] = this.listeners[t] || []).push(fn); }
  click() { if (this.disabled) return; (this.listeners.click || []).forEach((f) => f({ target: this })); }
  todos() { const r = []; (function rec(n) { n.children.forEach((c) => { r.push(c); rec(c); }); })(this); return r; }
  botones(texto) { return this.todos().filter((n) => n.tag === 'button' && n.textContent.indexOf(texto) >= 0); }
  boton(texto) { const b = this.botones(texto); assert.ok(b.length >= 1, 'no hay boton: ' + texto); return b[0]; }
}
Nodo.creados = 0;
const documento = { createElement: (t) => new Nodo(t) };
function cargar() {
  const sandbox = { document: documento, Promise, console, Object, JSON, setTimeout, clearTimeout };
  sandbox.window = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(SRC, sandbox, { filename: 'creador-funciones.js' });
  return sandbox.NEVENCreador;
}
const esperar = (ms) => new Promise((r) => setTimeout(r, ms));
const tick = () => new Promise((r) => setImmediate(r));
async function vaciarCola() { for (let i = 0; i < 8; i++) await tick(); }
function estadoBase(extra) {
  return Object.assign({ sesion: 'a'.repeat(32), paso: 'pedido', pasos: ['pedido', 'nombre', 'librerias', 'firma', 'archivos',
    'prueba', 'verificacion', 'instalacion'], aprobados: [], proc: null, motor: null, iteracion: 0, max_iteraciones: 3,
    nube: false, carpeta: null, archivos: {}, salidas: {} }, extra || {});
}
const medidas = [];
const fallos = [];
function registrar(nombre, ms, presupuestoMs, extra) {
  const ok = ms <= presupuestoMs;
  medidas.push(Object.assign({ caso: nombre, ms: Math.round(ms * 10) / 10, presupuesto_ms: presupuestoMs, ok: ok }, extra || {}));
  if (!ok) fallos.push(nombre + ': ' + ms.toFixed(1) + ' ms > ' + presupuestoMs + ' ms');
}
function medir(nombre, presupuestoMs, fn, extra) {
  const t0 = process.hrtime.bigint();
  const r = fn();
  const ms = Number(process.hrtime.bigint() - t0) / 1e6;
  registrar(nombre, ms, presupuestoMs, typeof extra === 'function' ? extra(r) : extra);
  return r;
}
const archivo3 = (n, tam) => [
  { nombre: 'usr_Grande.py', contenido: 'x = 1\n'.repeat(Math.floor(tam / 6)) },
  { nombre: 'UC_Grande_Python.json', contenido: '{}' }, { nombre: 'probar_Grande.py', contenido: 'y = 2\n' }];

(async function main() {
  const M = cargar();

  // 1. Respuesta de 200 KB con un paquete valido de ~190 KB: se lee una sola vez
  const paquete = { proc: 'Grande', motor: 'Python', descripcion: 'x', archivos: archivo3(3, 190000) };
  const resp200 = 'Texto previo. '.repeat(500) + '\n```neven-funcion-paquete\n' + JSON.stringify(paquete) + '\n```\nFin.';
  medir('respuesta 200 KB valida: extraer + diagnosticar', 250, () => {
    const p = M.extraerPaquete(resp200); const d = M.diagnosticarRespuesta(resp200); return [p, d];
  }, () => ({ bytes: resp200.length }));

  // 2. Bloque invalido de 5000 lineas
  const lineas5k = Array.from({ length: 5000 }, (_, i) => '  "linea_' + i + '": ' + i + ',').join('\n');
  const resp5k = 'Aqui va.\n```neven-funcion-paquete\n{\n' + lineas5k + '\n```\n';
  const dg5k = medir('bloque invalido de 5k lineas: diagnosticar', 100, () => M.diagnosticarRespuesta(resp5k),
    (r) => ({ estado: r.estado, bytes: resp5k.length }));
  assert.strictEqual(dg5k.estado, 'invalido');
  // el motivo que clasifico el servidor se muestra en el mensaje
  const conMotivo = M.diagnosticarRespuesta(resp5k, 'json_invalido(pos 77)');
  assert.ok(conMotivo.mensaje.indexOf('cerca del car') >= 0 && conMotivo.mensaje.indexOf('77') >= 0, conMotivo.mensaje);
  assert.ok(M.diagnosticarRespuesta(resp5k, 'numero_archivos(n=2)').mensaje.indexOf('2 archivo(s)') >= 0);
  assert.ok(M.diagnosticarRespuesta(resp5k, 'sin_cierre').mensaje.indexOf('cierre') >= 0);
  assert.ok(M.diagnosticarRespuesta(resp5k, 'falta_proc').mensaje.indexOf('proc') >= 0);
  assert.ok(M.diagnosticarRespuesta(resp5k, 'fence_interno').mensaje.indexOf('tres acentos graves') >= 0);

  // 2b. 3000 fences abiertos sin cerrar el JSON (peor caso del regex perezoso)
  const respFences = ('```neven-funcion-paquete\n{"a":1\n').repeat(3000);
  medir('3000 fences sin cierre: extraer + diagnosticar', 500, () => { M.extraerPaquete(respFences); return M.diagnosticarRespuesta(respFences); },
    () => ({ bytes: respFences.length }));

  // 2c. Respuesta enorme (5 MB): debe rechazarse antes de recorrerla
  const respGigante = 'a'.repeat(5000000) + '\n```neven-funcion-paquete\n' + JSON.stringify(paquete) + '\n```';
  medir('respuesta de 5 MB: extraer', 100, () => M.extraerPaquete(respGigante), () => ({ bytes: respGigante.length }));

  // 3. Vista previa de conversion con 20 000 lineas cambiadas
  {
    const diff = Array.from({ length: 20000 }, (_, i) => ({ archivo: 'usr_Derivar.R', linea: i + 1, antes: '# descripci\u00f3n ' + i, despues: '# descripcion ' + i }));
    let estado = estadoBase({ paso: 'archivos', proc: 'Derivar', motor: 'R', aprobados: ['pedido', 'nombre', 'librerias', 'firma'] });
    const calls = [];
    const api = { info: () => Promise.resolve({ status: 'ok', nube: false, max_iteraciones: 3 }),
      post(accion, cuerpo) {
        calls.push(accion);
        if (accion === 'stage') { const e = new Error('no ASCII'); e.code = 'r_no_ascii'; e.status = 422; return Promise.reject(e); }
        if (accion === 'convertir/preview') return Promise.resolve({ status: 'ok', estado, diff, token: 't'.repeat(64), lineas: diff.length, archivos: ['usr_Derivar.R'] });
        return Promise.resolve({ status: 'ok', estado });
      } };
    const pq = { proc: 'Derivar', motor: 'R', descripcion: 'd', archivos: [{ nombre: 'usr_Derivar.R', contenido: 'x' }, { nombre: 'UC_Derivar_R.json', contenido: '{}' }, { nombre: 'probar_Derivar.R', contenido: 'y' }] };
    const cont = new Nodo('div');
    M.crearPanel(cont, api, { document: documento, avisar: () => {}, enviarAlChat: () => {}, ultimaRespuesta: () => '```neven-funcion-paquete\n' + JSON.stringify(pq) + '\n```' });
    cont.boton('Crear funci').click(); await vaciarCola();
    cont.boton('Preparar archivos de la').click(); await vaciarCola();
    const antes = Nodo.creados;
    const t0 = process.hrtime.bigint();
    cont.boton('Convertir a ASCII').click(); await vaciarCola();
    const ms = Number(process.hrtime.bigint() - t0) / 1e6;
    registrar('preview de 20k lineas: pedir + pintar', ms, 500, { nodos_creados: Nodo.creados - antes });
    const nNodos = Nodo.creados - antes;
    if (nNodos > 5000) fallos.push('preview de 20k lineas crea ' + nNodos + ' nodos (tope 5000)');
    if (!REPRO) assert.ok(cont.textContent.indexOf('Mostrando') >= 0 || cont.textContent.indexOf('m\u00e1s') >= 0, 'debe avisar que se muestra solo una parte');
  }

  // 4. api.post que nunca resuelve: el panel no puede quedar ocupado para siempre
  {
    let nunca = false;
    const api = { info: () => Promise.resolve({ status: 'ok', nube: false, max_iteraciones: 3 }),
      post(accion) { if (accion === 'iniciar') return Promise.resolve({ status: 'ok', estado: estadoBase() });
        nunca = true; return new Promise(() => {}); } };
    const cont = new Nodo('div');
    M.crearPanel(cont, api, { document: documento, avisar: () => {}, enviarAlChat: () => {}, timeoutMs: 60 });
    cont.boton('Crear funci').click(); await vaciarCola();
    cont.todos().filter((n) => n.tag === 'textarea')[0].value = 'Una funcion';
    cont.boton('Aprobar el pedido').click(); await vaciarCola();
    assert.ok(nunca, 'la llamada de prueba no se hizo');
    const ocupadoAntes = cont.textContent.indexOf('Esperando la respuesta') >= 0;
    const t0 = Date.now();
    await esperar(400);
    const libre = cont.textContent.indexOf('Esperando la respuesta') < 0 && !cont.boton('Aprobar el pedido').disabled;
    registrar('api.post que nunca resuelve: libera ocupado tras el timeout', libre ? 0 : 1e9, 0, { ocupado_antes: ocupadoAntes, libre_a_los_ms: Date.now() - t0 });
    if (!REPRO) assert.ok(cont.textContent.indexOf('tard') >= 0 || cont.textContent.indexOf('tiempo') >= 0, 'debe decir que se agoto el tiempo');
  }

  console.log(JSON.stringify(medidas, null, 1));
  if (fallos.length && !REPRO) { console.error('FUERA DE PRESUPUESTO:\n' + fallos.join('\n')); process.exit(1); }
  console.log(REPRO ? 'REPRO: ' + fallos.length + ' fuera de presupuesto' : 'congelamiento: OK');
})().catch((e) => { console.error('FALLA:', e && e.stack || e); process.exit(1); });
