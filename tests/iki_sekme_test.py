"""İki sekmede değişme zamanı (ileri hoyrat bulguları, 1 Ocak 2027). Çalıştırma: python3 tests/iki_sekme_test.py (Playwright Chromium ister)
Bir sekmede yazılan kod ile seçilen tema, seviye, hedef ve ad, öbür sekmede yalnız bir ayar değişince eski hâline dönmez; silinen taslak geri
gelmez; damgasız eski kayıt okunur; yedek yüklenirken de yenisi kazanır; açık duran iki sekme birbirini sürekli yeniden yazdırmaz."""
import functools, http.server, json, os, sys, threading
from playwright.sync_api import sync_playwright

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
K = 'pythonpatika.v1'
SAY = "(() => { const k = Storage.prototype.setItem; window.__n = 0; Storage.prototype.setItem = function (a, v) { if (a === 'pythonpatika.v1') window.__n++; return k.call(this, a, v); }; })()"


class Sessiz(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main():
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Sessiz, directory=KOK))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    U = f'http://127.0.0.1:{srv.server_address[1]}/'
    sorun, hatalar = [], []

    def bekle(ad, cikan, beklenen):
        if cikan != beklenen: sorun.append(f'{ad}: beklenen {beklenen!r}, çıkan {cikan!r}')

    with sync_playwright() as p:
        t = p.chromium.launch()

        def ortam():
            c = t.new_context(service_workers='block'); c.set_default_timeout(90000); c.add_init_script(SAY); return c

        def ac(c, hedef, sec):
            s = c.new_page(); s.on('pageerror', lambda e: hatalar.append(str(e))); s.goto(U + hedef); s.wait_for_selector(sec, state='attached'); s.wait_for_timeout(600); return s
        oku = lambda s: json.loads(s.evaluate('k => localStorage.getItem(k)', K) or '{}')
        yaz = lambda s, v: (s.fill('#ta-play', v), s.wait_for_timeout(1100))
        sec = lambda s, q, v: (s.select_option(q, v), s.wait_for_timeout(700))

        c = ortam(); a = ac(c, '#/play', '#ta-play'); yaz(a, 'print("ESKI")')
        b = ac(c, '#/profile', 'select[data-theme]'); d = ac(c, '#/profile', 'select[data-theme]')
        sec(d, 'select[data-theme]', 'dark'); bekle('öbür sekmenin görünen teması', b.evaluate("document.documentElement.getAttribute('data-theme')"), 'dark')
        yaz(a, 'print("YENI uzun kod")'); sec(b, 'select[data-level]', 'orta')
        y = oku(a); bekle('kod, tema ve seviye', (y['pg'].get('__play'), y['theme'], y['level']), ('print("YENI uzun kod")', 'dark', 'orta'))
        a.reload(); a.wait_for_selector('#ta-play'); a.wait_for_timeout(500); bekle('yenilenen sekmedeki kod', a.input_value('#ta-play'), 'print("YENI uzun kod")')
        # Değer boşa dönünce de yenisi kazanır; ad
        d.fill('[data-name]', 'Deneme'); d.locator('[data-name]').blur(); d.wait_for_timeout(500); sec(d, 'select[data-theme]', ''); yaz(a, 'print("SON")'); y = oku(a)
        bekle('ad ve otomatik temaya dönüş', (y['name'], y['theme'], y['pg']['__play']), ('Deneme', '', 'print("SON")'))
        # Silinen alıştırma taslağı öbür sekmeden geri gelmez; yalnız öbüründe olan taslak korunur
        d.evaluate("() => { PY_CORE.P.pg['x#1'] = 'gecici'; PY_CORE.P.drafts.ar1 = 'arena'; PY_CORE.save(); }"); d.wait_for_timeout(600)
        d.evaluate("() => { delete PY_CORE.P.pg['x#1']; PY_CORE.save(); }"); d.wait_for_timeout(600); yaz(a, 'print("SON 2")'); y = oku(d)
        bekle('silinen ve duran taslak', ('x#1' in y['pg'], y['drafts'].get('ar1')), (False, 'arena'))
        # Açık sekmeler birbirini sürekli yazdırmaz
        once = [s.evaluate('__n') for s in (a, b, d)]; a.wait_for_timeout(3000); sonra = [s.evaluate('__n') for s in (a, b, d)]
        if sum(sonra) - sum(once) > 1: sorun.append(f'hiçbir şey yapılmazken sekmeler sürekli kaydediyor: {once} -> {sonra}')
        c.close()
        # Eski kayıt (damgasız) ve eski önbellekli sekmenin yazdığı kayıt
        c = ortam(); a = c.new_page(); a.goto(U + 'favicon.svg')
        a.evaluate("k => localStorage.setItem(k, JSON.stringify({ done: {}, ex: {}, xp: 0, days: {}, pg: { __play: 'print(7)' }, drafts: {}, theme: 'dark', level: 'orta' }))", K)
        a.goto(U + '#/play'); a.wait_for_selector('#ta-play'); a.wait_for_timeout(500)
        bekle('damgasız eski kayıt', (a.input_value('#ta-play'), a.evaluate("document.documentElement.getAttribute('data-theme')")), ('print(7)', 'dark'))
        c.close()
        # Yedek: eski yedek yenisini ezmez, yedekteki daha yeni kod ve ayar alınır, yedekte olmayan silinmez, damgasız yedek yalnız eksik olanı ekler
        al = lambda s: s.evaluate("() => JSON.parse(JSON.stringify(PY_CORE.P))")
        def yukle(s, v):
            s.evaluate("() => { location.hash = '#/profile'; }"); s.wait_for_selector('[data-act="prog-import"]', state='attached')
            s.set_input_files('[data-act="prog-import"]', {'name': 'y.json', 'mimeType': 'application/json', 'buffer': json.dumps({'app': 'kesit-python', 'v': 1, 'data': v}).encode()}); s.wait_for_timeout(700)
        kod = lambda s: (oku(s)['pg'].get('__play'), oku(s)['theme'], oku(s)['level'])
        m = ac(ortam(), '#/play', '#ta-play'); yaz(m, 'print("ilk")'); m.evaluate("() => { PY_CORE.P.theme = 'dark'; PY_CORE.P.level = 'temel'; PY_CORE.save(); }"); m.wait_for_timeout(400); eski = al(m)
        o2 = ac(ortam(), '#/profile', '[data-act="prog-import"]'); yukle(o2, eski); bekle('boş cihaza yedek', kod(o2), ('print("ilk")', 'dark', 'temel'))
        yaz(m, 'print("sonraki")'); m.evaluate("() => { PY_CORE.P.theme = 'light'; PY_CORE.P.level = 'orta'; PY_CORE.P.pg['x#1'] = 'yalniz burada'; PY_CORE.save(); }"); m.wait_for_timeout(400); yeni = al(m); son = ('print("sonraki")', 'light', 'orta')
        yukle(m, eski); bekle('eski yedek yenisini ezmez', kod(m), son)
        yukle(o2, yeni); bekle('yedekteki daha yenisi alınır', kod(o2), son)
        silik = json.loads(json.dumps(yeni)); silik['pg'].pop('x#1'); silik['damga']['p:x#1'] = -(abs(yeni['damga']['p:x#1']) + 9); yukle(m, silik); bekle('yedekte silinmiş taslak cihazdan silinmez', oku(m)['pg'].get('x#1'), 'yalniz burada')
        yukle(m, dict({k: v for k, v in eski.items() if k != 'damga'}, pg={'__play': 'print("zamansiz")', 'y#1': 'eksikti'})); bekle('damgasız yedek', kod(m) + (oku(m)['pg'].get('y#1'),), son + ('eksikti',))
        t.close()
    srv.shutdown()
    if hatalar: sorun.append('sayfa hatası: ' + hatalar[0][:200])
    if sorun:
        print('İKİ SEKME TESTİ: KIRMIZI\n- ' + '\n- '.join(sorun)); sys.exit(1)
    print('İKİ SEKME TESTİ: TEMİZ (kod, tema, seviye, ad, silinen taslak, eski kayıt, boşta yazma yok)')


if __name__ == '__main__':
    main()
