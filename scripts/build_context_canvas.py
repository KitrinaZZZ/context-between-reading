"""Load the technical demo fixture. No research documents or private data required."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[1]
def build():
    return json.loads((ROOT/'site/public/data/context-canvas.public.json').read_text(encoding='utf-8'))
if __name__=='__main__':
    build()
    print('Technical fixture ready; no inference performed.')
