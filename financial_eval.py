"""Evaluate authored expected outcomes independently of the accounting engine."""
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path
from financial.engine import review, company_review, signed
from auditguard.io import loads, dumps

def normalized(rows):
    if rows is None: return None
    # Independent normalization: no engine function is used for the oracle.
    net={}
    for x in rows:
        a=x['account']; net[a]=net.get(a,Decimal(0))+Decimal(str(x.get('debit',0)))-Decimal(str(x.get('credit',0)))
    return {k:v for k,v in net.items() if v}

def evaluate():
    data=Path('data/financial'); txs=loads((data/'scenarios.json').read_text()); expected=loads((data/'expected.json').read_text())
    actual={t['id']:review(t) for t in txs}; assert len(actual)==len(expected)
    checks=[]; outcomes=Counter(); matches=0; entry_total=0; entry_match=0; adj_total=0; adj_match=0; clean=0; false_positive=0; positive=0; identified=0; blocked=0; missed=0; balanced=0; balance_total=0
    for e in expected:
        r=actual[e['id']]; status=r['status']==e['status']; em=normalized(r['expected'])==normalized(e['expected']); am=normalized(r['adjustment'])==normalized(e['adjustment']); match=status and em and am; matches+=match; outcomes[r['status']]+=1
        if e['expected'] is not None: entry_total+=1; entry_match+=em
        if e['adjustment']: adj_total+=1; adj_match+=am
        if e['status']=='NO EXCEPTION': clean+=1; false_positive+=r['status']!='NO EXCEPTION'
        if e['status']=='PROPOSED ADJUSTMENT': positive+=1; identified+=r['status']=='PROPOSED ADJUSTMENT'
        if e['status'] in ('HOLD','ESCALATE'): blocked+=1; missed+=r['status'] not in ('HOLD','ESCALATE') or bool(r['adjustment'])
        for field in ('expected','adjustment'):
            if r[field]: balance_total+=1; balanced+=sum(normalized(r[field]).values(),Decimal(0))==0
        checks.append({'id':e['id'],'pattern':e['pattern'],'expected_status':e['status'],'actual_status':r['status'],'status_match':status,'entry_match':em,'adjustment_match':am,'exact_match':match})
    cexp=loads((data/'company_expected.json').read_text()); companies=[]; fields=0; field_matches=0; tb=0; equation=0; cf_cases=0; cf_pass=0; mat=0
    for name,w in sorted(cexp.items()):
        c=company_review(loads((data/'companies'/f'{name}.json').read_text())); a={'pretax_before':c['before']['pretax_income'],'pretax_after':c['after']['pretax_income'],'assets':c['after']['assets'],'cash':c['after']['cash'],'adjustments':len(c['differences']),'cfo':c['cash_flow'].get('operating_cash_flow')}; eq={k:a[k]==v for k,v in w.items()}; fields+=len(eq); field_matches+=sum(eq.values()); tb+=sum(x['signed_balance'] for x in c['adjusted_tb'])==0 and sum(x['signed_balance'] for x in c['unadjusted_tb'])==0; equation+=c['before']['accounting_equation_difference']==c['after']['accounting_equation_difference']==0; cf_cases+=w['cfo'] is not None; cf_pass+=w['cfo'] is not None and eq['cfo'] and c['cash_flow'].get('reconciliation_difference')==0; mat+=c['materiality']['overall']==5000 and c['materiality']['performance']==3750 and c['materiality']['clearly_trivial']==250
        companies.append({'company':c['company'],'expected':w,'actual':a,'matches':eq,'all_match':all(eq.values())})
    return {'scenario_count':len(checks),'pattern_count':len({x['pattern'] for x in checks}),'exact_matches':matches,'status_matches':sum(x['status_match'] for x in checks),'status_counts':dict(outcomes),'entry_matches':entry_match,'entry_total':entry_total,'adjustment_matches':adj_match,'adjustment_total':adj_total,'balanced_nonempty_entries':balanced,'nonempty_entries_checked':balance_total,'clean_false_positives':false_positive,'clean_cases':clean,'misstatements_identified':identified,'misstatement_cases':positive,'missed_blocked_cases':missed,'blocked_cases':blocked,'company_count':len(companies),'company_field_matches':field_matches,'company_field_checks':fields,'company_trial_balances_tied':tb,'company_accounting_equations_tied':equation,'supported_cash_flow_cases':cf_cases,'supported_cash_flow_pass':cf_pass,'materiality_examples_pass':mat,'scenarios':checks,'companies':companies}

if __name__=='__main__':
    import sys
    r=evaluate(); out=Path(sys.argv[1]) if len(sys.argv)>1 else None
    if out: out.write_text(dumps(r,indent=2)+'\n',encoding='utf-8')
    print(dumps({k:v for k,v in r.items() if k not in ('scenarios','companies')},indent=2))
    if r['exact_matches']!=r['scenario_count'] or r['company_field_matches']!=r['company_field_checks']: raise SystemExit(1)
