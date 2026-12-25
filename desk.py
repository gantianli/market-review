"""Private newspaper. Only built-in Python modules, no keys."""
from sources import *
from email.utils import parsedate_to_datetime
import hashlib,re,math,csv,io,xml.etree.ElementTree as ET,sys,os
from urllib.parse import urlsplit
from html import escape as e
P=pathlib.Path
DAY=dt.timedelta(days=1)
monthly=['CPIAUCNS','UNRATE','PAYEMS']

def valid(x):
    return x is not None and math.isfinite(float(x)) and float(x)>0

def prices(k,s,now):
    if k in FRED:
        rows=csv.DictReader(io.StringIO(s))
        return {d:float(r[k]) for r in rows if (d:=r[rows.fieldnames[0]])<now.date().isoformat() and r[k] not in ('','.','NA') and valid(r[k])}
    j=json.loads(s)['chart']['result'][0]
    if j['meta']['symbol'].upper()!=k.upper(): raise ValueError(k)
    z=ZoneInfo('UTC' if k.endswith('-USD') else j['meta']['exchangeTimezoneName'])
    local=now.astimezone(z)
    h={'Asia/Kuala_Lumpur':18,'Asia/Hong_Kong':17,'Asia/Shanghai':16,'Asia/Kolkata':17,'Asia/Singapore':18,'Asia/Tokyo':17,'Asia/Seoul':17,'America/New_York':17,'Europe/Zurich':19}.get(str(z),24)
    out={}
    for t,x in zip(j['timestamp'],j['indicators']['quote'][0]['close'],strict=True):
        d=dt.datetime.fromtimestamp(t,z).date()
        if valid(x) and (d<local.date() or (d==local.date() and local.hour>=h)):
            out[d.isoformat()]=float(x)
    return out

def pct(a,b):
    return (a/b-1)*100

def clean(rows,now):
    out={}
    for k,r in rows.items():
        dates=sorted(r)
        if len(r)<2 or (now.date()-dt.date.fromisoformat(dates[-1])).days>(75 if k in monthly else 6):continue
        out[k]={d:r[d] for d in dates[-26:]}
    return out

def merge(rows,notes):
    for alt,base in ALT.items():
        a,b=rows.pop(alt,{}),rows.get(base,{})
        if not a:continue
        common=sorted(a.keys()&b.keys())
        if common and abs(pct(a[common[-1]],b[common[-1]]))>.05:
            notes.append(base+' price conflict on '+common[-1]+'. Withheld.')
            rows.pop(base,None)
        elif max(a)>max(b,default=''):
            rows[base]=a
            notes.append(base+' uses Yahoo Finance through '+max(a)+'. FRED through '+max(b,default='unavailable')+'.')
        elif b and max(a)==max(b):notes.append(base+' matched across both feeds on '+max(b)+'.')

def readfeed(s,now):
    if '<!ENTITY' in s.upper():raise ValueError()
    root=ET.fromstring(s)
    if root.tag=='{http://www.w3.org/2005/Atom}feed':
        for item in root.findall('{*}entry'):
            d=dt.datetime.fromisoformat(item.findtext('{*}published')).astimezone(MY)
            u=item.find('{*}link').get('href')
            if urlsplit(u).scheme=='https' and now-7*DAY<=d<=now:
                yield item.findtext('{*}title')[:240],u,d.isoformat()
        return
    if root.find('channel') is None:raise ValueError()
    for item in root.findall('.//item'):
        try:
            d=parsedate_to_datetime(item.findtext('pubDate')).astimezone(MY)
            u=item.findtext('link').strip()
            title=' '.join(item.findtext('title').split())[:240]
            if not title or urlsplit(u).scheme not in ('http','https') or not urlsplit(u).hostname:continue
            if now-7*DAY<=d<=now:yield title,u,d.isoformat()
        except (TypeError,ValueError,AttributeError):continue

