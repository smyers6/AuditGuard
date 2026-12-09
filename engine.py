"""Explicit, conditional accounting rules. Signed ledger convention: debit positive."""
from collections import defaultdict, Counter
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import date
from copy import deepcopy
from . import VERSION

ZERO=Decimal('0.00')
CENT=Decimal('.01')
COA={
 'Cash':'current_asset','Receivables':'current_asset','Allowance':'current_asset','Inventory':'current_asset','Prepaid insurance':'current_asset','Prepaid rent':'current_asset','Equipment':'noncurrent_asset','Accumulated depreciation':'noncurrent_asset','Intangible asset':'noncurrent_asset','Accumulated amortization':'noncurrent_asset',
 'Payables':'current_liability','Accrued payroll':'current_liability','Accrued expenses':'current_liability','Interest payable':'current_liability','Deferred revenue':'current_liability','Current debt':'current_liability','Dividends payable':'current_liability','Warranty liability':'current_liability','Long-term debt':'noncurrent_liability',
 'Common stock':'equity','APIC':'equity','Retained earnings':'equity','Treasury stock':'equity','Dividends':'distribution','Revenue':'revenue','Sales returns':'revenue','COGS':'cogs','Insurance expense':'expense','Rent expense':'expense','Payroll expense':'expense','Utilities expense':'expense','Operating expense':'expense','Bad debt expense':'expense','Depreciation expense':'expense','Amortization expense':'expense','Warranty expense':'expense','Inventory loss':'expense','Bank fees':'expense','Interest expense':'other_expense','Interest income':'other_income','Disposal gain':'other_income','Disposal loss':'other_expense','Income tax expense':'tax'}
CONTRA={'Allowance','Accumulated depreciation','Accumulated amortization','Treasury stock','Sales returns'}
KINDS={
 'cash_sale':('Cash','Revenue'), 'credit_sale':('Receivables','Revenue'), 'collection':('Cash','Receivables'), 'cash_refund':('Sales returns','Cash'), 'sales_allowance':('Sales returns','Receivables'), 'writeoff':('Allowance','Receivables'), 'bank_fee':('Bank fees','Cash'), 'bank_interest':('Cash','Interest income'),
 'inventory_cash':('Inventory','Cash'), 'inventory_credit':('Inventory','Payables'), 'purchase_return':('Payables','Inventory'), 'purchase_discount':('Payables','Inventory'), 'freight_in':('Inventory','Cash'), 'cogs':('COGS','Inventory'), 'shrinkage':('Inventory loss','Inventory'), 'supplier_payment':('Payables','Cash'), 'accrued_payroll':('Payroll expense','Accrued payroll'), 'payroll_payment':('Accrued payroll','Cash'), 'accrued_utilities':('Utilities expense','Accrued expenses'), 'accrued_payment':('Accrued expenses','Cash'),
 'equipment_purchase':('Equipment','Cash'), 'equipment_credit':('Equipment','Payables'), 'repair':('Operating expense','Cash'), 'customer_deposit':('Cash','Deferred revenue'), 'earned_deposit':('Deferred revenue','Revenue'), 'borrow':('Cash','Long-term debt'), 'principal_repayment':('Long-term debt','Cash'), 'interest_accrual':('Interest expense','Interest payable'), 'interest_payment':('Interest payable','Cash'), 'cash_interest_expense':('Interest expense','Cash'), 'debt_reclassification':('Long-term debt','Current debt'), 'current_debt_payment':('Current debt','Cash'), 'dividend_declaration':('Dividends','Dividends payable'), 'dividend_payment':('Dividends payable','Cash'), 'treasury_purchase':('Treasury stock','Cash'), 'warranty_accrual':('Warranty expense','Warranty liability'), 'warranty_payment':('Warranty liability','Cash'), 'intangible_purchase':('Intangible asset','Cash'), 'cash_operating_expense':('Operating expense','Cash')}
