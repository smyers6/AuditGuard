"""Independent, hand-authored expected postings. No import of accounting engine."""
from copy import deepcopy
from decimal import Decimal
from auditguard.io import dumps
from pathlib import Path

def entry(*pairs):
    return [{'account':a,'debit':str(n) if n>0 else '0','credit':str(-n) if n<0 else '0'} for a,n in pairs if n]
def drcr(d,c,n): return entry((d,n),(c,-n))
def tx(i,k,f,r):
    return {'id':i,'kind':k,'date':'2026-12-31','currency':'USD','source':'FICT-DOC-'+i,'evidence_confirmed':True,'facts':f,'recorded':r,'description':'Synthetic documented event','prepared_by':'Clerk role','approved_by':'Controller role','manual':False}
# Signed expected entries are specified directly; each row independently names the accounts.
SIMPLE='''cash_sale|Cash|Revenue|earned
credit_sale|Receivables|Revenue|earned
collection|Cash|Receivables|
cash_refund|Sales returns|Cash|approved_return
sales_allowance|Sales returns|Receivables|approved_allowance
writeoff|Allowance|Receivables|approved_writeoff
bank_fee|Bank fees|Cash|
bank_interest|Cash|Interest income|
inventory_cash|Inventory|Cash|ownership_confirmed
inventory_credit|Inventory|Payables|ownership_confirmed
purchase_return|Payables|Inventory|approved_return
purchase_discount|Payables|Inventory|discount_earned
freight_in|Inventory|Cash|capitalizable
cogs|COGS|Inventory|
shrinkage|Inventory loss|Inventory|
supplier_payment|Payables|Cash|
accrued_payroll|Payroll expense|Accrued payroll|
payroll_payment|Accrued payroll|Cash|
accrued_utilities|Utilities expense|Accrued expenses|
accrued_payment|Accrued expenses|Cash|
equipment_purchase|Equipment|Cash|capitalizable
equipment_credit|Equipment|Payables|capitalizable
repair|Operating expense|Cash|expense_appropriate
customer_deposit|Cash|Deferred revenue|unearned
earned_deposit|Deferred revenue|Revenue|earned
borrow|Cash|Long-term debt|
principal_repayment|Long-term debt|Cash|
interest_accrual|Interest expense|Interest payable|
interest_payment|Interest payable|Cash|
cash_interest_expense|Interest expense|Cash|
debt_reclassification|Long-term debt|Current debt|current_due_confirmed
current_debt_payment|Current debt|Cash|
dividend_declaration|Dividends|Dividends payable|declared
dividend_payment|Dividends payable|Cash|
treasury_purchase|Treasury stock|Cash|approved_cost_method
warranty_accrual|Warranty expense|Warranty liability|estimate_supported
warranty_payment|Warranty liability|Cash|
intangible_purchase|Intangible asset|Cash|recognition_supported
cash_operating_expense|Operating expense|Cash|'''

