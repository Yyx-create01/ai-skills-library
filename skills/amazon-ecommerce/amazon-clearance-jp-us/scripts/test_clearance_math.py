from copy import deepcopy
from datetime import date
import unittest
from clearance_math import (volume_in,jp_disposal_fee_2025,ad_budget_for_target,
                            holding_cost,calculate_plan,fee_bounds,validate_cohorts,
                            us_liquidation_processing_fee,us_liquidation_scenarios,
                            jp_liquidation_processing_fee,jp_liquidation_scenarios)


def card():
    return dict(verified_for_plan=True,source='Synthetic test, not a real policy certification',verified_on='2026-11-02',
                volume_unit='ft3',basic_by_month={'2026-11':2.4,'2026-12':2.4},
                util_by_month={'2026-11':1.88,'2026-12':1.88},assessment_day=15,
                age_bands=[dict(min_days=0,max_days=365,volume_rate=0,min_per_unit=0),
                           dict(min_days=366,max_days=455,volume_rate=6.9,min_per_unit=.3),
                           dict(min_days=456,max_days=None,volume_rate=7.9,min_per_unit=.35)])


def plan():
    return dict(market='US',start_date='2026-11-02',end_date='2026-12-31',age_snapshot_date='2026-11-02',
                fx_to_cny=7,include_disposal=True,terminal_action='dispose',rates=card(),
                skus=[dict(sku='SYNTHETIC',name='Test only',qty=10,volume=dict(value=.01,unit='ft3'),
                           purchase_cny=14,freight_local=.5,disposal_fee_local=1,disposal_quote_confirmed=False,
                           processing_extra_per_unit_local=0,processing_extra_confirmed=False,
                           ages=[dict(min_days=400,max_days=455,qty=10)],
                           scenarios=[dict(name='paid',price_local=8,units_per_day=.2,commission_rate=.15,
                                           refund_rate=.03,fba_per_unit_local=3,other_per_unit_local=0,
                                           ad_budget_local=20)])])


