"""Kurum paketi kapalı ağda çalışıyor mu? tools/motor-paketle.py çalıştıktan sonra: python3 tests/motor_paketi.py [klasör ya da adres]
Bütün dış adresler kesilir; motor açılır, derslerin kullandığı kütüphaneler içe aktarılır, veri okunur, grafik çizilir. İkinci bölümde
sunucu da kesilir: sayfa bir kez açıldıktan sonra aynı kod önbellekten çalışmalı. Playwright Chromium ister."""
import functools
import http.server
import json
import os
import sys
import threading
from playwright.sync_api import sync_playwright

KOK = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORNEKLER = {
    'temel': 'print(sum(range(10)))',
    'pandas ve veri seti': 'import veri\ndf = veri.oku("anadolu_market", "orders")\nprint(len(df) > 0)',
    'sqlite': 'import veri\ncon = veri.baglan("anadolu_market")\nprint(con.execute("select count(*) from orders").fetchone()[0] > 0)',
    'matplotlib': 'import matplotlib.pyplot as plt\nplt.plot([1, 2]); plt.show(); print("çizildi")',
    'seaborn ve plotly': 'import seaborn\nimport plotly\nprint(seaborn.__version__, plotly.__version__)',
    'excel': 'import pandas as pd\npd.DataFrame({"a": [1]}).to_excel("x.xlsx", index=False)\nprint(pd.read_excel("x.xlsx").a[0])',
    'word ve pdf': 'import docx\nimport reportlab\nimport pypdf\nprint("tamam")',
    'scikit-learn': 'from sklearn.linear_model import LinearRegression\nprint(round(LinearRegression().fit([[1],[2]], [2,4]).predict([[3]])[0]))',
    'statsmodels': 'import statsmodels.api as sm\nprint("tamam")',
    'polars ve parquet': 'import polars as pl\npl.DataFrame({"a": [1, 2]}).write_parquet("x.parquet")\nprint(pl.read_parquet("x.parquet").height)',
    'duckdb': 'import duckdb\nprint(duckdb.sql("select 42").fetchone()[0])',
    'pydantic, sqlalchemy, jinja2, yaml': 'import pydantic, sqlalchemy, jinja2, yaml, jsonschema, bs4\nprint("tamam")',
    'saat dilimi ve hashlib': 'import hashlib\nfrom zoneinfo import ZoneInfo\nprint(ZoneInfo("Europe/Istanbul"), hashlib.sha256(b"a").hexdigest()[:4])',
    'pytest': 'import pytest\nprint("tamam")',
    'xgboost ve lightgbm': 'import xgboost, lightgbm\nprint("tamam")',
}


class Sessiz(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def bekle(pg, kosul, sn=60):
    # wait_for_function eval kullanır, sayfanın güvenlik politikası (CSP) izin vermez
    for _ in range(sn * 2):
        if pg.evaluate(kosul):
            return
        pg.wait_for_timeout(500)
    raise SystemExit(f'Sayfa hazır olmadı: {kosul}')


def main():
    if KOK.startswith('http'):
        adres = KOK
    else:
        srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Sessiz, directory=KOK))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        adres = f'http://localhost:{srv.server_address[1]}/'
    yerel, dis, hata = adres.split('/')[2], [], 0
    kapali = {'sunucu': False}

    def yol(r):
        if r.request.url.startswith(('http:', 'https:')) and r.request.url.split('/')[2] != yerel:
            dis.append(r.request.url)
            return r.abort()
        return r.abort() if kapali['sunucu'] else r.continue_()

    def kos(pg, ad, kod):
        nonlocal hata
        try:
            s = pg.evaluate('k => window.PY_ENGINE.run({code: k, limit: 180000})', kod)
            iyi, cikti = s['ok'], (s.get('out') or '').strip()[-80:] if s['ok'] else json.dumps(s.get('err'), ensure_ascii=False)[:300]
        except Exception as e:  # noqa: BLE001
            iyi, cikti = False, str(e)[:300]
        hata += not iyi
        print('PASS' if iyi else 'FAIL', ad, '·', cikti, flush=True)

    with sync_playwright() as p:
        b = p.chromium.launch()
        c = b.new_context()
        c.route('**/*', yol)
        pg = c.new_page()
        pg.goto(adres)
        bekle(pg, '!!(window.PY_ENGINE && navigator.serviceWorker && navigator.serviceWorker.controller)')
        for ad, kod in ORNEKLER.items():
            kos(pg, ad, kod)
        kapali['sunucu'] = True
        pg.reload()
        bekle(pg, '!!window.PY_ENGINE')
        kos(pg, 'sunucu kapalı, önbellekten', ORNEKLER['pandas ve veri seti'])
        b.close()
    motor = [u for u in dis if 'jsdelivr' in u or 'pyodide' in u]
    if motor:
        hata += 1
        print('FAIL motor dışarıya bağlanmak istedi:', motor[:3])
    print('Dış istek:', sorted(set(dis)) or 'yok')
    print(f'{len(ORNEKLER) + 1} denetim, {hata} hata')
    return 1 if hata else 0


if __name__ == '__main__':
    sys.exit(main())
