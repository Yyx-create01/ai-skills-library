import copy
import csv
import json
import io
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import decision_policy as dp
import finalize_search_term_report as fin

SKILL=Path(__file__).resolve().parents[1]

class UnifiedPolicy(unittest.TestCase):
    def setUp(self):
        self.meta={'has_orders_data':True,'target_acos':.2,'baseline':{'cvr':.05},
                   'decision_policy':{'currency':'USD','average_order_value':30,'attribution_mature':True,'baseline_reliable':True}}
        self.term={'search_term':'phone case','root_id':'case','match_types':['BROAD'],
                   'metrics':{'total':{'clicks':2,'spend':1,'orders':0,'sales':0,'cvr':0,'acos':None}}}
        self.cls={'category':'core_category_term','relevance':'high','source':'root'}
    def rec(self,spend=None,orders=None):
        if spend is not None:self.term['metrics']['total']['spend']=spend
        if orders is not None:self.term['metrics']['total']['orders']=orders
        return fin.decide_term(self.term,None,self.cls,self.meta)
    def test_default_cpa_6_warning_6_stop_12(self):
        b=self.rec()['budget'];self.assertEqual((b['target_cpa'],b['warning_spend'],b['stop_spend']),(6,6,12))
    def test_below_warning_low_sample_observe(self): self.assertEqual(self.rec(5.99)['decision'],'observe')
    def test_warning_boundary(self):
        r=self.rec(6);self.assertEqual(r['decision'],'reduce_bid');self.assertEqual(r['budget_state'],'warning')
    def test_two_clicks_reach_cap_pause_not_negative(self):
        r=self.rec(12);self.assertEqual(r['decision'],'pause_test');self.assertEqual(r['sample_state'],'insufficient_or_unverified');self.assertIsNone(r['negative_match_suggestion'])
    def test_core_protection_never_exempts_budget_cap(self):
        r=self.rec(12);self.assertTrue(r['core_protected']);self.assertEqual(r['decision'],'pause_test')
    def test_brand_cap_not_unlimited(self):
        self.cls['category']='brand_term';self.assertEqual(self.rec(12)['decision'],'pause_test')
    def test_immature_cap_still_pause_but_mark_provisional(self):
        self.meta['decision_policy']['attribution_mature']=False
        r=self.rec(12);self.assertEqual(r['decision'],'pause_test');self.assertEqual(r['attribution_state'],'unconfirmed_or_immature')
    def test_unknown_maturity_does_not_imply_mature(self):
        del self.meta['decision_policy']['attribution_mature'];self.assertEqual(self.rec()['attribution_state'],'unconfirmed_or_immature')
    def test_missing_orders_not_zero(self):
        self.meta['has_orders_data']=False;r=self.rec(100);self.assertEqual(r['decision'],'manual_review');self.assertNotEqual(r['budget_state'],'stop')
    def test_null_orders_not_zero(self):
        self.term['metrics']['total']['orders']=None;self.assertEqual(self.rec(100)['decision'],'manual_review')
    def test_missing_budget_never_falls_back_15(self):
        self.meta['decision_policy'].pop('average_order_value');r=self.rec(100);self.assertIsNone(r['budget']['stop_spend']);self.assertEqual(r['decision'],'manual_review')
    def test_no_currency_rejected(self):
        self.meta['decision_policy'].pop('currency')
        with self.assertRaises(ValueError):self.rec()
    def test_invalid_policy_values_rejected(self):
        for v in [0,-1,float('nan'),float('inf'),True]:
            with self.subTest(v=v),self.assertRaises(ValueError):dp.budget({'decision_policy':{'currency':'USD','target_cpa':v}},'case')
    def test_invalid_budget_order_rejected(self):
        self.meta['decision_policy'].update(warning_spend=10,stop_spend=5)
        with self.assertRaises(ValueError):self.rec()
    def test_typo_policy_rejected(self):
        self.meta['decision_policy']['stop_spned']=3
        with self.assertRaises(ValueError):self.rec()
    def test_per_term_override(self):
        self.meta['decision_policy']['per_term']={'phone case':{'warning_spend':10,'stop_spend':20}}
        self.assertEqual(self.rec(12)['budget_state'],'warning');self.assertEqual(self.rec(20)['decision'],'pause_test')
    def test_explicit_jpy_cap(self):
        self.meta['decision_policy']={'currency':'JPY','target_cpa':600,'attribution_mature':True}
        self.assertEqual(self.rec(1200)['decision'],'pause_test')
    def test_cumulative_episode_triggers_cap(self):
        self.meta['decision_policy']['per_term']={'phone case':{'cumulative_spend':12,'cumulative_orders':0,'episode':'launch-test-1'}}
        self.assertEqual(self.rec(1)['decision'],'pause_test')
    def test_cumulative_values_require_episode(self):
        self.meta['decision_policy']['per_term']={'phone case':{'cumulative_spend':12,'cumulative_orders':0}}
        with self.assertRaises(ValueError):self.rec()
    def test_cumulative_cannot_understate_report(self):
        self.meta['decision_policy']['per_term']={'phone case':{'cumulative_spend':.1,'cumulative_orders':0,'episode':'x'}}
        with self.assertRaises(ValueError):self.rec(1)
    def test_root_loss_cannot_negate_member(self):
        root={'metrics':{'total':{'clicks':200,'spend':200,'orders':0,'cvr':0}}}
        self.cls['relevance']='low';r=fin.decide_term(self.term,root,self.cls,self.meta)
        self.assertEqual(r['basis'],'root');self.assertEqual(r['decision'],'observe')
    def test_eight_clicks_is_not_maturity(self):
        self.term['metrics']['total']['clicks']=8;r=self.rec();self.assertEqual(r['basis'],'term');self.assertEqual(r['sample_state'],'insufficient_or_unverified')
    def test_zero_order_diagnostic_not_failure_probability(self):
        self.term['metrics']['total']['clicks']=45;r=self.rec()
        self.assertAlmostEqual(r['zero_order_probability'],.95**45);self.assertEqual(r['decision'],'reduce_bid');self.assertNotEqual(r['decision'],'negative_candidate')
    def test_unreliable_baseline_no_statistical_claim(self):
        self.meta['decision_policy']['baseline_reliable']=False;self.term['metrics']['total']['clicks']=500
        self.assertIsNone(self.rec()['zero_order_probability'])
    def test_root_irrelevance_without_term_evidence_needs_review(self):
        self.cls['category']='irrelevant_term';self.assertEqual(self.rec()['decision'],'manual_review')
    def test_confirmed_mismatch_no_click_threshold(self):
        self.cls.update(source='term_override',confirmed_mismatch=True,evidence='specification.csv compatibility excludes requested model')
        self.term['metrics']['total']['clicks']=0;r=self.rec(0)
        self.assertEqual(r['decision'],'negative_candidate');self.assertEqual(r['negative_match_suggestion'],'negative exact')
    def test_ai_confidence_without_evidence_not_enough(self):
        self.cls.update(source='term_override',confirmed_mismatch=True,evidence='')
        self.assertNotEqual(self.rec()['decision'],'negative_candidate')
    def test_unsafe_core_modifier_not_protected(self):
        self.cls.update(category='attribute_term',relevance='low',source='term_override',confirmed_mismatch=True,evidence='spec sheet says incompatible')
        r=self.rec();self.assertEqual(r['decision'],'negative_candidate');self.assertFalse(r['core_protected'])
    def test_identity_tag_can_be_overridden(self):
        self.term['hard_tag']='brand_term';cls=dp.classification(self.term,None,{'term_overrides':{'phone case':dict(self.cls,source='term_override',confirmed_mismatch=True,evidence='specific mismatch')}})
        self.assertEqual(cls['source'],'term_override')
    def test_identity_tag_not_high_relevance(self):
        self.term['hard_tag']='asin_term';cls=dp.classification(self.term,None,{})
        self.assertNotEqual(cls['relevance'],'high');self.assertTrue(cls['needs_listing_check'])
    def test_asin_mismatch_uses_product_negative(self):
        self.term['search_term']='B0PUBLIC01';self.term['hard_tag']='asin_term';self.cls.update(category='asin_term',source='term_override',confirmed_mismatch=True,evidence='target product facts mismatch')
        self.assertEqual(self.rec()['negative_match_suggestion'],'negative ASIN')
        self.cls['category']='irrelevant_term'
        self.assertEqual(self.rec()['negative_match_suggestion'],'negative ASIN')
    def test_profitable_order_not_no_order_pause(self):
        self.term['metrics']['total'].update(orders=3,clicks=100,spend=15,sales=90,acos=15/90,cvr=.03)
        self.assertEqual(self.rec()['decision'],'hold_test')
    def test_high_acos_order_term_reduce_not_negative(self):
        self.term['metrics']['total'].update(orders=3,spend=100,acos=1,cvr=.01)
        self.assertEqual(self.rec()['decision'],'reduce_bid')
    def test_low_sample_order_never_auto_scale(self):
        self.term['metrics']['total'].update(orders=1,clicks=2,cvr=.5,acos=.01)
        self.assertEqual(self.rec()['decision'],'observe')
    def test_phrase_requires_explicit_full_scope_review(self):
        records=[dict(root='case',decision='negative_candidate') for _ in range(3)]
        w={'roots':[{'root_id':'case','metrics':{'total':{'clicks':2,'spend':1}}}]}
        self.assertEqual(dp.phrase_candidates(w,{},records),[])
        c={'phrase_reviews':{'case':{'scope_checked':True,'evidence':'All matching terms and protected converters reviewed'}}}
        self.assertEqual(len(dp.phrase_candidates(w,c,records)),1)
        records.append(dict(root='case',decision='hold_test'));self.assertEqual(dp.phrase_candidates(w,c,records),[])