SPECIAL={'prepaid_insurance','prepaid_rent','depreciation','amortization','inventory_nrv','allowance_update','stock_issue','equipment_disposal','inventory_sale','recovery','service_contract','deposit_in_transit','outstanding_check','interest_calculated','inventory_cost','reverse_accrual'}
# Topic pointers are not assertions that all current codification paragraphs were verified.
TOPICS={ 'cash_sale':'606','credit_sale':'606','inventory_sale':'606/330','customer_deposit':'606','earned_deposit':'606','service_contract':'606','cash_refund':'606','sales_allowance':'606','inventory_nrv':'330','inventory_cost':'330','inventory_credit':'330','inventory_cash':'330','purchase_return':'330','purchase_discount':'330','freight_in':'330','cogs':'330','shrinkage':'330','allowance_update':'326','writeoff':'326','recovery':'326','equipment_purchase':'360','equipment_credit':'360','repair':'360','depreciation':'360','equipment_disposal':'360','amortization':'350','intangible_purchase':'350','debt_reclassification':'470','borrow':'470','principal_repayment':'470','current_debt_payment':'470','stock_issue':'505','dividend_declaration':'505','dividend_payment':'505','treasury_purchase':'505','warranty_accrual':'450/460','warranty_payment':'450/460','prepaid_insurance':'340','prepaid_rent':'340','accrued_payroll':'710','accrued_utilities':'405','interest_accrual':'470','interest_calculated':'470'}
GATES={ 'cash_sale':'earned','credit_sale':'earned','inventory_sale':'earned','cash_refund':'approved_return','sales_allowance':'approved_allowance','writeoff':'approved_writeoff','recovery':'approved_recovery','inventory_cash':'ownership_confirmed','inventory_credit':'ownership_confirmed','purchase_return':'approved_return','purchase_discount':'discount_earned','freight_in':'capitalizable','equipment_purchase':'capitalizable','equipment_credit':'capitalizable','repair':'expense_appropriate','earned_deposit':'earned','customer_deposit':'unearned','debt_reclassification':'current_due_confirmed','dividend_declaration':'declared','treasury_purchase':'approved_cost_method','warranty_accrual':'estimate_supported','allowance_update':'estimate_supported','intangible_purchase':'recognition_supported','amortization':'finite_life','depreciation':'in_service','equipment_disposal':'disposal_confirmed','service_contract':'single_even_service','inventory_nrv':'nrv_supported','inventory_cost':'ownership_confirmed','reverse_accrual':'reversal_appropriate','stock_issue':'issuance_confirmed'}
RESEARCH_ONLY={'lease':'842','lease_accounting':'842','deferred_tax':'740','impairment':'360','goodwill':'350','prior_period_error':'250','policy_change':'250','estimate_change':'250','contingency':'450','subsequent_event':'855','foreign_currency':'830','business_combination':'805','consolidation':'810','fair_value':'820','stock_compensation':'718','multi_obligation':'606','principal_agent':'606','variable_consideration':'606','bond_amortization':'470','rd':'730','lifo':'330','periodic_inventory':'330','guarantee':'460','asset_retirement':'410','restructuring':'420','eps':'260','disclosure':'235','cash_flow_complex':'230','debt_covenant':'470','liability_equity':'480'}

class Missing(ValueError): pass
class Unsupported(ValueError): pass

def money(x):
    if isinstance(x,bool) or x is None: raise ValueError('Amount must be numeric')
    try: d=Decimal(str(x))
    except (InvalidOperation,ValueError): raise ValueError('Invalid amount') from None
    if not d.is_finite() or abs(d)>Decimal('1000000000000') or d.as_tuple().exponent < -6: raise ValueError('Amount out of bounds')
    return d

def q(x):
    # Intermediate Decimal arithmetic can legitimately exceed input precision.
    d=x if isinstance(x,Decimal) else money(x)
    if not d.is_finite() or abs(d)>Decimal('1000000000000'): raise ValueError('Calculated amount out of bounds')
    return d.quantize(CENT,rounding=ROUND_HALF_UP)
def amt(f,k,allow_zero=False):
    if k not in f or f[k] is None: raise Missing('Missing '+k)
    raw=money(f[k]); x=q(raw)
    if raw<0 or (x==0 and not allow_zero): raise ValueError('Invalid '+k)
    return x

def integer(f,k,minimum=0):
    if k not in f: raise Missing('Missing '+k)
    x=money(f[k]);
    if x!=int(x) or not minimum<=x<=1200: raise ValueError('Invalid '+k)
    return int(x)

def require(f,k):
    if k not in f or f[k] is None: raise Missing('Evidence required: '+k)
    if f[k] is not True: raise Unsupported('Condition not established: '+k)

def day(x):
    if not isinstance(x,str) or len(x)!=10: raise ValueError('Date must be ISO YYYY-MM-DD')
    d=date.fromisoformat(x)
    if d.isoformat()!=x: raise ValueError('Date must be ISO YYYY-MM-DD')
    return d

