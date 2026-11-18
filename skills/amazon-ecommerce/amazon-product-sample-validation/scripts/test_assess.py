import copy
import json
from pathlib import Path
import unittest
from assess import assess,GATES

class SampleTests(unittest.TestCase):
    def setUp(self):
        self.p=json.loads((Path(__file__).parents[1]/'assets/validation.example.json').read_text(encoding='utf-8'))
    def complete(self):
        self.p['requirements'][0]['approval']={'by':'Synthetic evaluator','at':'2026-11-18','basis':'Synthetic acceptance test only'}
        self.p['observations']=[{'requirement_id':'REQ-1','sample_id':f'S{i}','lot_id':'L1','spec_revision':'R1','value':60,'unit':'N','source':'Synthetic test record','tested_at':'2026-11-18'} for i in range(3)]
        self.p['manual_gates']={g:{'status':'pass','source':'Synthetic review','reviewed_by':'Synthetic evaluator','reviewed_at':'2026-11-18','spec_revision':'R1'} for g in GATES}
    def test_plan_is_not_measurement(self):
        r=assess(self.p);self.assertEqual(r['decision'],'hold');self.assertEqual(r['requirements'][0]['status'],'unverified')
    def test_complete_synthetic_evidence_is_pilot_only(self):
        self.complete();r=assess(self.p)
        self.assertEqual(r['decision'],'pilot_candidate');self.assertFalse(r['production_approved'])
        self.assertAlmostEqual(r['quotes'][0]['batch_cost'],1340)
    def test_critical_failure_blocks_despite_other_passes(self):
        self.complete();self.p['observations'][0]['value']=49
        self.assertEqual(assess(self.p)['decision'],'revise')
    def test_repeated_measurements_are_not_independent_samples(self):
        self.complete();self.p['observations'][1]['sample_id']='S0'
        self.assertEqual(assess(self.p)['requirements'][0]['status'],'invalid')
        self.assertEqual(assess(self.p)['decision'],'hold')
    def test_old_revision_cannot_validate_new_design(self):
        self.complete();self.p['spec_revision']='R2'
        r=assess(self.p);self.assertEqual(r['decision'],'hold')
        self.assertEqual(r['requirements'][0]['independent_samples'],0)
    def test_wrong_units_are_invalid(self):
        self.complete();self.p['observations'][0]['unit']='kg'
        self.assertEqual(assess(self.p)['requirements'][0]['status'],'invalid')
    def test_no_threshold_approval_stays_unverified(self):
        self.complete();self.p['requirements'][0]['approval']={}
        self.assertEqual(assess(self.p)['decision'],'hold')
    def test_partial_sample_stays_unverified(self):
        self.complete();self.p['observations'].pop()
        self.assertEqual(assess(self.p)['decision'],'hold')
    def test_future_test_cannot_be_current_evidence(self):
        self.complete();self.p['observations'][0]['tested_at']='2026-11-19'
        self.assertEqual(assess(self.p)['requirements'][0]['status'],'invalid')
    def test_expired_quote_and_wrong_moq_excluded(self):
        self.complete();self.p['quotes'][0]['valid_until']='2026-11-17'
        self.assertEqual(assess(self.p)['quotes'][0]['status'],'invalid')
        self.assertEqual(assess(self.p)['decision'],'hold')
        self.p['quotes'][0]['valid_until']='2026-11-30';self.p['quotes'][0]['moq']=500
        self.assertEqual(assess(self.p)['decision'],'hold')
    def test_different_currencies_cannot_be_ranked(self):
        self.complete();self.p['quotes'][0]['currency']='CNY'
        self.assertEqual(assess(self.p)['quotes'][0]['status'],'invalid')
    def test_normalization_bases_must_match(self):
        self.complete();q=copy.deepcopy(self.p['quotes'][0]);q['supplier_id']='S2';q['normalization_basis']='different destination'
        self.p['quotes'].append(q)
        self.assertTrue(all(q['status']=='invalid' for q in assess(self.p)['quotes']))
    def test_gate_checkbox_without_evidence_cannot_pass(self):
        self.complete();self.p['manual_gates']['economics']={'status':'pass'}
        self.assertEqual(assess(self.p)['decision'],'hold')
    def test_not_applicable_needs_reason_and_evidence(self):
        self.complete();self.p['manual_gates']['compliance']['status']='not_applicable'
        self.assertEqual(assess(self.p)['decision'],'hold')
        self.p['manual_gates']['compliance']['reason']='Synthetic example with documented scope'
        self.assertEqual(assess(self.p)['decision'],'pilot_candidate')
    def test_unknown_requirement_id_cannot_silently_disappear(self):
        self.complete();self.p['observations'][0]['requirement_id']='wrong'
        self.assertTrue(assess(self.p)['issues']);self.assertEqual(assess(self.p)['decision'],'hold')
    def test_invalid_acceptance_bounds_and_duplicate_ids_rejected(self):
        self.complete();self.p['requirements'][0]['max']=40
        self.assertEqual(assess(self.p)['requirements'][0]['status'],'invalid')
        self.p['requirements'].append(copy.deepcopy(self.p['requirements'][0]))
        with self.assertRaises(ValueError):assess(self.p)

if __name__=='__main__':unittest.main()
