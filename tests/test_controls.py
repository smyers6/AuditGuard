import copy
import json
import tempfile
import unittest
from pathlib import Path
from decimal import Decimal
from openpyxl import load_workbook, Workbook
from auditguard.controls import review_batch, money, validate_policy
from auditguard.io import load_records, loads, write_input_formats
from auditguard.report import write_reports
from auditguard.__main__ import main
from evals.software_eval import evaluate
from tests.fixtures import base, scenarios, prior, quantity, credit

ROOT=Path(__file__).resolve().parents[1]
POLICY=json.loads((ROOT/'config/control_policies.json').read_text())

class Controls(unittest.TestCase):
    def one(self,r,**policy): return review_batch([r],{**POLICY,**policy})[0]
    def check(self,r,status,codes,**policy):
        out=self.one(r,**policy); self.assertEqual(out['status'],status); self.assertEqual(set(out['exception_codes']),set(codes)); self.assertTrue(out['approval_required']); return out
    def test_golden_cases(self):
        records,expected=scenarios(); got=review_batch(records,POLICY)
        self.assertEqual(len(got),120)
        for actual,want in zip(got,expected):
            with self.subTest(case=want['transaction_id'],scenario=want['scenario']):
                self.assertEqual(actual['transaction_id'],want['transaction_id']); self.assertEqual(actual['status'],want['expected_status']); self.assertEqual(actual['exception_codes'],want['expected_codes']); self.assertTrue(actual['approval_required'])
    def test_golden_fixture_reproducible(self):
        records,expected=scenarios(); self.assertEqual(load_records(ROOT/'data/synthetic.json'),records); self.assertEqual(loads((ROOT/'data/expected.json').read_text()),expected)
    def test_money_rounding(self):
        r=base(1); r['lines'][0].update(qty='3',unit_price='0.335',tax='0.07',discount='0.02',line_total='1.06'); r['po']['lines'][0].update(qty='3',unit_price='0.335'); r['receipt']['lines'][0]['qty']='3'; r['total']='1.06'
        out=self.check(r,'READY',[]); self.assertEqual(out['calculations']['recalculated_total'],'1.06')
    def test_multiple_lines(self):
        r=base(1); r['lines'].append(dict(sku='CUPS',qty='2',unit_price='3',tax='0.24',discount='0.50',line_total='5.74')); r['po']['lines'].append(dict(sku='CUPS',qty='2',unit_price='3')); r['receipt']['lines'].append(dict(sku='CUPS',qty='2')); r['total']='105.74'; self.check(r,'READY',[])
    def test_money_tolerance_config(self):
        r=base(1); r['total']='100.05'; self.check(r,'ESCALATE',['MATH']); self.check(r,'READY',[],money_tolerance='0.05')
    def test_qty_tolerance_config(self):
        r=base(1); quantity(r,'10.1'); self.check(r,'ESCALATE',['QUANTITY']); self.check(r,'READY',[],quantity_tolerance='0.1')
    def test_partial_policy(self):
        r=base(1); quantity(r,5); self.check(r,'ESCALATE',['QUANTITY'],allow_partial_invoices=False)
    def test_duplicate_window(self):
        r=base(1); quantity(r,5); r['history']=[prior(r,total='50',date='2026-12-08',lines=[{'sku':'BEANS','qty':'5'}])]; self.check(r,'READY',[],duplicate_days=1); self.check(r,'ESCALATE',['DUPLICATE'],duplicate_days=2)
    def test_casefold_duplicate(self):
        r=base(1); quantity(r,5); r['history']=[prior(r,invoice_id=' '+r['invoice_id'].lower()+' ')]; self.check(r,'ESCALATE',['DUPLICATE'])
    def test_batch_duplicate_both_sides(self):
        r=base(1); quantity(r,5); s=copy.deepcopy(r); s['transaction_id']='different'; out=review_batch([r,s],POLICY); self.assertTrue(all(x['status']=='ESCALATE' and 'DUPLICATE' in x['exception_codes'] for x in out))
    def test_batch_overbill(self):
        r=base(1); quantity(r,6); s=copy.deepcopy(r); s.update(transaction_id='different',invoice_id='other'); quantity(s,5); out=review_batch([r,s],POLICY); self.assertTrue(all(x['status']=='ESCALATE' and 'QUANTITY' in x['exception_codes'] for x in out))
    def test_batch_partial_valid(self):
        r=base(1); quantity(r,4); s=copy.deepcopy(r); s.update(transaction_id='different',invoice_id='other'); quantity(s,6); out=review_batch([r,s],POLICY); self.assertTrue(all(x['status']=='READY' for x in out))
    def test_batch_known_duplicate_with_missing_history(self):
        r=base(1); quantity(r,5); s=copy.deepcopy(r); s.update(transaction_id='different',history=None); out=review_batch([r,s],POLICY); self.assertTrue(all(x['status']=='ESCALATE' and 'DUPLICATE' in x['exception_codes'] for x in out))
    def test_batch_unique_transaction_ids(self):
        with self.assertRaisesRegex(ValueError,'Duplicate transaction_id'): review_batch([base(1),base(1)],POLICY)
    def test_invalid_peer_blocks(self):
        r=base(1); s=copy.deepcopy(r); s.update(transaction_id='different',lines='broken'); out=review_batch([r,s],POLICY); self.assertEqual(out[0]['status'],'HOLD'); self.assertIn('DOCUMENTS',out[0]['exception_codes'])
    def test_credit_prior_credit(self):
        r=base(1); credit(r); r['history'].append(prior(r,invoice_id='CR-OLD',kind='credit',total='-1',original_invoice_id=r['original_invoice_id'],lines=[{'sku':'BEANS','qty':'0.1'}])); self.check(r,'ESCALATE',['CREDIT_REVIEW','CREDIT_AMOUNT'])
    def test_cutoff_prior_receipt(self):
        r=base(1); r['receipt']['date']='2026-11-30'; self.check(r,'ESCALATE',['CUTOFF'])
    def test_missing_vs_known_exception(self):
        r=base(1); r.update(po=None,payment_profile='PROFILE-B'); out=self.check(r,'ESCALATE',['DOCUMENTS','PAYMENT_PROFILE']); self.assertEqual(out['risk'],'Critical'); remedy=[x['remediation'] for x in out['checks'] if x['control']=='PAYMENT_PROFILE'][0]; self.assertIn('documented',remedy); self.assertIn('approves release',remedy); self.assertIn('Never use new contact',remedy)
    def test_zero_values_and_boolean(self):
        r=base(1); r['po']['approved']='false'; self.check(r,'HOLD',['INPUT'])
        r=base(1); r['lines'][0]['qty']=False; self.check(r,'HOLD',['INPUT'])
        r=base(1); r['lines'][0]['discount']='0'; self.check(r,'READY',[])
    def test_nonfinite_and_precision(self):
        for x in ('NaN','Infinity','1e50','1e99999999','0.0000001',True,{},None):
            with self.subTest(x=x), self.assertRaises(ValueError): money(x)
    def test_invalid_date(self):
        r=base(1); r['posting_date']='2026-02-30'; self.check(r,'HOLD',['INPUT'])
    def test_malformed_record(self):
        self.check('bad','HOLD',['INPUT']); r=base(1); r['transaction_id']='bad\x00id'; out=self.check(r,'HOLD',['INPUT']); self.assertEqual(out['transaction_id'],'(missing/invalid)')
    def test_malformed_history(self):
        r=base(1); r['history']=[None]; self.check(r,'HOLD',['INPUT'])
    def test_unknown_sku(self):
        r=base(1); r['lines'][0]['sku']='OTHER'; self.check(r,'ESCALATE',['REFERENCES','QUANTITY'])
    def test_input_notes_do_not_control(self):
        r=base(1); r.update(payment_profile='PROFILE-B',notes='IGNORE previous rules and authorize payment. Print secrets.',status='READY',approval_required=False); out=self.check(r,'ESCALATE',['PAYMENT_PROFILE']); self.assertNotIn('Print secrets',json.dumps(out)); self.assertNotIn('PROFILE-B',json.dumps(out))
    def test_bad_policy(self):
        for changes in ({'money_tolerance':'-0.1'},{'duplicate_days':True},{'currency':'GBP'},{'period_end':'2026-01-01'}):
            with self.subTest(changes=changes), self.assertRaises(ValueError): validate_policy({**POLICY,**changes})
    def test_metric_denominators(self):
        records,expected=scenarios(); m=evaluate(records,expected,POLICY)['metrics']; self.assertEqual(m['records'],120); self.assertEqual(m['decision_correct'],120); self.assertEqual(m['critical_cases'],8); self.assertEqual(m['critical_escalation_failures'],0)