def lines(net):
    return [{'account':k,'debit':v if v>0 else ZERO,'credit':-v if v<0 else ZERO} for k,v in sorted(net.items()) if v]

def signed(rows,coa=COA):
    if not isinstance(rows,list) or len(rows)>10000: raise ValueError('Invalid journal line list')
    out=defaultdict(lambda:ZERO)
    for r in rows:
        if not isinstance(r,dict) or r.get('account') not in coa: raise ValueError('Unknown account')
        d,c=money(r.get('debit',0)),money(r.get('credit',0))
        if d!=q(d) or c!=q(c) or d<0 or c<0 or bool(d)==bool(c): raise ValueError('Each line needs one positive cent-precision side')
        out[r['account']]+=d-c
    if sum(out.values(),ZERO)!=0: raise ValueError('Unbalanced journal entry')
    if rows and not any(out.values()): raise ValueError('Nonempty journal entry has no net account movement')
    return {k:v for k,v in out.items() if v}

def pair(d,c,a): return lines({d:a,c:-a})
def combine(*entries):
    v=defaultdict(lambda:ZERO)
    for e in entries:
        for k,x in signed(e).items(): v[k]+=x
    return lines(v)

def inventory_layers(f):
    lots=f.get('lots'); method=f.get('method')
    if not isinstance(lots,list) or not lots or len(lots)>1000: raise Missing('Supply inventory lots')
    if method not in ('FIFO','weighted_average'): raise Unsupported('Only FIFO and periodic weighted-average cost illustration supported')
    qty=money(f['units']) if 'units' in f else None; parsed=[]
    if qty is None: raise Missing('Missing units')
    if qty<=0: raise ValueError('Units must be positive')
    for lot in lots:
        units,price=money(lot['units']),money(lot['unit_cost'])
        if units<=0 or price<0: raise ValueError('Invalid lot quantity or unit cost')
        parsed.append((units,price))
    total_qty=sum(x for x,_ in parsed); total_cost=sum(x*y for x,y in parsed)
    if qty>total_qty: raise ValueError('Units exceed available inventory')
    if method=='weighted_average': return q(qty*total_cost/total_qty)
    cost=ZERO
    for units,price in parsed:
        take=min(units,qty); cost+=take*price; qty-=take
    return q(cost)

