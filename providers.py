"""Fixed destinations; API secrets never become job fields or files."""
import http.client, json, threading, time, math, re
from decimal import Decimal
from engine import DEMO, synthetic, enrich, metrics, fold, questions
from concurrent.futures import ThreadPoolExecutor,as_completed
from datetime import datetime,timezone,timedelta

# New OpenAI-compatible destinations can be registered here, not via untrusted requests.
ENDPOINTS={
 'DeepSeek':('api.deepseek.com','/chat/completions'),
 'Doubao':('ark.cn-beijing.volces.com','/api/v3/chat/completions'),
 'Kimi':('api.moonshot.cn','/v1/chat/completions'),
 'OpenAI':('api.openai.com','/v1/chat/completions'),
 'Grok':('api.x.ai','/v1/chat/completions')}
def stamp():return datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='seconds')

def valid(cond):
    if not cond:raise ValueError('invalid')

def clean(v,n):
    valid(isinstance(v,str) and 0<len(v.strip())<=n and not re.search(r'[\x00-\x1f]',v))
    return v.strip()

def validate(raw):
    lang=raw['lang'];mode=raw['mode']
    valid(lang in ('zh','en') and mode in ('demo','live'))
    cat=clean(raw['category'],90);place=clean(raw['market'],90)
    names=[clean(n,60) for n in raw['names']]
    valid(isinstance(raw['names'],list) and 4<=len(names)<=6 and len(set(map(fold,names)))==len(names))
    qs=raw.get('questions') or questions(lang,place,cat)
    valid(isinstance(qs,list) and len(qs)==10)
    qs=[clean(q,360) for q in qs]
    valid(len(set(map(fold,qs)))==10)
    cfg=dict(lang=lang,mode=mode,names=names,market=place,category=cat,questions=qs,started=stamp())
    if mode=='demo':
        return dict(cfg,models=DEMO,currency='CNY',parallel=3,timeout=10,qps=1,retries=0),[{} for _ in DEMO]
    valid(raw.get('confirm') is True)
    for k,lo,hi in [('parallel',1,6),('timeout',5,120),('qps',1,5),('retries',0,3)]:
        v=raw[k];valid(type(v) is int and lo<=v<=hi);cfg[k]=v
    valid(raw['currency'] in ('USD','CNY'));cfg['currency']=raw['currency']
    valid(isinstance(raw['models'],list) and 1<=len(raw['models'])<=5)
    configs=[];labels=[]
    for item in raw['models']:
        vendor=item['vendor'];valid(vendor in ENDPOINTS)
        model=clean(item['model'],100);key=clean(item['key'],600)
        valid(re.fullmatch(r'[!-~]+',key) and re.fullmatch(r'[A-Za-z0-9_.:@/-]+',model))
        protocol=item.get('protocol','chat')
        valid(protocol=='chat' or (protocol=='responses' and vendor in ('OpenAI','Grok')))
        prices=[]
        for field in ('input','output'):
            p=item.get(field)
            valid(type(p) in (int,float) and math.isfinite(p) and 0<=p<=1e6)
            prices.append(p)
        label=vendor+' / '+model
        valid(label not in labels)
        labels.append(label)
        configs.append(dict(vendor=vendor,model=model,key=key,protocol=protocol,prices=prices))
    cfg['models']=labels
    cfg['pricing']=[dict(protocol=p['protocol'],rates=p['prices']) for p in configs]
    for c in configs:
        valid(c['key'] not in json.dumps(cfg,ensure_ascii=False))
    return cfg,configs

class Limiter:
    def __init__(self,rate):
        self.next=0;self.lock=threading.Lock();self.rate=rate
    def wait(self):
        with self.lock:
            delay=self.next-time.monotonic()
            if delay>0:time.sleep(delay)
            self.next=time.monotonic()+1/self.rate

