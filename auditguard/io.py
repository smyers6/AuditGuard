"""Portable file-format adapters. CSV/XLSX use JSON text for nested evidence."""
import csv
import json
from pathlib import Path
import math
import zipfile
from decimal import Decimal
from datetime import date, datetime
from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

FIELDS=['transaction_id','invoice_id','vendor_id','currency','kind','invoice_date','posting_date','total','prepared_by','approved_by','payment_profile','history_complete','original_invoice_id','lines','po','receipt','vendor','history','notes']
NESTED={'lines','po','receipt','vendor','history'}

def reject_constant(x): raise ValueError(f'Invalid JSON constant {x}')
def unique_object(pairs):
    out={}
    for k,v in pairs:
        if k in out: raise ValueError(f'Duplicate JSON key: {k}')
        out[k]=v
    return out

def loads(s): return json.loads(s,parse_float=Decimal,parse_constant=reject_constant,object_pairs_hook=unique_object)
def dumps(x,**kw): return json.dumps(x,default=str,ensure_ascii=False,**kw)

def parse_row(row,rownum):
    out={}
    for k,x in row.items():
        if k not in FIELDS or x is None or x=='': continue
        if k in NESTED:
            if not isinstance(x,str): raise ValueError(f'Row {rownum}: {k} must contain JSON text')
            try: out[k]=loads(x)
            except ValueError as e: raise ValueError(f'Row {rownum}, {k}: {e}') from None
        elif k=='history_complete' and isinstance(x,str):
            out[k]={'true':True,'false':False}.get(x.strip().lower(),x)
        elif k in ('invoice_date','posting_date') and isinstance(x,(date,datetime)):
            out[k]=x.date().isoformat() if isinstance(x,datetime) else x.isoformat()
        else: out[k]=x
    return out

def check_headers(headers):
    if any(not isinstance(x,str) or not x for x in headers) or len(set(headers))!=len(headers): raise ValueError('Blank or repeated column headers')
    if set(headers)-set(FIELDS): raise ValueError('Unknown headers: '+', '.join(sorted(set(headers)-set(FIELDS))))

def load_records(path):
    path=Path(path)
    if path.stat().st_size>20_000_000: raise ValueError('Input exceeds 20 MB')
    ext=path.suffix.lower()
    if ext=='.json':
        raw=loads(path.read_text(encoding='utf-8-sig'))
        if isinstance(raw,dict): return [raw]
        if not isinstance(raw,list): raise ValueError('JSON must contain one object or an array')
        return raw
    if ext=='.csv':
        with path.open(encoding='utf-8-sig',newline='') as f:
            reader=csv.DictReader(f); check_headers(reader.fieldnames or [])
            records=[]
            for i,r in enumerate(reader,2):
                if None in r: raise ValueError(f'Row {i}: extra fields')
                records.append(parse_row(r,i))
            return records
    if ext=='.xlsx':
        with zipfile.ZipFile(path) as z:
            if sum(i.file_size for i in z.infolist())>100_000_000: raise ValueError('Expanded workbook exceeds 100 MB')
        # read formulas as formulas and reject them; never evaluate workbook code.
        wb=load_workbook(path,read_only=True,data_only=False,keep_links=False)
        try:
            if 'Invoices' not in wb.sheetnames: raise ValueError('Excel requires an Invoices sheet')
            rows=wb['Invoices'].iter_rows(); first=next(rows,None)
            if not first: raise ValueError('Empty Invoices sheet')
            headers=[c.value for c in first]; check_headers(headers)
            result=[]
            for i,row in enumerate(rows,2):
                if any(c.data_type=='f' for c in row): raise ValueError(f'Row {i}: formulas are not supported; provide static values')
                vals=[c.value for c in row]
                if not any(x is not None for x in vals): continue
                result.append(parse_row(dict(zip(headers,vals)),i))
                if len(result)>10000: raise ValueError('Too many rows')
            return result
        finally: wb.close()
    raise ValueError('Supported input extensions: .json, .csv, .xlsx')

def row_values(record):
    return [dumps(record[k],separators=(',',':')) if k in NESTED and record.get(k) is not None else record.get(k) for k in FIELDS]

def safe_cell(cell,value):
    # Force strings to be stored as literal text even when beginning with '='.
    cell.value=value
    if isinstance(value,str): cell.data_type='s'

def csv_safe(value):
    if isinstance(value,str) and value.lstrip().startswith(('=','+','-','@')): return "'"+value
    return value

def write_sheet(wb,name,headers,rows,widths=None):
    ws=wb.create_sheet(name); ws.append(headers); ws.freeze_panes='A2'
    for i,c in enumerate(ws[1],1):
        c.fill=PatternFill('solid',fgColor='21384D'); c.font=Font(color='FFFFFF',bold=True)
        ws.column_dimensions[get_column_letter(i)].width=(widths or {}).get(i,24)
        c.alignment=Alignment(wrap_text=True,vertical='center')
    ws.row_dimensions[1].height=30
    for j,row in enumerate(rows,2):
        for i,val in enumerate(row,1):
            c=ws.cell(j,i); safe_cell(c,val); c.font=Font(color='000000',size=11)
            c.alignment=Alignment(wrap_text=True,vertical='top')
            if j%2==0: c.fill=PatternFill('solid',fgColor='F0F4F7')
        lines=max((sum(max(1,math.ceil(len(part)/max(8,(widths or {}).get(i,24)-3))) for part in str(val).split('\n')) for i,val in enumerate(row,1)),default=1)
        ws.row_dimensions[j].height=min(150,max(30,15*lines+6))
    ws.auto_filter.ref=ws.dimensions
    return ws

def write_input_formats(records,directory):
    directory=Path(directory); directory.mkdir(parents=True,exist_ok=True)
    (directory/'synthetic.json').write_text(dumps(records,indent=2)+'\n',encoding='utf-8')
    # Canonical fixtures contain static safe IDs; negative monetary values must remain numeric text.
    # CSV is machine input, not a spreadsheet-safe report. Reject dangerous text IDs in exported fixtures.
    with (directory/'synthetic.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.writer(f); writer.writerow(FIELDS)
        for r in records: writer.writerow(row_values(r))
    wb=Workbook(); wb.remove(wb.active)
    write_sheet(wb,'Invoices',FIELDS,(row_values(r) for r in records)); wb.save(directory/'synthetic.xlsx')