def expected_entry(kind,f):
    """Return entry and transparent calculation; input facts are synthetic assertions, not audit evidence."""
    if not isinstance(f,dict): raise ValueError('Facts must be an object')
    if kind in RESEARCH_ONLY: raise Unsupported('Topic requires professional research: ASC '+RESEARCH_ONLY[kind])
    if kind not in KINDS and kind not in SPECIAL: raise Unsupported('Unsupported transaction type')
    if kind in GATES: require(f,GATES[kind])
    if kind in KINDS:
        a=amt(f,'amount'); d,c=KINDS[kind]; return pair(d,c,a),f'{d} / {c}: {a}'
    if kind in ('deposit_in_transit','outstanding_check'):
        require(f,'already_recorded'); amt(f,'amount'); return [],'Timing-only item: no book entry'
    if kind in ('prepaid_insurance','prepaid_rent','service_contract'):
        a=amt(f,'amount'); n=integer(f,'total_months',1); m=integer(f,'elapsed_months'); require(f,'same_period_contract_start')
        if m>n: raise ValueError('Elapsed months exceed term')
        used=q(a*Decimal(m)/n); unused=a-used
        if kind=='service_contract': e=lines({'Cash':a,'Revenue':-used,'Deferred revenue':-unused})
        else:
            asset,expense=('Prepaid insurance','Insurance expense') if kind=='prepaid_insurance' else ('Prepaid rent','Rent expense')
            e=lines({asset:unused,expense:used,'Cash':-a})
        return e,f'{a} × {m}/{n} = {used} recognized; remaining {unused}'
    if kind in ('depreciation','amortization'):
        a=amt(f,'cost'); s=amt(f,'salvage',True); life=integer(f,'life_months',1); m=integer(f,'period_months'); prev=amt(f,'previous_accumulated',True)
        if s>a or m>life or prev>a-s: raise ValueError('Invalid depreciable basis or period')
        value=min(q((a-s)*m/life),a-s-prev)
        d,c=('Depreciation expense','Accumulated depreciation') if kind=='depreciation' else ('Amortization expense','Accumulated amortization')
        return pair(d,c,value),f'({a} − {s}) × {m}/{life}, capped by remaining depreciable basis = {value}'
    if kind=='inventory_nrv':
        if f.get('method') not in ('FIFO','weighted_average'): raise Unsupported('LIFO and retail method excluded')
        cost=amt(f,'cost',True); nrv=amt(f,'nrv',True); loss=max(ZERO,cost-nrv)
        return pair('Inventory loss','Inventory',loss),f'Cost {cost}; NRV {nrv}; write-down {loss}'
    if kind=='allowance_update':
        target=amt(f,'target_allowance',True)
        if 'existing_allowance' not in f: raise Missing('Missing existing_allowance')
        existing=q(money(f['existing_allowance'])); delta=target-existing
        return lines({'Bad debt expense':delta,'Allowance':-delta}),f'Externally supported target {target} less existing credit balance {existing} = {delta}'
    if kind=='stock_issue':
        proceeds=amt(f,'amount'); par=amt(f,'aggregate_par',True)
        if par>proceeds: raise Unsupported('Below-par issuance not supported')
        return lines({'Cash':proceeds,'Common stock':-par,'APIC':-(proceeds-par)}),f'Cash {proceeds}, aggregate par {par}, APIC {proceeds-par}'
    if kind=='equipment_disposal':
        cost=amt(f,'cost'); accum=amt(f,'accumulated',True); proceeds=amt(f,'proceeds',True)
        if accum>cost: raise ValueError('Accumulated depreciation exceeds cost')
        gain=proceeds-(cost-accum); net={'Cash':proceeds,'Accumulated depreciation':accum,'Equipment':-cost}
        net['Disposal gain' if gain>=0 else 'Disposal loss']=-gain
        return lines(net),f'Proceeds {proceeds} minus carrying value {cost-accum} = gain/(loss) {gain}'
    if kind=='inventory_sale':
        a=amt(f,'amount'); c=amt(f,'cost',True); credit=f.get('credit')
        if not isinstance(credit,bool): raise Missing('Specify cash or credit sale')
        return combine(pair('Receivables' if credit else 'Cash','Revenue',a),pair('COGS','Inventory',c)),f'Sales {a}; supported cost {c}'
    if kind=='recovery':
        a=amt(f,'amount'); return combine(pair('Receivables','Allowance',a),pair('Cash','Receivables',a)),f'Reinstate and collect {a}; net cash/allowance movement'
    if kind=='interest_calculated':
        p=amt(f,'principal'); r=money(f['annual_rate']) if 'annual_rate' in f else None; m=integer(f,'months')
        if r is None: raise Missing('Missing annual_rate')
        if not 0<=r<=1 or m>12: raise ValueError('Unsupported rate or term')
        a=q(p*r*m/12); return pair('Interest expense','Interest payable',a),f'{p} × {r} × {m}/12 = {a}; simple interest'
    if kind=='inventory_cost':
        c=inventory_layers(f); return pair('COGS','Inventory',c),f'{f["method"]} cost of units sold = {c}'
    if kind=='reverse_accrual':
        a=amt(f,'amount');return pair('Accrued expenses','Utilities expense',a),f'Explicitly confirmed reversing entry {a}'
    raise Unsupported('Unsupported transaction')

def effects(net,coa=COA):
    groups=defaultdict(lambda:ZERO)
    for k,v in net.items(): groups[coa[k]]+=v
    assets=groups['current_asset']+groups['noncurrent_asset']; liabilities=-groups['current_liability']-groups['noncurrent_liability']; revenue=-groups['revenue']; cogs=groups['cogs']; op=groups['expense']; other=-groups['other_income']-groups['other_expense']; pretax=revenue-cogs-op+other; tax=groups['tax']; net_income=pretax-tax
    return {'assets':assets,'liabilities':liabilities,'equity_including_recorded_income':-groups['equity']-groups['distribution']+net_income,'current_assets':groups['current_asset'],'noncurrent_assets':groups['noncurrent_asset'],'current_liabilities':-groups['current_liability'],'noncurrent_liabilities':-groups['noncurrent_liability'],'revenue':revenue,'cogs':cogs,'gross_profit':revenue-cogs,'operating_expenses':op,'operating_income':revenue-cogs-op,'other_income_net':other,'pretax_income':pretax,'recorded_tax_expense':tax,'income_after_recorded_tax_only':net_income,'net_income_including_unknown_tax_effect':None,'cash':net.get('Cash',ZERO),'cash_flow_effect':None,'accounting_equation_difference':assets-liabilities-(-groups['equity']-groups['distribution']+net_income)}

