"""Command line entry point; no network or credentials."""
import argparse
from pathlib import Path
import sys
import zipfile
from openpyxl.utils.exceptions import InvalidFileException
from .io import load_records, loads, dumps
from .controls import review_batch
from .report import write_reports


def main(argv=None):
    parser=argparse.ArgumentParser(description='Review synthetic AP transactions; never authorizes payment.')
    parser.add_argument('input',type=Path)
    parser.add_argument('--policy',type=Path,default=Path('config/control_policies.json'))
    parser.add_argument('--out',type=Path,default=Path('output'))
    a=parser.parse_args(argv)
    try:
        records=load_records(a.input); p=loads(a.policy.read_text(encoding='utf-8'))
        # Refuse nonempty output directories to prevent accidental overwrite of workpapers or source files.
        if a.out.exists() and (not a.out.is_dir() or any(a.out.iterdir())): raise ValueError('Output directory must be new or empty')
        result=review_batch(records,p,a.input.name)
        summary=write_reports(result,a.out); print(dumps(summary,indent=2))
        return 0
    except (OSError,ValueError,TypeError,KeyError,zipfile.BadZipFile,InvalidFileException) as e:
        print(f'AuditGuard input/configuration error: {e}',file=sys.stderr); return 2

if __name__=='__main__': sys.exit(main())