def request(model,prompt,timeout):
    host,path=ENDPOINTS[model['vendor']]
    if model['protocol']=='responses':
        path='/v1/responses'
        body=dict(model=model['model'],input=prompt,store=False)
    else:
        body=dict(model=model['model'],messages=[dict(role='user',content=prompt)],stream=False)
    conn=http.client.HTTPSConnection(host,timeout=timeout)
    try:
        conn.request('POST',path,json.dumps(body,ensure_ascii=False).encode(),{
            'Content-Type':'application/json','Authorization':'Bearer '+model['key']})
        r=conn.getresponse()
        delay=r.getheader('Retry-After','')
        if r.status!=200:return r.status,{},int(delay) if delay.isdigit() else 0
        raw=r.read(2_000_001)
        if len(raw)>2_000_000:return 413,{},0
        return 200,json.loads(raw),0
    finally:conn.close()

def unpack(blob,model):
    if model['protocol']=='responses':
        if blob.get('status','completed')!='completed':raise ValueError()
        answer='\n'.join(c['text'] for x in blob['output'] if x['type']=='message'
                         for c in x['content'] if c['type']=='output_text')
    else:
        item=blob['choices'][0]
        if item.get('finish_reason') in ('length','content_filter'):raise ValueError()
        answer=item['message']['content']
    valid(isinstance(answer,str) and answer.strip() and len(answer)<=40000)
    return answer.replace(model['key'],'[redacted]')

def billing(blob,model):
    usage=blob.get('usage') or {}
    a=usage.get('prompt_tokens',usage.get('input_tokens'))
    b=usage.get('completion_tokens',usage.get('output_tokens'))
    if any(type(v)!=int or not 0<=v<=10**10 for v in (a,b)):return {'unknown':True}
    price=sum(Decimal(str(p))*t for p,t in zip(model['prices'],(a,b)))/1000000
    return dict(input=a,output=b,cost=float(price))

def query(cfg,model,q,m,limiter,send):
    row=dict(q=q,m=m,attempts=0)
    if cfg['mode']=='demo':
        row.update(text=synthetic(cfg,q,m),input=0,output=0,cost=0)
        return enrich(row,cfg['names'])
    for attempt in range(1,cfg['retries']+2):
        row['attempts']=attempt;wait=0
        limiter.wait()
        try:
            code,blob,wait=send(model,cfg['questions'][q],cfg['timeout'])
            if code==200:
                row.update(billing(blob,model))
                row['text']=unpack(blob,model)
                return enrich(row,cfg['names'])
            error='HTTP '+str(int(code))
            if code not in (408,429,500,502,503,504):break
        except (TimeoutError,OSError,http.client.HTTPException) as e:
            error='timeout' if isinstance(e,TimeoutError) else 'network'
        except Exception:
            error='response';break
        if attempt<=cfg['retries']:
            if wait>60:break
            time.sleep(max(wait,.5*2**(attempt-1)))
    if 'cost' not in row:row['unknown']=True
    return dict(row,error=error)

def execute(cfg,configs,send=request,progress=lambda x:None):
    rows=[];n=len(configs)
    status=dict(done=0,total=n*10,input=0,output=0,cost=0,unknown=0,failed=0,retried=0)
    gates={x.get('vendor'):Limiter(cfg['qps']) for x in configs}
    progress(dict(status))
    with ThreadPoolExecutor(max_workers=cfg['parallel']) as pool:
        tasks={pool.submit(query,cfg,c,q,m,gates[c.get('vendor')],send):(q,m)
               for q in range(10) for m,c in enumerate(configs)}
        for future in as_completed(tasks):
            q,m=tasks[future]
            try:r=future.result()
            except Exception:r=dict(q=q,m=m,error='response',unknown=True)
            rows.append(r);status['done']+=1
            for k in ('input','output','cost','unknown'):status[k]+=r.get(k,0)
            status['failed']+=int(bool(r.get('error')))
            status['retried']+=max(0,r.get('attempts',1)-1)
            progress(dict(status))
    rows.sort(key=lambda r:(r['q'],r['m']))
    status['cost']=round(status['cost'],10)
    return dict(cfg=cfg,finished=stamp(),usage=status,rows=rows,
                metrics=metrics(rows,cfg['names']))
