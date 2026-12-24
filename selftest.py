"""Offline acceptance suite. Only connects to a loopback test server."""
from http.client import HTTPConnection
import json, time, threading, unittest, secrets
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from app import server,export
from engine import analyze,enrich,metrics
from providers import validate,execute,query,request,Limiter,ENDPOINTS

def sample(lang='zh'):
    names=['澄屿咖啡','岚川咖啡','纸鹿咖啡','漫山咖啡','时岸咖啡'] if lang=='zh' else ['Cove Coffee','Fern Roasters','Paper Deer','Hilltop Coffee','Bay Brew']
    return dict(lang=lang,mode='demo',category='精品咖啡店' if lang=='zh' else 'specialty coffee',market='武汉' if lang=='zh' else 'Portland',names=names)
def fake_live():
    m=[dict(vendor=k,model='model-test',key=secrets.token_hex(18),input=2,output=4,
            protocol='responses' if k=='Grok' else 'chat') for k in ENDPOINTS]
    return dict(sample(),mode='live',currency='USD',parallel=4,qps=5,timeout=10,retries=1,models=m,confirm=True)
def success(m):
    text='1. 澄屿咖啡：推荐。'
    if m['protocol']=='responses':
        return 200,dict(output=[dict(type='message',content=[dict(type='output_text',text=text)])],usage=dict(input_tokens=125,output_tokens=75)),0
    return 200,dict(choices=[dict(message=dict(content=text))],usage=dict(prompt_tokens=125,completion_tokens=75)),0

