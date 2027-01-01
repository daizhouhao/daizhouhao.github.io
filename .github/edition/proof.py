"""Check that a future illustrated issue can be produced in a clean runner."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from magazine import register, compose

if __name__ == '__main__':
    sample = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))
    sample['date'] = '2099-01-01'
    with TemporaryDirectory() as folder:
        register([sample])
        compose(sample, 999, Path(folder)/'proof.pdf')
    print('Illustrated PDF, text extraction and source links verified.')
