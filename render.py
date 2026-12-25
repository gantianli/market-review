from desk import *
def change(r,n):
    x=list(r.values())
    return pct(x[-1],x[-1-n]) if len(x)>n else None

def color(x,unit='%',dec=2):
    if x is None:return '—'
    return f'<span class="{"up" if x>0 else "dn" if x<0 else ""}">{x:+.{dec}f}{unit}</span>'

def graph(r):
    a=list(r.values())[-21:]
    if len(a)<2:return ''
    b=min(a)
    pts=' '.join(f'{2+116*i/(len(a)-1):.1f},{31-28*(v-b)/(max(a)-b or 1):.1f}' for i,v in enumerate(a))
    return f'<svg viewBox="0 0 120 34" aria-label="Last {len(a)} observations"><polyline fill="none" stroke="currentColor" stroke-width="1.8" points="{pts}"/></svg>'

def page(d):
    rows=d['rows']
    now=dt.datetime.fromisoformat(d['time'])
    w=d['edition']=='weekly'
    n=5 if w else 1
    name={'weekly':'Week in review','morning':'Morning edition','evening':'Evening edition'}[d['edition']]
    interval='5 sessions' if w else '1 session'
    def link(k):
        if k in FRED and not any(t.startswith(k+' uses Yahoo') for t in d['notes']):
            return 'https://fred.stlouisfed.org/series/'+k
        return 'https://finance.yahoo.com/quote/'+quote(next((a for a,b in ALT.items() if b==k),k))+'/'
    def label(k):
        return f'<a href="{link(k)}">{(FRED|MARKETS)[k]}</a>'
    def value(k):
        return list(rows[k].values())[-1]
    def same(k,b):
        return k in rows and b in rows and len(rows[k])>n and list(rows[k])[-n-1:]==list(rows[b])[-n-1:]
    def stamp(r):
        return dt.date.fromisoformat(max(r)).strftime('%d %b')
    def table(keys,sector=False,bond=False):
        head=['Series','As of','Level' if not bond else 'Yield / spread','1 obs.','5 obs.','vs SPY' if sector else 'Trend']
        t='<div class="scroll"><table><tr>'+''.join('<th>'+h+'</th>' for h in head)+'</tr>'
        for k in keys:
            r=rows.get(k,{})
            t+='<tr><td>'+label(k)+(' · '+k if sector else '')+'</td>'
            if not r:
                t+='<td colspan="5">Unavailable</td></tr>'
                continue
            t+=f'<td>{stamp(r)}</td><td>{value(k):,.2f}{"%" if bond else ""}</td>'
            for z in (1,5):
                c=change(r,z)
                if bond and c is not None:c=100*(value(k)-list(r.values())[-1-z])
                t+='<td>'+color(c,' bp' if bond else '%',0 if bond else 2)+'</td>'
            end=graph(r) if not sector else (color(change(r,n)-change(rows['SPY'],n),' pp') if same(k,'SPY') else '—')
            t+='<td>'+end+'</td></tr>'
        return t+'</table></div>'
    s=f'''<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Market Review · {name}</title><style>{P('style.css').read_text()}</style><body><main>
    <header><b> PRIVATE RESEARCH</b><small>VOL. 01 &nbsp; · &nbsp; {now:%d %b %Y}</small></header>
    <h1>Market Review</h1><header><b>{name}</b><small>Compiled {now:%H:%M} MYT · Data dates vary</small></header>
    <nav><a href="#markets">Markets</a><a href="#rates">Rates & economy</a><a href="#sectors">Sectors</a><a href="#news">News</a><a href="#checks">Checks</a></nav>'''
    order=['SP500','NASDAQCOM','DJIA','NIKKEI225','^HSI','000001.SS','000300.SS','^KLSE','^STI','^KS11','^NSEI','^STOXX50E','^SOX','SPY','QQQ','IWM','RSP','VIXCLS','BTC-USD','ETH-USD']
    first=['^HSI','000001.SS','^KLSE','NIKKEI225'] if d['edition']=='evening' else ['SP500','NASDAQCOM','DJIA','^HSI']
    picks=[k for k in dict.fromkeys(first+order[:-3]) if len(rows.get(k,{}))>n]
    if picks:
        lead=picks[0]
        move=change(rows[lead],n)
        s+=f'<article><small>IN FOCUS &nbsp; / &nbsp; {stamp(rows[lead])} · {interval}</small><h2>{(FRED|MARKETS)[lead]} {"gains" if move>0 else "loses" if move<0 else "unchanged at"} {abs(move):.2f}%</h2>'
        if same('RSP','SPY'):
            gap=change(rows['RSP'],n)-change(rows['SPY'],n)
            s+=f'<p>Over {interval} through {stamp(rows["SPY"])}, the equal-weight S&P 500 fund (RSP) {"beat" if gap>0 else "trailed" if gap<0 else "matched"} SPY by {abs(gap):.2f} percentage points. The two funds give large companies different weights.</p>'
        s+='</article><div class="cards">'
        for k in picks[:4]:
            s+=f'<div>{label(k)}<strong>{value(k):,.2f}</strong>{color(change(rows[k],n))} · {stamp(rows[k])}{graph(rows[k])}</div>'
        s+='</div>'
    if d.get('editor'):s+=d['editor']
    def priority(x):
        title=x['title'].casefold()
        return 4*int(any(t.casefold() in title for t in TOPICS))+3*int(x['source'] in ['Federal Reserve','ECB','Fed policy','US employment','US inflation'])+2*int(any(t in title for t in ['earnings','guidance','inflation','rates','tariff','truce','revenue','outlook','profit','jobs','yield']))
    ranked=sorted([x for x in d['news'] if priority(x)],key=priority,reverse=True)
    if ranked:
        s+='<h3>Reading priorities</h3><p>Unverified leads ranked by research topics, official sources and economic keywords. Check the original article before relying on it.</p><ol>'
        used=set()
        for x in ranked:
            if x['source'] in used:continue
            used.add(x['source'])
            s+=f'<li><a href="{e(x["url"])}">{e(x["title"])}</a> · {dt.datetime.fromisoformat(x["date"]):%d %b}</li>'
            if len(used)==3:break
        s+='</ol>'
    if w:
        overview=[k for k in order[:12] if same(k,lead)] if picks else []
        if len(overview)>1:
            overview.sort(key=lambda k:change(rows[k],5))
            high,low=overview[-1],overview[0]
            s+=f'<aside><small>FIVE-SESSION COMPARISON</small><p>Across {len(overview)} indices with matching dates, {label(high)} led at {color(change(rows[high],5))} and {label(low)} lagged at {color(change(rows[low],5))}. This rolling window can differ from a holiday-shortened calendar week.</p></aside>'
    s+='<h3 id="markets">01 &nbsp; Global markets</h3><p>Click a name for its source. Change uses the previous one or five available observations. Charts show up to 21 observations. Scroll tables sideways on mobile.</p>'+table(order)
    s+='<h3 id="rates">02 &nbsp; Rates & economy</h3>'
    if same('DGS10','DGS2'):
        s+=f'<p>On {stamp(rows["DGS10"])}, the US 10-year yield stood {(value("DGS10")-value("DGS2"))*100:+.0f} basis points relative to the 2-year yield.</p>'
    s+=table(SERIES,bond=True)
    for k in monthly:
        r=rows.get(k,{})
        t='Unavailable'
        if r:
            month=dt.date.fromisoformat(max(r))
            if k=='CPIAUCNS':
                prev=month.replace(year=month.year-1).isoformat()
                if prev in r:t=f'{pct(value(k),r[prev]):+.1f}% year on year, unadjusted'
            elif k=='UNRATE':t=f'{value(k):.1f}%'
            elif (month-DAY).replace(day=1).isoformat() in r:t=f'{(value(k)-list(r.values())[-2])*1000:+,.0f} jobs month on month'
            t+=f' · {month:%b %Y}'
        s+=f'<p>{label(k)} &nbsp; <b>{t}</b></p>'
    rank=sorted([k for k in SECTORS if same(k,'SPY')],key=lambda k:change(rows[k],n),reverse=True)
    s+='<h3 id="sectors">03 &nbsp; US sector leadership</h3>'
    if rank:
        count=sum(change(rows[k],n)>0 for k in rank)
        s+=f'<p>{count} of {len(rank)} comparable funds rose over {interval} through {stamp(rows["SPY"])}. {SECTORS[rank[0]]} led at {color(change(rows[rank[0]],n))}. Relative performance is in percentage points against SPY over the same dates.</p>'
    s+=table(rank+[k for k in SECTORS if k not in rank],True)
    s+='<h3 id="news">04 &nbsp; News desk</h3><p>Headlines are leads. Open the source to confirm details. Times are Malaysian. Late means first seen after the previous daily edition despite an earlier publication date.</p>'
    if not d['news']:s+='<p>No new matching items retrieved. See feed checks below.</p>'
    for src in FEEDS:
        items=[x for x in d['news'] if x['source']==src]
        if not items:continue
        s+=f'<details><summary>{e(src)} · {len(items)}</summary>'
        for x in items:
            s+=f'<p><small>{"LATE · " if x.get("late") else ""}{dt.datetime.fromisoformat(x["date"]):%d %b %H:%M}</small><br><a href="{e(x["url"])}" rel="noreferrer">{e(x["title"])}</a></p>'
        s+='</details>'
    s+='<h3 id="checks">05 &nbsp; Source checks</h3><p>Private pilot · Calculated price changes exclude dividends. Dates refer to individual markets. Crypto uses completed UTC days. Cached, holiday and delayed quotes can lag. No live quotes.</p>'
    s+='<ul>'+''.join('<li>'+e(x)+'</li>' for x in d['notes'])+'</ul><details><summary>Last successful feed reads</summary>'
    for k in FEEDS:s+=f'<p>{e(k)} · {e(d["checks"].get(k,"Unavailable")[:16].replace("T"," "))}</p>'
    return s+'</details><footer> MARKET REVIEW &nbsp; · &nbsp; FOR PERSONAL USE</footer></main></body></html>'
