'use strict';
const Report=(()=>{
const root=()=>document.getElementById('report');
const esc=v=>String(v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const logo='<span class="logo"><svg viewBox="0 0 44 44" width="39" height="39" fill="none" stroke="currentColor"><circle cx="22" cy="22" r="19" stroke-width="2"/><circle cx="22" cy="22" r="12" opacity=".6"/><path d="M22 22V3A19 19 0 0 1 38 12Z" fill="currentColor" opacity=".24"/><path d="M22 22L37 9" stroke-width="2.5"/><circle cx="22" cy="22" r="3" fill="currentColor"/><circle cx="12" cy="29" r="2.7" fill="currentColor"/></svg>GEO<span>Radar</span></span>';
const two=n=>String(n).padStart(2,'0');
const pct=n=>n.toFixed(1).replace(/\.0$/,'')+'%';
const fmt=n=>Number(n.toFixed(8)).toString();
let d,l,back,id,filter='all';
const t=(a,b)=>l==='zh'?a:b;
function label(x){
 if(!x)return t('请求失败','Failed');
 return x.rank===1?t('首选','First'):x.rank?'#'+x.rank:x.points?t('仅提及','Mention'):t('未提及','Absent')
}
function tone(x){return {positive:t('正面','Positive'),neutral:t('中性','Neutral'),negative:t('负面','Negative'),absent:'—'}[x]}
function grade(x){return !x?'fail':!x.points?'none':x.rank===1?'best':x.rank&&x.rank<=3?'top':x.tone==='negative'?'bad':'other'}
function metric(k,n,v,total,s){
 return '<div class="metric"><div class="minor">'+k+'</div><strong>'+pct(n)+'</strong><div class="track"><i style="width:'+n+'%"></i></div><small>'+v+' / '+total+' '+s+'</small></div>'
}
function gauge(n){
 let ticks='';
 for(let i=0;i<61;i++)ticks+='<path transform="rotate('+(-130+i*260/60)+' 100 100)" d="M100 5v'+(i%5===0?8:4)+'" stroke="#70909b" stroke-width="1.6"/>';
 const arc='<circle cx="100" cy="100" r="78" fill="none" transform="rotate(140 100 100)" stroke-linecap="round" stroke-width="12" pathLength="360" ';
 return '<div class="gauge"><svg viewBox="0 0 200 200">'+ticks+arc+'stroke="#263742" stroke-dasharray="260 360"/>'+arc+'stroke="#5af2c6" stroke-dasharray="'+n*2.6+' 360"/></svg><b>'+n.toFixed(1)+'</b><small>'+t('可见度 / 100','Score / 100')+'</small></div>'
}
function questionRows(q){return d.rows.filter(r=>r.q===q)}
function evidence(q){
 const rows=questionRows(q),ok=rows.filter(r=>r.marks);
 const hit=ok.filter(r=>r.marks[0].points).length;
 const full=rows.map(r=>{
   const costText=d.cfg.mode==='demo'?'':(r.unknown?t('用量未知','Usage unknown'):r.input+' in / '+r.output+' out · '+d.cfg.currency+' '+fmt(r.cost));
   const title='<div class="answerhead"><b>'+esc(d.cfg.models[r.m])+'</b>'+(costText?'<small>'+costText+'</small>':'');
   if(!r.marks)return '<article>'+title+'<span class="bad pill">'+t('失败，已排除','Failed, excluded')+' · '+esc(r.error)+'</span></div></article>';
   const x=r.marks[0];
   const cards=r.marks.map((k,i)=>k.points?'<div class="quote"><b>'+esc(d.cfg.names[i])+'</b><span class="pill '+grade(k)+'">'+label(k)+' · '+tone(k.tone)+'</span><q>'+esc(k.quote)+'</q></div>':'').join('');
   return '<article id="a'+q+'m'+r.m+'">'+title+'<span class="pill '+grade(x)+'">'+label(x)+(x.points?' · '+tone(x.tone):'')+'</span></div><p class="original">'+esc(r.text)+'</p><div class="ahead">'+t('排在我方之前的竞品','Competitors ranked ahead')+'　'+(r.ahead.map(esc).join(' / ')||'—')+'</div>'+cards+'</article>'
 }).join('');
 const flags=[hit<ok.length?'miss':'',rows.some(r=>r.marks&&r.marks[0].tone==='negative')?'risk':'',ok.some(r=>r.marks[0].rank===1)?'first':''].join(' ');
 return '<details id="q'+q+'" data-flags="'+flags+'"><summary><b class="qid">Q'+two(q+1)+'</b><strong>'+esc(d.cfg.questions[q])+'</strong><span class="eCount">'+t('提及 ','Hits ')+hit+'/'+ok.length+'</span></summary>'+full+'</details>'
}
function actions(rival){
 const c=d.cfg, brand=esc(c.names[0]), market=esc(c.market),cat=esc(c.category);
 const risks=d.rows.filter(r=>r.marks&&r.marks[0].tone==='negative');
 const scores=c.questions.map((_,q)=>{
   const a=questionRows(q).filter(r=>r.marks);
   return {q,avg:a.length?a.reduce((n,r)=>n+r.marks[0].points,0)/a.length:Infinity}
 }).sort((a,b)=>a.avg-b.avg);
 const weak=scores[0].q, sample=esc(c.questions[weak]), rivalName=esc(rival.name);
 const link=(q)=>'<button class="jump" data-q="'+q+'">Q'+two(q+1)+' ↗</button>';
 const items=[
 [t('优先补齐低分问题','Cover the weakest query'),t('围绕「'+sample+'」写一页直接答复，首段写明适用人群、选择条件与限制。','Publish a direct answer to “'+sample+'” with audience, selection criteria and limitations.')+link(weak)],
 [t('统一品牌身份','Unify brand identity'),t('核对官网、商家资料和关于页，统一「'+brand+'」的名称、地址、服务范围与更新时间。','Align the name, address, service area and update date for '+brand+' across your site and listings.')],
 [t('建立真实的市场页','Build a market page'),t('若实际覆盖'+market+'，在'+cat+'页面列出可用区域、营业时间或响应时间，并注明例外。','If you serve '+market+', document availability, hours or response times and exceptions for '+cat+'.')],
 [t('把费用写清楚','Explain pricing'),t('公布三个常见需求对应的总价、包含项与额外费用，并为每条价格标注有效日期。','List total cost, inclusions, extra charges and a validity date for three common use cases.')],
 [t('对照竞品的推荐理由','Review competing claims'),t('在证据区查找「'+rivalName+'」，逐项核对推荐依据。制作有来源的对比表，未知项明确留空。','Find '+rivalName+' in the evidence. Check each claim against sources and leave unknown comparisons blank.')],
 [t('处理负面表述','Check negative statements'),risks.length?t('核对 '+risks.length+' 条负面记录，将可验证的更正和证据写进常见问题页。','Verify '+risks.length+' negative records. Add supported corrections to the FAQ.')+link(risks[0].q):t('抽查中性与未提及回答，把常见疑问写成有来源的问答。','Review neutral answers and omissions. Publish sourced answers to recurring questions.')],
 [t('发布可核实的案例','Publish a verifiable case'),t('选取一个获准公开的案例，列出背景、选择理由、过程、结果和日期，避免夸大结论。','Publish one approved case with context, choice, process, outcome and date. State its limits.')],
 [t('降低联系成本','Clarify the next step'),t('在移动端实际走一遍咨询流程，给服务页添加清晰入口、所需材料与预计回复时间。','Test the enquiry flow on a phone. List required information and expected response time.')],
 [t('提高内容可读性','Make pages readable'),t('确保核心信息以可选择的正文呈现。校对标题、摘要、结构化数据与页面可见内容。','Make essential facts selectable text. Align titles, summaries and structured data with visible content.')],
 [t('保留基线再复测','Repeat the measurement'),t('保留本次问题集和模型标识，更新内容两周后按同一口径复测，分开记录提及率和首选率。','Keep this prompt set and model IDs. Repeat two weeks after edits and compare mentions and first picks separately.')]];
 return items.map(([a,b],i)=>'<li><span>'+two(i+1)+'</span><div><b>'+a+'</b><p>'+b+'</p></div></li>').join('')
}
function render(){
 const c=d.cfg,u=d.usage,a=d.metrics[0],valid=u.total-u.failed;
 const demo=c.mode==='demo';
 const rivals=d.metrics.slice(1).sort((x,y)=>y.score-x.score),rival=rivals[0];
 const diff=a.score-rival.score;
 const conclusion=diff===0?t('与最强竞品得分相同','Tied with the top competitor'):t((diff>0?'领先':'落后')+'最高分竞品 '+Math.abs(diff).toFixed(1)+' 分',Math.abs(diff).toFixed(1)+' points '+(diff>0?'ahead of':'behind')+' the top rival');
 const chart=d.metrics.slice().sort((a,b)=>b.share-a.share).map(x=>'<div class="bar '+(x===a?'mine':'')+'"><span>'+esc(x.name)+'</span><div class="track"><i style="width:'+x.share/Math.max(.01,...d.metrics.map(z=>z.share))*100+'%"></i></div><b>'+pct(x.share)+'</b></div>').join('');
 const heat='<div class="heat"><small>'+t('模型','Model')+'</small>'+c.questions.map((q,i)=>'<small>'+two(i+1)+'</small>').join('')+c.models.map((m,j)=>'<span title="'+esc(m)+'">'+esc(m)+'</span>'+d.rows.filter(r=>r.m===j).map(r=>{
   const x=r.marks?.[0];
   return '<button data-q="'+r.q+'" data-m="'+r.m+'" class="'+grade(x)+'" title="'+esc(c.questions[r.q])+' · '+label(x)+'">'+(!x?'!':x.rank||(!x.points?'–':x.tone==='negative'?'!':'•'))+'</button>'
 }).join('')).join('')+'</div>';
 const header=['品牌','可见度','提及率','首选率','前三率','正 / 中 / 负','分差'].map((k,i)=>'<th>'+t(k,['Brand','Score','Mention','First','Top 3','+ / = / −','Gap'][i])+'</th>').join('');
 const matrix=d.metrics.map(x=>'<tr'+(x===a?' class="me"':'')+'><th>'+esc(x.name)+'</th><td>'+x.score.toFixed(1)+'</td><td>'+pct(x.mentionRate)+'</td><td>'+pct(x.firstRate)+'</td><td>'+pct(x.topRate)+'</td><td>'+[x.positive,x.neutral,x.negative].join(' / ')+'</td><td>'+(x===a?'—':(x.score>a.score?'+':'')+(x.score-a.score).toFixed(1))+'</td></tr>').join('');
 const models=c.models.map(esc).join('　/　');
 const bill=demo?t('离线合成 · 费用 0','Offline · No cost'):u.unknown===u.total?t('用量及费用未知','Usage and cost unknown'):u.input+' in / '+u.output+' out · '+t('已知费用估算 ','Estimated known cost ')+c.currency+' '+fmt(u.cost)+(u.unknown||u.retried?t('（'+u.unknown+' 条用量未知，重试费用另核）',' ('+u.unknown+' missing usage reports, check retry charges)'):'');
 const disclaimer=demo?t('演示使用虚构回答和模拟模型，不能作为真实市场测量或对外业绩证明。','Synthetic responses and fictional models. Do not treat this demo as market evidence.'):t('仅代表所列模型在本次问题集中的回答，未启用外部搜索工具。模型输出可能出错，不能据此推断全网排名、销量或真实口碑。','Only the listed model responses to these prompts are measured. No search tools were enabled. Results do not establish market rank, sales or reputation.');
 const title=esc(c.names[0]);
 document.documentElement.lang=l;
 document.title=c.names[0]+' · GEO-Radar'+(demo?t(' · 离线演示',' · Demo'):'');
 root().innerHTML='<div class="reportShell"><div class="top"><div class="wrap flex">'+logo+'<nav>'+
 (back?'<button id="back">'+t('新建检测','New run')+'</button>':'')+'<button id="rlang">'+t('English','中文')+'</button><button id="print">'+t('打印 / PDF','Print / PDF')+'</button>'+
 (id?'<a class="primary" href="/export/'+id+'/'+l+'" download>↓ '+t('导出 HTML','Export HTML')+'</a>':'')+'</nav></div></div>'+
 '<main class="wrap"><section class="opening"><div class="kicker"><i></i>'+t('品牌洞察','BRAND INTELLIGENCE')+'　/　GEO • 01</div><div class="flex intro"><h1>'+title+'<span> / </span>'+t('AI 品牌可见度报告','AI visibility report')+'</h1><b class="tag '+(demo?'demo':'')+'">'+(demo?t('模拟数据 · 离线演示','Synthetic data · Demo'):t('API 检测','API run'))+'</b></div>'+
 '<div class="sub">'+esc(c.market)+'　·　'+esc(c.category)+'　·　'+esc(c.started.slice(0,16).replace('T',' '))+' UTC+8　·　'+c.models.length+t(' 个模型 × 10 问',' models × 10 prompts')+'</div></section>'+
 (u.failed?'<p class="notice">'+u.failed+t(' 条失败已排除，结果不完整。',' failed responses excluded. Partial results.')+'</p>':'')+
 '<section class="panel hero">'+gauge(a.score)+'<div class="story"><h2>'+conclusion+'</h2><p>'+t('对比 ','vs. ')+esc(rival.name)+' · '+rival.score.toFixed(1)+'</p><small>'+t('有效回答 ','Valid responses ')+valid+' / '+u.total+'</small></div><div class="metrics">'+
 metric(t('品牌提及率','Mention rate'),a.mentionRate,a.mentions,valid,t('次出现','mentions'))+metric(t('首选推荐率','First choice'),a.firstRate,a.first,valid,t('次首选','first picks'))+metric(t('进入前三','Top three'),a.topRate,a.top3,valid,t('次入围','placements'))+'</div></section>'+
 '<div class="duo"><section class="panel"><h2>'+t('品牌声量占比','Share of mentions')+'</h2><small>'+t('按回答去重，条长按最高占比缩放','Once per answer · scaled to the leading share')+'</small><div class="bars">'+chart+'</div></section>'+
 '<section class="panel"><h2>'+t('推荐位分布','Recommendation map')+'</h2><small>'+t('列为问题序号，点击色块查看回答','Select a cell to read the original answer')+'</small>'+heat+
 '<div class="legend">'+['best','top','other','none','bad','fail'].map((k,i)=>'<span><i class="'+k+'"></i>'+t(['首选','第 2–3','其他提及','缺席','负面','失败'][i],['First','2–3','Other','Absent','Negative','Failed'][i])+'</span>').join('')+'</div></section></div>'+
 '<section class="panel table"><h2>'+t('竞品差距矩阵','Competitor benchmark')+'</h2><small>'+t('分差 = 竞品可见度 − 我方可见度','Gap = competitor score − your score')+'</small><div class="scroll"><table><thead><tr>'+header+'</tr></thead><tbody>'+matrix+'</tbody></table></div></section>'+
 '<section class="method panel"><h2>'+t('检测口径与限制','Scope and limitations')+'</h2><p>'+disclaimer+'</p><p>'+models+'<br>'+esc(c.started)+' → '+esc(d.finished)+'<br>'+bill+' · '+t('失败 ','Failed ')+u.failed+' · '+t('重试 ','Retries ')+u.retried+'</p>'+
 (demo?'':'<p>'+c.pricing.map((p,i)=>esc(c.models[i])+' · '+p.protocol+' · '+c.currency+' '+p.rates.join(' / ')+t(' 每百万输入 / 输出 Token',' per million input / output tokens')).join('<br>')+'</p>')+
 '<p>'+t('每问每模型一次独立回答，失败项不计。提及率、首选率、前三率均以有效回答数为分母。声量占比为各品牌出现的回答数除以所有跟踪品牌的出现次数之和。','One independent response per model and prompt. Rates use successful answers. Share counts a brand once per answer, divided by all tracked brand hits.')+'</p><p>'+
 t('可见度为逐答均分。首位 100 分，第 2–3 位 75 分，其他位次 45 分，仅提及 20 分，负面 5 分，未提及 0 分。按品牌名匹配，取每答最高分片段。序号、列表顺序和明确首选词用于推定排名，情感由局部关键词判断。可能漏掉别称、反讽和复杂语境。竞品领先只表示排序靠前。请核对下方原文。','Mean per answer. First 100, ranks 2–3 score 75, later 45, unranked 20, negative 5, absent 0. The highest scoring name match prevails. Numbering, bullet order and explicit first-choice phrases indicate position. Local keyword sentiment can miss aliases, irony or context. Ranking ahead does not prove lost sales. Review the originals below.')+'</p></section>'+
 '<section class="evidence"><div class="kicker">02　/　EVIDENCE</div><h2>'+t('逐问原文与推荐理由','Answers and supporting passages')+'</h2><div class="filters">'+['all','first','miss','risk'].map((v,i)=>'<button data-filter="'+v+'">'+t(['全部 10 问','有首选','有缺席','有负面'][i],['All 10','First picks','Omissions','Negative'][i])+'</button>').join('')+'<button id="expand">'+t('全部展开 / 收起','Expand / collapse')+'</button></div><p id="empty" hidden>'+t('无匹配问题','No matching questions')+'</p>'+c.questions.map((_,q)=>evidence(q)).join('')+'</section>'+
 '<section class="actions"><div class="kicker">03　/　PLAYBOOK</div><h2>'+t('下一步 · 10 条内容优化行动','10 content actions')+'</h2><ol>'+actions(rival)+'</ol></section>'+
 '<footer>GEO-Radar　/　'+(demo?t('合成样例，仅供演示','Synthetic demo only'):t('仅供诊断参考','Diagnostic use only'))+'</footer></main></div>';
 function apply(v){
   filter=v;let n=0;
   root().querySelectorAll('details').forEach(el=>{el.hidden=v!=='all'&&!el.dataset.flags.split(' ').includes(v);if(!el.hidden)n++});
   document.getElementById('empty').hidden=!!n;
   root().querySelectorAll('[data-filter]').forEach(el=>el.classList.toggle('selected',v===el.dataset.filter))
 }
 apply(filter);
 root().onclick=e=>{
   const b=e.target.closest('button');if(!b)return;
   if(b.id==='rlang'){
     const open=[...root().querySelectorAll('details[open]')].map(el=>el.id);
     l=l==='zh'?'en':'zh';render();open.forEach(x=>document.getElementById(x).open=true)
   }
   if(b.id==='back'&&back)back(l);
   if(b.id==='print')window.print();
   if(b.dataset.filter)apply(b.dataset.filter);
   if(b.id==='expand'){
     const els=[...root().querySelectorAll('details:not([hidden])')],on=els.some(el=>!el.open);
     els.forEach(el=>el.open=on)
   }
   if(b.dataset.q!==undefined){
     apply('all');const q=b.dataset.q;
     const el=document.getElementById('q'+q);el.open=true;
     (document.getElementById('a'+q+'m'+b.dataset.m)||el).scrollIntoView({block:'start'})
   }
 }
}
let saved=[];
window.addEventListener('beforeprint',()=>{
 saved=[...root().querySelectorAll('details')].map(el=>[el,el.open,el.hidden]);
 saved.forEach(([el])=>{el.open=true;el.hidden=false})
});
window.addEventListener('afterprint',()=>saved.forEach(([el,o,h])=>{el.open=o;el.hidden=h}));
function start(data,lang,jobId='',onBack=null){d=data;l=lang;back=onBack;id=jobId;filter='all';render();window.scrollTo(0,0)}
return {start,logo,esc}
})();
