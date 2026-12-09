"""Read-only review reports; all amounts retain Decimal strings in JSON."""
from collections import Counter
from pathlib import Path
from .io import dumps, write_sheet, csv_safe
from openpyxl import Workbook
import csv


def summarize(results):
    return {'transactions':len(results),'status_counts':dict(Counter(x['status'] for x in results)),
            'risk_counts':dict(Counter(x['risk'] for x in results)),
            'exception_counts':dict(Counter(c for x in results for c in x['exception_codes']))}


def write_reports(results,directory):
    d=Path(directory); d.mkdir(parents=True,exist_ok=True)
    summary=summarize(results)
    (d/'reviews.json').write_text(dumps({'summary':summary,'reviews':results},indent=2)+'\n',encoding='utf-8')
    heads=['Transaction','Invoice','Vendor','PO','Receipt','Decision','Risk','Exception codes','Owner','Approver','Approval required','Source','Policy','Skill']
    rows=[[x['transaction_id'],x['invoice_id'],x['vendor_id'],x['po_id'],x['receipt_id'],x['recommendation'],x['risk'],', '.join(x['exception_codes']),x['owner'],x['approver'],'Yes',x['source'],x['policy_version'],x['skill_version']] for x in results]
    with (d/'transactions.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f); w.writerow(heads); w.writerows([csv_safe(y) for y in row] for row in rows)
    wb=Workbook(); wb.remove(wb.active)
    management=[['Records reviewed',summary['transactions'],'All synthetic; no assurance'],['Ready',summary['status_counts'].get('READY',0),'Manager must authorize payment'],['Hold',summary['status_counts'].get('HOLD',0),'Clerk obtains/corrects evidence'],['Escalate',summary['status_counts'].get('ESCALATE',0),'Stop processing; manager reviews'],['Critical risk',summary['risk_counts'].get('Critical',0),'Independent verification and manager release required']]
    management += [[code,count,'Number of transactions with this exception'] for code,count in sorted(summary['exception_counts'].items())]
    write_sheet(wb,'Management',['Metric','Count','Interpretation'],management,{1:28,2:15,3:70})
    write_sheet(wb,'Transactions',heads,rows,{1:17,2:17,3:17,4:17,5:17,6:34,7:14,8:38,9:35,10:35,11:18,12:42,13:14,14:14})
    failures=[]; detail=[]; counts=Counter()
    for x in results:
        # A control can have multiple observations; count unique outcome per transaction/control.
        grouped={}
        for c in x['checks']:
            line=[x['transaction_id'],c['control'],c['outcome'],c['expected'],c['observed'],c['assertion'],c['risk'],c['remediation'],x['owner']]
            detail.append(line); grouped[c['control']]=c['outcome']
            if c['outcome']=='FAIL': failures.append(line)
        counts.update(grouped.items())
    cols=['Transaction','Control','Outcome','Expected condition','Observed condition','Assertion / objective','Risk','Remediation','Owner']
    widths={1:17,2:24,3:20,4:48,5:48,6:28,7:15,8:70,9:35}
    write_sheet(wb,'Exceptions',cols,failures,widths)
    write_sheet(wb,'Control detail',cols,detail,widths)
    write_sheet(wb,'Control summary',['Control','Pass','Fail','Not evaluated'],[[c,counts[c,'PASS'],counts[c,'FAIL'],counts[c,'NOT EVALUATED']] for c in sorted({c for c,_ in counts})],{1:30,2:16,3:16,4:20})
    calc=[]
    for x in results:
        c=x['calculations']; calc.append([x['transaction_id'],'Invoice total',c.get('stated_total'),c.get('recalculated_total'),c.get('total_difference'),None,None])
        for sku,y in c.get('lines',{}).items(): calc.append([x['transaction_id'],'Line '+sku,y['stated'],y['recalculated'],y['difference'],None,None])
        for sku,y in c.get('quantities',{}).items(): calc.append([x['transaction_id'],'Quantity '+sku,y['current'],y['cumulative'],None,y['ordered'],y['received']])
    write_sheet(wb,'Calculations',['Transaction','Item','Stated / current','Calculated / cumulative','Difference','Ordered qty','Received qty'],calc,{1:17,2:30})
    wb.save(d/'audit_workpaper.xlsx')
    md=['# AuditGuard AI — management review','', '**Synthetic prototype only. No payment authorization or audit assurance.**','',f"Records reviewed: {len(results)}",'','| Decision | Count |','|---|---:|']
    md += [f'| {s} | {summary["status_counts"].get(s,0)} |' for s in ('READY','HOLD','ESCALATE')]
    md += ['','## Exception frequency','', '| Control | Affected records |','|---|---:|']+[f'| {k} | {v} |' for k,v in sorted(summary['exception_counts'].items())]
    md += ['','## Human actions','', 'Review the exception register, obtain missing evidence and document independent vendor verification before manager release. READY is a recommendation, not an approval. The engine does not perform payment actions.','']
    (d/'management_summary.md').write_text('\n'.join(md),encoding='utf-8')
    return summary
