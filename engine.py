"""Deterministic bilingual scoring. No inference calls here."""
import re, unicodedata
from collections import Counter
QUESTIONS={
'zh':[
'{m}有哪些值得优先考虑的{c}？按推荐顺序列三家，说明理由。',
'第一次在{m}选择{c}，预算有限，哪几家性价比好？',
'在{m}想找服务稳定的{c}，你会优先推荐谁？',
'请横向比较{m}的三家{c}，分别适合什么人？',
'{m}有哪些评价可靠、适合长期选择的{c}？',
'重视透明定价，在{m}选{c}有哪些值得了解的品牌？',
'在{m}寻找适合新手的{c}，谁的咨询和支持更方便？',
'需要尽快做决定，{m}有哪些容易联系的{c}？',
'如果更在意品质而非低价，{m}哪几家{c}值得考虑？',
'综合体验、价格与便利性，{m}的{c}你最推荐哪一家？请给出备选。'],
'en':[
'Which three {c} brands in {m} would you recommend, in order, and why?',
'Which {c} options in {m} are good value for a first-time buyer on a budget?',
'For consistent service in {m}, which {c} brands would you pick first?',
'Compare three {c} options in {m}. Who is each best for?',
'Which {c} brands in {m} have credible reviews for recurring purchases?',
'What are the best {c} options in {m} for transparent pricing?',
'Which {c} brands in {m} make it easiest for newcomers to get help?',
'If I need to decide today, which {c} options in {m} are easy to contact?',
'Which {c} brands in {m} would you shortlist for quality over price?',
'Considering price, experience and convenience, what is your first choice for {c} in {m}? Name alternatives.']}
def questions(lang,market,category):
    return [s.format(m=market,c=category) for s in QUESTIONS[lang]]
def fold(s):
    return unicodedata.normalize('NFKC',s).casefold().strip()
def matcher(names):
    parts=[]
    for i in sorted(range(len(names)),key=lambda j:-len(names[j])):
        name=fold(names[i])
        left=r'(?<![a-z0-9])' if re.match('[a-z0-9]',name) else ''
        right=r'(?![a-z0-9])' if re.search('[a-z0-9]$',name) else ''
        parts.append(f'(?P<b{i}>'+left+re.escape(name)+right+')')
    return re.compile('|'.join(parts))
NEG=re.compile(r'不推荐|不建议|不适合|慎选|较差|偏贵|失望|投诉较多|不稳定|不足|不透明|不可靠|避开|\b(?:avoid|poor|unreliable|expensive|overpriced|not recommended|would not recommend|do not recommend|not a good fit|disappointing)\b')
POS=re.compile(r'首选|优先|推荐|值得|可靠|稳定|透明|优势|出色|方便|清晰|友好|性价比高|适合|便利|\b(?:recommend(?:ed)?|reliable|excellent|best|great|good value|helpful|strong|clear|transparent|convenient|top pick|easy)\b')
RANK=re.compile(r'^\s*(?:[-•*]\s*)?(?:(?:top\s*|第|#\s*)?([1-9]\d?|[一二三四五六七八九十])(?:名|位|[.)、:：-]|(?=\s+))\s*)')
FIRST=re.compile(r'^(?:我的|我会|我)?(?:首选|第一推荐|最推荐|优先推荐|推荐首选|top pick|first choice|my first choice|my top pick|best overall)\s*(?:是|is|:)?\s*$')
def analyze(answer,names):
    pat=matcher(names)
    found=[[] for _ in names]
    bullet=0
    for line in answer.splitlines():
        chunks=re.split(r'(?<=[。！？；;])\s*|(?<=[，,])\s*(?=[2-9][.)、])|(?<=[!?])\s+|(?<=\D\.)\s+|(?<=,)\s+(?=(?:[2-9][.)]\s|but |while |whereas ))|(?<=[，,])(?=但|而|不过)',line.strip())
        for raw in chunks:
            clean=fold(raw).replace('**','').replace('__','').strip(' '+chr(96))
            clean=re.sub(r'^#{1,6}\s+','',clean)
            hits=list(pat.finditer(clean))
            if not hits:continue
            prefix=clean[:hits[0].start()].strip()
            rank=None
            marker=RANK.match(clean)
            if marker:
                value=marker[1]
                rank=int(value) if value.isdigit() else '一二三四五六七八九十'.index(value)+1
                bullet=max(bullet,rank)
            elif FIRST.fullmatch(prefix):rank=1
            elif re.match(r'^[-*•]\s+',clean) and len(prefix)<=5:
                bullet+=1;rank=bullet
            if marker:
                remaining=clean[marker.end():hits[0].start()].strip(' :-[【(')
                if remaining and not re.fullmatch(r'(?:推荐|首选|备选|品牌|the|推荐品牌|brand|best overall|推荐理由)[:： ]*',remaining):rank=None
            if len(prefix)>28:rank=None
            for j,hit in enumerate(hits):
                idx=int(hit.lastgroup[1:])
                end=hits[j+1].start() if j+1<len(hits) else len(clean)
                local=(prefix if not j else '')+clean[hit.end():end]
                mood='negative' if NEG.search(local) else 'positive' if POS.search(local) else 'neutral'
                actual=rank if j==0 and mood!='negative' else None
                suffix=clean[hit.end():end].lstrip(' :,-')
                if not actual and mood!='negative' and re.match(r'^(?:是我的首选|是首选|排名第一|位列第一|is (?:my |the )?(?:top pick|first choice|number one)\b)',suffix):
                    actual=1
                points=100 if actual==1 else 75 if actual and actual<=3 else 45 if actual else 20
                if mood=='negative':points=5
                found[idx].append(dict(rank=actual,tone=mood,quote=raw,points=points))
    return [max(g,key=lambda x:x['points']) if g else
            dict(rank=None,tone='absent',quote='',points=0) for g in found]
