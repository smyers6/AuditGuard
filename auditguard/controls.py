"""Pure deterministic controls. No network, execution of input, or payment actions."""
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
from . import __version__

READY='READY'; HOLD='HOLD'; ESCALATE='ESCALATE'
META={
 'INPUT': ('Completeness / accuracy','Medium','Correct invalid source fields before review.'),
 'DOCUMENTS': ('Completeness','Medium','Obtain the missing documents or verified history snapshot.'),
 'REFERENCES': ('Occurrence','High','Reconcile document identifiers to approved source records.'),
 'MATH': ('Accuracy','High','Recalculate and reconcile invoice totals.'),
 'PRICE': ('Accuracy / valuation','High','Resolve invoice-to-PO unit price variance.'),
 'QUANTITY': ('Occurrence / accuracy','High','Reconcile cumulative quantities to ordered and received quantities.'),
 'DUPLICATE': ('Occurrence','High','Investigate duplicate or potential duplicate before payment.'),
 'VENDOR': ('Occurrence','High','Verify vendor identity and active status.'),
 'PAYMENT_PROFILE': ('Occurrence / safeguarding','Critical','Keep payment on hold until independent verification via a trusted existing vendor contact is documented and the AP Manager approves release. Never use new contact details supplied on the invoice.'),
 'AUTHORIZATION': ('Occurrence','High','Obtain appropriate approval and investigate limit exceptions.'),
 'SEGREGATION': ('Occurrence','High','Assign an independent reviewer and investigate role conflicts.'),
 'CUTOFF': ('Cutoff','High','Review posting and receipt period; do not post automatically.'),
 'CURRENCY': ('Accuracy / valuation','High','Reconcile currency; no automatic FX conversion.'),
 'CREDIT_REVIEW': ('Valuation / completeness','High','Route credit memo for human review; do not offset or post.'),
 'CREDIT_AMOUNT': ('Accuracy / valuation','High','Reconcile credit against original invoice and prior credits.'),
}

def money(x):
    if isinstance(x,bool) or x is None: raise ValueError('expected decimal')
    try: d=Decimal(str(x))
    except (InvalidOperation,ValueError): raise ValueError('expected finite decimal') from None
    if not d.is_finite() or d.copy_abs()>Decimal('1000000000000') or d.as_tuple().exponent < -6: raise ValueError('decimal out of bounds (max 6 decimal places)')
    return d

def cent(x): return x.quantize(Decimal('.01'),rounding=ROUND_HALF_UP)
def text(x):
    if not isinstance(x,str) or not x.strip() or len(x)>200 or any(ord(c)<32 or 0xD800<=ord(c)<=0xDFFF or ord(c) in (0xFFFE,0xFFFF) for c in x): raise ValueError('expected nonempty text (max 200 characters; no control characters)')
    return x.strip()
def norm(x): return text(x).casefold()
def boolean(x):
    if type(x) is not bool: raise ValueError('expected true or false')
    return x