class MathTests(unittest.TestCase):
    def jp_liquid(self,**changes):
        args=dict(market='JP',qty=10,purchase_cny=14,freight_jpy=100,fx_to_cny=.05,
                  value_basis_jpy=1000,processing_fee_jpy=50,eligibility='confirmed',
                  eligibility_source='Synthetic eligibility',value_basis_source='Synthetic ASP proxy',
                  fee_source='Synthetic Japan card',other_cost_jpy=0,other_cost_note='Synthetic baseline')
        args.update(changes)
        return jp_liquidation_scenarios(**args)

    def test_jp_liquidation_size_and_currency(self):
        self.assertEqual(jp_liquidation_processing_fee(True),50)
        self.assertEqual(jp_liquidation_processing_fee(False),160)
        with self.assertRaises(ValueError):jp_liquidation_processing_fee('standard')
        r=self.jp_liquid();mid=r['recovery_cases'][1]
        self.assertEqual(r['currency'],'JPY');self.assertEqual(r['commission_rate'],.11)
        self.assertAlmostEqual(mid['gross_recovery_jpy'],750)
        self.assertAlmostEqual(mid['commission_jpy'],82.5)
        self.assertAlmostEqual(mid['net_recovery_jpy'],167.5)
        self.assertAlmostEqual(mid['loss_cny'],190-167.5*.05)
        self.assertNotIn('net_recovery_usd',mid)

    def test_jp_liquidation_negative_and_large(self):
        r=self.jp_liquid(processing_fee_jpy=jp_liquidation_processing_fee(False))
        self.assertLess(r['recovery_cases'][2]['net_recovery_jpy'],0)
        self.assertGreater(r['loss_low_cny'],190)

    def test_jp_liquidation_eligibility(self):
        self.assertFalse(self.jp_liquid(eligibility='unknown')['comparable'])
        self.assertFalse(self.jp_liquid(eligibility='ineligible')['available'])
        with self.assertRaises(ValueError):self.jp_liquid(market='US')

    def test_jp_liquidation_in_plan(self):
        p=plan();p['market']='JP';p['fx_to_cny']=.05
        p['skus'][0]['scenarios'][0]['units_per_day']=0
        p['skus'][0]['liquidation']=dict(market='JP',currency='JPY',eligibility='confirmed',eligibility_source='Synthetic',
              value_basis_local=1000,value_basis_source='Synthetic proxy',
              processing_fee_per_unit_local=50,fee_source='Synthetic card',
              other_cost_local=0,other_cost_note='Synthetic baseline')
        r=calculate_plan(p)['rows'][0]
        liq=r['scenarios'][1]
        self.assertEqual(liq['currency'],'JPY')
        self.assertAlmostEqual(liq['recovery_cases'][0]['commission_jpy'],55)
        self.assertAlmostEqual(liq['recovery_cases'][0]['processing_jpy'],500)
        self.assertNotIn('disposal_cny',liq)
        p['skus'][0]['liquidation']['currency']='USD'
        with self.assertRaises(ValueError):calculate_plan(p)

    def liquid(self,**changes):
        args=dict(market='US',qty=10,purchase_cny=14,freight_usd=.5,fx_to_cny=7,
                  value_basis_usd=20,processing_fee_usd=.25,eligibility='confirmed',
                  eligibility_source='Synthetic eligibility',value_basis_source='Synthetic ASP proxy',
                  fee_source='Synthetic processing card',other_cost_usd=0,other_cost_note='Synthetic baseline')
        args.update(changes)
        return us_liquidation_scenarios(**args)

    def test_us_liquidation_tiers(self):
        for w,fee in [(.01,.25),(.5,.25),(.5001,.30),(1,.30),(1.0001,.35),(2,.35)]:
            with self.subTest(w=w):self.assertAlmostEqual(us_liquidation_processing_fee(w,True),fee)
        for w,fee in [(1,.60),(1.001,.70),(2,.70),(2.001,.90),(4,.90),(4.001,1.45),(10,1.45)]:
            with self.subTest(w=w):self.assertAlmostEqual(us_liquidation_processing_fee(w,False),fee)

    def test_us_liquidation_excess_explicit(self):
        with self.assertRaises(ValueError):us_liquidation_processing_fee(2.5,True)
        self.assertAlmostEqual(us_liquidation_processing_fee(2.5,True,excess_rule='proportional_estimate'),.50)
        self.assertAlmostEqual(us_liquidation_processing_fee(2.5,True,excess_rule='ceil_lb_verified'),.60)
        self.assertAlmostEqual(us_liquidation_processing_fee(10.5,False,excess_rule='proportional_estimate'),2)
        with self.assertRaises(ValueError):us_liquidation_processing_fee(0,True)

    def test_us_liquidation_commission_on_gross(self):
        r=self.liquid();low,mid,high=r['recovery_cases']
        self.assertAlmostEqual(mid['gross_recovery_usd'],15)
        self.assertAlmostEqual(mid['commission_usd'],2.25)
        self.assertAlmostEqual(mid['net_recovery_usd'],10.25)
        self.assertAlmostEqual(mid['loss_cny'],175-10.25*7)
        self.assertGreater(low['loss_cny'],high['loss_cny'])
        self.assertAlmostEqual(r['loss_high_cny'],low['loss_cny'])

    def test_us_liquidation_negative_recovery_kept(self):
        r=self.liquid(value_basis_usd=1,processing_fee_usd=.25)
        self.assertLess(r['recovery_cases'][0]['net_recovery_usd'],0)
        self.assertLess(r['loss_high_cny'],245)  # Synthetic disposal cost $1/unit.
        self.assertAlmostEqual(self.liquid(qty=0)['loss_high_cny'],0)

    def test_us_liquidation_eligibility_and_market(self):
        self.assertFalse(self.liquid(eligibility='unknown')['comparable'])
        self.assertFalse(self.liquid(eligibility='ineligible')['available'])
        with self.assertRaises(ValueError):self.liquid(market='JP')
        with self.assertRaises(ValueError):self.liquid(fee_source='')
        with self.assertRaises(ValueError):self.liquid(other_cost_note='')

    def test_us_liquidation_plan_conditional_candidate(self):
        p=plan();p['skus'][0]['scenarios'][0]['units_per_day']=0
        before=calculate_plan(p)['rows'][0]['lowest_modeled_loss_candidate']
        l=dict(market='US',currency='USD',eligibility='unknown',eligibility_source='Synthetic eligibility',
                      value_basis_local=20,value_basis_source='Synthetic proxy',
                      processing_fee_per_unit_local=.25,fee_source='Synthetic fee',
                      other_cost_local=0,other_cost_note='Synthetic baseline')
        p['skus'][0]['liquidation']=l
        r=calculate_plan(p)['rows'][0]
        self.assertEqual(r['lowest_modeled_loss_candidate'],before)
        self.assertEqual(len(r['scenarios']),3)
        l['eligibility']='confirmed';r=calculate_plan(p)['rows'][0]
        self.assertEqual(r['lowest_modeled_loss_candidate'],'美国FBA批量清货')
        liq=r['scenarios'][1]
        self.assertAlmostEqual(liq['loss_high_cny'],liq['recovery_cases'][0]['loss_cny'])
        self.assertNotIn('disposal_cny',liq)
        l['eligibility']='ineligible';self.assertEqual(len(calculate_plan(p)['rows'][0]['scenarios']),2)
        p['market']='EU'
        with self.assertRaises(ValueError):calculate_plan(p)

    def test_us_liquidation_costs_and_fx(self):
        a=self.liquid();b=self.liquid(other_cost_usd=3)
        self.assertAlmostEqual(b['loss_high_cny']-a['loss_high_cny'],21)
        c=self.liquid(fx_to_cny=8)['recovery_cases'][0]
        self.assertEqual(c['purchase_cny'],140)
        self.assertAlmostEqual(c['loss_cny'],140+40-c['future_net_usd']*8)

    def test_volume(self):
        self.assertAlmostEqual(volume_in(.001,'m3','dm3'),1)
        self.assertAlmostEqual(volume_in(1728,'in3','ft3'),1)
        self.assertAlmostEqual(volume_in(1,'m3','ft3'),35.3146667214886)

    def test_jp_standard_boundaries(self):
        for w,fee in [(200,60),(201,90),(500,90),(501,130),(1000,130),(1001,200.085),(1500,242.5)]:
            with self.subTest(w=w):self.assertAlmostEqual(jp_disposal_fee_2025(w,True),fee)

    def test_jp_large_boundaries(self):
        for w,fee in [(500,170),(501,220),(1000,220),(1001,310),(2000,310),(2001,520),
                      (5000,520),(5001,870.1),(5500,920)]:
            with self.subTest(w=w):self.assertAlmostEqual(jp_disposal_fee_2025(w,False),fee)

    def test_minimum_not_additive(self):
        self.assertEqual(fee_bounds(366,455,.01,card()['age_bands']),(.3,.3))
        self.assertEqual(fee_bounds(456,None,.01,card()['age_bands']),(.35,.35))
        self.assertEqual(fee_bounds(366,None,.01,card()['age_bands']),(.3,.35))

    def test_calendar_daily_inventory(self):
        c=card();c['age_bands']=[dict(min_days=0,max_days=None,volume_rate=0,min_per_unit=0)]
        h=holding_cost(30,1,.1,[dict(min_days=0,max_days=0,qty=30)],date(2026,11,1),date(2026,11,30),date(2026,11,1),c)
        self.assertAlmostEqual(h['basic'],sum(range(1,31))*.1*2.4/30)
        self.assertEqual(h['util_high'],0)

    def test_31day_month(self):
        c=card();h=holding_cost(10,0,.1,[dict(min_days=1,max_days=1,qty=10)],date(2026,12,1),date(2026,12,31),date(2026,12,1),c)
        self.assertAlmostEqual(h['basic'],2.4)

    def test_fifo_and_assessment_boundary(self):
        c=card();c['util_by_month']['2026-11']=0
        ages=[dict(min_days=0,max_days=30,qty=5),dict(min_days=450,max_days=455,qty=5)]
        h=holding_cost(10,1,.01,ages,date(2026,11,10),date(2026,11,15),date(2026,11,10),c)
        self.assertEqual(h['age_high'],0)  # Five oldest units sold before 15th.
        h=holding_cost(10,0,.01,ages,date(2026,11,10),date(2026,11,15),date(2026,11,10),c)
        self.assertAlmostEqual(h['age_low'],1.5)
        self.assertAlmostEqual(h['age_high'],1.75)  # Old bucket straddles 456.

    def test_util_only_over_30(self):
        c=card();ages=[dict(min_days=30,max_days=30,qty=5),dict(min_days=31,max_days=31,qty=5)]
        h=holding_cost(10,0,.1,ages,date(2026,11,2),date(2026,11,2),date(2026,11,2),c)
        self.assertAlmostEqual(h['util_high'],5*.1*1.88/30)

    def test_bad_inputs_fail_visible(self):
        with self.assertRaises(ValueError):volume_in(1,'m3','unknown')
        with self.assertRaises(ValueError):jp_disposal_fee_2025(-1,True)
        with self.assertRaises(ValueError):validate_cohorts([dict(min_days=0,max_days=30,qty=1)],2)
        p=plan();p['rates']['verified_for_plan']=False
        with self.assertRaises(ValueError):calculate_plan(p)
        p=plan();p['skus'].append(deepcopy(p['skus'][0]))
        with self.assertRaises(ValueError):calculate_plan(p)

    def test_budget_no_evidence_not_zero(self):
        b=ad_budget_for_target(100,10,1,2,100,100,0,1)
        self.assertFalse(b['available']);self.assertNotIn('total_ad',b)
        b=ad_budget_for_target(0,10,0,2,None,None,None,None)
        self.assertEqual(b['total_ad'],0)

    def test_budget_incrementality(self):
        args=[100,10,1,2,100,100,10,1]
        a=ad_budget_for_target(*args);b=ad_budget_for_target(*args,incrementality=.5)
        self.assertEqual(a['base_ad'],20);self.assertEqual(a['extra_ad'],900)
        self.assertEqual(b['extra_ad'],1800)

    def test_cost_bridge_and_zero_sales_spend(self):
        p=plan();p['skus'][0]['scenarios'][0]['units_per_day']=0
        out=calculate_plan(p);now,paid=out['rows'][0]['scenarios']
        self.assertEqual(now['purchase_cny'],140);self.assertEqual(now['freight_cny'],35)
        self.assertEqual(now['additional_cash_cny'],70);self.assertEqual(now['loss_high_cny'],245)
        self.assertEqual(paid['ad_cny'],140)
        self.assertAlmostEqual(paid['loss_high_cny'],245+140+paid['basic_cny']+paid['util_high_cny']+paid['age_high_cny'])
        self.assertEqual(len(out['rows'][0]['warnings']),2)

    def test_remaining_asset_not_disposal_loss(self):
        p=plan();p['terminal_action']='retain';p['skus'][0]['scenarios'][0]['units_per_day']=0
        out=calculate_plan(p);paid=out['rows'][0]['scenarios'][1]
        self.assertIsNone(paid['loss_high_cny']);self.assertEqual(paid['remaining_cost_asset_cny'],175)
        self.assertEqual(paid['disposal_cny'],0);self.assertIsNone(out['conditional_total_loss_cny'])

    def test_ad_failure_keeps_entire_budget(self):
        p=plan();a=deepcopy(p['skus'][0]['scenarios'][0]);a['name']='failure'
        a['units_per_day']=8/60;p['skus'][0]['scenarios'].append(a)
        full,failed=calculate_plan(p)['rows'][0]['scenarios'][1:]
        self.assertEqual(full['ad_cny'],failed['ad_cny']);self.assertAlmostEqual(failed['remaining'],2)

    def test_processing_fee_and_fx_flow(self):
        p=plan();a=calculate_plan(p)['rows'][0]['scenarios'][0]
        p['skus'][0]['processing_extra_per_unit_local']=1
        b=calculate_plan(p)['rows'][0]['scenarios'][0]
        self.assertEqual(b['loss_high_cny']-a['loss_high_cny'],70)
        p['fx_to_cny']=8;c=calculate_plan(p)['rows'][0]['scenarios'][0]
        self.assertEqual(c['purchase_cny'],140);self.assertEqual(c['loss_high_cny'],340)


if __name__=='__main__':unittest.main()
