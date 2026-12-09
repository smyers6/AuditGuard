"""Portable workbook generator reuses the existing project's literal-text safety helper."""
from pathlib import Path
from decimal import Decimal
import csv
from openpyxl import Workbook
from auditguard.io import dumps,write_sheet,csv_safe
from .engine import ZERO,COA

MONEY='#,##0.00;[Red](#,##0.00);–'
def write(out,result,rules):
    p=Path(out)
    if p.exists() and (not p.is_dir() or any(p.iterdir())): raise ValueError('Output directory must be new or empty')
    p.mkdir(parents=True,exist_ok=True)
    (p/'review.json').write_text(dumps(result,indent=2)+'\n',encoding='utf-8')
    wb=Workbook(); wb.remove(wb.active); wb.properties.creator='AuditGuard AI'; wb.properties.title='Synthetic financial accounting workpaper'; wb.properties.description='Illustrative; proposed entries not posted.'
    def sheet(name,headers,rows,widths=None,amountcols=()):
        rows=list(rows); safe_rows=[[float(x) if isinstance(x,Decimal) else x for x in row] for row in rows]
        ws=write_sheet(wb,name,headers,safe_rows,widths)
        for row in ws.iter_rows(min_row=2):
            for i in amountcols:
                if isinstance(row[i-1].value,(float,int)) and not isinstance(row[i-1].value,bool): row[i-1].number_format=MONEY
        return ws
    reviews=result['findings']; company='company' in result
    sheet('Engagement Overview',['Item','Value'],[['Version',result.get('version','2.0.0')],['Scope','Synthetic only; no assurance or actual posting'],['Company',result.get('company','Independent scenarios')],['Reviewed',len(reviews)],['Proposed adjustments',sum(bool(r['adjustment']) for r in reviews)],['Unresolved',sum(r['status'] in ('HOLD','ESCALATE') for r in reviews)],['Reviewer','Controller / accounting reviewer; all proposals pending'],['Tax','Tax consequences not calculated'],['Accounting authority','Topic pointers; verify applicability and current codification before use']],{1:31,2:75})
    fheads=['Finding ID','Transaction type','Status','Finding','Topic pointer','Evidence reference','Calculation','Reason / limits','Risk','Assertions','Owner']
    frows=[[r['id'],r['kind'],r['status'],r['finding'],r['topic_pointer'],r['source'],r.get('calculation'),r.get('reason'),'High' if r['risk']=='High' else r['risk'],', '.join(r['assertions']),r['owner']] for r in reviews]
    sheet('GAAP Findings Register',fheads,frows,{1:20,2:25,3:26,4:44,5:22,6:25,7:55,8:55,9:15,10:35,11:32})
    for field,name in [('recorded','Recorded Entries'),('expected','Expected Entries'),('adjustment','Proposed Adjusting Entries')]:
        rs=[[r['id'],x['account'],x['debit'],x['credit'],'Pending review; not posted' if field=='adjustment' else 'As supplied' if field=='recorded' else 'Conditional accounting model'] for r in reviews for x in (r[field] or [])]
        if rs: sheet(name,['Finding ID','Account','Debit','Credit','Status'],rs,{1:20,2:30,3:18,4:18,5:40},(3,4))
    impact=[[r['id'],k,v,'Not determined' if v is None else 'Increase' if v>0 else 'Decrease' if v<0 else 'No change'] for r in reviews if r['adjustment'] for k,v in r['impact'].items()]
    if impact: sheet('Financial Impact',['Finding ID','Measure','Proposed change','Direction'],impact,{1:20,2:45,3:22,4:24},(3,))
    procedures=[[r['id'],', '.join(r['assertions']),r['source'],r['procedure'],r['management_action'],r['owner'],'PROPOSED — NOT PERFORMED'] for r in reviews if r['status']!='NO EXCEPTION']
    if procedures: sheet('Suggested Audit Procedures',['Finding','Assertions','Source','Procedure','Management action','Owner','Execution status'],procedures,{1:20,2:34,3:26,4:65,5:65,6:32,7:31})
    for area,kinds in [('Receivables',{'collection','writeoff','allowance_update','recovery','credit_sale'}),('Inventory',{'inventory_cash','inventory_credit','inventory_sale','inventory_cost','inventory_nrv','shrinkage','cogs','purchase_return','purchase_discount'}),('Payables',{'supplier_payment','inventory_credit','equipment_credit','accrued_utilities','accrued_payroll','accrued_payment'}),('Fixed Assets',{'equipment_purchase','equipment_credit','depreciation','equipment_disposal','repair','amortization'}),('Revenue',{'cash_sale','credit_sale','customer_deposit','earned_deposit','service_contract','inventory_sale'})]:
        rs=[row for r,row in zip(reviews,frows) if r['kind'] in kinds]
        if rs: sheet(area+' Testing',fheads,rs,{1:20,2:24,3:24,4:40,5:22,6:25,7:50,8:45,9:15,10:35,11:30})
    if company:
        for key,name in [('opening','Opening Trial Balance'),('unadjusted_tb','Unadjusted Trial Balance'),('adjusted_tb','Adjusted Trial Balance')]:
            data=result[key]; rs=[[r['account'],r['classification'],r['debit'],r['credit']] for r in data]; rs.append(['TOTAL','',sum(r['debit'] for r in data),sum(r['credit'] for r in data)])
            ws=sheet(name,['Account','Classification','Debit','Credit'],rs,{1:32,2:25,3:20,4:20},(3,4)); end=len(rs)+1
            # Formula-derived tie check plus independently calculated Python totals in prior row.
            ws.cell(end+2,1,'Trial balance difference (Excel)'); ws.cell(end+2,3,f'=SUM(C2:C{end-1})-SUM(D2:D{end-1})'); ws.cell(end+2,3).number_format=MONEY
        if result['ledger']: sheet('General Ledger',['Transaction','Date','Account','Debit','Credit','Source'],[[r[k] for k in ['id','date','account','debit','credit','source']] for r in result['ledger']],{1:20,2:16,3:32,4:18,5:18,6:30},(4,5))
        if result['journal_risks']: sheet('Journal Entry Testing',['Transaction','Indicators (not fraud)'],[[r['id'],', '.join(r['indicators']) or 'None under configured tests'] for r in result['journal_risks']],{1:22,2:70})
        if result['adjustments']: sheet('Adjustment Ledger',['Entry ID','Finding ID','Account','Debit','Credit','Status'],[[r[k] for k in ['id','finding_id','account','debit','credit','status']] for r in result['adjustments']],{1:26,2:22,3:32,4:18,5:18,6:30},(4,5))
        before,after=result['before'],result['after']
        def financial_rows(keys): return [[k,before[k],after[k],result['changes'].get(k)] for k in keys]
        sheet('Financial Statement Summary',['Measure','Unadjusted','Illustrative adjusted','Change'],financial_rows(before),{1:50,2:21,3:23,4:21},(2,3,4))
        sheet('Adjusted Balance Sheet',['Measure','Unadjusted','Illustrative adjusted','Change'],financial_rows(['current_assets','noncurrent_assets','assets','current_liabilities','noncurrent_liabilities','liabilities','equity_including_recorded_income','accounting_equation_difference']),{1:42,2:21,3:23,4:21},(2,3,4))
        sheet('Adjusted Income Statement',['Measure','Unadjusted','Illustrative adjusted','Change'],financial_rows(['revenue','cogs','gross_profit','operating_expenses','operating_income','other_income_net','pretax_income','recorded_tax_expense','income_after_recorded_tax_only','net_income_including_unknown_tax_effect']),{1:48,2:21,3:23,4:21},(2,3,4))
        sheet('Retained Earnings',['Measure','Illustrative amount'],list(result['retained_earnings_illustration'].items()),{1:42,2:23},(2,))
        cf=result['cash_flow']; cfrows=[]
        for k,v in cf.items():
            if isinstance(v,dict): cfrows.extend([[k+' / '+a,b] for a,b in v.items()])
            else: cfrows.append([k,v])
        sheet('Cash Flow Analysis',['Measure','Value'],cfrows,{1:55,2:68},(2,))
        sheet('Materiality Analysis',['Measure','Value'],list(result['materiality'].items()),{1:33,2:77},(2,))
        diffs=result['differences']; keys=['id','entry','gross_entry_debits','assets','liabilities','pretax_income','equity_before_unknown_tax','threshold_flag','qualitative_review_required','status']
        if diffs: sheet('Summary of Audit Differences',keys,[[r[k] for k in keys] for r in diffs],{1:20,2:24,3:20,4:20,5:20,6:20,7:24,8:20,9:24,10:17},(3,4,5,6,7))
        sheet('Audit Risk Assessment',['Measure','Value'],[['Gross absolute pretax changes',result['aggregate_absolute_pretax']],['Net pretax change',result['aggregate_net_pretax']],['Unresolved findings',result['unresolved_count']],['Risk interpretation','Indicators are educational, not fraud determinations.']],{1:35,2:65},(2,))
    sheet('GAAP Reference Register',['Topic','Rule coverage','Source','Verification / limitations'],[[r['topic'],r['support'],r['url'],r['limitations']] for r in rules],{1:22,2:48,3:65,4:85})
    sheet('Review Checklist',['Finding ID','Required review','Status'],[[r['id'],'Confirm evidence, period, accounting guidance and entry; approve/reject independently','Pending — no sign-off'] for r in reviews],{1:22,2:75,3:35})
    wb.save(p/'financial_workpaper.xlsx')
    with (p/'findings.csv').open('w',encoding='utf-8',newline='') as f: csv.writer(f).writerows([fheads]+[[csv_safe(v) for v in row] for row in frows])
    (p/'summary.md').write_text('# Synthetic financial review\n\nNo posting or assurance. All adjustments require human approval.\n\n'+f'Records: {len(reviews)}; proposals: {sum(bool(r["adjustment"]) for r in reviews)}; unresolved: {sum(r["status"] in ("HOLD","ESCALATE") for r in reviews)}.\n\n'+('\n'.join(f'{k}: {v}' for k,v in result['changes'].items()) if company else 'Independent transaction cases; no combined ledger.'),encoding='utf-8')
