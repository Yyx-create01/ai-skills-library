import copy
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from compare_snapshots import compare

class Snapshots(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/'baseline.db'
        self.s={'asin':'B0EXAMPLE1','observed_asin':'B0EXAMPLE1','identity_confirmed':True,
                'site':'US','delivery_context':'US-90001-confirmed','captured_at':'2026-11-13T09:00:00+08:00',
                'page_status':'ok','fields':{'title':'Example 1','price':'30 USD','seller':'Example'}}
    def next(self,**changes):
        s=copy.deepcopy(self.s);s['captured_at']='2026-11-14T09:00:00+08:00';s.update(changes);return s
    def stored(self):
        with closing(sqlite3.connect(self.db)) as c:return json.loads(c.execute('SELECT fields FROM baseline').fetchone()[0])
    def test_first_creates_without_alert(self):
        r=compare(self.s,self.db);self.assertEqual(r['status'],'baseline_created');self.assertEqual(r['changes'],[])
    def test_title_and_price_change_is_reported(self):
        compare(self.s,self.db);s=self.next();s['fields'].update(title='Example 2',price='31 USD')
        self.assertEqual({x['field'] for x in compare(s,self.db)['changes']},{'title','price'})
    def test_captcha_never_overwrites(self):
        compare(self.s,self.db);compare(self.next(page_status='captcha'),self.db);self.assertEqual(self.stored()['title'],'Example 1')
    def test_identity_mismatch_never_overwrites(self):
        compare(self.s,self.db);self.assertEqual(compare(self.next(observed_asin='B0EXAMPLE2'),self.db)['status'],'identity_review')
        self.assertEqual(self.stored()['title'],'Example 1')
    def test_missing_price_not_deleted(self):
        compare(self.s,self.db);s=self.next();s['fields']['price']=None
        r=compare(s,self.db);self.assertEqual(self.stored()['price'],'30 USD');self.assertIn('price',r['missing_fields'])
    def test_delivery_context_separate(self):
        compare(self.s,self.db);self.assertEqual(compare(self.next(delivery_context='JP-100-0001'),self.db)['status'],'baseline_created')
    def test_stale_snapshot_not_written(self):
        compare(self.next(),self.db);self.assertEqual(compare(self.s,self.db)['status'],'stale_snapshot')
    def test_false_buy_box_is_preserved(self):
        s=copy.deepcopy(self.s);s['fields']['buy_box']=False;compare(s,self.db);self.assertIs(self.stored()['buy_box'],False)
    def test_unconfirmed_first_run_does_not_create_db(self):
        self.s['identity_confirmed']=False;compare(self.s,self.db);self.assertFalse(self.db.exists())

if __name__=='__main__':unittest.main()
