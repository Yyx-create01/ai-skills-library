import copy
import json
from pathlib import Path
import unittest
from calculate import calculate

class EconomicsTests(unittest.TestCase):
    def setUp(self):
        self.payload=json.loads((Path(__file__).parents[1]/'assets/scenarios.example.json').read_text(encoding='utf-8'))
        self.s=self.payload['scenarios'][1]
    def run_model(self): return calculate(self.payload)['scenarios'][1]
    def test_known_hand_calculation(self):
        result=self.run_model();m=result['metrics']
        self.assertAlmostEqual(m['pre_ad_contribution'],10.45)
        self.assertAlmostEqual(m['post_ad_after_development'],5.95)
        self.assertAlmostEqual(m['break_even_acos'],10.45/25)
        self.assertAlmostEqual(m['target_cpa'],7.95)
        self.assertAlmostEqual(m['allowed_cpc'],0.795)
    def test_explicit_acos_denominator(self):
        self.s['unit']['ad_revenue']['value']=20
        result=self.run_model()
        self.assertAlmostEqual(result['metrics']['break_even_acos'],10.45/20)
        self.assertTrue(any('differs' in x for x in result['warnings']))
    def test_unknown_cost_blocks_calculation(self):
        self.s['costs']['fba']={'value':None,'status':'unknown'}
        result=self.run_model()
        self.assertEqual(result['status'],'incomplete');self.assertIsNone(result['metrics'])
        self.assertEqual(result['decision'],'hold')
    def test_missing_cost_is_not_zero(self):
        del self.s['costs']['returns']
        self.assertIn('costs.returns',self.run_model()['missing'])
    def test_zero_ad_cvr_is_valid_no_affordable_click(self):
        self.s['unit']['ad_cvr']['value']=0
        self.assertEqual(self.run_model()['metrics']['allowed_cpc'],0)
    def test_percentage_instead_of_ratio_is_invalid(self):
        self.s['unit']['ad_cvr']['value']=10
        self.assertEqual(self.run_model()['status'],'invalid')
    def test_negative_profit_retained_not_clamped(self):
        self.s['costs']['fba']['value']=100
        result=self.run_model()
        self.assertLess(result['metrics']['pre_ad_contribution'],0)
        self.assertLess(result['metrics']['break_even_acos'],0)
        self.assertEqual(result['metrics']['allowed_cpc'],0);self.assertEqual(result['decision'],'revise')
    def test_moq_constraint_is_not_silently_rounded(self):
        self.s['inventory']['quantity']['value']=50
        result=self.run_model()
        self.assertFalse(result['metrics']['quantity_meets_moq']);self.assertEqual(result['decision'],'revise')
    def test_cash_schedule_reconciles_and_payout_timing(self):
        m=self.run_model()['metrics']
        self.assertAlmostEqual(m['cash_exposure_upper_bound'],2354)
        self.assertAlmostEqual(sum(x['amount'] for x in m['cash_schedule']),m['cash_exposure_upper_bound'])
        self.assertEqual(m['earliest_payout_day_assumed'],64)
        self.assertEqual(m['batch_sell_through_payout_day_assumed'],124)
    def test_fractional_quantity_and_nan_are_invalid(self):
        for path,key,value in [('inventory','quantity',1.5),('costs','fba',float('nan')),('costs','fba',True)]:
            with self.subTest(key=key,value=value):
                p=copy.deepcopy(self.payload);p['scenarios'][1][path][key]['value']=value
                self.assertEqual(calculate(p)['scenarios'][1]['status'],'invalid')
    def test_unsupported_source_is_invalid(self):
        self.s['costs']['fba']['status']='verified_by_AI'
        self.assertEqual(self.run_model()['status'],'invalid')
    def test_claimed_quote_without_source_is_downgraded(self):
        self.s['costs']['fba']={'value':4,'status':'quoted'}
        self.assertIn('costs.fba',self.run_model()['estimated_inputs'])
    def test_duplicate_scenario_names_rejected(self):
        self.payload['scenarios'][0]['name']='base'
        with self.assertRaises(ValueError):calculate(self.payload)

if __name__=='__main__':unittest.main()
