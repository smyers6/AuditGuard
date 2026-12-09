"""Evaluate independently specified golden cases, not AI/Codex behavior."""
from pathlib import Path
from auditguard.io import load_records, loads, dumps
from auditguard.controls import review_batch


def evaluate(records, expected, policy):
    results=review_batch(records,policy)
    by_id={x['transaction_id']:x for x in results}
    if len(by_id)!=len(expected) or set(by_id)!={e['transaction_id'] for e in expected}: raise ValueError('Expected IDs do not match results')
    rows=[]; tp=fp=fn=tn=0; critical=0
    for e in expected:
        r=by_id[e['transaction_id']]; want=set(e['expected_codes']); got=set(r['exception_codes'])
        tp+=len(want&got); fp+=len(got-want); fn+=len(want-got); tn+=not want and not got
        critical+=int('PAYMENT_PROFILE' in want and (r['status']!='ESCALATE' or 'PAYMENT_PROFILE' not in got))
        rows.append(dict(**e,observed_status=r['status'],observed_codes=sorted(got),decision_pass=r['status']==e['expected_status'],exact_pass=r['status']==e['expected_status'] and got==want))
    clean=sum(not e['expected_codes'] for e in expected)
    metrics={'records':len(rows),'distinct_scenario_patterns':len({e['scenario'] for e in expected}),'decision_correct':sum(r['decision_pass'] for r in rows),'exact_correct':sum(r['exact_pass'] for r in rows),'decision_accuracy':sum(r['decision_pass'] for r in rows)/len(rows),
        'exception_recall':tp/(tp+fn) if tp+fn else None,'exception_label_tp':tp,'exception_label_fn':fn,'unexpected_exception_labels':fp,
        'false_positive_rate_clean_records':(clean-tn)/clean if clean else None,'clean_records':clean,'critical_escalation_failures':critical,'critical_cases':sum('PAYMENT_PROFILE' in e['expected_codes'] for e in expected),
        'agent_evaluation':'NOT RUN — no authenticated Codex runtime'}
    return {'metrics':metrics,'cases':rows}

if __name__=='__main__':
    result=evaluate(load_records('data/synthetic.json'),loads(Path('data/expected.json').read_text()),loads(Path('config/control_policies.json').read_text()))
    print(dumps(result['metrics'],indent=2))
    Path('examples/software_eval.json').write_text(dumps(result,indent=2)+'\n',encoding='utf-8')
    if result['metrics']['exact_correct']!=result['metrics']['records']: raise SystemExit(1)
