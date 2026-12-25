import unittest, tempfile, json, datetime as dt
from pathlib import Path
from cloud import plan,build,MY,seal
from test_desk import feed
class Cloud(unittest.TestCase):
 def test_schedule(self):
    for hour,want in [(7,[]),(8,['morning']),(10,['morning']),(11,[]),(18,['weekly']),(20,['weekly','evening']),(21,['evening'])]:
        self.assertEqual(plan(dt.datetime(2026,12,27,hour,4,tzinfo=MY)),want)
 def test_protection(self):
    self.assertNotEqual(seal('title'),seal('title'))
 def test_queue(self):
    with tempfile.TemporaryDirectory() as folder:
        now=dt.datetime(2026,12,25,8,4,tzinfo=MY)
        raw={'ECB':feed(now,'unpublished headline')}
        for k in ('SP500','DJIA','DGS2','DGS10','VIXCLS'):
            raw[k]=f'observation_date,{k}\n2026-12-23,99\n2026-12-24,100'
        p=Path(folder)
        build(raw,now,[],p)
        self.assertEqual(len(json.loads((p/'queue.json').read_text())['pending']),1)
        self.assertEqual(build(raw,now,['morning'],p),['morning'])
        self.assertEqual(build(raw,now,['morning'],p),[])
        for f in p.iterdir():
            self.assertNotIn('unpublished headline',f.read_text())
            self.assertNotIn('example.com',f.read_text())
        self.assertFalse(json.loads((p/'queue.json').read_text())['pending'])
 def test_outage(self):
    with tempfile.TemporaryDirectory() as folder:
        with self.assertRaises(RuntimeError): build({},dt.datetime.now(MY),[],Path(folder))
        self.assertFalse(list(Path(folder).iterdir()))
