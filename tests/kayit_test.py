"""Kayıt ve tekrar (KGH-01, KGH-05, KPY-03). Çalıştırma: python3 tests/kayit_test.py [klasör]
(varsayılan: depo kökü; kaynak dalında derlenmiş paket gh/kesit-python). Playwright Chromium ister; Python motoru gerekmez.
Fikstür tests/veri/eski-kayit.json ortak kayıt parçasından önceki yayının kendi koduyla üretildi: 106 ders, 2.028 alıştırma, eski
biçimde ({due, iv, n, ok}) 155 kayıtlı yanlış listesi, taslak, sınav, mülakat. Hiçbiri kaybolmamalı; yanlışlar gelecekleri günde kalmalı."""
import functools, http.server, json, os, sys, threading
from playwright.sync_api import sync_playwright

DEPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KOK = sys.argv[1] if len(sys.argv) > 1 else (DEPO + '/gh/kesit-python' if os.path.isdir(DEPO + '/gh/kesit-python') else DEPO)
ESKI = json.load(open(DEPO + '/tests/veri/eski-kayit.json', encoding='utf-8'))
K = 'pythonpatika.v1'
SERBEST = {'_ts', 'pilot', 'rv'}


class Sessiz(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Sessiz, directory=KOK))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    adres = f'http://127.0.0.1:{srv.server_address[1]}/'
    hatalar, sorun = [], []
    eski = json.loads(ESKI['kayit'][K])

    with sync_playwright() as p:
        tarayici = p.chromium.launch()

        def sayfa(ctx=None, kayit=None, hash_='', ek=''):
            c = ctx or tarayici.new_context(service_workers='block')
            c.route('**/cdn.jsdelivr.net/**', lambda r: r.abort())
            if ek: c.add_init_script(ek)
            s = c.new_page(); s.on('pageerror', lambda e: hatalar.append(str(e)))
            if kayit:
                s.goto(adres + 'config.js'); s.evaluate('(k) => { for (const a in k) localStorage.setItem(a, k[a]); }', kayit)
            s.goto(adres + hash_); s.wait_for_function('() => window.PY_CORE && window.PY_CORE.KAYIT', timeout=120000); s.wait_for_timeout(1500)
            return s
        oku = lambda s: json.loads(s.evaluate('(k) => localStorage.getItem(k)', K) or '{}')
        kaydet = lambda s: (s.evaluate('() => PY_CORE.save()'), s.wait_for_timeout(400))

        def tekrar_ayni(s, y, ad):
            gun = s.evaluate("(rv) => Object.fromEntries(Object.entries(rv).map(([k, r]) => [k, KESIT_TEKRAR.gun(new Date(r.due))]))", eski['rv'])
            for k, r in eski['rv'].items():
                z = (y.get('rv') or {}).get(k)
                if not z: sorun.append(f'{ad}: yanlış listesindeki {k} kayboldu'); return
                if z['d'] != gun[k] or z.get('n') != r.get('n'): sorun.append(f'{ad}: {k} günü ya da yanlış sayısı değişti: {r} -> {z}'); return
            yok = [k for k in eski['ex'] if k not in y['rv']]
            yerel = s.evaluate("(a) => a.filter(k => { const m = k.match(/^(.+?)#(.+)$/), l = PY_LESSONS.find(x => x.id === m[1]); const e = l && l.ex.find(x => (x.id || x._k) === m[2]); return !(e && e.t === 'local'); })", yok)
            if yerel: sorun.append(f'{ad}: çözülmüş {len(yerel)} görev tekrar sırasında değil (örnek {yerel[:2]})')
            yeni = [r['d'] for k, r in y['rv'].items() if k not in eski['rv']]
            if yeni and max(yeni.count(g) for g in set(yeni)) > 10: sorun.append(f'{ad}: çözülmüş görevler aynı güne yığıldı')

        # 1) Eski kayıt: aç, yeniden yaz, karşılaştır
        s = sayfa(kayit=ESKI['kayit']); kaydet(s); y = oku(s)
        for a, v in eski.items():
            if a not in SERBEST and y.get(a) != v: sorun.append(f'eski kayıt: {a} alanı değişti')
        tekrar_ayni(s, y, 'eski kayıt')
        # 2) Eski yedek boş cihaza (İlerlemem › Yedekten geri yükle)
        s = sayfa(); s.evaluate("() => PY_CORE.go('profile')"); s.wait_for_timeout(500)
        s.set_input_files('[data-act=prog-import]', {'name': 'y.json', 'mimeType': 'application/json', 'buffer': json.dumps(ESKI['yedek']).encode()}); s.wait_for_timeout(1000); y = oku(s)
        for a in ('done', 'ex', 'days', 'xp', 'exams', 'iv', 'name', 'pg', 'read'):
            if y.get(a) != eski[a]: sorun.append(f'eski yedek: {a} alanı değişti')
        tekrar_ayni(s, y, 'eski yedek')
        # 3) Tekrar: doğru cevap sonraki aralığa geçirir, yanlış yarına döndürür, listeden silinmez; ders çözümü ilk kez çözülünce yarına girer
        mc = s.evaluate("() => { const o = []; for (const l of PY_LESSONS) for (const e of l.ex || []) if (e.t === 'mc' && o.length < 4) o.push(l.id + '#' + (e.id || e._k)); return o; }")
        o = dict(eski, ex={mc[0]: '2026-01-01', mc[1]: '2026-01-01'}, rv={mc[0]: {'b': 0, 'd': '2026-01-01'}, mc[1]: {'b': 3, 'd': '2026-01-02'}}, pg='')
        s = sayfa(kayit={K: json.dumps(o)}, hash_='#/review'); s.wait_for_timeout(1500)
        cevap = lambda k: s.evaluate("(k) => { const m = k.match(/^(.+?)#(.+)$/), l = PY_LESSONS.find(x => x.id === m[1]); return l.ex.find(x => (x.id || x._k) === m[2]).a; }", k)
        if s.locator('[data-mc]').count() != 2: sorun.append('bugün bekleyen iki tekrar görünmüyor: ' + s.inner_text('#main')[:160])
        else:
            tik = lambda k, i: (s.locator(f'[data-mc="{k}"] .opt[data-i="{i}"]').click(), s.wait_for_timeout(400))
            tik(mc[0], cevap(mc[0])); y = oku(s)['rv']
            if y[mc[0]]['b'] != 1 or y[mc[0]]['d'] != s.evaluate('KESIT_TEKRAR.ekle(KESIT_TEKRAR.gun(), 3)'): sorun.append(f'doğru cevap 3 gün sonraya geçmedi: {y[mc[0]]}')
            tik(mc[1], (cevap(mc[1]) + 1) % 3); y = oku(s)['rv']
            if y[mc[1]]['b'] != 0 or y[mc[1]]['d'] != s.evaluate('KESIT_TEKRAR.ekle(KESIT_TEKRAR.gun(), 1)') or y[mc[1]].get('n') != 1: sorun.append(f'yanlış cevap yarına dönmedi: {y[mc[1]]}')
            s.locator(f'[data-mc="{mc[1]}"] [data-act=mc-again]').click(); tik(mc[1], cevap(mc[1]))
            if oku(s)['rv'][mc[1]]['b'] != 0: sorun.append('yanlıştan sonra aynı gün doğru yapmak aralığı uzattı')
        ders = mc[2].split('#')[0]; s.evaluate('(d) => { location.hash = "#/lesson/" + d; }', ders); s.wait_for_timeout(2000); s.locator('.steps [data-sub=alistirma]').first.click(); s.wait_for_timeout(500)
        if s.locator(f'[data-mc="{mc[2]}"]').count():
            s.locator(f'[data-mc="{mc[2]}"] .opt[data-i="{cevap(mc[2])}"]').evaluate('(b) => b.click()'); s.wait_for_timeout(500)
            if oku(s)['rv'].get(mc[2], {}).get('d') != s.evaluate('KESIT_TEKRAR.ekle(KESIT_TEKRAR.gun(), 1)'): sorun.append('ilk kez çözülen görev yarınki tekrara girmedi (yalnız yanlışlar geliyordu)')
        else: sorun.append('ders alıştırması açılmadı: ' + mc[2])
        # 4) İki sekme: birinde yapılan tekrar öbürünün eski kaydıyla geri alınmaz
        c = tarayici.new_context(service_workers='block'); a = sayfa(c, ESKI['kayit']); b = sayfa(c); k = next(iter(eski['rv']))
        a.evaluate("(k) => { PY_CORE.P.rv[k] = { b: 4, d: '2027-03-01', n: 2, s: Date.now() }; PY_CORE.save(); }", k); a.wait_for_timeout(500); kaydet(b)
        if oku(b)['rv'][k]['d'] != '2027-03-01': sorun.append('öbür sekme yapılan tekrarı geri aldı')
        # 5) Yer dolunca taslaklar bırakılır, ilerleme yazılır; hiç yazılamazsa söylenir
        s = sayfa(kayit=ESKI['kayit']); kaydet(s)
        s.evaluate("""(K) => { const koy = Storage.prototype.setItem, n = localStorage.getItem(K).length + 100; Storage.prototype.setItem = function (k, v) { if (k === K && String(v).length > n) throw new DOMException('x', 'QuotaExceededError'); return koy.call(this, k, v); };
          PY_CORE.P.pg.buyuk = 'x'.repeat(5000); PY_CORE.P.xp += 1; }""", K); kaydet(s); y = oku(s)
        if y['xp'] != eski['xp'] + 1 or y['pg'] or y['ex'] != eski['ex']: sorun.append('yer dolunca taslaklar bırakılmadı ya da ilerleme yazılmadı')
        if 'taslak' not in s.inner_text('body'): sorun.append('yer dolunca uyarı yok')
        s.evaluate("() => { Storage.prototype.setItem = function () { throw new DOMException('x', 'QuotaExceededError'); }; }"); kaydet(s)
        if 'kaydedilemedi' not in s.inner_text('body'): sorun.append('hiç yazılamayınca uyarı yok')
        # 6) Yedek hatırlatması ve kalıcı saklama
        s = sayfa(kayit=dict(ESKI['kayit'], **{'kesit.yedek.python': json.dumps({'ilk': 1700000000000})}),
                  ek="(() => { const d = navigator.storage; if (!d) return; d.persisted = () => Promise.resolve(false); d.persist = () => { window.__k = (window.__k || 0) + 1; return Promise.resolve(true); }; })()")
        if not s.locator('#kesit-yedek').count(): sorun.append('30 gündür yedek yok, hatırlatma çıkmıyor')
        else:
            if s.locator('.bkcard').count(): sorun.append('iki yedek hatırlatması birden çıkıyor')
            with s.expect_download() as inen: s.click('#kesit-yedek >> text=Yedeği indir')
            y = json.load(open(inen.value.path(), encoding='utf-8'))
            if y['app'] != 'kesit-python' or y['data']['ex'] != eski['ex']: sorun.append('hatırlatmadan indirilen yedek eksik')
            s.wait_for_timeout(600)
            if s.evaluate('window.__k') != 1: sorun.append('kalıcı saklama bir kez istenmedi')
            s.reload(); s.wait_for_timeout(2500)
            if s.locator('#kesit-yedek').count(): sorun.append('yedek alındı, hatırlatma hâlâ çıkıyor')
        s = sayfa()
        if s.locator('#kesit-yedek').count(): sorun.append('ilerlemesi olmayana hatırlatma çıkıyor')
        tarayici.close()
    srv.shutdown()
    if hatalar: sorun.append('sayfa hatası: ' + hatalar[0][:200])
    if sorun:
        print('KAYIT TESTİ: KIRMIZI\n- ' + '\n- '.join(sorun)); sys.exit(1)
    print('KAYIT TESTİ: TEMİZ (eski kayıt, yanlış listesi ve yedek eksiksiz, tekrar kuralı, dolu depo, iki sekme, yedek hatırlatması)')


if __name__ == '__main__':
    main()