def ingest(state,raw,now,notes):
    for k in FEEDS:
        try:items=list(readfeed(raw[k],now))
        except Exception:
            notes.append(k+' feed unavailable')
            continue
        state['checks'][k]=now.isoformat()
        for title,u,date in items:
            uid=hashlib.sha256(re.sub(r'\W','',title.casefold()).encode()).hexdigest()[:24]
            state['news'].setdefault(uid,dict(title=title,url=u,date=date,source=k,found=now.isoformat(),sent=False))
    state['news']={i:n for i,n in state['news'].items() if dt.datetime.fromisoformat(n['found'])>=now-14*DAY}

def select(state,now,edition):
    items=sorted(state['news'].values(),key=lambda n:n['date'],reverse=True)
    if edition=='weekly':return [x for x in items if dt.datetime.fromisoformat(x['date'])>=now-7*DAY]
    first='daily' not in state
    last=state.get('daily',(now-DAY).isoformat())
    out=[]
    for n in items:
        if n['sent']:continue
        if not first or n['date']>=last:
            out.append(dict(n,late=n['date']<last))
        n['sent']=True
    state['daily']=now.isoformat()
    return out

def run(edition,now,raw,root=P('private')):
    root.mkdir(exist_ok=True,parents=True)
    file=root/'state.json'
    state=json.loads(file.read_text()) if file.exists() else dict(checks={},news={},history={})
    notes=[]
    ingest(state,raw,now,notes)
    if edition=='scan':
        for note in notes:print('::warning::'+note)
    if edition!='scan':
        rows={}
        for k in [*FRED,*MARKETS]:
            try:rows[k]=prices(k,raw[k],now)
            except Exception:pass
        rows=clean(rows,now)
        merge(rows,notes)
        for k,v in rows.items():
            if k in state['history'] and max(v)<max(state['history'][k]):
                notes.append(k+' feed rolled back. Using saved observations.')
            else:state['history'][k]=v
        saved=clean(state['history'],now)
        for k in ALT.values():
            if any(t.startswith(k+' price conflict') for t in notes):
                state['history'].pop(k,None)
            elif k in rows:
                state.setdefault('altUsed',{})[k]=any(t.startswith(k+' uses Yahoo') for t in notes)
        for k,v in saved.items():
            if k not in rows and not any(t.startswith(k+' price conflict') for t in notes):
                notes.append(k+' cached • '+max(v))
                if state.get('altUsed',{}).get(k):notes.append(k+' uses Yahoo Finance (cached).')
                rows[k]=v
            elif k in rows and max(rows[k])<max(v):rows[k]=v
        for k in (*FRED,*[m for m in MARKETS if m not in ALT]):
            if k not in rows:notes.append(k+' unavailable or insufficient completed observations.')
        if not any(k in rows for k in ['SP500','NASDAQCOM','DJIA','^HSI','^KLSE','NIKKEI225']):
            raise RuntimeError('No usable benchmark. Previous edition preserved.')
        data=dict(time=now.isoformat(),edition=edition,rows=rows,notes=notes,checks=state['checks'],news=select(state,now,edition))
        from render import page
        path=root/(now.strftime('%Y-%m-%d')+'-'+edition)
        if path.with_suffix('.html').exists():raise RuntimeError('Edition already exists')
        rendered=page(data)
        path.with_suffix('.json').write_text(json.dumps(data,ensure_ascii=False))
        path.with_suffix('.html').write_text(rendered)
        print(edition,len(rows),'series,',len(data['news']),'news items',notes)
    tmp=file.with_suffix('.tmp')
    tmp.write_text(json.dumps(state,ensure_ascii=False))
    tmp.replace(file)
if __name__=='__main__':
    ed=sys.argv[1]
    assert ed in ('scan','morning','evening','weekly')
    raw=collect(dt.datetime.now(MY),ed=='scan')
    if not any(raw.get(k) for k in FEEDS):print('::warning::All news feeds offline')
    run(ed,dt.datetime.now(MY),raw)
