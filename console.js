'use strict';
const $=id=>document.getElementById(id),esc=Report.esc;
let lang='zh',config,busy=false;
const t=(zh,en)=>lang==='zh'?zh:en;
const demo={
 zh:{brand:'澄屿咖啡',category:'精品咖啡店',market:'武汉',rivals:'岚川咖啡、纸鹿咖啡、漫山咖啡、时岸咖啡'},
 en:{brand:'Cove Coffee',category:'specialty coffee',market:'Portland',rivals:'Fern Roasters, Paper Deer, Hilltop Coffee, Bay Brew'}};
let state={...demo.zh,mode:'demo',custom:false,questions:'',currency:'CNY',parallel:3,qps:2,timeout:40,retries:1,models:[]};
function remember(){
 if(!$('brand'))return;
 for(let k of ['brand','category','market','rivals','questions','currency','parallel','qps','timeout','retries'])state[k]=$(k).value.trim();
 state.models=[...document.querySelectorAll('.provider')].map(p=>({
   vendor:p.dataset.name,enabled:p.querySelector('.enable').checked,
   ...Object.fromEntries([...p.querySelectorAll('[data-key]')].filter(e=>e.dataset.key!=='key').map(e=>[e.dataset.key,e.value]))
 }))
}
function input(k,title,extra=''){
 return '<label>'+title+'<input id="'+k+'" required value="'+esc(state[k])+'" '+extra+'></label>'
}
function auto(){
 if(!state.custom)$('questions').value=config.questions[lang].map(q=>q.replace(/\{m\}|\{c\}/g,x=>$(x==='{m}'?'market':'category').value.trim())).join('\n')
}
function providers(){
 return Object.entries(config.providers).map(([name,host])=>{
   let p=state.models.find(i=>i.vendor===name)||{};
   let opt=['OpenAI','Grok'].includes(name);
   return '<div class="provider" data-name="'+name+'"><label class="inline"><input type="checkbox" class="enable" '+(p.enabled?'checked':'')+'><b>'+name+'</b><small>'+host+'</small></label>'+
   '<div class="pfields" '+(p.enabled?'':'hidden')+'><label>'+t('模型或接入点 ID','Model or endpoint ID')+'<input data-key="model" autocomplete="off" value="'+esc(p.model||'')+'"></label><label>API Key<input data-key="key" type="password" autocomplete="new-password" spellcheck="false" placeholder="'+t('只用于本次请求','Current run only')+'"></label>'+
   '<label>'+t('输入单价','Input rate')+'<input data-key="input" type="number" min="0" max="1000000" step="any" value="'+esc(p.input||'')+'"></label><label>'+t('输出单价','Output rate')+'<input data-key="output" type="number" min="0" max="1000000" step="any" value="'+esc(p.output||'')+'"></label>'+
   (opt?'<label>'+t('接口协议','API')+'<select data-key="protocol">'+['chat','responses'].map(z=>'<option '+((p.protocol||(name==='Grok'?'responses':'chat'))===z?'selected':'')+'>'+z+'</option>').join('')+'</select></label>':'')+'</div></div>'
 }).join('')
}
function paint(){
 document.documentElement.lang=lang;document.title='GEO-Radar · '+t('品牌监测','AI visibility');
 const live=state.mode==='live';
 $('setup').innerHTML='<div class="top"><div class="wrap flex">'+Report.logo+'<nav><small>127.0.0.1</small><button id="lang">'+t('English','中文')+'</button></nav></div></div>'+
 '<main class="wrap"><section class="opening"><div class="kicker"><i></i>'+t('品牌监测工作台','VISIBILITY WORKSPACE')+'</div><h1>'+t('用户问 AI，谁会被先推荐？','Who does AI recommend first?')+'</h1><div class="sub">'+t('用 10 个购买问题对比品牌提及、推荐排序与原文证据。','Compare mentions, rankings and evidence across 10 buying questions.')+'</div></section>'+
 '<form id="form" autocomplete="off"><div class="setupgrid"><section class="panel form"><h2>01　'+t('检测对象','Market & brands')+'</h2>'+
 input('brand',t('品牌名','Brand'),'maxlength="60"')+'<div class="pair">'+input('category',t('品类或业务','Category'),'maxlength="90"')+input('market',t('城市或市场','Market'),'maxlength="90"')+'</div>'+
 input('rivals',t('3–5 个竞品，用逗号分隔','3–5 competitors, comma-separated'))+
 '<h2 class="space">02　'+t('运行模式','Run mode')+'</h2><div class="tabs"><button type="button" id="demo" class="'+(!live?'selected':'')+'">'+t('离线演示','Offline demo')+'</button><button type="button" id="live" class="'+(live?'selected':'')+'">'+t('真实 API 检测','Live API')+'</button></div>'+
 '<p class="hint">'+(live?t('将问题发往所选供应商，可能产生费用。不会自动向模型提供品牌名单。','Prompts go to the selected providers and may incur charges. No brand list is appended.'):t('Atlas、Nova、Orion 为模拟模型。固定样例按品牌名填充，不会请求外部服务，不能用于推断真实表现。','Atlas, Nova and Orion are fictional. Responses use fixed scenarios with your brand names. No external calls or real market claims.'))+'</p></section>'+
 '<section class="panel form"><div class="flex"><h2>03　'+t('购买提问集','Purchase prompts')+'</h2><button id="auto" type="button">'+t('重新生成','Regenerate')+'</button></div><small>'+t('每行一问，可直接编辑。请避免在提问中暗示答案。','Edit one question per line. Avoid leading prompts.')+'</small><textarea id="questions" rows="12" spellcheck="false" required>'+esc(state.questions)+'</textarea><div class="flex"><small id="qstatus"></small><small id="qcount"></small></div></section></div>'+
 (live?'<section class="panel form settings"><h2>04　'+t('模型与计费','Models & costs')+'</h2><p>'+t('单价均按每百万 Token 填写。使用同一币种，按供应商控制台核对单价。密钥不保存，切换页面或语言后需重填。','Rates per million tokens. Use one currency and verify rates in your account. Keys are cleared on navigation and language changes.')+'</p><div class="limits"><label>'+t('币种','Currency')+'<select id="currency"><option>CNY</option><option>USD</option></select></label>'+
 input('parallel',t('总并发','Workers'),'type="number" min="1" max="6"')+input('qps',t('每平台每秒','Req/s per provider'),'type="number" min="1" max="5"')+
 input('timeout',t('超时秒数','Timeout (s)'),'type="number" min="5" max="120"')+input('retries',t('重试次数','Retries'),'type="number" min="0" max="3"')+'</div>'+providers()+
 '<label class="inline"><input id="consent" type="checkbox" required>'+t('我确认发送这些问题，接受供应商计费及重试可能产生的费用。','I approve sending these prompts and accept possible charges, including retries.')+'</label></section>':
 '<div hidden>'+['currency','parallel','qps','timeout','retries'].map(k=>'<input id="'+k+'" value="'+esc(state[k])+'">').join('')+'</div>')+
 '<section class="panel start"><div><b id="status"></b><p id="bill"></p><progress hidden id="progress"></progress></div><button type="submit" class="primary" id="start">'+(live?t('确认并检测','Run live scan'):t('运行离线演示','Run demo'))+'　→</button></section></form><footer>GEO-Radar　/　'+t('本机运行 · 不自动发布','Local workspace · No automatic publishing')+'</footer></main>';
 $('currency').value=state.currency;
 $('lang').onclick=()=>{
   remember();let preset=Object.keys(demo[lang]).every(k=>state[k]===demo[lang][k]);
   lang=lang==='zh'?'en':'zh';if(preset&&!state.custom)Object.assign(state,demo[lang]);paint()
 };
 for(let k of ['demo','live'])$(k).onclick=()=>{if(state.mode!==k){remember();state.mode=k;paint()}};
 function recount(){
   $('qcount').textContent=lines().length+' / 10';
   $('qstatus').textContent=state.custom?t('自定义','Custom'):t('自动生成','Generated');
   let n=live?document.querySelectorAll('.enable:checked').length:3;
   $('status').textContent=n+t(' 个模型 · ',' models · ')+n*10+t(' 条回答',' answers');
   $('bill').textContent=live?t('预计基础请求数，不含重试。','Request count excludes retries.'):t('无需密钥 · 零 API 成本','No key · No API charge')
 }
 $('questions').oninput=()=>{state.custom=true;recount()};
 $('auto').onclick=()=>{state.custom=false;auto();recount()};
 for(let k of ['market','category'])$(k).oninput=()=>{auto();recount()};
 document.querySelectorAll('.enable').forEach(b=>b.onchange=()=>{
   const row=b.closest('.provider');row.querySelector('.pfields').hidden=!b.checked;
   if(!b.checked)row.querySelector('[data-key="key"]').value='';recount()
 });
 auto();recount();$('form').onsubmit=run
}
function lines(){return $('questions').value.split(/\r?\n/).map(v=>v.trim()).filter(Boolean)}
function reset(l){
 lang=l;$('report').hidden=true;$('report').replaceChildren();$('setup').hidden=false;paint();window.scrollTo(0,0)
}
function lock(v){busy=v;document.querySelectorAll('#setup button,#setup input,#setup select,#setup textarea').forEach(e=>e.disabled=v)}
async function run(event){
 event.preventDefault();if(busy)return;
 remember();const live=state.mode==='live';
 const qs=lines(),names=[state.brand,...state.rivals.split(/[,，、;；]/).map(s=>s.trim()).filter(Boolean)];
 let error=t('请检查品牌、品类、市场、3–5 个不同竞品和 10 个不同问题。','Check the market, category, 3–5 distinct competitors and 10 distinct prompts.');
 try{
  if(names.length<4||names.length>6||new Set(names).size!==names.length||qs.length!==10||new Set(qs).size!==10)throw Error();
  const req={lang,mode:state.mode,category:state.category,market:state.market,names,questions:qs};
  if(live){
    error=t('请选择模型并填全模型 ID、密钥和两项单价。','Select a provider and enter a model ID, key and both rates.');
    req.confirm=$('consent').checked;req.currency=state.currency;
    for(let k of ['parallel','qps','timeout','retries'])req[k]=+state[k];
    req.models=[...document.querySelectorAll('.enable:checked')].map(b=>{
      let row=b.closest('.provider'),m={vendor:row.dataset.name};
      for(let e of row.querySelectorAll('[data-key]')){
        if(!e.value.trim())throw Error();m[e.dataset.key]=e.type==='number'?e.valueAsNumber:e.value.trim()
      }return m
    });
    if(!req.models.length)throw Error()
  }
  lock(true);$('progress').hidden=false;$('status').textContent=t('正在检测…','Running…');$('bill').textContent='';
  error=t('本机服务不可用或请求无效，请核对输入。','Service unavailable or invalid inputs.');
  const pending=fetch('/start',{method:'POST',headers:{'Content-Type':'application/json','X-GEO':'local'},body:JSON.stringify(req)});
  delete req.models;document.querySelectorAll('[data-key="key"]').forEach(el=>el.value='');
  if(live)$('consent').checked=false;
  const resp=await pending;
  if(resp.status===409)error=t('已有检测在运行，请稍后重试。','A scan is already running.');
  if(!resp.ok)throw Error();
  const id=(await resp.json()).id;
  while(true){
    const response=await fetch('/status/'+id);
    if(!response.ok)throw Error();
    let job=await response.json(),u=job.progress;
    if(u){
      $('progress').max=u.total;$('progress').value=u.done;
      $('status').textContent=u.done+' / '+u.total+'　·　'+t('失败 ','Failed ')+u.failed;
      $('bill').textContent=u.done>0 && u.unknown===u.done?t('用量与费用未知','Usage and cost unknown'):u.input+' in / '+u.output+' out　·　'+t('已知估算 ','Known estimate ')+state.currency+' '+u.cost.toFixed(7)+(u.retried||u.unknown?t('（可能不完整）',' (partial)'):'')
    }
    if(job.state==='failed')throw Error();
    if(job.state==='done'){
      if(!job.data.metrics.length){error=t('所有请求失败，未生成分数。','All requests failed. No score. ')+[...new Set(job.data.rows.map(r=>r.error))].join(' / ');throw Error()}
      $('setup').hidden=true;$('report').hidden=false;
      Report.start(job.data,lang,id,reset);break
    }
    await new Promise(resolve=>setTimeout(resolve,live?450:90))
  }
 }catch(e){$('status').textContent=error;$('progress').hidden=true}
 finally{lock(false)}
}
fetch('/config').then(r=>r.json()).then(v=>{config=v;paint()}).catch(()=>$('setup').textContent='请重启本机服务 / Restart GEO-Radar')