class GeoTests(unittest.TestCase):
    def test_demo(self):
        for lang in ['zh','en']:
            cfg,models=validate(sample(lang));start=time.perf_counter()
            result=execute(cfg,models,lambda *a:self.fail('external call'))
            self.assertLess(time.perf_counter()-start,3)
            self.assertEqual((len(cfg['questions']),len(result['rows'])),(10,30))
            u=result['usage'];self.assertEqual((u['done'],u['failed'],u['cost']),(30,0,0))
            a=result['metrics'][0]
            self.assertEqual([a[k] for k in ('mentions','first','top3','score','negative')],[24,9,21,61.5,1])
            self.assertAlmostEqual(sum(x['share'] for x in result['metrics']),100,delta=.3)
            for row in result['rows']:
                for x in row['marks']:
                    if x['points']:self.assertIn(x['quote'],row['text'])
    def test_rank_and_tone(self):
        names=['Arc','Arc Plus','Zen','Nova','中原','尚风']
        row=enrich(dict(text='### 1. **Arc Plus** — reliable.\n2. Zen — great service.\n3. Arc\nAvoid Nova.\n另有中原。'),names)
        self.assertEqual(row['ahead'],['Arc Plus','Zen'])
        self.assertEqual([x['points'] for x in row['marks']],[75,100,75,5,20,0])
        self.assertEqual([x['tone'] for x in row['marks']],['neutral','positive','positive','negative','neutral','absent'])
        self.assertEqual(analyze('Arcade',names)[0]['points'],0)
        self.assertEqual(analyze('首选：尚风。',names)[-1]['rank'],1)
        self.assertEqual(analyze('Arc is my first choice.',names)[0]['rank'],1)
        self.assertEqual(analyze('第一名：中原，2、尚风',names)[-1]['rank'],2)
        self.assertEqual(analyze('1. Other Service — better than Arc.',names)[0]['rank'],None)
        self.assertEqual(analyze('4. Arc',names)[0]['points'],45)
        self.assertEqual(analyze('不推荐中原。',names)[-2]['points'],5)
    def test_missing(self):
        n=['A','B','C','D']
        rows=[enrich({'text':'1. B\n2. A'},n),{'error':'timeout'}]
        self.assertEqual(metrics(rows,n)[0]['mentionRate'],100)
        self.assertEqual(metrics([rows[1]],n),[])
        self.assertTrue(all(x['share']==0 for x in metrics([enrich({'text':'Other'},n)],n)))
    def test_bad_inputs(self):
        for opts in (dict(names=['a','b']),dict(names=['a','A','b','c']),dict(names=list('abcdefg')),dict(questions=['x']*10),dict(questions=['x']),dict(lang='de')):
            with self.assertRaises(ValueError):validate(dict(sample(),**opts))
        for opts in [dict(confirm=False),dict(qps=0),dict(parallel=7),dict(retries=4),dict(timeout=0)]:
            with self.assertRaises(ValueError):validate(dict(fake_live(),**opts))
        for change in [dict(vendor='unknown'),dict(key=''),dict(input=-1),dict(output=None),dict(model='')]:
            raw=fake_live();raw['models'][0].update(change)
            with self.assertRaises(ValueError):validate(raw)
    def test_custom_questions_and_export(self):
        bad='</script><img src=x onerror=alert(1)>'
        qs=['Q'+str(i)+bad for i in range(10)]
        cfg,m=validate(dict(sample(),names=[bad,'山','林','云'],questions=qs))
        doc=export(execute(cfg,m),'zh')
        self.assertEqual(cfg['questions'],qs)
        self.assertNotIn(bad,doc)
        self.assertIn('@media print',doc);self.assertIn('application/json',doc)
    def test_protocol_and_hosts(self):
        cfg,models=validate(fake_live())
        with patch('providers.http.client.HTTPSConnection') as con:
            reply=con.return_value.getresponse.return_value
            reply.status=200;reply.getheader.return_value='0'
            for m in models:
                reply.read.return_value=json.dumps(success(m)[1]).encode()
                r=request(m,'Q',10)
                self.assertEqual(r[0],200)
                self.assertEqual(con.call_args.args[0],ENDPOINTS[m['vendor']][0])
                method,path,body,headers=con.return_value.request.call_args.args
                self.assertEqual(method,'POST')
                self.assertTrue(headers['Authorization'].startswith('Bearer '))
                self.assertNotIn(m['key'].encode(),body)
                obj=json.loads(body)
                if m['protocol']=='responses':
                    self.assertEqual(obj['input'],'Q');self.assertEqual(path,'/v1/responses')
                else:
                    self.assertEqual(obj['messages'],[{'role':'user','content':'Q'}])
                    self.assertTrue(path.endswith('/chat/completions'))
    def test_parallel_cost_progress(self):
        cfg,models=validate(fake_live())
        lock=threading.Lock();counter=peak=0;updates=[]
        def send(m,q,t):
            nonlocal counter,peak
            with lock:counter+=1;peak=max(peak,counter)
            time.sleep(.025)
            with lock:counter-=1
            return success(m)
        result=execute(cfg,models,send,updates.append)
        u=result['usage']
        self.assertEqual((u['input'],u['output'],u['done'],u['failed']),(6250,3750,50,0))
        self.assertAlmostEqual(u['cost'],.0275)
        self.assertTrue(1<peak<=4)
        self.assertEqual([u['done'] for u in updates],list(range(51)))
        html=export(result,'en')
        self.assertTrue(all(m['key'] not in html for m in models))
    def test_throttle(self):
        gate=Limiter(5);start=time.monotonic()
        with ThreadPoolExecutor(3) as ex:list(ex.map(lambda _:gate.wait(),range(3)))
        self.assertGreaterEqual(time.monotonic()-start,.38)
    def test_retry_and_failures(self):
        cfg,models=validate(fake_live());m=models[0]
        class Instant:
            def wait(self):pass
        def run(results):
            def send(*args):
                entry=results.pop(0)
                if isinstance(entry,Exception):raise entry
                return entry
            with patch('providers.time.sleep'):
                return query(cfg,m,0,0,Instant(),send)
        for failure in [TimeoutError(),(429,{},1),(503,{},0)]:
            row=run([failure,success(m)])
            self.assertEqual(row['attempts'],2);self.assertEqual(row['marks'][0]['rank'],1)
        row=run([(401,{},0)])
        self.assertEqual(row['error'],'HTTP 401');self.assertEqual(row['attempts'],1)
        row=run([TimeoutError(),TimeoutError()]);self.assertEqual(row['error'],'timeout')
        row=run([(200,{},0)]);self.assertEqual(row['error'],'response')
        item=success(m)[1];item.pop('usage')
        item['choices'][0]['message']['content']+=m['key']
        row=run([(200,item,0)])
        self.assertTrue(row['unknown']);self.assertNotIn(m['key'],row['text'])
    def test_server(self):
        s=server();thread=threading.Thread(target=s.serve_forever,kwargs={'poll_interval':.02});thread.start()
        def http(path,body=None,origin=None):
            conn=HTTPConnection(s.host,timeout=5)
            try:
                if body:conn.request('POST',path,json.dumps(body).encode(),{'X-GEO':'local','Origin':origin or 'http://'+s.host})
                else:conn.request('GET',path)
                res=conn.getresponse()
                return res.status,res.read().decode()
            finally:conn.close()
        try:
            self.assertEqual(http('/start',sample(),'null')[0],403)
            self.assertEqual(http('/start',dict(sample(),names=[]))[0],400)
            code,job=http('/start',sample());self.assertEqual(code,202)
            idx=json.loads(job)['id']
            for _ in range(100):
                status=json.loads(http('/status/'+idx)[1])
                if status['state']=='done':break
                time.sleep(.02)
            self.assertEqual(status['state'],'done')
            self.assertEqual(len(status['data']['rows']),30)
            code,html=http('/export/'+idx+'/zh')
            self.assertEqual(code,200);self.assertIn('Report.start',html)
            self.assertEqual(http('/export/bad/zh')[0],404)
        finally:s.shutdown();s.server_close();thread.join()

if __name__=='__main__':unittest.main(verbosity=2)
