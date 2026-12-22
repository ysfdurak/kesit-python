#!/usr/bin/env python3
"""Kurum paketi için Python motorunu pakete koyar: kapalı ağda (cdn.jsdelivr.net yok) dersler çalışsın.

Yalnız kurum paketi hazırlanırken çalışır (.github/workflows/kurulum-kiti.yml → derle). Site motoru CDN'den almaya devam
eder; ~145 MB depoya girmez. Çalışma klasöründeki dosyaları DEĞİŞTİRİR, sonuç commit'lenmez.

  1. Pyodide'ın GitHub sürüm arşivini indirir, SHA-256 özetini denetler (ARSIV_OZET).
  2. Motoru ve derslerin kullandığı paketleri (tools/motor-paketleri.json + bağımlılıkları) pyodide/<sürüm>/ altına koyar;
     her paketin özeti pyodide-lock.json ile karşılaştırılır.
  3. pyworker.js, engine.js, sw.js ve CSP'deki CDN adresini yerel klasöre çevirir; ekrandaki "jsDelivr'dan iner" yazısını düzeltir.
Kullanım: python3 tools/motor-paketle.py [--arsiv pyodide-0.27.8.tar.bz2]
"""
import argparse
import hashlib
import json
import os
import pathlib
import re
import shutil
import sys
import tarfile
import tempfile
import urllib.request

SURUM = '0.27.8'
ARSIV = f'https://github.com/pyodide/pyodide/releases/download/{SURUM}/pyodide-{SURUM}.tar.bz2'
ARSIV_OZET = 'cc72c2ec27cc018d8c20a4b8811bfdd1301f600d6b76250886fb455e62ed20a8'
MOTOR = ('pyodide.js', 'pyodide.asm.js', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json')
CDN = f'https://cdn.jsdelivr.net/npm/pyodide@{SURUM}/'
YEREL = f'pyodide/{SURUM}/'
KOK = pathlib.Path(__file__).resolve().parent.parent


def ozet(yol):
    h = hashlib.sha256()
    with open(yol, 'rb') as f:
        for p in iter(lambda: f.read(1 << 20), b''):
            h.update(p)
    return h.hexdigest()


def degistir(dosya, ciftler):
    p = KOK / dosya
    t = p.read_text(encoding='utf-8')
    for eski, yeni in ciftler:
        if eski not in t:
            sys.exit(f'{dosya}: beklenen metin yok, araç güncellenmeli: {eski[:80]}')
        t = t.replace(eski, yeni)
    p.write_text(t, encoding='utf-8')


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--arsiv')
    g = a.parse_args()
    gecici = pathlib.Path(tempfile.mkdtemp())
    arsiv = g.arsiv
    if not arsiv or not os.path.exists(arsiv):
        arsiv = g.arsiv or str(gecici / 'pyodide.tar.bz2')
        print('İndiriliyor:', ARSIV)
        with urllib.request.urlopen(ARSIV, timeout=120) as r, open(arsiv, 'wb') as f:
            shutil.copyfileobj(r, f, 1 << 20)
    if ozet(arsiv) != ARSIV_OZET:
        sys.exit('Pyodide arşivinin SHA-256 özeti beklenenle aynı değil; paket üretilmedi.')

    with tarfile.open(arsiv, 'r:bz2') as t:
        kilit = json.load(t.extractfile('pyodide/pyodide-lock.json'))['packages']
        paketler = set()

        def ekle(ad):
            ad = ad.lower().replace('_', '-')
            if ad in paketler:
                return
            if ad not in kilit:
                sys.exit(f'Pyodide {SURUM} içinde paket yok: {ad}')
            paketler.add(ad)
            for b in kilit[ad]['depends']:
                ekle(b)
        for ad in json.loads((KOK / 'tools/motor-paketleri.json').read_text(encoding='utf-8')):
            ekle(ad)
    beklenen = {kilit[p]['file_name']: kilit[p]['sha256'] for p in paketler}
    istenen = set(MOTOR) | set(beklenen)
    hedef = KOK / 'pyodide' / SURUM
    shutil.rmtree(KOK / 'pyodide', ignore_errors=True)
    hedef.mkdir(parents=True)
    with tarfile.open(arsiv, 'r:bz2') as t:
        for u in t:
            ad = u.name.split('/', 1)[-1]
            if u.isfile() and ad in istenen:
                with t.extractfile(u) as k, open(hedef / ad, 'wb') as f:
                    shutil.copyfileobj(k, f, 1 << 20)
    eksik = [d for d in istenen if not (hedef / d).exists()]
    bozuk = [d for d, o in beklenen.items() if (hedef / d).exists() and ozet(hedef / d) != o]
    if eksik or bozuk:
        sys.exit(f'Eksik: {eksik} · özeti tutmayan: {bozuk}')
    (hedef / 'LISANSLAR.md').write_text(
        f'# Python motoru\n\nPyodide {SURUM} (Mozilla Public License 2.0), kaynak: {ARSIV}\n\nDosyalar değiştirilmedi. '
        f'`.whl` ve `.zip` paketleri kendi lisanslarıyla gelir (her `.whl` içindeki `*.dist-info` klasörü). '
        f'Kesit Python lisansına tabi değildir.\n', encoding='utf-8')

    degistir('pyworker.js', [(f"'{CDN}pyodide.js'", f"'{YEREL}pyodide.js'"), (f"'{CDN}'", f"new URL('{YEREL}', self.location.href).href")])
    degistir('engine.js', [(f"'{CDN}pyodide.asm.wasm'", f"new URL('{YEREL}pyodide.asm.wasm', location.href).href")])
    degistir('sw.js', [(f"'{CDN}'", f"new URL('{YEREL}', self.location.href).href")])
    degistir('index.html', [(' https://cdn.jsdelivr.net', ''), ('internetten (jsDelivr) indirilir', 'bu kurulumun sunucusundan yüklenir')])
    degistir('vaka/depo/index.html', [(' https://cdn.jsdelivr.net', '')])
    degistir('app.js', [('kurum ağı jsDelivr\\\'ı engelliyor olabilir', 'sorun sürerse kurulumu yapan BT ekibine haber ver'),
                        ('jsDelivr\\\'dan iner (yaklaşık 6 MB). Bağlantı kesilmiş ya da kurum ağı bu adresi engelliyor olabilir.',
                         'bu kurulumun sunucusundan iner (yaklaşık 14 MB). Bağlantı kesilmiş olabilir; sürerse BT ekibine haber ver.')])
    degistir('portfolio.js', [('jsDelivr’dan iner; bu sırada tarayıcın o sunucuya bağlanır ve IP adresin gibi standart bağlantı bilgileri ona iletilir.',
                               'bu kurulumun kendi sunucusundan iner; dışarıya bağlanılmaz.')])
    kalan = [str(p.relative_to(KOK)) for p in KOK.glob('*.js') if re.search(r'cdn\.jsdelivr\.net', p.read_text(encoding='utf-8'))]
    if kalan:
        sys.exit(f'CDN adresi kaldı: {kalan}')
    mb = sum(f.stat().st_size for f in hedef.iterdir()) / 1e6
    print(f'Motor pakete eklendi: {len(paketler)} paket, {mb:.0f} MB → {hedef.relative_to(KOK)}')


if __name__ == '__main__':
    main()
