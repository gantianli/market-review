"""Public runner. Only encrypted fragments and generic publication metadata persist."""
import os, json, base64, hashlib, tempfile, gzip, sys, contextlib, io
from pathlib import Path
import datetime as dt
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sources import FRED, MARKETS, ALT
from desk import MY, FEEDS, readfeed, run, collect, DAY
from html import escape

def seal(text):
    public=serialization.load_pem_public_key(Path('recipient.pem').read_bytes())
    key=AESGCM.generate_key(bit_length=256)
    nonce=os.urandom(12)
    wrapped=public.encrypt(key,padding.OAEP(mgf=padding.MGF1(hashes.SHA256()),algorithm=hashes.SHA256(),label=None))
    encrypted=AESGCM(key).encrypt(nonce,gzip.compress(text.encode()),None)
    return [base64.b64encode(x).decode() for x in [wrapped,nonce,encrypted]]

def store(p,data):
    part=p.with_suffix('.tmp')
    part.write_text(json.dumps(data,separators=(',',':')))
    part.replace(p)

def plan(t):
    jobs=[]
    for ed,h in [('morning',8),('weekly',18),('evening',20)]:
        if ed=='weekly' and t.weekday()!=6:continue
        due=t.replace(hour=h,minute=0,second=0,microsecond=0)
        if due<=t<due+dt.timedelta(hours=3):jobs.append(ed)
    return jobs

def batch(raw,now,state):
    seen=state['seen']
    rows={}
    ok=0
    for k in FEEDS:
        try:found=list(readfeed(raw[k],now))
        except Exception:continue
        ok+=1
        for title,u,date in found:
            uid=hashlib.sha256(' '.join(title.casefold().split()).encode()).hexdigest()[:32]
            if uid in seen:continue
            seen[uid]=date[:10]
            if date>=state.get('since',(now-DAY).isoformat()) or state.get('daily'):
                rows[uid]=(title,u,date,k)
    if not ok:raise RuntimeError('All news sources failed')
    state['seen']={i:d for i,d in seen.items() if d>=(now-8*DAY).date().isoformat()}
    if rows:
        bits=[]
        for title,u,date,k in sorted(rows.values(),key=lambda x:x[2],reverse=True):
            tag='Late · ' if date<state.get('daily','') else ''
            bits.append(f'<p><small>{tag}{escape(k)} · {date[:16]}</small><br><a href="{escape(u)}" rel="noreferrer">{escape(title)}</a></p>')
        state['pending'].append(seal(''.join(bits)))
    return ok

def build(raw,now,editions,out):
    out.mkdir(exist_ok=True)
    mem=out/'queue.json'
    state=json.loads(mem.read_text()) if mem.exists() else dict(seen={},pending=[],since=(now-DAY).isoformat())
    ok=batch(raw,now,state)
    built=[]
    for ed in editions:
        if ed not in ['morning','evening','weekly']:raise ValueError()
        p=out/(ed+'.json')
        if p.exists() and json.loads(p.read_text())['day']==str(now.date()):continue
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stdout(io.StringIO()):
                run(ed,now,raw,Path(tmp))
            html=next(Path(tmp).glob('*.html')).read_text()
            data=json.loads(next(Path(tmp).glob('*-'+ed+'.json')).read_text())
            if len(data['rows'])<5:raise RuntimeError('Insufficient data')
            macro=['CPIAUCNS','UNRATE','PAYEMS']
            print('Usable series:',len(data['rows']),'of',len(FRED)+len(MARKETS)-len(ALT),'• macro data available:',[m for m in macro if m in data['rows']])
            gaps=[escape(k) for k in data['notes'] if 'feed unavailable' in k]
            if gaps:
                html=html.replace('</nav>','</nav><p><b>Coverage note</b> · '+ ' · '.join(gaps)+'. See dated figures in Rates &amp; economy.</p>',1)
            if os.environ.get('INITIAL_SAMPLE')=='yes':
                html=html.replace('<nav>', '<p><b>Launch sample</b> · Generated on demand outside the regular schedule.</p><nav>',1)
            blocks=[seal(html)]
            if ed!='weekly':
                blocks.extend(state['pending'])
                state['pending']=[]
                state['daily']=now.isoformat()
            store(p,dict(day=str(now.date()),blocks=blocks))
            built.append(ed)
    store(mem,state)
    print('Feeds readable:',ok,'of',len(FEEDS),'• built:',built or 'scan only')
    return built

def main():
    now=dt.datetime.now(MY)
    out=Path('sealed')
    jobs=[j for j in plan(now) if not (out/(j+'.json')).exists() or json.loads((out/(j+'.json')).read_text())['day']!=str(now.date())]
    preview='--preview' in sys.argv
    if preview:
        jobs=['morning','evening','weekly']
        out=Path('preview')
    elif os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and not jobs and not any(out.glob('*.json')):
        jobs=['morning','weekly']
        os.environ['INITIAL_SAMPLE']='yes'
    raw=collect(now,not jobs)
    build(raw,dt.datetime.now(MY),jobs,out)
if __name__=='__main__':main()
