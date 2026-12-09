"""Financial interchange formats, static values only. No macro execution."""
from pathlib import Path
import csv, zipfile
from openpyxl import load_workbook, Workbook
from auditguard.io import loads,dumps,write_sheet

def load(path):
    p=Path(path)
    if p.stat().st_size>20_000_000: raise ValueError('Input exceeds 20 MB')
    ext=p.suffix.lower()
    if ext=='.json': return loads(p.read_text(encoding='utf-8-sig'))
    if ext=='.csv':
        with p.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.reader(f))
    elif ext=='.xlsx':
        with zipfile.ZipFile(p) as z:
            if sum(i.file_size for i in z.infolist())>100_000_000: raise ValueError('Expanded workbook exceeds limit')
            if any('vbaProject' in n or n.startswith('xl/externalLinks/') for n in z.namelist()): raise ValueError('Macros/external links unsupported')
        wb=load_workbook(p,read_only=True,data_only=False,keep_links=False)
        try:
            if 'FinancialInput' not in wb.sheetnames: raise ValueError('Expected FinancialInput sheet')
            rows=[]
            for row in wb['FinancialInput'].iter_rows():
                if any(c.data_type=='f' for c in row): raise ValueError('Formula inputs unsupported')
                vals=[c.value for c in row]
                if any(v is not None for v in vals): rows.append(vals)
                if len(rows)>10002: raise ValueError('Too many records')
        finally: wb.close()
    else: raise ValueError('Use JSON, CSV or XLSX')
    if not rows or rows[0]!=['record_type','payload_json']: raise ValueError('Expected record_type,payload_json headers')
    meta=None; tx=[]
    for row in rows[1:]:
        if len(row)!=2 or not isinstance(row[1],str): raise ValueError('Each row must have two text fields')
        kind,payload=row; obj=loads(payload)
        if not isinstance(obj,dict): raise ValueError('Expected JSON object payload')
        if kind=='company' and meta is None: meta=obj
        elif kind=='transaction': tx.append(obj)
        else: raise ValueError('Unknown or duplicate row type')
    if meta is None: return tx
    if 'transactions' in meta: raise ValueError('Transactions must be in separate rows')
    return dict(meta,transactions=tx)

def export(doc,directory):
    p=Path(directory); p.mkdir(parents=True,exist_ok=True)
    rows=[['company',dumps({k:v for k,v in doc.items() if k!='transactions'})]] if isinstance(doc,dict) and 'transactions' in doc else []
    for t in doc['transactions'] if rows else doc: rows.append(['transaction',dumps(t)])
    if any(len(r[1])>32767 for r in rows): raise ValueError('Excel cell text limit exceeded')
    with (p/'input.csv').open('w',encoding='utf-8',newline='') as f: csv.writer(f).writerows([['record_type','payload_json']]+rows)
    wb=Workbook(); wb.remove(wb.active); write_sheet(wb,'FinancialInput',['record_type','payload_json'],rows,{1:20,2:100}); wb.properties.creator='AuditGuard AI'; wb.save(p/'input.xlsx')