class ReportIntegration(unittest.TestCase):
    def test_outputs_keep_pause_separate_and_expose_policy(self):
        w=json.loads((SKILL/'tests/fixtures/finalize_workbook.json').read_text())
        c=json.loads((SKILL/'tests/fixtures/finalize_classifications.json').read_text())
        p={'currency':'USD','average_order_value':30,'attribution_mature':False,'baseline_reliable':False}
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);pf=root/'policy.json';pf.write_text(json.dumps(p))
            result=fin.run([str(SKILL/'tests/fixtures/finalize_workbook.json'),'--classifications',str(SKILL/'tests/fixtures/finalize_classifications.json'),'--policy',str(pf),'--output-dir',str(root)])
            files=list(root.glob('*'));self.assertEqual(len(files),7)
            detail=next(root.glob('*明细.csv'));rows=list(csv.DictReader(io.StringIO(detail.read_text(encoding='utf-8-sig'))))
            pauses={r['term'] for r in rows if r['decision']=='pause_test'};self.assertTrue(pauses)
            negative=next(root.glob('*否词清单.csv'));negatives=list(csv.DictReader(io.StringIO(negative.read_text(encoding='utf-8-sig'))))
            self.assertFalse(pauses & {r['search_term'] for r in negatives})
            self.assertTrue(all(float(r['stop_spend'])==18 for r in rows))  # fixture target ACoS is 30%
            for path in root.glob('*.html'):
                html=path.read_text(encoding='utf-8');self.assertNotIn('__PAYLOAD_JSON__',html)
                self.assertIn('测试预算与归因状态',html);self.assertIn('pause_test',html)
            self.assertIn('暂停测试',next(root.glob('*.md')).read_text(encoding='utf-8'))
    def test_missing_orders_remain_null_in_payload(self):
        w=json.loads((SKILL/'tests/fixtures/finalize_workbook_no_orders.json').read_text())
        c=json.loads((SKILL/'tests/fixtures/finalize_classifications_no_orders.json').read_text())
        records=fin.decide_all(w,c);summary=fin.compute_summary(records,w['meta']);payload=fin.build_payload(w,c,records,summary,[])
        self.assertTrue(all(t['orders'] is None for t in payload['terms']))
        self.assertIsNone(summary['waste']['zero_order_spend'])

if __name__=='__main__':unittest.main()
