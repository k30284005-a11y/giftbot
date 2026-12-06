import os
import json
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / '.env')
API_ID = int(os.getenv('API_ID') or 0)
API_HASH = os.getenv('API_HASH', '')
PHONE = os.getenv('PHONE', '')
BOT_TOKEN = os.getenv('BOT_TOKEN', '')
OWNER_ID = int(os.getenv('OWNER_ID') or 0)
DATA = Path(os.getenv('DATA_DIR') or ROOT)
DATA.mkdir(parents=True, exist_ok=True)
SESSION_STRING = os.getenv('SESSION_STRING', '').strip()
EXTRA_SESSIONS = [x.strip() for x in os.getenv('EXTRA_SESSIONS', '').split(',') if x.strip()]
SESSION = str(DATA / Path(os.getenv('SESSION_NAME', 'gift_sniper')).name)
PATH = DATA / 'settings.json'
DEFAULT = dict(collections={}, interval=1.0, parallel=10, hours=0.0, budget=2000, limit=3, test=True)

def validate(s):
    if type(s['test']) is not bool: raise ValueError('Rejim noto‘g‘ri')
    for k, lo, hi in [('interval', .1, 3600), ('budget', 1, 10**9), ('limit', 1, 10000)]:
        v = s[k]
        if type(v) not in (int, float) or not lo <= v <= hi: raise ValueError(f'{k}: {lo}–{hi}')
        if k in ('budget','limit') and type(v) is not int: raise ValueError('Butun son kerak')
    vh = s['hours']
    if type(vh) not in (int, float) or (vh != 0 and not .01 <= vh <= 720):
        raise ValueError('hours: 0 (cheksiz) yoki 0.01–720')
    if 'parallel' in s and (type(s['parallel']) is not int or not 1 <= s['parallel'] <= 30): raise ValueError('parallel: 1–30')
    for k, v in s['collections'].items():
        if not k.isdigit() or int(k) <= 0 or type(v['max_price']) is not int or v['max_price'] <= 0: raise ValueError('ID yoki narx noto‘g‘ri')
    return s

def save(s):
    validate(s)
    tmp = PATH.with_suffix('.tmp')
    tmp.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(PATH)

def load():
    if not PATH.exists(): save(DEFAULT)
    return validate(json.loads(PATH.read_text(encoding='utf-8')))