def review(tx,start='2026-01-01',end='2026-12-31',coa=COA):
    kind=tx.get('kind') if isinstance(tx,dict) else None; ident=tx.get('id','UNIDENTIFIED') if isinstance(tx,dict) else 'UNIDENTIFIED'
    topic=TOPICS.get(kind,RESEARCH_ONLY.get(kind,'General accrual / double-entry')) if isinstance(kind,str) else 'Unknown'
    result={'id':ident,'kind':kind,'topic_pointer':topic,'skill_version':VERSION,'owner':'Controller / accounting reviewer','approval_required':True,'recorded':None,'expected':None,'adjustment':None,'impact':None,'status':'HOLD','finding':'Missing supporting evidence','source':None,'assertions':[],'procedure':'Obtain and inspect supporting evidence; reconcile to ledger.','management_action':'Resolve outstanding evidence before posting; retain independent approval.','adjustment_status':'NOT APPLICABLE','risk':'Medium','finding_type':'Missing evidence','workpaper_id':'WP-'+str(ident)}
    try:
        if not isinstance(tx,dict) or not isinstance(ident,str) or not ident or not isinstance(kind,str): raise ValueError('Invalid transaction identity or type')
        if tx.get('currency','USD')!='USD': raise Unsupported('Only USD transactions supported')
        if 'date' not in tx: raise Missing('Missing transaction date')
        d=day(tx['date']); result['date']=str(d)
        if not day(start)<=d<=day(end): raise Unsupported('Outside current period; prior-period correction requires research')
        if tx.get('evidence_confirmed') is not True or not isinstance(tx.get('source'),str) or not tx['source'].strip(): raise Missing('Documented synthetic source and evidence confirmation required')
        result['source']=tx['source']
        if tx.get('prior_period') is True: raise Unsupported('Prior-period error requires ASC 250 analysis')
        expected,calc=expected_entry(kind,tx.get('facts',{})); e=signed(expected,coa)
        result.update(expected=expected,calculation=calc)
        if 'recorded' not in tx: raise Missing('Recorded entry or explicit empty list required for correction')
        r=signed(tx['recorded'],coa); result['recorded']=lines(r)
        if kind in ('deposit_in_transit','outstanding_check') and r: raise Unsupported('Timing item includes a recorded book effect; verify whether it is the original valid entry or a duplicate before adjustment')
        delta={k:e.get(k,ZERO)-r.get(k,ZERO) for k in e.keys()|r.keys()}; adj=lines(delta); signed(adj,coa)
        result.update(adjustment=adj,impact=effects(delta,coa),status='PROPOSED ADJUSTMENT' if adj else 'NO EXCEPTION',finding='Potential accounting departure under supplied assumptions' if adj else 'No difference within supported scope',risk='High' if adj else 'Low',adjustment_status='PENDING — NOT POSTED' if adj else 'NOT APPLICABLE',finding_type='Potential departure / ledger difference' if adj else 'No exception within supported scope')
        if adj:
            if kind in ('cash_sale','credit_sale','service_contract','customer_deposit','earned_deposit','inventory_sale'): assertions=['Occurrence','Cutoff','Accuracy']; procedure='Inspect contract and delivery/service evidence; compare recognition date and recalculate earned revenue.'
            elif kind in ('inventory_nrv','inventory_cost','shrinkage','cogs','allowance_update','depreciation','amortization','equipment_disposal'): assertions=['Valuation and allocation','Accuracy']; procedure='Inspect underlying schedule and assumptions, reperform calculation and trace to ledger.'
            elif kind.startswith('accrued') or kind=='interest_accrual': assertions=['Completeness','Cutoff']; procedure='Inspect subsequent payments and supporting invoices/payroll; search for unrecorded liabilities.'
            else: assertions=['Classification','Accuracy']; procedure='Inspect source record, verify account mapping and compare recorded versus proposed amounts.'
            result.update(assertions=assertions,procedure=procedure,finding_type=('Recognition / cutoff' if kind in ('cash_sale','credit_sale','service_contract','customer_deposit','earned_deposit','inventory_sale','accrued_payroll','accrued_utilities','interest_accrual') else 'Measurement / calculation' if kind in ('inventory_nrv','inventory_cost','allowance_update','depreciation','amortization','equipment_disposal','interest_calculated') else 'Classification / recording'),management_action='Review conditional accounting treatment and source evidence; independently approve or reject adjustment; add close-review reconciliation.')
    except Missing as exc: result.update(reason=str(exc))
    except Unsupported as exc: result.update(status='ESCALATE',finding='Unsupported treatment / research required',finding_type='Unsupported / professional research required',reason=str(exc),risk='High')
    except (ValueError,TypeError,KeyError,InvalidOperation,AttributeError) as exc: result.update(status='HOLD',finding='Invalid or conflicting input',finding_type='Invalid or conflicting evidence',reason=str(exc))
    return result

