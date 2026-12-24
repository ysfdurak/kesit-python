#!/usr/bin/env python3
"""Sınır denetimi (KPY-01): çözümdeki karşılaştırma işareti kaydırılınca (>= yerine >) testler bunu yakalıyor mu?

Her kod görevinde çözümün <, <=, >, >= işaretleri tek tek kaydırılır ve görevin kendi testleri koşulur. Kaydırılmış kod geçiyorsa
öğrencinin sınır hatası da "Tüm testler geçti" alır. Bilinen açıklar tools/sinir_acik.json içindedir; listede olmayan yeni bir açık
çıkarsa betik kırmızı biter. Çözüm: göreve tam sınır değeriyle bir assert ekle, yalnız metin sınırı açıkça söylüyorsa ("ve üzeri",
"en az", "aşan"). Metin söylemiyorsa doğru cevabı reddetmemek için assert yazma, listeye al.

Ayrıca doğru cevabın reddedilmediğine bakar: aynı görevlerde çözüm ve karşılaştırmaları ters yazılmış hâli (a >= b yerine b <= a) geçmeli.

Kullanım: python3 tools/sinir.py [--parca 1/2] [--yaz]     (Linux; çözümlerin istediği paketler kurulu olmalı, NASIL.md)
  --yaz: açık listesini yeniden yazar (parçasız koşulur)"""
