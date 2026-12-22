/**
 * creador-funciones.js - Panel "Crear funcion NEVEN" de la pestana Data IA y tarjeta de
 * los bloques ```neven-funcion-paquete del chat (INV-TF-07).
 *
 * Principio: el agente nunca decide ni instala. Cada paso lo aprueba el usuario con un
 * clic; el servidor lleva el estado y ejecuta solo lo que el usuario aprueba.
 *
 * Seguridad de interfaz: TODO texto que viene del modelo, de los archivos, del verificador o
 * de la prueba se pinta con textContent / createElement. Este modulo no usa ninguna API que
 * interprete HTML (la prueba node tests/js/creador_funciones_check.js lo comprueba).
 * Los bloques del chat solo informan: la tarjeta envia algo al servidor unicamente cuando el
 * usuario pulsa su boton.
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) { module.exports = factory(root); }
  else { root.NEVENCreador = factory(root); }
})(typeof window !== 'undefined' ? window : this, function (root) {
  'use strict';

  var CLASE_BLOQUE = 'language-neven-funcion-paquete';
  var MAX_JSON = 800000;
  var MAX_ARCHIVO = 200000;
  var MAX_RESPUESTA = 1000000;     // texto del agente que se analiza; mas grande se rechaza sin recorrerlo
  var MAX_BLOQUES = 50;            // bloques cercados que se prueban por respuesta
  var MAX_LINEAS_VISTA = 200;      // lineas de la vista previa de conversion que se pintan
  var PLAZO_DEFECTO_MS = 120000;   // una llamada al servidor que no responde libera el panel
  var PLAZO_LARGO_MS = 360000;     // entorno, prueba, verificacion e instalacion (el servidor espera hasta 300 s)
  var PLAZOS_MS = { entorno: PLAZO_LARGO_MS, test: PLAZO_LARGO_MS, verify: PLAZO_LARGO_MS, install: PLAZO_LARGO_MS };
  var PROC_RE = /^[A-Z][A-Za-z0-9]{0,39}$/;
  var MOTORES = ['R', 'Julia', 'Python'];
  var ETIQUETAS = {
    pedido: '1. Pedido', nombre: '2. Nombre', librerias: '3. Librerías', firma: '4. Firma y motor',
    archivos: '5. Archivos', prueba: '6. Prueba de referencia', verificacion: '7. Verificación',
    instalacion: '8. Instalación'
  };
  var panelActivo = null;

  function doc(opts) { return (opts && opts.document) || root.document; }

  function h(d, tag, props, hijos) {
    var el = d.createElement(tag);
    props = props || {};
    if (props.cls) { el.className = props.cls; }
    if (props.texto !== undefined) { el.textContent = String(props.texto); }
    if (props.type) { el.setAttribute('type', props.type); }
    if (props.placeholder) { el.setAttribute('placeholder', props.placeholder); }
    if (props.value !== undefined) { el.value = props.value; }
    if (props.disabled) { el.disabled = true; }
    if (props.rows) { el.setAttribute('rows', String(props.rows)); }
    if (props.id) { el.setAttribute('id', props.id); }
    if (props.click) { el.addEventListener('click', props.click); }
    (hijos || []).forEach(function (c) { if (c) { el.appendChild(c); } });
    return el;
  }

  function vaciar(el) { while (el.children && el.children.length) { el.removeChild(el.children[0]); } el.textContent = ''; }

  // ---------------------------------------------------------------- bloques del chat

  /** Valida y normaliza el paquete propuesto por el modelo. Devuelve null si no es utilizable. */
  function leerPaquete(texto) {
    if (typeof texto !== 'string' || texto.length > MAX_JSON) { return null; }
    var p;
    try { p = JSON.parse(texto); } catch (e) { return null; }
    if (!p || typeof p !== 'object' || Array.isArray(p)) { return null; }
    if (typeof p.proc !== 'string' || !PROC_RE.test(p.proc)) { return null; }
    if (MOTORES.indexOf(p.motor) < 0) { return null; }
    if (!Array.isArray(p.archivos) || p.archivos.length !== 3) { return null; }
    var archivos = [];
    for (var i = 0; i < p.archivos.length; i++) {
      var a = p.archivos[i];
      if (!a || typeof a.nombre !== 'string' || a.nombre.length > 100 || typeof a.contenido !== 'string' ||
          a.contenido.length > MAX_ARCHIVO) { return null; }
      archivos.push({ nombre: a.nombre, contenido: a.contenido });
    }
    var desc = typeof p.descripcion === 'string' ? p.descripcion.slice(0, 500) : '';
    return { proc: p.proc, motor: p.motor, descripcion: desc, archivos: archivos };
  }

  /**
   * Busca en el texto de una respuesta del agente el bloque neven-funcion-paquete (o, si el
   * modelo uso otra etiqueta, cualquier bloque cercado cuyo JSON cumpla leerPaquete).
   * Devuelve el paquete validado o null. Sirve cuando la tarjeta del chat no se pinto.
   */
  var ultimaExtraccion = { texto: null, paquete: null };
  function extraerPaquete(texto) {
    if (typeof texto !== 'string' || texto.length > MAX_RESPUESTA) { return null; }
    // render() y revisarRespuesta() preguntan varias veces por la misma respuesta: se analiza una vez.
    if (ultimaExtraccion.texto === texto) { return ultimaExtraccion.paquete; }
    var re = /```[ \t]*([\w-]*)[ \t]*\r?\n([\s\S]*?)```/g;
    var m, otro = null, hallado = null, vistos = 0;
    while (vistos < MAX_BLOQUES && (m = re.exec(texto)) !== null) {
      vistos++;
      var p = leerPaquete(m[2].trim());
      if (!p) { continue; }
      if (m[1] === 'neven-funcion-paquete') { hallado = p; break; }
      if (!otro) { otro = p; }
    }
    hallado = hallado || otro;
    ultimaExtraccion = { texto: texto, paquete: hallado };
    return hallado;
  }

  /** Texto en espanol para un motivo que clasifico el servidor (analizar_respuesta_detalle). */
  function motivoLegible(motivo) {
    if (typeof motivo !== 'string' || !motivo) { return ''; }
    var n = /\d+/.exec(motivo);
    if (motivo.indexOf('json_invalido') === 0) {
      return 'el JSON del bloque no se puede leer' + (n ? ' (el error est\u00e1 cerca del car\u00e1cter ' + n[0] + ')' : '') +
        '. Suele ser un salto de l\u00ednea o una barra invertida sin escapar dentro de una cadena';
    }
    if (motivo === 'sin_cierre') { return 'el bloque no tiene la l\u00ednea de cierre; la respuesta se cort\u00f3 antes de terminar'; }
    if (motivo.indexOf('numero_archivos') === 0) { return 'el bloque trae ' + (n ? n[0] : 'otra cantidad de') + ' archivo(s) y deben ser exactamente tres'; }
    if (motivo === 'falta_proc') { return 'el bloque no trae el campo proc con el nombre de la funci\u00f3n'; }
    if (motivo === 'fence_interno') { return 'un archivo contiene tres acentos graves seguidos y cierra el bloque antes de tiempo'; }
    return motivo;
  }

  /**
   * Explica por que una respuesta del agente no sirve para preparar archivos.
   * { estado: 'ok' | 'invalido' | 'sin_bloque', mensaje }
   */
  function diagnosticarRespuesta(texto, motivo) {
    if (typeof texto !== 'string' || !texto) { return { estado: 'sin_bloque', mensaje: 'Aún no hay respuesta del agente (no trae el bloque neven-funcion-paquete con los archivos).' }; }
    if (texto.length > MAX_RESPUESTA) {
      return { estado: 'invalido', mensaje: 'La respuesta del agente es demasiado grande (' + Math.round(texto.length / 1000) +
        ' KB) para analizarla. P\u00eddale los archivos de nuevo, con menos c\u00f3digo.' };
    }
    if (extraerPaquete(texto)) { return { estado: 'ok', mensaje: '' }; }
    if (texto.indexOf('neven-funcion-paquete') >= 0) {
      var porque = motivoLegible(motivo);
      if (porque) {
        return { estado: 'invalido', mensaje: 'La respuesta trae un bloque neven-funcion-paquete que no sirve: ' + porque + '.' };
      }
      return { estado: 'invalido', mensaje: 'La respuesta trae un bloque neven-funcion-paquete, pero llegó incompleto o no es un JSON válido con exactamente tres archivos.' };
    }
    return { estado: 'sin_bloque', mensaje: 'La respuesta no trae el bloque neven-funcion-paquete con los archivos. Lo que el agente dice haber escrito no existe en su equipo: el agente solo escribe texto.' };
  }
  var PEDIR_ARCHIVOS = 'Propón ahora los tres archivos de la función en un único bloque neven-funcion-paquete, sin preguntarme antes si deseas prepararlos.';
  /**
   * Despues de pintar una respuesta del agente: si el bloque no se convirtio en tarjeta pero el texto
   * si lo trae, agrega la tarjeta; si estamos en el paso de archivos y no lo trae, avisa por que.
   */
  function revisarRespuesta(raiz, texto, opts) {
    opts = opts || {};
    if (!raiz || typeof raiz.appendChild !== 'function') { return 'nada'; }
    var panel = opts.panel || panelActivo;
    if (!panel || !panel.sesion()) { return 'nada'; }
    if (typeof raiz.querySelectorAll === 'function' && raiz.querySelectorAll('div.neven-creador-tarjeta').length) { return 'tarjeta'; }
    var d = doc(opts);
    var paquete = extraerPaquete(texto);
    if (paquete) { raiz.appendChild(tarjeta(d, paquete, opts)); return 'tarjeta_agregada'; }
    var est = panel.estado();
    if (!est || est.paso !== 'archivos') { return 'nada'; }
    var dg = diagnosticarRespuesta(texto, opts.motivo);
    var botonera = [];
    if (panel.pedirArchivos) {
      var b = h(d, 'button', { texto: 'Pedir los archivos al agente', cls: 'btn btn-secondary' });
      b.addEventListener('click', function () { panel.pedirArchivos(); });
      botonera.push(b);
    }
    raiz.appendChild(h(d, 'div', { cls: 'neven-creador-aviso neven-creador-sin-bloque' },
      [h(d, 'div', { texto: dg.mensaje })].concat(botonera)));
    return dg.estado;
  }
  function tarjeta(d, paquete, opts) {
    var estado = h(d, 'div', { cls: 'neven-creador-estado' });
    var boton = h(d, 'button', { texto: 'Preparar archivos', cls: 'btn btn-secondary' });
    var confirmar = null;
    function preparar() {
      var alPreparar = (opts && opts.onPreparar) ||
        (panelActivo && function (p, o) { return panelActivo.cargarPaquete(p, o); });
      if (!alPreparar) {
        estado.textContent = 'Abra primero el panel «Crear función NEVEN» y apruebe los pasos anteriores.';
        return;
      }
      boton.disabled = true;
      if (confirmar) { confirmar.disabled = true; }
      Promise.resolve(alPreparar(paquete, {})).then(function (r) {
        estado.textContent = (r && r.mensaje) || 'Listo.';
        boton.disabled = false;
        if (confirmar && confirmar.parentNode) { confirmar.parentNode.removeChild(confirmar); }
        confirmar = null;
      }, function (e) {
        estado.textContent = (e && e.message) || 'No se pudo preparar.';
        boton.disabled = false;
        if (e && (e.code === 'nombre_distinto' || e.code === 'nombre_no_permitido') && e.esperado && !confirmar) {
          // el paquete trae otro nombre: la sesion no se renombra; se ofrece pedirlo de nuevo con el nombre vigente
          confirmar = h(d, 'button', { texto: 'Pedir los archivos con el nombre ' + e.esperado, cls: 'btn btn-secondary' });
          confirmar.addEventListener('click', function () {
            var f = (opts && opts.onPedirNombre) || (panelActivo && function () { return panelActivo.pedirArchivosConNombre(); });
            if (f) { f(e.esperado, e.propuesto); }
          });
          if (boton.parentNode) { boton.parentNode.appendChild(confirmar); }
        } else if (confirmar) {
          confirmar.disabled = false;
        }
      });
    }
    boton.addEventListener('click', function () { preparar(); });
    return h(d, 'div', { cls: 'neven-creador-tarjeta' }, [
      h(d, 'div', { cls: 'neven-creador-titulo', texto: 'Función propuesta por el agente: ' + paquete.proc }),
      h(d, 'div', { texto: 'Motor: ' + paquete.motor }),
      paquete.descripcion ? h(d, 'div', { texto: paquete.descripcion }) : null,
      h(d, 'ul', {}, paquete.archivos.map(function (a) {
        return h(d, 'li', { texto: a.nombre + ' (' + a.contenido.length + ' caracteres)' });
      })),
      h(d, 'div', { cls: 'neven-creador-aviso',
        texto: 'El agente solo propone. No se guarda ni se ejecuta nada hasta que usted pulse el botón.' }),
      boton, estado
    ]);
  }

  /** Convierte los bloques neven-funcion-paquete ya pintados en <code> en tarjetas. */
  function hidratarBloques(raiz, opts) {
    if (!raiz || typeof raiz.querySelectorAll !== 'function') { return 0; }
    var d = doc(opts);
    var n = 0;
    var codigos = raiz.querySelectorAll('code.' + CLASE_BLOQUE);
    for (var i = 0; i < codigos.length; i++) {
      var code = codigos[i];
      var paquete = leerPaquete(code.textContent);
      if (!paquete) { continue; }              // bloque inerte: se queda como codigo
      var pre = code.parentNode;
      if (!pre || !pre.parentNode) { continue; }
      pre.parentNode.replaceChild(tarjeta(d, paquete, opts), pre);
      n++;
    }
    return n;
  }

  // ---------------------------------------------------------------- panel

  function crearPanel(contenedor, api, opts) {
    opts = opts || {};
    var d = doc(opts);
    var S = { fase: 'inicio', info: null, trabajando: null, estado: null, error: '', salida: {}, vistos: null, paquete: null,
              ocupado: false, modal: null, aviso: '', nota: '', revision: false, nombreRechazado: null,
              confirmaVolver: null, borradorNuevo: '' };
    var self = {};

    function maxIter() { return (S.estado && S.estado.max_iteraciones) || (S.info && S.info.max_iteraciones) || 3; }
    function maxReescrituras() { return (S.estado && S.estado.max_reescrituras) || (S.info && S.info.max_reescrituras) || 3; }
    function hayPaquete() { return !!(S.estado && S.estado.archivos && Object.keys(S.estado.archivos).length > 0); }
    /** Lo que el panel recuerda de un diseno que ya no vale (se llama tras renombrar o volver). */
    function olvidarDiseno(destino) {
      S.vistos = null; S.informe = null; S.preview = null; S.rechazo = null; S.modal = null; S.revision = false;
      S.nombreRechazado = null; S.confirmaVolver = null; S.conversion = null; delete S.salida.prueba; delete S.salida.verificacion;
      if (destino === 'nombre') { S.libre = false; delete S.salida.nombre; }
      if (destino === 'nombre' || destino === 'librerias') { S.evaluado = false; delete S.salida.entorno; }
    }

    function plazoMs(accion) { return opts.timeoutMs || PLAZOS_MS[accion] || PLAZO_DEFECTO_MS; }
    /**
     * Llama al servidor con un plazo: si no responde, aborta el fetch, libera el panel (S.ocupado)
     * y muestra por que. Antes una peticion colgada dejaba todos los botones deshabilitados para siempre.
     */
    function llamar(accion, cuerpo) {
      var ms = plazoMs(accion);
      S.error = ''; S.ocupado = true; S.trabajando = { accion: accion, segundos: Math.round(ms / 1000) }; render();
      cuerpo = cuerpo || {};
      if (S.estado) { cuerpo.sesion = S.estado.sesion; }
      var ctl = typeof root.AbortController === 'function' ? new root.AbortController() : null;
      var timer = null;
      var vencido = new Promise(function (ok, rechazar) {
        if (typeof root.setTimeout !== 'function') { return; }
        timer = root.setTimeout(function () {
          if (ctl) { try { ctl.abort(); } catch (x) { /* ya terminado */ } }
          var e = new Error('El servidor tard\u00f3 m\u00e1s de ' + Math.round(ms / 1000) + ' s en responder (' + accion +
            '). Se liber\u00f3 el panel; el servidor puede seguir trabajando. Compruebe el resultado y reintente.');
          e.code = 'tiempo_agotado';
          rechazar(e);
        }, ms);
      });
      var llamada;
      try { llamada = Promise.resolve(api.post(accion, cuerpo, ctl ? { signal: ctl.signal } : undefined)); }
      catch (x) { llamada = Promise.reject(x); }
      function soltar() {
        if (timer !== null && typeof root.clearTimeout === 'function') { root.clearTimeout(timer); }
        S.ocupado = false; S.trabajando = null;
      }
      return Promise.race([llamada, vencido]).then(function (r) {
        soltar();
        if (r && r.estado) { S.estado = r.estado; if (opts.alCambiar) { opts.alCambiar(S.estado); } }
        render();
        return r;
      }, function (e) {
        soltar();
        S.error = (e && e.message) || 'Error.';
        render();
        throw e;
      });
    }
    function seguro(p) { return p.then(null, function () { return null; }); }

    function agregar(c, x) { if (x) { c.appendChild(x); } }
    function aviso(t) { return h(d, 'div', { cls: 'neven-creador-aviso', texto: t }); }
    function salida(titulo, o) {
      if (!o) { return null; }
      return h(d, 'div', { cls: 'neven-creador-salida' }, [
        h(d, 'div', { texto: titulo + ' (código de salida ' + o.rc + (o.agotado ? ', tiempo agotado' : '') + ')' }),
        h(d, 'pre', { texto: o.salida || '' })
      ]);
    }
    function verCodigo(r) {
      return h(d, 'div', { cls: 'neven-creador-archivos' }, (r.archivos || []).map(function (a) {
        return h(d, 'div', {}, [
          h(d, 'div', { texto: a.nombre + ' · ' + a.bytes + ' bytes · sha256 ' + a.sha256 }),
          h(d, 'pre', { texto: a.contenido })
        ]);
      }));
    }
    /** Mensaje visible: toast de Studio si existe y siempre una linea dentro del panel. */
    function avisar(t) {
      S.nota = t;
      var f = opts.avisar || root.showToast;
      if (typeof f === 'function') { try { f(t); } catch (e) { /* el panel ya muestra la nota */ } }
      render();
    }
    /**
     * Con "motivo", un boton que no puede actuar sigue pulsable y explica por que (sin botones
     * muertos). Sin "motivo" se deshabilita. Mientras hay una peticion en curso se deshabilita.
     */
    function boton(texto, fn, deshabilitado, motivo) {
      var inactivo = !!deshabilitado && !!motivo && !S.ocupado;
      var el = h(d, 'button', { texto: texto, cls: 'btn btn-secondary' + (inactivo ? ' neven-creador-inactivo' : ''),
        disabled: (!!deshabilitado && !motivo) || S.ocupado,
        click: inactivo ? function () { avisar(motivo); } : fn });
      if (inactivo) { el.setAttribute('aria-disabled', 'true'); }
      return el;
    }
    function pedirAlAgente(texto) {
      if (!opts.enviarAlChat) { avisar('El chat de Data IA no está disponible para enviar la petición.'); return; }
      opts.enviarAlChat(texto);
      avisar('Petición enviada al agente. Su respuesta aparece en el chat, debajo de este panel.');
    }
    function prepararDeRespuesta() {
      var txt = opts.ultimaRespuesta ? opts.ultimaRespuesta() : '';
      var p = extraerPaquete(txt);
      if (!p) {
        avisar(diagnosticarRespuesta(txt, opts.ultimoMotivo ? opts.ultimoMotivo() : '').mensaje + ' Pulse «Pedir los archivos al agente».');
        return;
      }
      seguro(self.cargarPaquete(p).then(function (r) { avisar((r && r.mensaje) || 'Archivos preparados.'); },
        function (e) { avisar((e && e.message) || 'No se pudo preparar.'); }));
    }
    /** El nombre de la sesion manda: un paquete con otro nombre se rechaza y se ofrece pedirlo de nuevo con el nombre vigente. */
    function textoPedirConNombre(nombre, recibido) {
      return 'Entrega de nuevo los tres archivos con el nombre «' + nombre + '»: el campo proc del bloque y los nombres de archivo ' +
        'deben usar exactamente ' + nombre + (recibido && recibido !== nombre ? ' (el paquete anterior traía ' + recibido + ', que no vale)' : '') +
        '. La sesión no cambia de nombre. Aplica todos los cambios que acordamos después de la versión anterior; no copies el paquete viejo.';
    }
    function avisoNombre() {
      var r = S.nombreRechazado;
      if (!r || !S.estado || !S.estado.proc) { return null; }
      return h(d, 'div', { cls: 'neven-creador-aviso neven-creador-nombre-rechazado' }, [
        h(d, 'div', { texto: 'El paquete del agente trae el nombre ' + (r.propuesto || '(otro)') + ' y esta sesión se llama ' + S.estado.proc +
          '. El nombre de la sesión no se cambia por lo que traiga el paquete; no se preparó nada.' }),
        boton('Pedir los archivos con el nombre ' + S.estado.proc, function () {
          pedirAlAgente(textoPedirConNombre(S.estado.proc, r.propuesto));
        }),
        boton('Descartar el aviso', function () { S.nombreRechazado = null; render(); })
      ]);
    }
    /** El agente devolvio byte a byte los archivos ya preparados: el servidor no cambio nada ni gasto una correccion. */
    function avisoIdentico() {
      if (!S.estado || !S.estado.stage_identico) { return null; }
      return h(d, 'div', { cls: 'neven-creador-aviso neven-creador-identico' }, [
        h(d, 'div', { texto: 'El agente devolvió los mismos archivos que ya estaban preparados (' + S.estado.proc +
          '): no cambió nada y no se gastó una corrección. Pídale que aplique los cambios acordados.' }),
        boton('Pedir que aplique los cambios', function () {
          pedirAlAgente('Los archivos que devolviste son idénticos a los ya preparados (' + S.estado.proc + '): no aplicaste ningún cambio. ' +
            'Entrega los tres archivos completos con el nombre ' + S.estado.proc + ' y con todos los cambios que acordamos.');
        })
      ]);
    }
    var MAX_FALLA = 1500;
    function textoFalla(f) {
      var s = String(f.salida || '');
      if (s.length > MAX_FALLA) { s = s.slice(0, MAX_FALLA) + '\n[...recortado...]'; }
      return (f.paso === 'prueba' ? 'La prueba de referencia' : 'El verificador') + ' falló (código de salida ' + f.rc + ') con esta salida:\n' + s +
        '\nCorrige la causa y entrega los tres archivos completos con el nombre ' + (S.estado && S.estado.proc) + '.';
    }
    /** Salida de la ultima prueba o verificacion fallida, aunque el paquete se haya vuelto a preparar o renombrado. */
    function bloqueFalla() {
      var f = S.estado && S.estado.ultima_falla;
      if (!f) { return null; }
      var vigente = S.estado.salidas && S.estado.salidas[f.paso];
      if (vigente && vigente.rc === f.rc) { return null; }    // ya se ve en su propio bloque de salida
      return h(d, 'div', { cls: 'neven-creador-salida neven-creador-falla' }, [
        h(d, 'div', { texto: (f.paso === 'prueba' ? 'Última prueba de referencia fallida' : 'Último verificador fallido') +
          ' (código de salida ' + f.rc + (f.proc ? ', paquete ' + f.proc : '') + ')' }),
        h(d, 'pre', { texto: f.salida || '' }),
        boton('Pedir corrección con esta salida', function () { pedirAlAgente(textoFalla(f)); })
      ]);
    }
    function huerfanas() { return (S.estado && S.estado.huerfanas) || []; }
    /** Texto para el usuario cuando el servidor no pudo borrar la carpeta de preparación anterior. */
    function textoHuerfanas(lista) {
      return 'No se pudo borrar la carpeta de preparación anterior: ' + lista.join('; ') +
        '. Ciérrela si está abierta en otro programa o revise si guarda archivos suyos, y pulse «Quitar carpetas sobrantes». No está en la carpeta functions.';
    }
    /** Renombrar o volver atras: el servidor libera el nombre viejo y reemplaza los archivos de esta sesión. */
    function rehacer(accion, cuerpo, destino, mensaje) {
      return seguro(llamar(accion, cuerpo).then(function (r) {
        if (!r) { return; }
        olvidarDiseno(destino);
        var sobran = huerfanas();
        avisar(mensaje + (sobran.length ? ' ' + textoHuerfanas(sobran) : ''));
      }));
    }
    /** Volver a Nombre, Librerías o Firma con paquete preparado gasta una reescritura: se pide confirmar antes. */
    function pedirVolver(accion, cuerpo, destino, mensaje) {
      if (!hayPaquete()) { rehacer(accion, cuerpo, destino, mensaje); return; }
      S.confirmaVolver = { accion: accion, cuerpo: cuerpo, destino: destino, mensaje: mensaje };
      S.nota = ''; render();
    }
    function confirmacionVolver() {
      var v = S.confirmaVolver;
      if (!v || !S.estado) { return null; }
      var quedan = maxReescrituras() - (S.estado.reescrituras || 0);
      return h(d, 'div', { cls: 'neven-creador-aviso neven-creador-confirma-volver' }, [
        h(d, 'div', { texto: 'Volver descarta los archivos preparados y consume 1 reescritura: quedan ' + quedan + ' de ' +
          maxReescrituras() + ' y después de esta quedarán ' + Math.max(quedan - 1, 0) + '. Si no quiere cambiar nada, cancele.' }),
        boton('Confirmar y volver', function () {
          var x = S.confirmaVolver; S.confirmaVolver = null;
          rehacer(x.accion, x.cuerpo, x.destino, x.mensaje);
        }),
        boton('Cancelar', function () { S.confirmaVolver = null; render(); })
      ]);
    }
    function avisoHuerfanas() {
      var sobran = huerfanas();
      if (!sobran.length) { return null; }
      return h(d, 'div', { cls: 'neven-creador-aviso neven-creador-huerfanas' }, [
        h(d, 'div', { texto: textoHuerfanas(sobran) }),
        boton('Quitar carpetas sobrantes', function () {
          seguro(llamar('limpiar', {}).then(function (r) {
            if (!r) { return; }
            var quedan = huerfanas();
            avisar(quedan.length ? 'Siguen sin poder borrarse: ' + quedan.join('; ') : 'Carpetas sobrantes quitadas.');
          }));
        })
      ]);
    }
    function revision() {
      var e = S.estado;
      var cuesta = hayPaquete();
      var agotado = cuesta && (e.reescrituras || 0) >= maxReescrituras();
      var cont = h(d, 'div', { cls: 'neven-creador-revision' });
      cont.appendChild(h(d, 'div', { cls: 'neven-creador-contador',
        texto: 'Reescrituras: ' + (e.reescrituras || 0) + ' de ' + maxReescrituras() }));
      if (!S.revision) {
        cont.appendChild(boton('Cambiar nombre o librería', function () { S.revision = true; render(); }, agotado,
          'Se alcanzó el tope de ' + maxReescrituras() + ' reescrituras. Cancele y empiece de nuevo.'));
        return cont;
      }
      cont.appendChild(aviso('Los archivos preparados de esta sesión se reemplazan; nada se escribe en la carpeta functions hasta el último paso.' +
        (cuesta ? ' Esto cuenta como una reescritura y reinicia las correcciones.' : '')));
      var nuevo = h(d, 'input', { type: 'text', placeholder: 'NuevoNombre', value: S.borradorNuevo || '' });
      nuevo.addEventListener('input', function () { S.borradorNuevo = nuevo.value; });
      cont.appendChild(nuevo);
      cont.appendChild(boton('Renombrar', function () {
        var n = (nuevo.value || '').trim();
        if (!PROC_RE.test(n)) { avisar('El nombre debe empezar con mayúscula y llevar solo letras y números (máximo 40).'); return; }
        if (n === e.proc) { avisar('Ese ya es el nombre actual (' + e.proc + ').'); return; }
        rehacer('renombrar', { proc: n }, 'archivos', 'Nombre cambiado a ' + n + ' (se liberó ' + e.proc +
          '). Pida al agente los archivos con el nombre nuevo y pulse «Preparar archivos».');
      }));
      cont.appendChild(boton('Volver a Librerías', function () {
        pedirVolver('volver', { a: 'librerias' }, 'librerias', 'Volvió al paso Librerías: evalúe la librería nueva y apruebe de nuevo.');
      }));
      cont.appendChild(boton('Volver a Firma y motor', function () {
        pedirVolver('volver', { a: 'firma' }, 'firma', 'Volvió al paso Firma y motor.');
      }));
      cont.appendChild(boton('Volver al Nombre', function () {
        pedirVolver('volver', { a: 'nombre' }, 'nombre', 'Volvió al paso Nombre: el nombre anterior quedó libre.');
      }));
      cont.appendChild(boton('Cancelar', function () { S.revision = false; render(); }));
      return cont;
    }
    /** Huella del contenido de un paquete: sirve para saber si el autor pulso Preparar sobre lo mismo. */
    var huellas = typeof WeakMap === 'function' ? new WeakMap() : null;
    function huella(p) {
      if (huellas && p && typeof p === 'object' && huellas.has(p)) { return huellas.get(p); }
      var h = JSON.stringify((p && p.archivos || []).map(function (a) { return [a.nombre, a.contenido]; }));
      if (huellas && p && typeof p === 'object') { huellas.set(p, h); }
      return h;
    }
    function pedirConversion() {
      var p = S.rechazo && S.rechazo.paquete;
      if (!p) { avisar('No hay un paquete rechazado que convertir. Pulse «Preparar archivos» primero.'); return; }
      seguro(llamar('convertir/preview', { archivos: p.archivos }).then(function (r) {
        S.conversion = { diff: r.diff || [], token: r.token, lineas: r.lineas, archivos: r.archivos || [] };
        avisar('Vista previa de la conversión a ASCII: ' + S.conversion.lineas + ' línea(s) cambian en ' +
          S.conversion.archivos.join(', ') + '. Revise y apruebe; hasta entonces no se escribió nada.');
      }, function (e) { S.conversion = null; avisar((e && e.message) || 'No se pudo convertir.'); }));
    }
    function aprobarConversion() {
      var c = S.conversion;
      if (!c) { return; }
      seguro(llamar('convertir/aprobar', { token: c.token }).then(function () {
        S.conversion = null; S.rechazo = null; S.vistos = null; S.revision = false;
        avisar('Archivos preparados con la conversión a ASCII aprobada. Pulse «Ver el código completo» para revisarlos y aprobar.');
      }, function (e) { S.conversion = null; avisar((e && e.message) || 'No se pudo preparar la conversión.'); }));
    }
    function vistaConversion() {
      var c = S.conversion;
      if (!c) { return null; }
      var porArchivo = {};
      // Una conversion grande no se pinta entera: el panel se congelaba con miles de nodos. Aprobar aplica todo.
      var visibles = c.diff.length > MAX_LINEAS_VISTA ? c.diff.slice(0, MAX_LINEAS_VISTA) : c.diff;
      visibles.forEach(function (x) { (porArchivo[x.archivo] = porArchivo[x.archivo] || []).push(x); });
      var recorte = visibles.length < c.diff.length
        ? h(d, 'div', { cls: 'neven-creador-aviso', texto: 'Mostrando las primeras ' + visibles.length + ' de ' + c.diff.length +
            ' l\u00edneas que cambian (' + (c.diff.length - visibles.length) + ' m\u00e1s no se muestran). Al aprobar se aplican todas.' })
        : null;
      var hijos = [h(d, 'div', { texto: 'Cambios propuestos (' + c.lineas + ' línea(s)). Nada se escribió todavía.' })];
      if (recorte) { hijos.push(recorte); }
      Object.keys(porArchivo).forEach(function (n) {
        hijos.push(h(d, 'div', { cls: 'neven-creador-titulo', texto: n }));
        porArchivo[n].forEach(function (x) {
          hijos.push(h(d, 'div', { cls: 'neven-creador-diff' }, [
            h(d, 'div', { texto: 'línea ' + x.linea }),
            h(d, 'pre', { cls: 'neven-creador-diff-antes', texto: '- ' + x.antes }),
            h(d, 'pre', { cls: 'neven-creador-diff-despues', texto: '+ ' + x.despues })
          ]));
        });
      });
      hijos.push(boton('Aprobar la conversión y preparar archivos', aprobarConversion));
      hijos.push(boton('Descartar la conversión', function () { S.conversion = null; render(); }));
      return h(d, 'div', { cls: 'neven-creador-aviso neven-creador-conversion' }, hijos);
    }
    /** Convertir a ASCII solo se ofrece cuando el servidor rechazo por r_no_ascii. */
    function bloqueConversion() {
      var r = S.rechazo;
      if (!r || r.codigo !== 'r_no_ascii' || !r.paquete) { return null; }
      var cont = h(d, 'div', { cls: 'neven-creador-bloque-conversion' });
      cont.appendChild(boton('Convertir a ASCII', pedirConversion, (S.estado.iteracion || 0) >= maxIter(),
        'Se alcanzó el tope de ' + maxIter() + ' correcciones. Use «Cambiar nombre o librería» o cancele y empiece de nuevo.'));
      agregar(cont, vistaConversion());
      return cont;
    }
    /** Bloque comun de los pasos archivos (con archivos), prueba, verificacion e instalacion. */
    function bloqueRevision() {
      var cont = h(d, 'div', { cls: 'neven-creador-bloque-revision' });
      if (S.rechazo && S.estado && S.estado.paso !== 'archivos') {
        cont.appendChild(h(d, 'div', { cls: 'neven-creador-error neven-creador-rechazo', texto: S.rechazo.mensaje }));
        agregar(cont, bloqueConversion());
      }
      cont.appendChild(boton('Preparar archivos de la última respuesta del agente', prepararDeRespuesta));
      cont.appendChild(revision());
      return cont;
    }
    function aprobar(paso, extra) {
      return boton('Aprobar este paso', function () { seguro(llamar('aprobar', Object.assign({ paso: paso }, extra || {}))); });
    }

    // ---- acciones por paso
    function accionesPaso(paso) {
      var e = S.estado;
      var cont = h(d, 'div', { cls: 'neven-creador-acciones' });
      var ap = function (p, extra) { return aprobar(p, extra); };
      if (paso === 'pedido') {
        var ta = h(d, 'textarea', { rows: 3, placeholder: 'Describa en español qué quiere calcular', value: S.borradorPedido || '' });
        ta.addEventListener('input', function () { S.borradorPedido = ta.value; });
        cont.appendChild(ta);
        cont.appendChild(boton('Aprobar el pedido', function () {
          seguro(llamar('aprobar', { paso: 'pedido', texto: ta.value }));
        }));
        cont.appendChild(aviso('Converse con el agente en el chat de Data IA; él le propondrá los pasos.'));
      } else if (paso === 'nombre') {
        var inp = h(d, 'input', { type: 'text', placeholder: 'NombreFuncion', value: S.borradorProc || '' });
        inp.addEventListener('input', function () { S.borradorProc = inp.value; });
        cont.appendChild(inp);
        cont.appendChild(boton('Comprobar nombre', function () { seguro(llamar('nombre', { proc: inp.value }).then(function (r) { S.salida.nombre = r && r.resultado; S.libre = r && r.libre; render(); })); }));
        agregar(cont, salida('Comprobación del nombre', S.salida.nombre));
        cont.appendChild(boton('Aprobar este paso', function () { seguro(llamar('aprobar', { paso: 'nombre' })); }, !S.libre));
      } else if (paso === 'librerias') {
        var pq = h(d, 'input', { type: 'text', placeholder: 'R:MASS,car J:DataFrames P:numpy', value: S.borradorPaq || '' });
        pq.addEventListener('input', function () { S.borradorPaq = pq.value; });
        cont.appendChild(pq);
        cont.appendChild(boton('Evaluar librerías', function () {
          var lista = pq.value.split(/\s+/).filter(function (x) { return x; });
          seguro(llamar('entorno', { paquetes: lista }).then(function (r) { S.salida.entorno = r && r.resultado; S.evaluado = true; render(); }));
        }));
        agregar(cont, salida('Entorno', S.salida.entorno));
        cont.appendChild(boton('Aprobar este paso', function () { seguro(llamar('aprobar', { paso: 'librerias' })); }, !S.evaluado));
        cont.appendChild(aviso('NEVEN no instala paquetes: si falta alguno, el agente le dirá cómo instalarlo usted mismo.'));
      } else if (paso === 'firma') {
        var sel = h(d, 'select', {});
        MOTORES.forEach(function (m) { var o = h(d, 'option', { texto: m, value: m }); sel.appendChild(o); });
        sel.value = S.borradorMotor || 'R';
        var fi = h(d, 'textarea', { rows: 2, placeholder: 'Entradas, parámetros y salidas', value: S.borradorFirma || '' });
        fi.addEventListener('input', function () { S.borradorFirma = fi.value; });
        sel.addEventListener('change', function () { S.borradorMotor = sel.value; });
        cont.appendChild(sel); cont.appendChild(fi);
        cont.appendChild(boton('Aprobar firma y motor', function () {
          seguro(llamar('aprobar', { paso: 'firma', motor: sel.value, firma: fi.value }));
        }));
      } else if (paso === 'archivos') {
        cont.appendChild(h(d, 'div', { cls: 'neven-creador-contador', texto: 'Correcciones: ' + e.iteracion + ' de ' + maxIter() }));
        var hayArchivos = !!e.archivos && Object.keys(e.archivos).length > 0;
        cont.appendChild(aviso(hayArchivos
          ? 'Archivos preparados. Revise el código completo y apruebe.'
          : 'Todavía no hay archivos preparados. Cuando el agente los proponga, pulse «Preparar archivos» en su tarjeta del chat, o use los botones de abajo.'));
        if (!hayArchivos) {
          cont.appendChild(boton('Pedir los archivos al agente', function () {
            pedirAlAgente(PEDIR_ARCHIVOS);
          }));
        }
        cont.appendChild(boton('Ver el código completo', function () {
          seguro(llamar('archivos', {}).then(function (r) { S.vistos = r; render(); }));
        }, !hayArchivos, 'Todavía no hay archivos preparados: pídaselos al agente y pulse «Preparar archivos».'));
        if (S.vistos) { cont.appendChild(verCodigo(S.vistos)); }
        cont.appendChild(boton('Aprobar los archivos', function () { seguro(llamar('aprobar', { paso: 'archivos' })); }, !S.vistos,
          hayArchivos ? 'Primero revise el código completo con «Ver el código completo».'
                      : 'Todavía no hay archivos preparados: no hay nada que aprobar.'));
        if (S.rechazo) {
          cont.appendChild(h(d, 'div', { cls: 'neven-creador-error neven-creador-rechazo' }, [
            h(d, 'div', { texto: 'El servidor no guardó los archivos propuestos, por eso no hay nada que ver.' }),
            S.rechazo.nota ? h(d, 'div', { cls: 'neven-creador-aviso', texto: S.rechazo.nota }) : null,
            h(d, 'div', { texto: S.rechazo.mensaje })
          ]));
          agregar(cont, bloqueConversion());
          cont.appendChild(boton('Pedir corrección al agente', function () {
            pedirAlAgente(textoCorreccionRechazo(S.rechazo));
          }, e.iteracion >= maxIter(), 'Se alcanzó el tope de ' + maxIter() + ' correcciones. Use «Cambiar nombre o librería» o cancele y empiece de nuevo.'));
        }
        agregar(cont, bloqueFalla());
        cont.appendChild(correccion());
        cont.appendChild(bloqueRevision());
      } else if (paso === 'prueba') {
        cont.appendChild(boton('Ejecutar prueba…', function () { abrirModalPrueba(); }));
        agregar(cont, salida('Prueba de referencia', e.salidas && e.salidas.prueba));
        agregar(cont, bloqueFalla());
        cont.appendChild(ap('prueba'));
        cont.appendChild(correccion());
        cont.appendChild(bloqueRevision());
      } else if (paso === 'verificacion') {
        cont.appendChild(boton('Ejecutar verificador', function () {
          seguro(llamar('verify', {}).then(function (r) { S.informe = r && r.informe; render(); }));
        }));
        agregar(cont, salida('Verificador', e.salidas && e.salidas.verificacion));
        agregar(cont, bloqueFalla());
        cont.appendChild(ap('verificacion'));
        cont.appendChild(correccion());
        cont.appendChild(bloqueRevision());
      } else if (paso === 'instalacion') {
        cont.appendChild(aviso('Los archivos verificados están en: ' + (e.carpeta || '') + '. Instalar copia solo dos archivos a la carpeta functions de NEVEN, con su confirmación, un respaldo y Excel cerrado.'));
        if (S.instalado) {
          cont.appendChild(resultadoInstalacion());
        } else {
          cont.appendChild(boton('Preparar instalación', function () {
            seguro(llamar('install/preview', {}).then(function (r) { S.preview = r; S.nombreTecleado = ''; render(); }));
          }));
          if (S.preview) { cont.appendChild(modalInstalacion()); }
          cont.appendChild(bloqueRevision());
        }
      }
      return cont;
    }

    function textoCorreccionRechazo(r) {
      return 'El servidor rechazó los archivos que propusiste y no guardó nada. Motivo exacto: ' + r.mensaje +
        ' Corrige solo eso y entrega de nuevo los tres archivos completos en un único bloque neven-funcion-paquete.';
    }
    function correccion() {
      var e = S.estado;
      var tope = e.iteracion >= maxIter();
      var f = e.ultima_falla;
      // con una prueba o verificacion fallida la correccion llega prellenada con su salida
      var nota = h(d, 'textarea', { rows: 2, placeholder: 'Qué quiere corregir (opcional)', value: f ? textoFalla(f) : '' });
      return h(d, 'div', { cls: 'neven-creador-correccion' }, [
        tope ? aviso(maxReescrituras() - (e.reescrituras || 0) > 0
          ? 'Se alcanzó el tope de ' + maxIter() + ' correcciones de este diseño. Use «Cambiar nombre o librería» para reescribir (quedan ' +
            (maxReescrituras() - (e.reescrituras || 0)) + ' reescrituras).'
          : 'Se alcanzó el tope de correcciones y de reescrituras. Cancele y empiece de nuevo.') : null,
        nota,
        boton('Pedir corrección al agente', function () {
          pedirAlAgente('Necesito una corrección de la función. ' + (nota.value || '') +
            ' Revisa las salidas del servidor y propón los tres archivos corregidos en un bloque neven-funcion-paquete.');
        }, tope)
      ]);
    }

    function modalInstalacion() {
      var p = S.preview;
      var abierto = !!p.excel_abierto;
      var lista = h(d, 'ul', {}, p.archivos.map(function (a) {
        return h(d, 'li', {}, [
          h(d, 'div', { texto: a.destino }),
          h(d, 'div', { texto: a.bytes + ' bytes · sha256 ' + a.sha256 })
        ]);
      }));
      var campo = h(d, 'input', { type: 'text', placeholder: 'Escriba el nombre: ' + p.proc, value: '' });
      var instalar = h(d, 'button', { texto: 'Instalar', cls: 'btn btn-primary', disabled: true });
      function evaluar() {
        var ok = !abierto && p.puede_instalar === true && !!p.nonce && campo.value === p.proc && !S.ocupado;
        instalar.disabled = !ok;
      }
      campo.addEventListener('input', evaluar);
      instalar.addEventListener('click', function () {
        if (instalar.disabled) { return; }
        var nonce = p.nonce;
        S.preview = null;
        seguro(llamar('install', { nonce: nonce, proc_escrito: campo.value }).then(function (r) {
          if (r) { S.instalado = r; }
          render();
        }));
      });
      evaluar();
      return h(d, 'div', { cls: 'neven-creador-modal' }, [
        h(d, 'div', { cls: 'neven-creador-titulo', texto: 'Confirmar la instalación de ' + p.proc }),
        h(d, 'div', { texto: 'Se copiarán exactamente estos archivos a la carpeta functions (en este orden):' }),
        lista,
        salida('Verificador', p.verificador),
        salida('Prueba de referencia', p.prueba),
        p.ya_existe && p.ya_existe.length ? h(d, 'div', { cls: 'neven-creador-error', texto: 'Ya existe en functions: ' + p.ya_existe.join(', ') + '. No se reemplaza nada: elija otro nombre.' }) : null,
        abierto ? h(d, 'div', { cls: 'neven-creador-error', texto: 'Excel está abierto: ciérrelo y pulse «Volver a comprobar».' }) : null,
        aviso(p.aviso_no_reemplaza || 'No se reemplaza nada.'),
        aviso(p.aviso_reinicio),
        h(d, 'div', { texto: 'Se guarda un respaldo en: ' + (p.carpeta_respaldo || '') }),
        campo,
        instalar,
        boton('Volver a comprobar', function () {
          seguro(llamar('install/preview', {}).then(function (r) { S.preview = r; render(); }));
        }),
        boton('Cancelar', function () { S.preview = null; render(); })
      ]);
    }

    function resultadoInstalacion() {
      var r = S.instalado;
      var hijos = [
        h(d, 'div', { cls: 'neven-creador-titulo', texto: 'Función instalada: ' + r.proc }),
        h(d, 'div', { texto: 'Identificador de la instalación: ' + r.id_instalacion }),
        h(d, 'div', { texto: 'Respaldo: ' + r.respaldo }),
        h(d, 'ul', {}, (r.archivos || []).map(function (a) { return h(d, 'li', { texto: a.destino }); })),
        h(d, 'div', { cls: 'neven-creador-aviso', texto: r.aviso_reinicio || '' }),
        h(d, 'div', { texto: 'Fórmula de prueba: ' + ((r.formulas_de_prueba || [])[0] || '') })
      ];
      if (S.revertido) {
        hijos.push(h(d, 'div', { cls: 'neven-creador-aviso', texto: 'Instalación revertida. Cierre Excel y vuelva a abrirlo.' }));
      } else if (S.confirmaRollback) {
        hijos.push(aviso('Se borrarán solo estos dos archivos de functions, si no cambiaron desde que se instalaron. Excel debe estar cerrado.'));
        hijos.push(boton('Confirmar deshacer', function () {
          S.confirmaRollback = false;
          seguro(llamar('rollback', { id_instalacion: r.id_instalacion, confirmo_rollback: true }).then(function (x) {
            if (x) { S.revertido = true; }
            render();
          }));
        }));
        hijos.push(boton('Cancelar', function () { S.confirmaRollback = false; render(); }));
      } else {
        hijos.push(boton('Deshacer (rollback)', function () { S.confirmaRollback = true; render(); }));
      }
      return h(d, 'div', { cls: 'neven-creador-modal' }, hijos);
    }

    function abrirModalPrueba() {
      seguro(llamar('archivos', {}).then(function (r) {
        S.vistos = r;
        S.modal = { archivos: r.archivos };
        render();
      }));
    }

    function modal() {
      var mapa = {};
      S.modal.archivos.forEach(function (a) { mapa[a.nombre] = a.sha256; });
      return h(d, 'div', { cls: 'neven-creador-modal' }, [
        h(d, 'div', { cls: 'neven-creador-titulo', texto: 'Confirmar la prueba' }),
        aviso('Se ejecutará este código completo en su equipo, con tiempo límite, en una carpeta temporal. Revíselo antes de continuar.'),
        verCodigo({ archivos: S.modal.archivos }),
        boton('Ejecutar prueba', function () {
          S.modal = null;
          seguro(llamar('test', { confirmo_codigo: true, sha256: mapa }));
        }),
        boton('Cancelar', function () { S.modal = null; render(); })
      ]);
    }

    // ---- render
    function detalleEspera() {
      return S.trabajando ? ' (' + S.trabajando.accion + '; si no responde en ' + S.trabajando.segundos + ' s se libera el panel)' : '';
    }
    function render() {
      vaciar(contenedor);
      var raiz = h(d, 'div', { cls: 'neven-creador' });
      raiz.appendChild(h(d, 'div', { cls: 'neven-creador-titulo', texto: 'Crear función NEVEN' }));
      if (S.error) { raiz.appendChild(h(d, 'div', { cls: 'neven-creador-error', texto: S.error })); }
      if (S.ocupado) { raiz.appendChild(h(d, 'div', { cls: 'neven-creador-aviso', texto: 'Esperando la respuesta del servidor' + detalleEspera() + '…' })); }
      if (S.nota) { raiz.appendChild(h(d, 'div', { cls: 'neven-creador-aviso', texto: S.nota })); }
      if (S.fase === 'activo') {
        agregar(raiz, avisoNombre()); agregar(raiz, avisoIdentico()); agregar(raiz, confirmacionVolver()); agregar(raiz, avisoHuerfanas());
      }
      if (S.fase === 'inicio') {
        raiz.appendChild(aviso('El agente nunca decide ni instala por su cuenta: usted aprueba cada paso con un clic.'));
        raiz.appendChild(boton('Crear función NEVEN', function () { self.comenzar(); }));
      } else if (S.fase === 'aviso_nube') {
        raiz.appendChild(h(d, 'div', { cls: 'neven-creador-aviso', texto: S.aviso }));
        raiz.appendChild(boton('Acepto', function () { self.iniciar(true); }));
        raiz.appendChild(boton('Cancelar', function () { S.fase = 'inicio'; render(); }));
      } else if (S.fase === 'activo' && S.estado) {
        var lista = h(d, 'ol', { cls: 'neven-creador-pasos' });
        (S.estado.pasos || []).forEach(function (p) {
          var aprobado = S.estado.aprobados.indexOf(p) >= 0;
          var actual = S.estado.paso === p;
          var li = h(d, 'li', { cls: actual ? 'actual' : (aprobado ? 'aprobado' : 'pendiente'),
            texto: (ETIQUETAS[p] || p) + (aprobado ? ' ✓' : (actual ? ' ← paso actual' : '')) });
          if (actual) { li.appendChild(accionesPaso(p)); }
          lista.appendChild(li);
        });
        raiz.appendChild(lista);
        if (S.modal) { raiz.appendChild(modal()); }
        // Siempre activo, aunque haya una peticion en curso o el servidor no responda.
        raiz.appendChild(h(d, 'button', { texto: 'Cancelar y borrar la sesión', cls: 'btn btn-secondary',
          click: function () { seguro(self.cancelar()); } }));
      }
      contenedor.appendChild(raiz);
    }

    // ---- API publica del panel
    self.comenzar = function () {
      return Promise.resolve(api.info()).then(function (info) {
        S.info = info;
        if (info && info.nube) { S.fase = 'aviso_nube'; S.aviso = info.aviso_nube || ''; render(); return null; }
        return self.iniciar(false);
      }, function (e) { S.error = (e && e.message) || 'Error.'; render(); });
    };
    self.iniciar = function (acepta) {
      var cuerpo = acepta ? { acepta_nube: true } : {};
      return Promise.resolve(api.post('iniciar', cuerpo)).then(function (r) {
        S.estado = r.estado; S.fase = 'activo';
        if (opts.alCambiar) { opts.alCambiar(S.estado); }
        render();
      }, function (e) { S.error = (e && e.message) || 'Error.'; S.fase = 'inicio'; render(); });
    };
    self.cancelar = function () {
      // Primero se limpia el panel: cancelar no depende de que el servidor responda.
      var sid = S.estado && S.estado.sesion;
      S.estado = null; S.fase = 'inicio'; S.vistos = null; S.salida = {}; S.modal = null;
      S.preview = null; S.instalado = null; S.revertido = false; S.confirmaRollback = false;
      S.error = ''; S.rechazo = null; S.ocupado = false; S.nota = ''; S.libre = false; S.evaluado = false;
      S.revision = false; S.nombreRechazado = null; S.confirmaVolver = null; S.borradorNuevo = ''; S.conversion = null;
      if (opts.alCambiar) { opts.alCambiar(null); }
      render();
      var f = opts.avisar || root.showToast;
      return Promise.resolve(sid ? api.post('cancelar', { sesion: sid }) : null).then(function () {
        if (typeof f === 'function') { f('Sesión cancelada y borrada.'); }
      }, function () {
        if (typeof f === 'function') { f('Sesión cancelada. El servidor no confirmó el borrado; vence sola en unas horas.'); }
      });
    };
    self.sesion = function () { return S.estado ? S.estado.sesion : null; };
    self.pedirArchivos = function () { pedirAlAgente(PEDIR_ARCHIVOS); };
    self.pedirArchivosConNombre = function () {
      if (!S.estado || !S.estado.proc) { return; }
      pedirAlAgente(textoPedirConNombre(S.estado.proc, S.nombreRechazado && S.nombreRechazado.propuesto));
    };
    self.estado = function () { return S.estado; };
    self.cargarPaquete = function (p, o) {
      o = o || {};
      if (!S.estado) { return Promise.reject(new Error('Inicie primero la sesión de «Crear función NEVEN».')); }
      if (['archivos', 'prueba', 'verificacion', 'instalacion'].indexOf(S.estado.paso) < 0) {
        return Promise.reject(new Error('Apruebe primero el pedido, el nombre, las librerías y la firma.'));
      }
      if (S.estado.motor && p.motor !== S.estado.motor) {
        return Promise.reject(new Error('El motor de la propuesta no coincide con el aprobado (' + S.estado.motor +
          '). Para cambiar de motor use «Cambiar nombre o librería» y «Volver a Firma y motor».'));
      }
      if (!!S.estado.proc && p.proc !== S.estado.proc) {
        // El nombre de la sesion es autoritativo: nunca se renombra por lo que traiga el paquete.
        var ex = new Error('El paquete del agente trae el nombre ' + p.proc + ' y esta sesión se llama ' + S.estado.proc +
          '. No se cambió el nombre ni se preparó nada. Pulse «Pedir los archivos con el nombre ' + S.estado.proc + '».');
        ex.code = 'nombre_distinto'; ex.esperado = S.estado.proc; ex.propuesto = p.proc;
        S.nombreRechazado = { propuesto: p.proc };
        S.nota = ex.message; render();
        return Promise.reject(ex);
      }
      S.vistos = null;
      return llamar('stage', { archivos: p.archivos }).then(function (r) {
        S.rechazo = null;
        S.revision = false;
        S.nombreRechazado = null;
        var sobran = huerfanas();
        var igual = !!(r && r.estado && r.estado.stage_identico);
        S.nota = ''; render();
        return { identico: igual,
                 mensaje: (igual
                   ? 'El agente devolvió los mismos archivos que ya estaban preparados: no cambió nada y no se gastó una corrección. Pídale que aplique los cambios acordados.'
                   : 'Archivos preparados en la carpeta de preparación. Revíselos en el panel.') +
                   (sobran.length ? ' ' + textoHuerfanas(sobran) : '') };
      }, function (e) {
        if (e && e.code === 'nombre_no_permitido' && S.estado && S.estado.proc) {
          S.nombreRechazado = { propuesto: p.proc };
          e.esperado = S.estado.proc; e.propuesto = p.proc;
        }
        // El servidor no guardo nada: se dice por que, en el panel y en el toast, y se ofrece pedir la correccion.
        var motivo = (e && e.message) || 'El servidor no aceptó los archivos.';
        var firma = huella(p);
        var repetido = !!S.rechazo && S.rechazo.firma === firma;
        var nota = '';
        if (repetido) {
          // Pulsar Preparar de nuevo sobre la misma respuesta no cambia nada: se dice y se ofrecen las salidas.
          nota = 'Es el mismo contenido que el servidor ya rechazó: pulsar «Preparar archivos» otra vez no lo cambia. ' +
            (e && e.code === 'r_no_ascii' ? 'Use «Convertir a ASCII» o «Pedir corrección al agente».' : 'Use «Pedir corrección al agente».');
        }
        S.rechazo = { codigo: e && e.code, mensaje: motivo, nota: nota, detalle: e && e.detalle, paquete: p, firma: firma, repetido: repetido };
        S.conversion = null;
        if (nota) { motivo = nota + ' ' + motivo; }
        S.error = '';
        avisar('No se prepararon archivos. ' + motivo);
        throw e;
      });
    };
    render();
    panelActivo = self;
    return self;
  }

  /** API HTTP del panel. fetchFn lleva el X-NEVEN-Token (neven-auth.js parchea fetch de la pagina). */
  function crearApi(fetchFn, base) {
    function leer(r) {
      return r.json().then(function (js) {
        if (!r.ok || !js || js.status !== 'ok') {
          var e = new Error((js && js.message) || ('Error HTTP ' + r.status));
          e.code = js && js.code; e.status = r.status; e.detalle = js && js.detalle;
          throw e;
        }
        return js;
      });
    }
    return {
      info: function () { return fetchFn(base + '/api/creador/info').then(leer); },
      post: function (accion, cuerpo, o) {
        var init = { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(cuerpo || {}) };
        if (o && o.signal) { init.signal = o.signal; }
        return fetchFn(base + '/api/creador/' + accion, init).then(leer);
      }
    };
  }

  return { leerPaquete: leerPaquete, extraerPaquete: extraerPaquete, hidratarBloques: hidratarBloques, diagnosticarRespuesta: diagnosticarRespuesta,
           revisarRespuesta: revisarRespuesta, crearPanel: crearPanel, crearApi: crearApi,
           panelActivo: function () { return panelActivo; }, ETIQUETAS: ETIQUETAS };
});