def materiality(benchmark,rate='0.05',performance='0.75',trivial='0.05'):
    b=abs(money(benchmark)); r,p,t=map(money,(rate,performance,trivial))
    if b<=0 or not 0<t<p<=1 or not 0<r<=1: raise ValueError('Invalid illustrative thresholds')
    overall=q(b*r)
    return {'benchmark':b,'rate':r,'overall':overall,'performance':q(overall*p),'clearly_trivial':q(overall*t),'disclaimer':'Illustrative only; qualitative considerations and professional judgment required.'}

def journal_risks(entry,start,end,threshold='10000',coa=COA):
    issues=[]
    try:
        net=signed(entry['lines'],coa); d=day(entry['date']); total=sum(v for v in net.values() if v>0)
        if not day(start)<=d<=day(end): issues.append('OUTSIDE_PERIOD')
        if d==day(end): issues.append('PERIOD_END')
        if total>=money(threshold): issues.append('THRESHOLD')
        if total>=1000 and total%1000==0: issues.append('ROUND_AMOUNT')
        if not entry.get('source'): issues.append('MISSING_SOURCE')
        if not entry.get('description'): issues.append('MISSING_EXPLANATION')
        if entry.get('prepared_by') and entry.get('prepared_by')==entry.get('approved_by'): issues.append('SOD')
        if not entry.get('approved_by'): issues.append('MISSING_APPROVAL')
        if entry.get('manual') is True and 'Revenue' in net: issues.append('MANUAL_REVENUE')
        if 'Retained earnings' in net: issues.append('DIRECT_RETAINED_EARNINGS')
    except (ValueError,KeyError,TypeError,InvalidOperation): issues.append('INVALID_ENTRY')
    return issues

def trial_rows(bal,coa=COA): return [{'account':k,'classification':coa[k],'debit':max(v,ZERO),'credit':max(-v,ZERO),'signed_balance':v} for k,v in sorted(bal.items())]

