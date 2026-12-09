"""Restricted indirect cash-flow illustration; fail closed on unsupported activity."""
from .engine import ZERO, signed, effects, COA

# Deliberately narrow: no noncash investing/financing changes, disposals,
# complex debt, acquisitions, FX, restricted cash, or tax reconciliation.
OPERATING={'cash_sale','credit_sale','collection','cash_refund','sales_allowance','writeoff','bank_fee','bank_interest','inventory_cash','inventory_credit','purchase_return','purchase_discount','freight_in','cogs','shrinkage','supplier_payment','accrued_payroll','payroll_payment','accrued_utilities','accrued_payment','repair','customer_deposit','earned_deposit','interest_accrual','interest_payment','cash_interest_expense','warranty_accrual','warranty_payment','cash_operating_expense','prepaid_insurance','prepaid_rent','depreciation','amortization','inventory_nrv','allowance_update','inventory_sale','recovery','service_contract','deposit_in_transit','outstanding_check','interest_calculated','inventory_cost','reverse_accrual'}
INVESTING={'equipment_purchase','intangible_purchase'}
FINANCING={'borrow','principal_repayment','current_debt_payment','dividend_payment','stock_issue','treasury_purchase','dividend_declaration','debt_reclassification'}
WORKING_ASSETS={'Receivables','Allowance','Inventory','Prepaid insurance','Prepaid rent'}
WORKING_LIAB={'Payables','Accrued payroll','Accrued expenses','Interest payable','Deferred revenue','Warranty liability'}

def indirect(opening,adjusted,reviews,coa=COA):
    """Compute from expected movements only when all cases resolved and types supported."""
    if (set(opening)|set(adjusted))-set(COA): return {'status':'NOT GENERATED','reason':'Custom accounts require manual cash-flow mapping'}
    if any(r['status'] not in ('NO EXCEPTION','PROPOSED ADJUSTMENT') or r['kind'] not in OPERATING|INVESTING|FINANCING for r in reviews):
        return {'status':'NOT GENERATED','reason':'Unresolved or unsupported cash-flow classification / noncash activity'}
    delta={a:adjusted.get(a,ZERO)-opening.get(a,ZERO) for a in set(opening)|set(adjusted)}
    # Current-period P&L is already represented by adjusted balances. Receivables
    # net of allowance means write-offs and allowance changes are not added twice.
    income=effects(adjusted,coa)['income_after_recorded_tax_only']
    noncash=adjusted.get('Depreciation expense',ZERO)+adjusted.get('Amortization expense',ZERO)
    changes={a:-delta.get(a,ZERO) for a in sorted(WORKING_ASSETS|WORKING_LIAB)}
    cfo=income+noncash+sum(changes.values(),ZERO)
    direct={'operating':ZERO,'investing':ZERO,'financing':ZERO}
    for r in reviews:
        group='operating' if r['kind'] in OPERATING else 'investing' if r['kind'] in INVESTING else 'financing'
        direct[group]+=signed(r['expected']).get('Cash',ZERO)
    opening_cash=opening.get('Cash',ZERO); closing_cash=adjusted.get('Cash',ZERO)
    if cfo!=direct['operating'] or cfo+direct['investing']+direct['financing']!=closing_cash-opening_cash:
        return {'status':'NOT GENERATED','reason':'Indirect and independently classified cash movements do not reconcile; no balancing plug'}
    return {'status':'ILLUSTRATIVE — pending adjustments, recorded tax only','income_after_recorded_tax_only':income,'depreciation_amortization':noncash,'working_capital_adjustments':changes,'operating_cash_flow':cfo,'investing_cash_flow':direct['investing'],'financing_cash_flow':direct['financing'],'opening_cash':opening_cash,'closing_cash':closing_cash,'net_cash_change':closing_cash-opening_cash,'reconciliation_difference':ZERO,'classification_check':direct}
