from config import *
from urllib.request import Request,urlopen
import datetime as dt, json, concurrent.futures, pathlib, time
from zoneinfo import ZoneInfo
from urllib.parse import quote
MY=ZoneInfo('Asia/Kuala_Lumpur')
FRED={'SP500':'S&P 500','NASDAQCOM':'Nasdaq Composite','DJIA':'Dow Jones','NIKKEI225':'Nikkei 225','VIXCLS':'VIX',**SERIES,'CPIAUCNS':'US CPI','UNRATE':'US unemployment','PAYEMS':'US payrolls'}
for k in ['^VIX','^N225','GC=F','CL=F','DX-Y.NYB','MYR=X']: MARKETS.pop(k)
FEEDS.update({'Malaysia':'https://news.google.com/rss/search?q=Bursa+Malaysia+Bank+Negara+when:7d&hl=en-MY&gl=MY&ceid=MY:en','Fed policy':'https://www.federalreserve.gov/feeds/press_monetary.xml','US inflation':'https://www.bls.gov/feed/cpi.rss','US employment':'https://www.bls.gov/feed/empsit.rss'})
def url(k,now):
    if k in FRED:return 'https://fred.stlouisfed.org/graph/fredgraph.csv?id='+k
    if k in FEEDS:return FEEDS[k]
    return 'https://query1.finance.yahoo.com/v8/finance/chart/'+quote(k)+'?range=3mo&interval=1d'
def fetch(k,now):
    for attempt in range(2):
        try:
            with urlopen(Request(url(k,now),headers={} if k in FRED else {"User-Agent":"Mozilla/5.0 (compatible; PersonalMarketReview/1.0)"}),timeout=18) as r:
                data=r.read(5000000).decode('utf-8-sig')
                if not data.strip():raise ValueError()
                return data
        except Exception as e:
            if attempt:print(k,type(e).__name__,getattr(e,'code',''),flush=True)
            else:time.sleep(1)
def collect(now,news_only=False):
    keys=list(FEEDS) if news_only else [*FRED,*FEEDS,*MARKETS]
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        return dict(zip(keys,pool.map(lambda k:fetch(k,now),keys)))
ALT={'^GSPC':'SP500','^IXIC':'NASDAQCOM','^DJI':'DJIA','^N225':'NIKKEI225','^VIX':'VIXCLS'}
MARKETS.update({k:FRED[v] for k,v in ALT.items()})