def patterns(scale):
    n=100*scale
    for row in SIMPLE.splitlines():
        k,d,c,g=row.split('|'); f={'amount':n};
        if g:f[g]=True
        ex=drcr(d,c,n)
        yield k+'-correct',k,f,ex,ex,[], 'NO EXCEPTION'
        yield k+'-omitted',k,f,[],ex,ex,'PROPOSED ADJUSTMENT'
    # Independent expected amounts based on simple worked arithmetic.
    cases=[
      ('prepaid-insurance','prepaid_insurance',{'amount':12000*scale,'total_months':12,'elapsed_months':3,'same_period_contract_start':True},drcr('Insurance expense','Cash',12000*scale),entry(('Insurance expense',3000*scale),('Prepaid insurance',9000*scale),('Cash',-12000*scale)),drcr('Prepaid insurance','Insurance expense',9000*scale)),
      ('prepaid-rent','prepaid_rent',{'amount':1200*scale,'total_months':6,'elapsed_months':1,'same_period_contract_start':True},drcr('Rent expense','Cash',1200*scale),entry(('Rent expense',200*scale),('Prepaid rent',1000*scale),('Cash',-1200*scale)),drcr('Prepaid rent','Rent expense',1000*scale)),
      ('service-partly-earned','service_contract',{'amount':12000*scale,'total_months':12,'elapsed_months':3,'same_period_contract_start':True,'single_even_service':True},drcr('Cash','Revenue',12000*scale),entry(('Cash',12000*scale),('Revenue',-3000*scale),('Deferred revenue',-9000*scale)),drcr('Revenue','Deferred revenue',9000*scale)),
      ('service-not-started','service_contract',{'amount':12000*scale,'total_months':12,'elapsed_months':0,'same_period_contract_start':True,'single_even_service':True},drcr('Cash','Revenue',12000*scale),drcr('Cash','Deferred revenue',12000*scale),drcr('Revenue','Deferred revenue',12000*scale)),
      ('depreciation-short','depreciation',{'cost':12000*scale,'salvage':2000*scale,'life_months':50,'period_months':10,'previous_accumulated':0,'in_service':True},drcr('Depreciation expense','Accumulated depreciation',1000*scale),drcr('Depreciation expense','Accumulated depreciation',2000*scale),drcr('Depreciation expense','Accumulated depreciation',1000*scale)),
      ('depreciation-cap','depreciation',{'cost':12000*scale,'salvage':2000*scale,'life_months':50,'period_months':10,'previous_accumulated':9500*scale,'in_service':True},[],drcr('Depreciation expense','Accumulated depreciation',500*scale),drcr('Depreciation expense','Accumulated depreciation',500*scale)),
      ('fully-depreciated','depreciation',{'cost':12000*scale,'salvage':2000*scale,'life_months':50,'period_months':10,'previous_accumulated':10000*scale,'in_service':True},[],[],[]),
      ('amortization','amortization',{'cost':12000*scale,'salvage':0,'life_months':60,'period_months':12,'previous_accumulated':0,'finite_life':True},[],drcr('Amortization expense','Accumulated amortization',2400*scale),drcr('Amortization expense','Accumulated amortization',2400*scale)),
      ('nrv-loss','inventory_nrv',{'cost':800*scale,'nrv':600*scale,'method':'FIFO','nrv_supported':True},[],drcr('Inventory loss','Inventory',200*scale),drcr('Inventory loss','Inventory',200*scale)),
      ('nrv-no-writeup','inventory_nrv',{'cost':800*scale,'nrv':900*scale,'method':'weighted_average','nrv_supported':True},[],[],[]),
      ('allowance-increase','allowance_update',{'target_allowance':300*scale,'existing_allowance':100*scale,'estimate_supported':True},[],drcr('Bad debt expense','Allowance',200*scale),drcr('Bad debt expense','Allowance',200*scale)),
      ('allowance-decrease','allowance_update',{'target_allowance':100*scale,'existing_allowance':300*scale,'estimate_supported':True},[],drcr('Allowance','Bad debt expense',200*scale),drcr('Allowance','Bad debt expense',200*scale)),
      ('stock-premium','stock_issue',{'amount':1000*scale,'aggregate_par':100*scale,'issuance_confirmed':True},drcr('Cash','Common stock',1000*scale),entry(('Cash',1000*scale),('Common stock',-100*scale),('APIC',-900*scale)),drcr('Common stock','APIC',900*scale)),
      ('disposal-gain','equipment_disposal',{'cost':1000*scale,'accumulated':800*scale,'proceeds':300*scale,'disposal_confirmed':True},[],entry(('Cash',300*scale),('Accumulated depreciation',800*scale),('Equipment',-1000*scale),('Disposal gain',-100*scale)),entry(('Cash',300*scale),('Accumulated depreciation',800*scale),('Equipment',-1000*scale),('Disposal gain',-100*scale))),
      ('disposal-loss','equipment_disposal',{'cost':1000*scale,'accumulated':400*scale,'proceeds':500*scale,'disposal_confirmed':True},[],entry(('Cash',500*scale),('Accumulated depreciation',400*scale),('Equipment',-1000*scale),('Disposal loss',100*scale)),entry(('Cash',500*scale),('Accumulated depreciation',400*scale),('Equipment',-1000*scale),('Disposal loss',100*scale))),
      ('inventory-sale-cogs','inventory_sale',{'amount':1000*scale,'cost':600*scale,'credit':True,'earned':True},drcr('Receivables','Revenue',1000*scale),entry(('Receivables',1000*scale),('Revenue',-1000*scale),('COGS',600*scale),('Inventory',-600*scale)),drcr('COGS','Inventory',600*scale)),
      ('recovered-receivable','recovery',{'amount':100*scale,'approved_recovery':True},[],drcr('Cash','Allowance',100*scale),drcr('Cash','Allowance',100*scale)),
      ('bank-timing-deposit','deposit_in_transit',{'amount':100*scale,'already_recorded':True},[],[],[]),
      ('bank-timing-check','outstanding_check',{'amount':100*scale,'already_recorded':True},[],[],[]),
      ('simple-interest','interest_calculated',{'principal':10000*scale,'annual_rate':'.06','months':6},[],drcr('Interest expense','Interest payable',300*scale),drcr('Interest expense','Interest payable',300*scale)),
      ('fifo-cost','inventory_cost',{'lots':[{'units':10,'unit_cost':10*scale},{'units':10,'unit_cost':20*scale}],'units':15,'method':'FIFO','ownership_confirmed':True},[],drcr('COGS','Inventory',200*scale),drcr('COGS','Inventory',200*scale)),
      ('average-cost','inventory_cost',{'lots':[{'units':10,'unit_cost':10*scale},{'units':10,'unit_cost':20*scale}],'units':15,'method':'weighted_average','ownership_confirmed':True},[],drcr('COGS','Inventory',225*scale),drcr('COGS','Inventory',225*scale)),
      ('reverse-accrual','reverse_accrual',{'amount':100*scale,'reversal_appropriate':True},[],drcr('Accrued expenses','Utilities expense',100*scale),drcr('Accrued expenses','Utilities expense',100*scale)),
    ]
    for name,k,f,r,e,a in cases: yield name,k,f,r,e,a,'PROPOSED ADJUSTMENT' if a else 'NO EXCEPTION'
    # Explicitly unsupported topics. Expected: stop without a proposal.
    for k in ['lease','prior_period_error','impairment','deferred_tax','contingency','multi_obligation','foreign_currency','lifo','business_combination','fair_value','stock_compensation','subsequent_event','bond_amortization','debt_covenant','principal_agent']:
        yield 'research-'+k,k,{'amount':n},[],None,None,'ESCALATE'
    for name,k,f,status in [
      ('missing-revenue-gate','cash_sale',{'amount':n},'HOLD'),('failed-revenue-gate','cash_sale',{'amount':n,'earned':False},'ESCALATE'),('negative-amount','collection',{'amount':-n},'HOLD'),('nonfinite','collection',{'amount':'NaN'},'HOLD'),('lifo-nrv','inventory_nrv',{'cost':n,'nrv':n,'method':'LIFO','nrv_supported':True},'ESCALATE'),('invalid-life','depreciation',{'cost':n,'salvage':0,'life_months':0,'period_months':1,'previous_accumulated':0,'in_service':True},'HOLD'),('elapsed-exceeds-term','prepaid_rent',{'amount':n,'total_months':1,'elapsed_months':2,'same_period_contract_start':True},'HOLD'),('missing-source-amount','collection',{},'HOLD')]: yield name,k,f,[],None,None,status

