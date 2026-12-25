from desk import *
import unittest,tempfile
from render import page
from email.utils import format_datetime
now=dt.datetime(2026,12,25,8,tzinfo=MY)
def feed(t,title='test',url='https://example.com/a'):
    return f'<rss><channel><item><pubDate>{format_datetime(t)}</pubDate><title>{title}</title><link>{url}</link></item></channel></rss>'
def data():
    return dict(checks={},news={})
class Test(unittest.TestCase):
 def test_late(self):
    a=data()
    select(a,now,'morning')
    ingest(a,{'ECB':feed(now-DAY)},now+DAY/4,[])
    b=select(a,now+DAY/2,'evening')
    self.assertTrue(b[0]['late'])
    self.assertEqual(select(a,now+DAY,'morning'),[])
 def test_duplicate(self):
    a=data()
    ingest(a,{'ECB':feed(now),'Earnings':feed(now)},now,[])
    self.assertEqual(len(a['news']),1)
 def test_weekly_distinct(self):
    a=data()
    ingest(a,{'ECB':feed(now)},now,[])
    self.assertEqual(len(select(a,now,'weekly')),1)
    self.assertEqual(len(select(a,now,'morning')),1)
 def test_unsafe(self):
    self.assertFalse(list(readfeed(feed(now,url='javascript:alert(1)'),now)))
 def test_future(self):
    self.assertFalse(list(readfeed(feed(now+DAY),now)))
 def test_rates(self):
    self.assertAlmostEqual(pct(105,100),5)
    self.assertEqual(prices('DGS10','observation_date,DGS10\n2026-12-22,5.02\n2026-12-23,.\n',now),{'2026-12-22':5.02})
 def test_incomplete(self):
    t=int(now.timestamp())
    raw=json.dumps({'chart':{'result':[{'meta':{'symbol':'^KLSE','exchangeTimezoneName':'Asia/Kuala_Lumpur'},'timestamp':[t-86400,t],'indicators':{'quote':[{'close':[1500,1600]}]}}]}})
    self.assertEqual(prices('^KLSE',raw,now),{'2026-12-24':1500})
 def test_conflict(self):
    r={'SP500':{'a':10},'^GSPC':{'a':11}}
    merge(r,[])
    self.assertFalse(r)
 def test_expiry(self):
    self.assertEqual(clean({'SP500':{'2026-11-01':3,'2026-11-02':2}},now),{})
 def test_failed_run(self):
    with tempfile.TemporaryDirectory() as td:
        root=P(td)
        run('morning',now,{'SP500':'observation_date,SP500\n2026-12-23,10\n2026-12-24,11','ECB':feed(now)},root)
        old=(root/'state.json').read_bytes()
        with self.assertRaises(RuntimeError):run('evening',now+10*DAY,{},root)
        self.assertEqual(old,(root/'state.json').read_bytes())
 def test_atom(self):
    s='<feed xmlns="http://www.w3.org/2005/Atom"><entry><published>2026-12-24T21:00:00Z</published><title>Inflation</title><link href="https://www.bls.gov/"/></entry></feed>'
    self.assertEqual(list(readfeed(s,now))[0][0],'Inflation')