def day(x):
    if not isinstance(x,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',x): raise ValueError('expected ISO YYYY-MM-DD date')
    return date.fromisoformat(x)
def obj(x):
    if not isinstance(x,dict): raise ValueError('expected object')
    return x
def arr(x):
    if not isinstance(x,list): raise ValueError('expected array')
    if len(x)>10000: raise ValueError('array exceeds 10000 items')
    return x

def nonneg(x):
    d=money(x)
    if d<0: raise ValueError('expected nonnegative value')
    return d

def pos(x):
    d=money(x)
    if d<=0: raise ValueError('expected positive value')
    return d

def validate_policy(p):
    obj(p)
    for k in ('version','manager','clerk'): text(p[k])
    if p['currency']!='USD': raise ValueError('only USD policy supported')
    if day(p['period_start'])>day(p['period_end']): raise ValueError('invalid period')
    nonneg(p['money_tolerance']); nonneg(p['quantity_tolerance']); boolean(p['allow_partial_invoices'])
    if type(p['duplicate_days']) is not int or not 0<=p['duplicate_days']<=365: raise ValueError('duplicate_days must be 0–365')
    return p

class Review:
    def __init__(self): self.findings=defaultdict(list); self.passed=defaultdict(list); self.calculations={}
    def fail(self,code,expected,observed): self.findings[code].append((str(expected),str(observed)))
    def ok(self,code,expected,observed): self.passed[code].append((str(expected),str(observed)))
    def field(self,d,k,parse,path=''):
        label=f'{path}{k}'
        if k not in d or d[k] is None or d[k]=='':
            self.fail('DOCUMENTS','Required field present',f'{label} missing'); return None
        try: return parse(d[k])
        except (ValueError,TypeError,KeyError) as e:
            self.fail('INPUT','Valid field',f'{label}: {e}'); return None
    def require(self,code,condition,expected,observed):
        if condition: self.ok(code,expected,observed)
        else: self.fail(code,expected,observed)
    def result(self,r,p,source):
        status=ESCALATE if any(META[c][1] in ('High','Critical') for c in self.findings) else HOLD if self.findings else READY
        severity=next((s for s in ('Critical','High','Medium') if any(META[c][1]==s for c in self.findings)),'Low')
        checks=[]
        for c,(assertion,risk,remedy) in META.items():
            for expected,observed in self.findings.get(c,[]):
                checks.append(dict(control=c,outcome='FAIL',expected=expected,observed=observed,assertion=assertion,risk=risk,remediation=remedy))
            if c not in self.findings:
                if c in self.passed:
                    for expected,observed in self.passed[c]:
                        checks.append(dict(control=c,outcome='PASS',expected=expected,observed=observed,assertion=assertion,risk='Low',remediation='None'))
                else: checks.append(dict(control=c,outcome='NOT EVALUATED',expected='See policy',observed='Not applicable or prerequisites unavailable',assertion=assertion,risk='Not rated',remediation='None'))
        return dict(transaction_id=safe_id(r.get('transaction_id')),invoice_id=safe_id(r.get('invoice_id')),vendor_id=safe_id(r.get('vendor_id')),source=source,po_id=safe_id(r['po'].get('id')) if isinstance(r.get('po'),dict) else '',receipt_id=safe_id(r['receipt'].get('id')) if isinstance(r.get('receipt'),dict) else '',
            status=status,recommendation={'READY':'READY FOR HUMAN REVIEW','HOLD':'HOLD — obtain or correct evidence','ESCALATE':'ESCALATE — stop processing'}[status],risk=severity,risk_reason='Highest exception severity; no exception means low risk, not assurance.',exception_codes=sorted(self.findings),checks=checks,calculations=self.calculations,
            owner=p['manager'] if status==ESCALATE else p['clerk'],approver=p['manager'],approval_required=True,policy_version=p['version'],skill_version=__version__)

def safe_id(x):
    try: return text(x)
    except ValueError: return '(missing/invalid)'

def parse_lines(v,raw,path,invoice=False,po=False):
    if raw is None: return None
    if not raw: v.fail('DOCUMENTS','At least one line',path+' empty'); return None
    out={}; valid=True
    for i,item in enumerate(raw):
        if not isinstance(item,dict): v.fail('INPUT','Line object',f'{path}[{i}] invalid'); valid=False; continue
        prefix=f'{path}[{i}].'; sku=v.field(item,'sku',norm,prefix); qty=v.field(item,'qty',pos,prefix)
        vals={'qty':qty}
        if invoice or po: vals['unit_price']=v.field(item,'unit_price',nonneg,prefix)
        if invoice:
            for k in ('tax','discount'): vals[k]=v.field(item,k,nonneg,prefix)
            vals['line_total']=v.field(item,'line_total',money,prefix)
        if sku is None or any(x is None for x in vals.values()): valid=False; continue
        if sku in out: v.fail('INPUT','Unique SKU per document',f'{path}: repeated SKU'); valid=False
        out[sku]=vals
    return out if valid else None

def normalized_history(v,r):
    h=v.field(r,'history',arr); result=[]; seen=set()
    if h is None: return None
    valid=True
    for i,item in enumerate(h):
        if not isinstance(item,dict): v.fail('INPUT','History object',f'history[{i}] invalid'); valid=False; continue
        prefix=f'history[{i}].'
        x={k:v.field(item,k,fn,prefix) for k,fn in [('invoice_id',norm),('vendor_id',norm),('po_id',norm),('currency',text),('date',day),('total',money),('kind',text)]}
        x['lines']=parse_lines(v,v.field(item,'lines',arr,prefix),prefix+'lines')
        if x['kind']=='credit': x['original_invoice_id']=v.field(item,'original_invoice_id',norm,prefix)
        if any(y is None for y in x.values()): valid=False; continue
        if x['kind'] not in ('invoice','credit') or (x['kind']=='invoice' and x['total']<0) or (x['kind']=='credit' and x['total']>=0):
            v.fail('INPUT','Valid history kind/sign',prefix+'kind/total conflict'); valid=False; continue
        key=(x['vendor_id'],x['invoice_id'])
        if key in seen: v.fail('INPUT','Unique historical vendor/invoice key',prefix+'duplicate key'); valid=False
        seen.add(key); result.append(x)
    return result if valid else None

def review_one(r,p,peers,source):
    v=Review()
    if not isinstance(r,dict):
        v.fail('INPUT','Transaction object','Record not an object'); return v.result({},p,source)
    f=v.field; mt=money(p['money_tolerance']); qt=money(p['quantity_tolerance'])
    tid=f(r,'transaction_id',text); inv=f(r,'invoice_id',norm); vendor=f(r,'vendor_id',norm)
    currency=f(r,'currency',text); kind=f(r,'kind',text); total=f(r,'total',money)
    if kind not in (None,'invoice','credit'): v.fail('INPUT','invoice or credit','Unsupported transaction kind'); kind=None
    dt=f(r,'invoice_date',day); post=f(r,'posting_date',day)
    prep=f(r,'prepared_by',norm); approver=f(r,'approved_by',norm); profile=f(r,'payment_profile',text)
    complete=f(r,'history_complete',boolean)
    if complete is False: v.fail('DOCUMENTS','Complete relevant prior transaction history','history_complete is false')
    lines=parse_lines(v,f(r,'lines',arr),'lines',invoice=True)
    po=f(r,'po',obj); rec=f(r,'receipt',obj); master=f(r,'vendor',obj)
    history=normalized_history(v,r)
    poid=po_vendor=po_currency=po_lines=po_approver=rec_date=rec_lines=master_id=master_currency=None
    if po is not None:
        poid=f(po,'id',norm,'po.'); po_vendor=f(po,'vendor_id',norm,'po.'); po_currency=f(po,'currency',text,'po.')
        approved=f(po,'approved',boolean,'po.'); limit=f(po,'approval_limit',nonneg,'po.'); po_approver=f(po,'approver',norm,'po.')
        po_lines=parse_lines(v,f(po,'lines',arr,'po.'),'po.lines',po=True)
        if approved is not None: v.require('AUTHORIZATION',approved,'Approved PO','Approved' if approved else 'Unapproved PO')
        if po_lines is not None and limit is not None:
            po_value=sum((cent(x['qty']*x['unit_price']) for x in po_lines.values()),Decimal(0))
            v.calculations['po_value']=str(po_value)
            v.require('AUTHORIZATION',po_value<=limit,'PO net value within approval limit',f'{po_value} vs {limit}')
        if vendor is not None and po_vendor is not None: v.require('REFERENCES',vendor==po_vendor,'PO vendor matches invoice vendor','Match' if vendor==po_vendor else 'Vendor mismatch')
    if rec is not None:
        f(rec,'id',text,'receipt.'); rid=f(rec,'po_id',norm,'receipt.'); rec_date=f(rec,'date',day,'receipt.')
        rec_lines=parse_lines(v,f(rec,'lines',arr,'receipt.'),'receipt.lines')
        if poid is not None and rid is not None: v.require('REFERENCES',rid==poid,'Receipt references PO','Match' if rid==poid else 'Receipt PO mismatch')
    if master is not None:
        master_id=f(master,'id',norm,'vendor.'); active=f(master,'active',boolean,'vendor.'); master_currency=f(master,'currency',text,'vendor.'); existing=f(master,'payment_profile',text,'vendor.')
        if active is not None: v.require('VENDOR',active,'Active vendor','Active' if active else 'Inactive')
        if master_id is not None and vendor is not None: v.require('VENDOR',master_id==vendor,'Vendor master ID matches invoice','Match' if master_id==vendor else 'Mismatch')
        if existing is not None and profile is not None: v.require('PAYMENT_PROFILE',existing==profile,'Payment profile matches existing trusted master','Match' if existing==profile else 'Changed profile (values omitted)')
    currencies=[x for x in (currency,po_currency,master_currency) if x is not None]
    if currencies: v.require('CURRENCY',all(x==p['currency'] for x in currencies),'All supplied currencies match policy USD','Match' if all(x==p['currency'] for x in currencies) else 'Currency mismatch; no conversion')
    if prep is not None and approver is not None: v.require('SEGREGATION',prep!=approver,'Preparer differs from invoice approver','Independent' if prep!=approver else 'Same person')
    if prep is not None and po_approver is not None: v.require('SEGREGATION',prep!=po_approver,'Preparer differs from PO approver','Independent' if prep!=po_approver else 'Same person')
    if post is not None:
        start,end=day(p['period_start']),day(p['period_end']); v.require('CUTOFF',start<=post<=end,'Posting within review period',str(post))
        if dt is not None: v.require('CUTOFF',dt<=post,'Invoice date no later than posting',str(dt))
        if rec_date is not None:
            v.require('CUTOFF',rec_date<=post,'Receipt no later than posting',str(rec_date))
            if kind=='invoice': v.require('CUTOFF',rec_date>=start,'Receipt in current review period or prior-period accrual requires human review',str(rec_date))
    if lines is not None and kind is not None:
        sign=1 if kind=='invoice' else -1; expected_total=Decimal(0)
        for sku,x in lines.items():
            gross=cent(x['qty']*x['unit_price']); calculated=sign*cent(gross+x['tax']-x['discount']); expected_total+=calculated
            v.calculations.setdefault('lines',{})[sku]={'recalculated':str(calculated),'stated':str(x['line_total']),'difference':str(x['line_total']-calculated)}
            v.require('MATH',x['discount']<=gross and abs(x['line_total']-calculated)<=mt and sign*x['line_total']>=0,'Signed line total within money tolerance; discount ≤ gross',f'{sku}: stated {x["line_total"]}, calculated {calculated}')
        if total is not None:
            v.calculations.update(recalculated_total=str(expected_total),stated_total=str(total),total_difference=str(total-expected_total))
            stated_sum=sum((x['line_total'] for x in lines.values()),Decimal(0))
            v.require('MATH',abs(total-expected_total)<=mt and abs(total-stated_sum)<=mt and (total>=0 if kind=='invoice' else total<0),'Invoice total matches recalculated and stated line totals',f'{total} vs {expected_total}; stated line sum {stated_sum}')
    # Other batch rows are parsed independently; malformed relevant rows block readiness.
    other=[]
    for peer in peers:
        if not isinstance(peer,dict): continue
        try:
            if norm(peer.get('vendor_id'))!=vendor: continue
            pi=norm(peer.get('invoice_id')); pd=day(peer.get('invoice_date')); pt=money(peer.get('total')); pk=text(peer.get('kind')); pc=text(peer.get('currency'))
            pp=norm(obj(peer.get('po')).get('id'))
            pl={}; raw=arr(peer.get('lines'))
            for x in raw:
                sku=norm(x['sku']); qty=pos(x['qty'])
                if sku in pl: raise ValueError('repeated peer SKU')
                pl[sku]={'qty':qty}
            if not pl or pk not in ('invoice','credit'): raise ValueError('invalid peer lines/kind')
            other.append({'invoice_id':pi,'vendor_id':vendor,'po_id':pp,'date':pd,'total':pt,'kind':pk,'currency':pc,'lines':pl,'original_invoice_id':norm(peer['original_invoice_id']) if pk=='credit' else None})
        except (ValueError,TypeError,KeyError):
            if isinstance(peer.get('vendor_id'),str) and peer['vendor_id'].strip().casefold()==vendor: v.fail('DOCUMENTS','Valid relevant batch peer','Malformed same-vendor batch peer')
    if vendor is not None and inv is not None:
        candidates=[x for x in (history or [])+other if x['vendor_id']==vendor]
        exact=any(x['invoice_id']==inv for x in candidates)
        possible=any(x['invoice_id']!=inv and x['kind']==kind and x['currency']==currency and poid is not None and x['po_id']==poid and total is not None and x['total']==total and dt is not None and abs((dt-x['date']).days)<=p['duplicate_days'] for x in candidates)
        if exact or possible or (history is not None and complete is True):
            v.require('DUPLICATE',not (exact or possible),'No exact or potential duplicate', 'Exact vendor/invoice duplicate' if exact else 'Same vendor/PO/amount/currency within date window' if possible else 'No match in supplied snapshot/batch')
    if lines is not None and po_lines is not None:
        for sku,x in lines.items():
            if sku not in po_lines: v.fail('REFERENCES','Invoice SKU exists on PO',f'{sku} absent'); continue
            v.require('PRICE',abs(x['unit_price']-po_lines[sku]['unit_price'])<=mt,'Unit price within tolerance',f'{sku}: {x["unit_price"]} vs {po_lines[sku]["unit_price"]}')
    if kind=='invoice' and lines is not None and po_lines is not None and rec_lines is not None and history is not None and complete is True and poid is not None:
        prior_qty=defaultdict(Decimal); peer_qty=defaultdict(Decimal)
        for population,target in ((history,prior_qty),(other,peer_qty)):
            for x in population:
                if x['vendor_id']==vendor and x['po_id']==poid and x['kind']=='invoice':
                    if x['currency']!=currency: v.fail('CURRENCY','Relevant prior/batch currency agrees','Prior/batch currency mismatch')
                    for sku,line in x['lines'].items(): target[sku]+=line['qty']
        for sku in set(lines)|set(prior_qty)|set(peer_qty):
            current=lines.get(sku,{}).get('qty',Decimal(0)); cumulative=current+prior_qty[sku]+peer_qty[sku]
            ordered=po_lines.get(sku,{}).get('qty',Decimal(0)); received=rec_lines.get(sku,{}).get('qty',Decimal(0))
            v.calculations.setdefault('quantities',{})[sku]={'current':str(current),'historical':str(prior_qty[sku]),'batch_peers':str(peer_qty[sku]),'cumulative':str(cumulative),'ordered':str(ordered),'received':str(received)}
            v.require('QUANTITY',cumulative<=ordered+qt and cumulative<=received+qt,'Cumulative invoiced qty within ordered and received qty',f'{sku}: {cumulative} invoiced / {ordered} ordered / {received} received')
        if not p['allow_partial_invoices']:
            for sku,x in po_lines.items(): v.require('QUANTITY',abs(lines.get(sku,{}).get('qty',Decimal(0))-x['qty'])<=qt,'Full PO quantity required by policy',sku)
    if kind=='credit':
        v.fail('CREDIT_REVIEW','All credits require manual review','Credit memo submitted')
        original=f(r,'original_invoice_id',norm)
        if original is not None and history is not None and vendor is not None:
            matches=[x for x in history if x['invoice_id']==original and x['vendor_id']==vendor and x['kind']=='invoice']
            if len(matches)!=1: v.fail('CREDIT_AMOUNT','One original invoice in history','Original missing or ambiguous')
            else:
                orig=matches[0]; credits=[x for x in history+other if x['kind']=='credit' and x.get('original_invoice_id')==original and x['vendor_id']==vendor]
                if orig['po_id']!=poid or orig['currency']!=currency or any(x['currency']!=currency for x in credits): v.fail('CREDIT_AMOUNT','Same original PO and currency','Original/credit mismatch')
                if total is not None:
                    used=sum((-x['total'] for x in credits),Decimal(0)); v.require('CREDIT_AMOUNT',-total+used<=orig['total']+mt,'Total credits do not exceed original amount',f'{-total+used} vs {orig["total"]}')
                if lines is not None:
                    for sku,x in lines.items():
                        used=sum((y['lines'].get(sku,{}).get('qty',Decimal(0)) for y in credits),Decimal(0)); maximum=orig['lines'].get(sku,{}).get('qty',Decimal(0)); v.require('CREDIT_AMOUNT',x['qty']+used<=maximum+qt,'Credit quantity within original quantity',f'{sku}: {x["qty"]+used} vs {maximum}')
    if not v.findings.get('INPUT'): v.ok('INPUT','Valid typed supplied fields','No malformed fields detected')
    if not v.findings.get('DOCUMENTS'): v.ok('DOCUMENTS','Required evidence supplied','Required fields supplied')
    return v.result(r,p,source)

def review_batch(records,policy,source='synthetic input'):
    validate_policy(policy); arr(records)
    if not records: raise ValueError('No transaction records')
    ids=Counter(x.get('transaction_id') for x in records if isinstance(x,dict) and isinstance(x.get('transaction_id'),str))
    if any(n>1 for n in ids.values()): raise ValueError('Duplicate transaction_id; fix input before review')
    # Same-vendor peer index avoids scanning unrelated rows. Unknown vendor rows cannot be attributed.
    groups=defaultdict(list)
    for i,r in enumerate(records):
        if isinstance(r,dict) and isinstance(r.get('vendor_id'),str): groups[r['vendor_id'].strip().casefold()].append((i,r))
    results=[]
    for i,r in enumerate(records):
        key=r.get('vendor_id','') if isinstance(r,dict) else ''
        peers=[x for j,x in groups.get(key.strip().casefold(),[]) if j!=i] if isinstance(key,str) else []
        results.append(review_one(r,policy,peers,f'{source} | record {i+1}'))
    return results
