/**
 * visor.js - pestana Visor del TaskPane (D11).
 *
 * Las funciones de los motores (R, Julia, Python) publican cada grafico como un archivo
 * <NEVEN_HOME>\bridge\visor\<clave>.json (esquema v:1, docs/CONTRATO_FUNCIONES.md). Esta
 * pestana lista las claves (GET /api/visor/list), baja las que cambiaron de hash
 * (GET /api/visor/get) y las dibuja con buildSlotElement, el mismo renderer de Data Lab
 * (INV-TF-01). Cuando una funcion se recalcula, la clave sigue igual y la tarjeta se
 * reemplaza en su sitio.
 *
 * Disparadores de actualizacion:
 *  - office.js (ExcelApi 1.9): worksheets.onCalculated, con antirrebote de 300 ms.
 *  - Sondeo de respaldo: 2 s con la pestana visible, 10 s oculta.
 *
 * Paleta: los graficos Plotly se tematizan con ColorPalettes (plotly-palette.js) y se redibujan
 * al cambiar de paleta con el JSON ya descargado (redrawAll), sin volver a ejecutar la funcion.
 */
(function (root) {
  'use strict';

  var POLL_VISIBLE_MS = 2000;
  var POLL_HIDDEN_MS = 10000;
  var DEBOUNCE_MS = 300;

  var state = {
    cards: {},        // clave -> { hash, el, body, title }
    dismissed: {},    // clave -> hash que el usuario quito
    announced: {},    // clave -> true (ya se trajo la pestana al frente)
    busy: false,
    pending: false,
    timer: null,
    debounce: null,
    started: false,
    lastError: null
  };

  function $(id) { return root.document.getElementById(id); }

  function setStatus(msg, isError) {
    var el = $('visor-status');
    if (!el) { return; }
    el.textContent = msg || '';
    el.style.display = msg ? '' : 'none';
    el.style.color = isError ? 'var(--danger, #e74c3c)' : 'var(--text-dim, #888)';
  }

  function updateEmptyHint() {
    var hint = $('visor-empty');
    if (!hint) { return; }
    hint.style.display = Object.keys(state.cards).length === 0 && !state.lastError ? '' : 'none';
  }

  /** Convierte la envoltura v:1 en un slot de Data Lab. */
  function envelopeToSlot(env) {
    var tipo = env.tipo;
    var slot = { name: env.clave, label: env.titulo || env.clave, tier: 1 };
    if (tipo === 'plotly' || tipo === 'html') {
      slot.type = 'html';
      slot.value = env.valor;
    } else if (tipo === 'image') {
      slot.type = 'image';
      slot.value = env.valor;
    } else if (tipo === 'pdf') {
      slot.type = 'pdf';
      slot.value = env.clave;
    } else if (tipo === 'latex') {
      slot.type = 'latex';
      slot.value = env.valor;
    } else {
      slot.type = 'text';
      slot.value = 'Tipo de grafico no soportado: ' + tipo;
    }
    return slot;
  }

  function renderBody(card, env) {
    while (card.body.firstChild) { card.body.removeChild(card.body.firstChild); }
    var el;
    try {
      var slot = envelopeToSlot(env);
      card.redraw = null;
      if (env.tipo === 'plotly') {
        // El grafico se tematiza con la paleta de Studio y se redibuja al cambiarla (sin volver a Excel).
        slot.themable = true;
        slot.registerRedraw = function (fn) { card.redraw = fn; };
      }
      el = root.buildSlotElement(slot);
      var h = el.querySelector ? el.querySelector('h4') : null;
      if (h) { h.style.display = 'none'; }
    } catch (e) {
      el = root.document.createElement('div');
      el.textContent = 'No se pudo dibujar el grafico: ' + (e && e.message ? e.message : e);
    }
    card.body.appendChild(el);
  }

  function formatTime(iso) {
    var d = new Date(iso);
    if (isNaN(d.getTime())) { return ''; }
    return d.toLocaleTimeString();
  }

  function createCard(env) {
    var el = root.document.createElement('div');
    el.className = 'visor-card';
    el.style.cssText = 'border:1px solid var(--border);border-radius:var(--radius);margin-bottom:12px;' +
      'background:var(--bg-secondary);overflow:hidden';
    var head = root.document.createElement('div');
    head.style.cssText = 'display:flex;align-items:center;gap:6px;padding:6px 10px;font-size:11px;' +
      'border-bottom:1px solid var(--border)';
    var title = root.document.createElement('span');
    title.style.cssText = 'flex:1;font-weight:700;color:var(--accent);overflow:hidden;text-overflow:ellipsis;white-space:nowrap';
    var stamp = root.document.createElement('span');
    stamp.style.cssText = 'color:var(--text-dim, #888);font-size:10px';
    var toggle = root.document.createElement('button');
    toggle.textContent = '\u2212';
    toggle.title = 'Plegar';
    var close = root.document.createElement('button');
    close.textContent = '\u00d7';
    close.title = 'Quitar hasta que el grafico cambie';
    [toggle, close].forEach(function (b) {
      b.style.cssText = 'background:none;border:none;color:var(--text);cursor:pointer;font-size:14px;padding:0 4px';
    });
    head.appendChild(title);
    head.appendChild(stamp);
    head.appendChild(toggle);
    head.appendChild(close);
    var body = root.document.createElement('div');
    body.style.cssText = 'padding:8px 10px';
    el.appendChild(head);
    el.appendChild(body);
    var card = { clave: env.clave, hash: null, el: el, body: body, title: title, stamp: stamp };
    toggle.addEventListener('click', function () {
      var hidden = body.style.display === 'none';
      body.style.display = hidden ? '' : 'none';
      toggle.textContent = hidden ? '\u2212' : '+';
    });
    close.addEventListener('click', function () { quitar(card); });
    return card;
  }

  function notify(msg) {
    if (typeof root.showToast === 'function') { root.showToast(msg); } else { setStatus(msg, true); }
  }
  /** Borra el archivo en el servidor (persistente); la tarjeta se quita solo si el servidor confirma. */
  function quitar(card) {
    var clave = card.clave;
    state.dismissed[clave] = card.hash;     // respaldo: el sondeo no la redibuja mientras se confirma
    return postJson('/api/visor/quitar', { clave: clave }).then(function () {
      removeCard(clave);
      updateEmptyHint();
    }).catch(function (e) {
      if (state.cards[clave] === card && state.dismissed[clave] === card.hash) { delete state.dismissed[clave]; }
      notify('No se pudo quitar el grafico: ' + (e && e.message ? e.message : e));
    });
  }
  function quitarTodo() {
    var cards = Object.keys(state.cards).map(function (k) { return state.cards[k]; });
    if (!cards.length) { return Promise.resolve(); }
    if (typeof root.confirm === 'function' && !root.confirm('Quitar todos los graficos del Visor?')) {
      return Promise.resolve();
    }
    return Promise.all(cards.map(quitar));
  }
  function removeCard(clave) {
    var card = state.cards[clave];
    if (!card) { return; }
    if (card.el.parentNode) { card.el.parentNode.removeChild(card.el); }
    delete state.cards[clave];
  }

  /** Dibuja o reemplaza la tarjeta de una clave. Devuelve true si es nueva. */
  function showEnvelope(env) {
    var container = $('visor-cards');
    if (!container) { return false; }
    var card = state.cards[env.clave];
    var isNew = !card;
    if (isNew) {
      card = createCard(env);
      state.cards[env.clave] = card;
      container.insertBefore(card.el, container.firstChild || null);
    }
    card.hash = env.hash;
    card.title.textContent = env.titulo || env.clave;
    card.stamp.textContent = formatTime(env.actualizado);
    renderBody(card, env);
    return isNew;
  }

  function getJson(url) {
    return root.fetch(url, { cache: 'no-store' }).then(function (r) {
      if (r.status === 404 && url.indexOf('/api/visor/list') === 0) {
        var e = new Error('El servidor de NEVEN Studio no tiene el visor: reinicie NEVEN Studio.');
        e.code = 'visor_missing';
        throw e;
      }
      if (!r.ok) { throw new Error('HTTP ' + r.status + ' en ' + url.split('?')[0]); }
      return r.json();
    });
  }

  /** POST JSON; el secreto de sesion lo agrega neven-auth.js al fetch de la pagina (como en el resto del panel). */
  function postJson(url, body) {
    return root.fetch(url, {
      method: 'POST', cache: 'no-store',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (j) {
        if (!r.ok || (j && j.status === 'error')) {
          throw new Error((j && j.message) || ('HTTP ' + r.status));
        }
        return j;
      });
    });
  }
  function bringToFront(clave) {
    if (state.announced[clave]) { return; }
    state.announced[clave] = true;
    try {
      var tab = root.document.querySelector('.tab[data-tab="visor"]');
      if (tab && typeof tab.click === 'function') { tab.click(); }
      if (root.Office && root.Office.addin && typeof root.Office.addin.showAsTaskpane === 'function') {
        root.Office.addin.showAsTaskpane();
      }
    } catch (e) { /* mostrar el panel es opcional */ }
  }

  /** Aplica la lista del servidor: baja las claves nuevas o cambiadas y quita las que ya no existen. */
  function applyList(items) {
    var vistas = {};
    var tareas = [];
    items.forEach(function (it) {
      vistas[it.clave] = true;
      var card = state.cards[it.clave];
      if (state.dismissed[it.clave] === it.hash) { return; }
      if (card && card.hash === it.hash) { return; }
      delete state.dismissed[it.clave];
      tareas.push(getJson('/api/visor/get?clave=' + encodeURIComponent(it.clave)).then(function (res) {
        var isNew = showEnvelope(res.data);
        if (isNew) { bringToFront(it.clave); }
      }).catch(function (e) {
        setStatus('No se pudo cargar ' + it.clave + ': ' + (e && e.message ? e.message : e), true);
      }));
    });
    Object.keys(state.cards).forEach(function (clave) {
      if (!vistas[clave]) { removeCard(clave); }
    });
    Object.keys(state.dismissed).forEach(function (clave) {
      if (!vistas[clave]) { delete state.dismissed[clave]; }
    });
    return Promise.all(tareas).then(updateEmptyHint);
  }

  /** Una consulta al servidor. Si llega otra mientras corre, se repite al terminar. */
  function refresh() {
    if (state.busy) { state.pending = true; return Promise.resolve(); }
    state.busy = true;
    return getJson('/api/visor/list').then(function (res) {
      state.lastError = null;
      setStatus('');
      return applyList(res.items || []);
    }).catch(function (e) {
      state.lastError = e;
      setStatus(e && e.message ? e.message : String(e), true);
      updateEmptyHint();
    }).then(function () {
      state.busy = false;
      if (state.pending) { state.pending = false; return refresh(); }
    });
  }

  function scheduleRefresh() {
    if (state.debounce) { root.clearTimeout(state.debounce); }
    state.debounce = root.setTimeout(function () { state.debounce = null; refresh(); }, DEBOUNCE_MS);
  }

  function isVisible() {
    var el = $('visor');
    return !!(el && el.classList && el.classList.contains('active')) && !(root.document && root.document.hidden);
  }

  function pollLoop() {
    refresh().then(function () {
      state.timer = root.setTimeout(pollLoop, isVisible() ? POLL_VISIBLE_MS : POLL_HIDDEN_MS);
    });
  }

  /** onCalculated de todas las hojas (ExcelApi 1.9). Sin soporte, basta el sondeo. */
  function hookOffice() {
    try {
      var O = root.Office;
      if (!O || !O.context || !O.context.requirements || !root.Excel) { return false; }
      if (!O.context.requirements.isSetSupported('ExcelApi', '1.9')) { return false; }
      root.Excel.run(function (ctx) {
        ctx.workbook.worksheets.onCalculated.add(function () { scheduleRefresh(); return Promise.resolve(); });
        return ctx.sync();
      }).catch(function () { /* queda el sondeo */ });
      return true;
    } catch (e) {
      return false;
    }
  }

  /** Redibuja los graficos Plotly de todas las tarjetas con la paleta actual. */
  function redrawAll() {
    Object.keys(state.cards).forEach(function (clave) {
      var card = state.cards[clave];
      if (card && typeof card.redraw === 'function') {
        try { card.redraw(); } catch (e) { /* un grafico roto no debe impedir redibujar los demas */ }
      }
    });
  }
  function start() {
    if (state.started) { return; }
    state.started = true;
    var limpiar = $('visor-limpiar');
    if (limpiar && typeof limpiar.addEventListener === 'function') {
      limpiar.addEventListener('click', function () { quitarTodo(); });
    }
    if (root.ColorPalettes && typeof root.ColorPalettes.onPaletteChange === 'function') {
      root.ColorPalettes.onPaletteChange(redrawAll);
    }
    if (root.Office && typeof root.Office.onReady === 'function') {
      root.Office.onReady(function () { hookOffice(); });
    }
    pollLoop();
  }

  var api = {
    start: start,
    quitar: quitar,
    quitarTodo: quitarTodo,
    refresh: refresh,
    applyList: applyList,
    showEnvelope: showEnvelope,
    envelopeToSlot: envelopeToSlot,
    scheduleRefresh: scheduleRefresh,
    hookOffice: hookOffice,
    redrawAll: redrawAll,
    _state: state
  };
  root.NEVENVisor = api;
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; }
  if (root.document && typeof root.document.addEventListener === 'function' && !root.__NEVEN_VISOR_NO_AUTOSTART) {
    if (root.document.readyState === 'loading') {
      root.document.addEventListener('DOMContentLoaded', start);
    } else {
      start();
    }
  }
})(typeof window !== 'undefined' ? window : globalThis);
