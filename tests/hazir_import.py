#!/usr/bin/env python3
"""İki kural, gerçek Python'da (tools/verify.py ile aynı çalıştırıcı; hazır import bölümü kaynak/pyworker.js'ten okunur):

KPY-02  Hazır koddaki import satırını değiştiren doğru çözüm "Test başarısız (NameError)" almaz; ama import'suz kullanılan ad hâlâ hatadır.
KPY-04  "Yazdır" diyen başlangıç görevi, yazdırma satırı silinince geçmez; başka biçimde yazdıran doğru çözüm geçer.

Çalıştırma: python3 tests/hazir_import.py            (standart kütüphane yeter; CI böyle koşar)
            TAM=1 python3 tests/hazir_import.py      (testleri hazır import'un adını anan bütün görevler; pandas vb. gerekir)"""
import ast, glob, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, KOK + '/tools'); os.chdir(KOK)
import verify as V
dosyalar = [f'kaynak/c_{x}.js' for x in ('temel', 'orta', 'ileri')] + ['kaynak/bank.js', 'kaynak/exams.js'] + sorted(glob.glob('kaynak/v2/*/*.js') + glob.glob('kaynak/v3/*/*.js'))
veri = json.loads(subprocess.run(['node', '-e', V.DUMP] + dosyalar, capture_output=True, text=True, check=True).stdout)
gorev = {n: e for n, tur, e in V.collect(veri) if tur == 'code' or (tur == 'arena' and e.get('mode') == 'func')}
hatalar = []

def dene(ad, kod, gecmeli, not_):
    e = gorev[ad]; r = V.py(kod, e.get('tests') or '', e.get('stdin'), start=e.get('start'))
    gecti = not r['err'] and (e.get('expect') is None or V.norm(r['out']) == V.norm(e['expect']))
    if gecti != gecmeli: hatalar.append(f"{ad} · {not_}: {'geçmeliydi' if gecmeli else 'reddedilmeliydi'} · {(r['err'] or '').strip().splitlines()[-1:]}")

# --- KPY-02
P = 'paketleme-dagitim#paketleme-dagitim-7'
os_path = '''import argparse, os, sys

def main(argv=None):
    p = argparse.ArgumentParser(prog='satir-say')
    p.add_argument('--dosya', required=True)
    a = p.parse_args(argv)
    if not os.path.exists(a.dosya):
        print(f'hata: {a.dosya} bulunamadı', file=sys.stderr)
        return 1
    with open(a.dosya, encoding='utf-8') as f:
        print(sum(1 for _ in f))
    return 0
'''
dene(P, os_path, True, 'Path yerine os.path')
dene(P, gorev[P]['sol'].replace('from pathlib import Path\n', ''), False, 'Path import edilmeden kullanılıyor')

def adlar(kaynak):
    try: return {(a.asname or a.name).split('.')[0] for n in ast.parse(kaynak).body if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
    except SyntaxError: return {(p.split(' as ')[-1]).split('.')[0].strip() for s in re.findall(r'^(?:import|from \S+ import) (.+)$', kaynak, re.M) for p in s.split(',')}

def baska_adla(kod, hedef):
    """Aynı çözüm, hazır import'un adını taşımadan: import edilen ad _baska_<ad> olur (öğrencinin import'u değiştirmesiyle aynı durum)."""
    class D(ast.NodeTransformer):
        def visit_alias(self, a):
            ad = (a.asname or a.name)
            return ast.alias(a.name, '_baska_' + ad) if ad in hedef and '.' not in ad else a
        def visit_arg(self, a): return ast.arg('_baska_' + a.arg, a.annotation) if a.arg in hedef else a
        def visit_Name(self, n): return ast.Name('_baska_' + n.id, n.ctx) if n.id in hedef else n
    return ast.unparse(ast.fix_missing_locations(D().visit(ast.parse(kod))))

std = set(sys.stdlib_module_names) | {'veri'}
bagli = []
for ad, e in gorev.items():
    if not e.get('start') or not e.get('tests'): continue
    try: t = ast.parse(e['tests'])
    except SyntaxError: continue
    kendi = {a for n in ast.walk(t) if isinstance(n, (ast.Import, ast.ImportFrom)) for a in [(x.asname or x.name).split('.')[0] for x in n.names]}
    h = (adlar(e['start']) & {n.id for n in ast.walk(t) if isinstance(n, ast.Name)}) - kendi
    if h: bagli.append((ad, h))
# Kaynağın yazılışını denetleyen (ör. "Decimal(" ara) ya da adı bilerek isteyen görevlerde ad değiştirmek zaten geçmez
sinanan = [(a, h) for a, h in bagli if not re.search(r'__source__|__kod__|inspect\.|globals\(|__main__', gorev[a]['tests'])]
if not os.environ.get('TAM'):   # CI: yalnız standart kütüphane, eşit aralıklı 40 görev
    paket = lambda e: {n.split('.')[0] for s in (e['sol'], e['tests']) for n in re.findall(r'^\s*(?:import|from)\s+([\w.]+)', s, re.M)}
    sinanan = [(a, h) for a, h in sinanan if paket(gorev[a]) <= std and not gorev[a].get('needs') and not re.search(r'polars|duckdb|pandas|numpy|sklearn', gorev[a]['sol'] + gorev[a]['tests'])]; sinanan = sinanan[::max(1, len(sinanan) // 40)]
def tek(x):
    ad, h = x
    try: kod = baska_adla(gorev[ad]['sol'], h)
    except SyntaxError: return
    dene(ad, kod, True, 'aynı çözüm, ' + ', '.join(sorted(h)) + ' adı olmadan')
with ThreadPoolExecutor(int(os.environ.get('VW', '2'))) as tp: list(tp.map(tek, sinanan))

# --- KPY-04
def sessiz(kod): return '\n'.join(s for s in kod.splitlines() if not s.lstrip().startswith('print(')) + '\n'
for ad, baska in (('ilk-program#ilk-program-1', 'ad = input()\nmesaj = f"Merhaba, {ad}!"\nprint("->", mesaj)\n'),
                  ('ilk-program#ilk-program-2', 'toplam = int(input()) + int(input())\nprint(f"{toplam:,} TL")\n'),
                  ('degiskenler#degiskenler-3', 'KDV_ORANI = 0.20\nfiyat = 1250\nkdv = fiyat * KDV_ORANI\nkdv_dahil = fiyat + kdv\nprint(f"{kdv:.2f} ve {kdv_dahil:,.2f}")\n')):
    dene(ad, gorev[ad]['sol'], True, 'örnek çözüm'); dene(ad, sessiz(gorev[ad]['sol']), False, 'yazdırma satırı yok'); dene(ad, baska, True, 'başka biçimde yazdırma')
dene('degiskenler#degiskenler-3', sessiz(gorev['degiskenler#degiskenler-3']['sol']) + 'print(kdv)\n', False, 'yalnız biri yazdırılmış')

print(f'Hazır import: {len(bagli)} görevin testi hazır koddaki import adını kullanıyor, {len(sinanan)} görev adı değiştirilmiş çözümle denendi. Yazdırma: 3 görev.')
if hatalar: print('\n'.join(hatalar)); sys.exit(1)
print('hata 0')