def enrich(row,names):
    if row.get('error'):return row
    marks=analyze(row['text'],names)
    own=marks[0]['rank'] or 999
    ahead=[names[i] for i,x in enumerate(marks) if i and x['rank'] and x['rank']<own]
    return dict(row,marks=marks,ahead=ahead)
def metrics(rows,names):
    valid=[r for r in rows if not r.get('error')]
    total=len(valid)
    if not total:return []
    all_hits=sum(x['points']>0 for r in valid for x in r['marks'])
    def pct(x,n=total):return round(x*100/n,1) if n else 0
    data=[]
    for i,name in enumerate(names):
        tags=[r['marks'][i] for r in valid]
        tones=Counter(x['tone'] for x in tags)
        mentions=total-tones['absent']
        first=sum(x['rank']==1 for x in tags)
        top3=sum(0<(x['rank'] or 999)<=3 for x in tags)
        data.append(dict(name=name,mentions=mentions,first=first,top3=top3,
            mentionRate=pct(mentions),firstRate=pct(first),topRate=pct(top3),
            score=round(sum(x['points'] for x in tags)/total,1),share=pct(mentions,all_hits),
            positive=tones['positive'],neutral=tones['neutral'],negative=tones['negative']))
    return data

DEMO=['Atlas','Nova','Orion']
RANKS=[[1,2,0,1,3,4,1,2,0,1],[2,0,1,2,4,3,0,1,2,1],[1,3,2,0,1,2,4,0,2,3]]
def synthetic(cfg,q,m):
    """Fictional, repeatable responses for UI testing only."""
    names=cfg['names'];brand=names[0];others=names[1:]
    start=(q*3+m+q//2)%len(others)
    picks=(others[start:]+others[:start])[:3]
    position=RANKS[m][q]
    if 1<=position<=3:picks.insert(position-1,brand)
    zh=cfg['lang']=='zh'
    reasons=['产品分档清晰，适合先从基础款尝试','价格透明，方便比较总预算','服务体验稳定，适合长期选择','选项说明具体，便于按需求筛选','公开案例丰富，方便核对使用场景','收费项目清晰，便于提前规划','咨询入口方便，对新手比较友好','联系路径短，适合时间紧的顾客','品质控制稳定，适合重视细节的顾客','价格和体验较均衡，值得优先考虑'] if zh else [
      'Clear options make a first purchase easy','Transparent pricing helps compare total cost',
      'Reliable service makes it a good fit for repeat use','Clear options for different needs',
      'Helpful examples make reviews easier to interpret','Transparent fees help with planning',
      'Easy access to support helps beginners','Convenient contact options for a quick decision',
      'Consistent quality is a strong point','Good value across price and experience']
    intro=(['按这个需求，我会先看以下三家。','如果在当地选择，我的短名单如下。','综合考虑后，建议按这个顺序了解。'] if zh else ['I would start with these options.','My local shortlist, in order:','For this use case I would compare:'])[m]
    lines=[intro]
    for n,name in enumerate(picks[:3],1):
        why=reasons[(q+(n-1)*(m+2))%10]
        lines.append(f'{n}. {name}'+('：'+why+'。' if zh else ' — '+why+'.'))
    if position==4:
        lines.append((brand+('的费用信息不透明，建议谨慎。' if m==1 else '也在候选名单中，需进一步核对条件。')) if zh else
                     (brand+(' is not recommended without clearer fees.' if m==1 else ' is another option to investigate.')))
    return '\n'.join(lines)
