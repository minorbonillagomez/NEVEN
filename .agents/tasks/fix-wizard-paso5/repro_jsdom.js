const {JSDOM, VirtualConsole, requestInterceptor} = require(process.env.APPDATA + '/npm/node_modules/jsdom');
const TP='F:/ANTIGRAVITY/2026/NEVEN_wt/fix-wizard-paso5/src/TaskPane/';
const vc=new VirtualConsole(); const errs=[];
vc.on('jsdomError',e=>{ const m=(e.detail&&e.detail.message)||e.message; if(!/Could not load/.test(m)) errs.push(m); });
const calls=[];
const PASOS=['pedido','nombre','librerias','firma','archivos','prueba','verificacion','instalacion'];
let st={sesion:'a'.repeat(32),paso:'pedido',pasos:PASOS,aprobados:[],iteracion:0,max_iteraciones:3,archivos:{},salidas:{}};
function resp(b){return Promise.resolve({ok:true,status:200,json:()=>Promise.resolve(b),text:()=>Promise.resolve(JSON.stringify(b))});}
JSDOM.fromFile(TP+'taskpane.html',{runScripts:'dangerously',resources:{interceptors:[requestInterceptor((req,ctx)=>{ if(ctx.url.startsWith('file:')) return; const u=new URL(ctx.url); if(false){ const f=TP+decodeURIComponent(u.pathname.slice(1)); return require('fs').existsSync(f)?require('fs').readFileSync(f):Buffer.from(''); } return Buffer.from(''); })]},virtualConsole:vc,pretendToBeVisual:true,url:'file:///'+TP+'taskpane.html',
 beforeParse(w){ w.fetch=function(u,o){ const p=String(u).replace(/^https:\/\/localhost:5555/,''); calls.push((o&&o.method||'GET')+' '+p);
   if(p==='/api/creador/info') return resp({status:'ok',nube:false,max_iteraciones:3});
   if(p==='/api/creador/iniciar') return resp({status:'ok',estado:st});
   if(p==='/api/creador/aprobar'){ const b=JSON.parse(o.body); const i=PASOS.indexOf(b.paso); st=Object.assign({},st,{aprobados:PASOS.slice(0,i+1),paso:PASOS[i+1]}); if(b.paso==='nombre'){st.proc='Derivar'} return resp({status:'ok',estado:st}); }
   if(p==='/api/creador/nombre') return resp({status:'ok',libre:true,resultado:{rc:0,salida:'ok'},estado:st});
   if(p==='/api/creador/entorno') return resp({status:'ok',resultado:{rc:0,salida:'ok'},estado:st});
   if(p==='/api/creador/cancelar') return resp({status:'ok'});
   if(p==='/api/ai/chat') return resp({status:'ok',reply:'Hola',tokens_used:1});
   return resp({status:'ok'}); }; w.matchMedia=w.matchMedia||(()=>({matches:false,addListener(){},addEventListener(){}})); }
}).then(async dom=>{ const w=dom.window,d=w.document; const sl=ms=>new Promise(r=>setTimeout(r,ms));
  await sl(1500); d.querySelector('.tab[data-tab="ai"]').click(); await sl(800);
  const panel=d.getElementById('ai-creador-panel'); const B=t=>[...panel.querySelectorAll('button')].filter(b=>b.textContent.includes(t));
  w._aiTabInitialized=false; try{ w.initAITab(); }catch(e){ console.log('INIT THREW', e.stack.split('\n').slice(0,3).join(' | ')); } console.log('NC',typeof w.NEVENCreador, w.document.getElementById('ai-creador-panel')&&1, w.document.querySelectorAll('script[src]').length); console.log('panel created', !!w._aiCreadorPanel, w._aiTabInitialized, typeof w.initAITab, errs, calls.slice(-8));
  B('Crear función NEVEN')[0].click(); await sl(200);
  for (const t of ['Aprobar el pedido','Comprobar nombre','Aprobar este paso','Evaluar librer','Aprobar este paso','Aprobar firma']) { const b=B(t)[0]; if(!b){console.log('missing',t,panel.textContent.slice(0,200));break;} b.click(); await sl(150);} 
  console.log('STEP', w._aiCreadorPanel.estado().paso);
  console.log([...panel.querySelectorAll('button')].map(b=>b.textContent+(b.disabled?' [disabled]':'')));
  console.log('click Pedir correccion'); const n0=calls.length; B('Pedir corrección')[0].click(); await sl(300); console.log(calls.slice(n0));
  console.log('click Ver'); B('Ver el código')[0].click(); await sl(100); console.log(calls.slice(-1));
  console.log('click Aprobar archivos'); B('Aprobar los archivos')[0].click(); await sl(100); console.log(calls.slice(-1));
  console.log('click Cancelar'); B('Cancelar y borrar')[0].click(); await sl(300); console.log(calls.slice(-1), 'fase buttons', [...panel.querySelectorAll('button')].map(b=>b.textContent));
  console.log('ERRS',errs); process.exit(0);
});





