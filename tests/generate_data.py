from pathlib import Path
from tests.fixtures import scenarios
from auditguard.io import write_input_formats, dumps

if __name__=='__main__':
    records, expected=scenarios()
    write_input_formats(records,'data')
    Path('data/expected.json').write_text(dumps(expected,indent=2)+'\n',encoding='utf-8')