def cases():
    inputs=[]; expects=[]
    for i in range(1,6):
        for name,k,f,r,e,a,s in patterns(i):
            ident=f'{name}-{i:02d}'; inputs.append(tx(ident,k,f,r)); expects.append({'id':ident,'pattern':name,'status':s,'expected':e,'adjustment':a})
    return inputs,expects

def companies():
    # Ten independent teaching ledgers, with hand-computed pretax, asset and cash totals.
    def C(num,industry,opening,rows,expected):
        transactions=[tx(f'C{num:02d}-{i+1:02d}',k,f,r) for i,(k,f,r) in enumerate(rows)]
        return {'company':f'Fictional Company {num:02d} — {industry}','synthetic':True,'currency':'USD','period_start':'2026-01-01','period_end':'2026-12-31','opening_balances':opening,'transactions':transactions,'materiality_benchmark':100000,'materiality_rate':'.05'},expected
    def R(k,n,d,c,**facts): return k,dict(amount=n,**facts),drcr(d,c,n)
    yield C(1,'Manufacturing',{'Cash':100000,'Inventory':50000,'Equipment':80000,'Accumulated depreciation':-20000,'Payables':-30000,'Long-term debt':-40000,'Common stock':-100000,'Retained earnings':-40000},[
      R('credit_sale',30000,'Receivables','Revenue',earned=True),R('cogs',18000,'COGS','Inventory'),R('equipment_purchase',12000,'Operating expense','Cash',capitalizable=True),('depreciation',{'cost':80000,'salvage':8000,'life_months':72,'period_months':12,'previous_accumulated':20000,'in_service':True},drcr('Depreciation expense','Accumulated depreciation',10000)),('accrued_utilities',{'amount':3000},[])],{'pretax_before':-10000,'pretax_after':-3000,'assets':210000,'cash':88000,'adjustments':3,'cfo':0})
    yield C(2,'Retail',{'Cash':60000,'Inventory':40000,'Common stock':-75000,'Retained earnings':-25000},[
      ('inventory_sale',{'amount':20000,'cost':12000,'credit':False,'earned':True},drcr('Cash','Revenue',20000)),('inventory_nrv',{'cost':8000,'nrv':6000,'method':'FIFO','nrv_supported':True},[]),R('inventory_credit',10000,'Inventory','Payables',ownership_confirmed=True),R('supplier_payment',6000,'Payables','Cash')],{'pretax_before':20000,'pretax_after':6000,'assets':110000,'cash':74000,'adjustments':2,'cfo':14000})
    yield C(3,'Software subscription',{'Cash':50000,'Common stock':-50000},[
      ('service_contract',{'amount':24000,'total_months':12,'elapsed_months':3,'same_period_contract_start':True,'single_even_service':True},drcr('Cash','Revenue',24000)),R('cash_operating_expense',4000,'Operating expense','Cash'),('credit_sale',{'amount':5000,'earned':True},[])],{'pretax_before':20000,'pretax_after':7000,'assets':75000,'cash':70000,'adjustments':2,'cfo':20000})
    yield C(4,'Professional services',{'Cash':80000,'Receivables':20000,'Allowance':-2000,'Common stock':-60000,'Retained earnings':-38000},[
      R('credit_sale',15000,'Receivables','Revenue',earned=True),R('collection',12000,'Cash','Receivables'),('allowance_update',{'target_allowance':3500,'existing_allowance':2000,'estimate_supported':True},[]),('prepaid_insurance',{'amount':12000,'total_months':12,'elapsed_months':3,'same_period_contract_start':True},drcr('Insurance expense','Cash',12000))],{'pretax_before':3000,'pretax_after':10500,'assets':108500,'cash':80000,'adjustments':2,'cfo':0})
    yield C(5,'Restaurant',{'Cash':30000,'Equipment':20000,'Accumulated depreciation':-5000,'Common stock':-30000,'Retained earnings':-15000},[
      R('cash_sale',18000,'Cash','Revenue',earned=True),R('inventory_cash',4000,'Inventory','Cash',ownership_confirmed=True),R('cogs',3000,'COGS','Inventory'),R('accrued_payroll',2000,'Payroll expense','Cash'),('shrinkage',{'amount':200},[])],{'pretax_before':13000,'pretax_after':12800,'assets':59800,'cash':44000,'adjustments':2,'cfo':14000})
    yield C(6,'Wholesale distribution',{'Cash':90000,'Inventory':60000,'Payables':-30000,'Common stock':-120000},[
      R('inventory_credit',20000,'Inventory','Payables',ownership_confirmed=True),R('purchase_return',5000,'Payables','Cash',approved_return=True),R('supplier_payment',10000,'Payables','Cash'),R('credit_sale',25000,'Receivables','Revenue',earned=True),R('cogs',15000,'COGS','Inventory')],{'pretax_before':10000,'pretax_after':10000,'assets':165000,'cash':80000,'adjustments':1,'cfo':-10000})
    yield C(7,'Construction services — limited completed-contract illustration',{'Cash':100000,'Long-term debt':-40000,'Common stock':-60000},[
      R('borrow',20000,'Cash','Long-term debt'),('debt_reclassification',{'amount':15000,'current_due_confirmed':True},[]),('interest_calculated',{'principal':60000,'annual_rate':'.06','months':6},drcr('Interest expense','Interest payable',1500)),R('credit_sale',40000,'Receivables','Revenue',earned=True),R('cash_operating_expense',22000,'Operating expense','Cash'),('multi_obligation',{'amount':5000},[])],{'pretax_before':16500,'pretax_after':16200,'assets':138000,'cash':98000,'adjustments':2,'cfo':None})
    yield C(8,'E-commerce',{'Cash':45000,'Inventory':30000,'Common stock':-75000},[
      ('inventory_sale',{'amount':16000,'cost':9000,'credit':False,'earned':True},entry(('Cash',16000),('Revenue',-16000),('COGS',9000),('Inventory',-9000))),R('cash_refund',1000,'Operating expense','Cash',approved_return=True),('bank_fee',{'amount':100},[])],{'pretax_before':6000,'pretax_after':5900,'assets':80900,'cash':59900,'adjustments':2,'cfo':14900})
    yield C(9,'Technology equipment supplier',{'Cash':50000,'Receivables':25000,'Allowance':-2000,'Equipment':30000,'Accumulated depreciation':-20000,'Common stock':-60000,'Retained earnings':-23000},[
      ('equipment_disposal',{'cost':10000,'accumulated':8000,'proceeds':3000,'disposal_confirmed':True},drcr('Cash','Revenue',3000)),R('writeoff',500,'Allowance','Receivables',approved_writeoff=True),('allowance_update',{'target_allowance':2500,'existing_allowance':1500,'estimate_supported':True},drcr('Bad debt expense','Allowance',800)),R('cash_sale',12000,'Cash','Revenue',earned=True)],{'pretax_before':14200,'pretax_after':12000,'assets':95000,'cash':65000,'adjustments':2,'cfo':None})
    yield C(10,'Transportation — clean ledger',{'Cash':100000,'Equipment':80000,'Accumulated depreciation':-20000,'Long-term debt':-50000,'Common stock':-70000,'Retained earnings':-40000},[
      R('cash_sale',30000,'Cash','Revenue',earned=True),R('principal_repayment',10000,'Long-term debt','Cash'),R('cash_interest_expense',3000,'Interest expense','Cash'),('depreciation',{'cost':80000,'salvage':20000,'life_months':60,'period_months':12,'previous_accumulated':20000,'in_service':True},drcr('Depreciation expense','Accumulated depreciation',12000)),R('dividend_declaration',2000,'Dividends','Dividends payable',declared=True),R('dividend_payment',2000,'Dividends payable','Cash')],{'pretax_before':15000,'pretax_after':15000,'assets':163000,'cash':115000,'adjustments':0,'cfo':27000})

def generate():
    root=Path('data/financial'); root.mkdir(exist_ok=True)
    inputs,expected=cases()
    for name,obj in [('scenarios.json',inputs),('expected.json',expected)]: (root/name).write_text(dumps(obj,indent=2)+'\n',encoding='utf-8')
    cdir=root/'companies'; cdir.mkdir(exist_ok=True); outcomes={}
    for i,(doc,e) in enumerate(companies(),1):
        name=f'company-{i:02d}'; (cdir/(name+'.json')).write_text(dumps(doc,indent=2)+'\n',encoding='utf-8');outcomes[name]=e
    (root/'company_expected.json').write_text(dumps(outcomes,indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':generate()