import ast, io, json, os, shutil, signal, subprocess, sys, tempfile, time
os.environ.update(OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1', MPLBACKEND='Agg')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verify
KOK = verify.KOK
LISTE = KOK + '/tools/sinir_acik.json'
RUNNER = compile(verify.RUNNER, 'runner', 'exec')
KAYDIR = {ast.Lt: ('<', '<='), ast.LtE: ('<=', '<'), ast.Gt: ('>', '>='), ast.GtE: ('>=', '>')}
TERS = {ast.Lt: '>', ast.LtE: '>=', ast.Gt: '<', ast.GtE: '<='}
PAKET = 'numpy pandas scipy.stats sklearn.linear_model sklearn.model_selection sklearn.ensemble sklearn.pipeline sklearn.metrics ' \
        'statsmodels.api polars duckdb pyarrow pydantic jinja2 yaml matplotlib.pyplot sqlite3 asyncio unittest decimal openpyxl sqlalchemy click'


def calis(cfg, sure=20):
    """Kodu ayrı süreçte koşar; ağır paketler bir kez yüklendiği için görev başına saniyenin onda biri sürer."""
    r, w = os.pipe(); td = tempfile.mkdtemp(); pid = os.fork()
    if pid == 0:
        try:
            os.setsid(); os.close(r); os.dup2(w, 1); os.dup2(os.open(os.devnull, os.O_WRONLY), 2); os.chdir(td)
            sys.stdin = io.StringIO(json.dumps(cfg)); signal.alarm(sure)
            sys.stdout = sys.__stdout__ = os.fdopen(1, 'w')
            exec(RUNNER, {'__name__': '__main__'}); sys.__stdout__.flush()
        except BaseException: pass
        finally: os._exit(0)
    os.close(w)
    with os.fdopen(r, 'rb') as f: b = f.read()
    try: os.killpg(pid, 9)
    except OSError: pass
    os.waitpid(pid, 0); shutil.rmtree(td, ignore_errors=True)
    try: return json.loads(b.decode().strip().splitlines()[-1])
    except (ValueError, IndexError): return {'out': '', 'err': 'zaman aşımı ya da çökme', 'etype': 'Cokme'}


def gecti(e, kod, sure=20):
    r = calis({'code': kod, 'tests': e.get('tests') or '', 'stdin': e.get('stdin'), 'start': e.get('start') or ''}, sure)
    return not r['err'] and (e.get('expect') is None or verify.norm(r['out']) == verify.norm(e['expect'])), r


def karsilastirmalar(src):
    """(satır, metin, işaret değişimi, kaydırılmış kod, ters yazılmış kod ya da None)"""
    try: agac = ast.parse(src)
    except SyntaxError: return
    B = src.encode(); bas = [0]
    for s in B.splitlines(keepends=True): bas.append(bas[-1] + len(s))
    yer = lambda satir, sutun: bas[satir - 1] + sutun
    parca = lambda n: B[yer(n.lineno, n.col_offset):yer(n.end_lineno, n.end_col_offset)].decode()
    for n in ast.walk(agac):
        if not isinstance(n, ast.Compare): continue
        sol = n.left
        for op, sag in zip(n.ops, n.comparators):
            if type(op) in KAYDIR:
                eski, yeni = KAYDIR[type(op)]
                a, z = yer(sol.end_lineno, sol.end_col_offset), yer(sag.lineno, sag.col_offset)
                kod = (B[:a] + B[a:z].decode().replace(eski, yeni, 1).encode() + B[z:]).decode()
                ters = None
                if len(n.ops) == 1:
                    ters = (B[:yer(n.lineno, n.col_offset)] + f'(({parca(sag)}) {TERS[type(op)]} ({parca(sol)}))'.encode() + B[yer(n.end_lineno, n.end_col_offset):]).decode()
                yield n.lineno, parca(n), eski + '→' + yeni, kod, ters
            sol = sag


def gorevler():
    dosya = verify.icerik()
    d = json.loads(subprocess.run(['node', '-e', verify.DUMP] + dosya, capture_output=True, text=True, check=True).stdout)
    for l in d['lessons']:
        for i, e in enumerate(l.get('ex') or []):
            if e.get('t') == 'code': yield f"{l['id']}#{e.get('id') or i}", e
    for e in d['bank']:
        if e.get('t') in (None, 'code'): yield 'bank#' + e['id'], e
    for x in d['exams']:
        for i, q in enumerate(x.get('qs') or []):
            if q.get('t') == 'code': yield f"exam {x['id']}#{i}", q


def main():
    parca, kac = 1, 1
    if '--parca' in sys.argv: parca, kac = map(int, sys.argv[sys.argv.index('--parca') + 1].split('/'))
    yaz = '--yaz' in sys.argv
    if yaz and kac > 1: sys.exit('--yaz parçasız koşulur')
    bilinen = {(a, m, d) for a, L in (json.load(open(LISTE, encoding='utf-8')) if os.path.exists(LISTE) else {}).items() for m, d in L}
    for m in PAKET.split():
        try: __import__(m)
        except Exception as h: print('paket yok:', m, h)
    t0 = time.time(); acik = {}; yeni = []; kapanan = []; red = []; n = na = nt = ng = 0
    for ad, e in [g for j, g in enumerate(gorevler()) if j % kac == parca - 1]:
        if not e.get('sol') or (not e.get('tests') and e.get('expect') is None): continue
        L = list(karsilastirmalar(e['sol']))
        if not L: continue
        ng += 1
        t1 = time.time(); ok, r = gecti(e, e['sol']); t1 = time.time() - t1
        if not ok: red.append(f"{ad}: çözüm geçmedi: {(r['err'] or 'çıktı farklı')[-300:]}"); continue
        sure = int(max(5, t1 * 5 + 1))   # işareti kaydırılmış kod sonsuz döngüye girebilir
        for satir, metin, deg, kod, ters in L:
            n += 1; k = (ad, metin, deg)
            if gecti(e, kod, sure)[0]:
                na += 1; acik.setdefault(ad, []); [metin, deg] in acik[ad] or acik[ad].append([metin, deg])
                if k not in bilinen: yeni.append(f'{ad} satır {satir}: {metin}  {deg}')
            elif k in bilinen: kapanan.append(k)
            if ters:
                nt += 1; ok, r = gecti(e, ters)
                if not ok: red.append(f"{ad} satır {satir}: ters yazılmış doğru kod reddedildi: {metin}: {(r['err'] or 'çıktı farklı')[-300:]}")
    kapanan = [k for k in kapanan if list(k[1:]) not in acik.get(k[0], [])]
    print(f'{ng} görev, {n} karşılaştırma: {n - na} kaydırma yakalanıyor, {na} açık ({sum(map(len, acik.values()))} kayıt); {nt} ters yazılmış doğru kod denendi ({time.time() - t0:.0f} sn)')
    if yaz:
        with open(LISTE, 'w', encoding='utf-8') as f: f.write('{\n' + ',\n'.join(json.dumps(a, ensure_ascii=False) + ': ' + json.dumps(L, ensure_ascii=False) for a, L in sorted(acik.items())) + '\n}\n')
        print('yazıldı:', LISTE); yeni = []
    if kapanan: print(f'{len(kapanan)} açık kapanmış, listeyi tazele (--yaz):', kapanan[:10])
    for x in red: print('REDDEDİLEN DOĞRU CEVAP', x)
    for x in yeni: print('YENİ AÇIK', x)
    sys.exit(1 if red or yeni else 0)


if __name__ == '__main__': main()
