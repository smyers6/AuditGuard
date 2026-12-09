import argparse,sys
from pathlib import Path
from auditguard.io import loads,dumps
from .inputs import load
from .engine import review,company_review,expected_entry,signed
from .report import write

def main(argv=None):
    p=argparse.ArgumentParser(description='Synthetic financial accounting; no actual journal posting.')
    p.add_argument('input',type=Path); p.add_argument('--out',type=Path,required=True); p.add_argument('--mode',choices=['review','generate','company'],default='review'); p.add_argument('--start',default='2026-01-01');p.add_argument('--end',default='2026-12-31'); a=p.parse_args(argv)
    try:
        d=load(a.input)
        if a.mode=='company': result=company_review(d)
        else:
            records=d if isinstance(d,list) else [d]; ids=[r.get('id') for r in records]
            if len(set(ids))!=len(ids): raise ValueError('Duplicate transaction ID')
            rr=[]
            for t in records:
                if a.mode=='generate':
                    # Proposed initial entry, not an audit correction; preserve supplied data.
                    r=review(dict(t,recorded=[]),a.start,a.end)
                    r.update(adjustment=None,impact=None,recorded=None,status='PROPOSED INITIAL ENTRY' if r['status'] in ('NO EXCEPTION','PROPOSED ADJUSTMENT') else r['status'],finding='Initial entry illustration; no recorded ledger comparison' if r['expected'] is not None else r['finding'])
                else: r=review(t,a.start,a.end)
                rr.append(r)
            result={'version':'2.0.0','synthetic':True,'findings':rr,'mode':a.mode}
        rules=loads((Path(__file__).resolve().parents[1]/'config/gaap_register.json').read_text(encoding='utf-8'))
        write(a.out,result,rules); print(dumps({'records':len(result['findings']),'proposed_adjustments':sum(bool(r['adjustment']) for r in result['findings']),'unresolved':sum(r['status'] in ('HOLD','ESCALATE') for r in result['findings']),'output':a.out.name},indent=2)); return 0
    except Exception as e: print(f'Financial review failed: {e}',file=sys.stderr); return 2
if __name__=='__main__': sys.exit(main())