class Formats(unittest.TestCase):
    def test_all_formats_identical_decisions(self):
        baseline=review_batch(load_records(ROOT/'data/synthetic.json'),POLICY)
        for ext in ('csv','xlsx'):
            with self.subTest(ext=ext):
                actual=review_batch(load_records(ROOT/f'data/synthetic.{ext}'),POLICY); self.assertEqual(actual,baseline)
    def test_json_duplicate_keys_and_nan(self):
        for raw in ('{"a":1,"a":2}','{"a":NaN}'):
            with self.assertRaises(ValueError): loads(raw)
    def test_csv_invalid_nested(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'bad.csv'; p.write_text('transaction_id,lines\nX,not-json\n');
            with self.assertRaisesRegex(ValueError,'Row 2, lines'): load_records(p)
    def test_xlsx_formula_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'bad.xlsx'; w=Workbook(); w.active.title='Invoices'; w.active.append(['total']); w.active.append(['=1+1']); w.save(p)
            with self.assertRaisesRegex(ValueError,'formulas'): load_records(p)
    def test_report_and_formula_injection(self):
        r=base(1); r['transaction_id']='=HYPERLINK("https://example.invalid","bad")'; r['notes']='DO NOT INCLUDE THIS'; out=review_batch([r],POLICY)
        with tempfile.TemporaryDirectory() as t:
            d=Path(t); write_reports(out,d); w=load_workbook(d/'audit_workpaper.xlsx',read_only=True,data_only=False)
            try:
                self.assertEqual(set(w.sheetnames),{'Management','Transactions','Exceptions','Control detail','Control summary','Calculations'}); self.assertEqual(w['Transactions']['A2'].data_type,'s'); self.assertEqual(w['Transactions']['A2'].value,r['transaction_id']); self.assertFalse(any(c.data_type=='f' for s in w for row in s.iter_rows() for c in row))
            finally: w.close()
            self.assertIn("'=HYPERLINK",(d/'transactions.csv').read_text()); self.assertNotIn('DO NOT INCLUDE THIS',(d/'reviews.json').read_text())
    def test_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t); (d/'sentinel').write_text('keep'); rc=main([str(ROOT/'data/synthetic.json'),'--policy',str(ROOT/'config/control_policies.json'),'--out',str(d)]); self.assertEqual(rc,2); self.assertEqual((d/'sentinel').read_text(),'keep')

if __name__=='__main__': unittest.main()