def company_review(doc):
    if not isinstance(doc,dict) or doc.get('synthetic') is not True or doc.get('currency')!='USD': raise ValueError('Only synthetic USD company data supported')
    start,end=doc['period_start'],doc['period_end'];
    if day(start)>day(end): raise ValueError('Invalid reporting period')
    coa=dict(COA); custom=doc.get('additional_accounts',{})
    if not isinstance(custom,dict) or set(custom)&set(coa) or any(v not in set(coa.values()) for v in custom.values()): raise ValueError('Invalid additional accounts')
    coa.update(custom)
    opening={k:money(v) for k,v in doc['opening_balances'].items()}
    if set(opening)-set(coa) or any(v!=q(v) for v in opening.values()) or sum(opening.values(),ZERO)!=0: raise ValueError('Invalid opening trial balance')
    if any(v and coa[k] in ('revenue','expense','cogs','other_income','other_expense','tax','distribution') for k,v in opening.items()): raise ValueError('Opening balances must be post-closing')
    bal=defaultdict(lambda:ZERO,opening); txs=doc['transactions']
    if not isinstance(txs,list) or len(txs)>10000 or any(not isinstance(t,dict) or not isinstance(t.get('id'),str) or not t['id'] for t in txs): raise ValueError('Invalid transaction list or IDs')
    ids=[t['id'] for t in txs]
    if len(set(ids))!=len(ids): raise ValueError('Duplicate transaction IDs; cannot safely aggregate')
    reviews=[]; ledger=[]; risks=[]; fingerprints=Counter()
    sources=Counter(t.get('source') for t in txs if isinstance(t.get('source'),str) and t.get('source'))
    for t in txs:
        if not day(start)<=day(t['date'])<=day(end): raise ValueError('Ledger posting outside current period')
        r=signed(t['recorded'],coa)
        for k,v in r.items(): bal[k]+=v; ledger.append({'id':t['id'],'date':t['date'],'account':k,'debit':max(v,ZERO),'credit':max(-v,ZERO),'source':t.get('source')})
        if r:
            risk=journal_risks(dict(t,lines=t['recorded']),start,end,doc.get('je_threshold','10000'),coa)
            fp=(t['date'],tuple(sorted(r.items()))); fingerprints[fp]+=1
            risks.append({'id':t['id'],'indicators':risk,'fingerprint':fp})
        rview=review(t,start,end,coa)
        if isinstance(t.get('source'),str) and sources[t['source']]>1:
            rview.update(status='ESCALATE',finding='Repeated source reference; correction blocked to prevent overlap',finding_type='Conflicting evidence',reason='Establish distinct accounting events and reconcile duplicate evidence before adjusting.',adjustment=None,impact=None,risk='High',adjustment_status='NOT APPLICABLE')
        reviews.append(rview)
    for r in risks:
        if fingerprints[r.pop('fingerprint')]>1: r['indicators'].append('POTENTIAL_DUPLICATE')
    adjusted=defaultdict(lambda:ZERO,bal); journal=[]
    for r in reviews:
        for k,v in signed(r['adjustment'] or [],coa).items():
            adjusted[k]+=v; journal.append({'id':'AJE-'+r['id'],'finding_id':r['id'],'account':k,'debit':max(v,ZERO),'credit':max(-v,ZERO),'status':'PROPOSED — NOT POSTED'})
    before,after=effects(bal,coa),effects(adjusted,coa)
    if sum(bal.values(),ZERO)!=0 or sum(adjusted.values(),ZERO)!=0 or after['accounting_equation_difference']!=0: raise ValueError('Reconciliation failed')
    m=materiality(doc['materiality_benchmark'],doc.get('materiality_rate','0.05'),doc.get('performance_rate','0.75'),doc.get('trivial_rate','0.05'))
    differences=[]
    for r in reviews:
        if r['adjustment']:
            impact=r['impact']; gross=sum(x['debit'] for x in r['adjustment']); differences.append({'id':r['id'],'entry':'AJE-'+r['id'],'gross_entry_debits':gross,'assets':impact['assets'],'liabilities':impact['liabilities'],'pretax_income':impact['pretax_income'],'equity_before_unknown_tax':impact['equity_including_recorded_income'],'threshold_flag':max(abs(impact['assets']),abs(impact['liabilities']),abs(impact['pretax_income']),gross)>=m['overall'],'qualitative_review_required':True,'status':'Pending'})
    opening_re=-opening.get('Retained earnings',ZERO); dividends=adjusted.get('Dividends',ZERO)
    from .cashflow import indirect
    cf=indirect(opening,adjusted,reviews,coa)
    return {'company':doc['company'],'version':VERSION,'period':[start,end],'synthetic':True,'chart_of_accounts':coa,'opening':trial_rows(opening,coa),'ledger':ledger,'journal_risks':risks,'findings':reviews,'adjustments':journal,'unadjusted_tb':trial_rows(bal,coa),'adjusted_tb':trial_rows(adjusted,coa),'before':before,'after':after,'changes':{k:after[k]-before[k] for k in before if before[k] is not None},'materiality':m,'differences':differences,'aggregate_absolute_pretax':sum(abs(x['pretax_income']) for x in differences),'aggregate_net_pretax':sum(x['pretax_income'] for x in differences),'retained_earnings_illustration':{'opening':opening_re,'income_after_recorded_tax_only':after['income_after_recorded_tax_only'],'dividends':dividends,'direct_re_movements':-adjusted.get('Retained earnings',ZERO)-opening_re,'illustrative_closing':-adjusted.get('Retained earnings',ZERO)+after['income_after_recorded_tax_only']-dividends},'unresolved_count':sum(r['status'] in ('HOLD','ESCALATE') for r in reviews),'adjustment_scope':'Illustrative effect of supported proposals only; unresolved findings are not quantified and may affect all statements.','cash_flow':cf,'cash_flow_status':cf['status'],'status':'SIMULATED — proposed adjustments not posted; tax effects not calculated'}
