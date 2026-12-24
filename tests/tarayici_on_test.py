"""Tarayıcı ön test denetimleri (ön test 18 Aralık 2026). Çalıştırma: python3 tests/tarayici_on_test.py [klasör]
(varsayılan: depo kökü; kaynak dalında derlenmiş paket gh/kesit-python). Playwright Chromium ister; Python motoru gerekmez.
1) İki sekme: aynı tarayıcıda iki sekme açıkken bir sekmenin kaydı öbüründe çözülen alıştırmayı silmemeli. Eskiden her sekme
   kendi bellekteki kopyasını yazıyordu: son yazan kazanıyor, öbürünün ilerlemesi kayboluyordu.
2) Sıfırla: alıştırmada yazılan kod "Sıfırla" ile sorulmadan siliniyordu; artık "Geri al" ile geri gelir.
3) Tur 2 (19 Aralık 2026): xp alanı metin ya da sonsuz olan yedek "depolama dolu" diyerek bütün oturumun kaydını düşürüyordu;
   artık hiçbir şey değiştirmeden reddedilir.
4) Tur 2: MB'larca yapıştırılan taslak sonraki bütün kayıtları düşürüyordu; artık o taslak kayda yazılmaz, ilerleme yazılır.
5) 24 Aralık 2026: ders araması yalnız Dersler sayfasındaydı; Ctrl+K her sayfada arar.
6) 24 Aralık 2026: telefonda Dersler 60, Pratik 70 ekran boyuydu; bölümler kapalı gelir."""
import functools, http.server, json, os, sys, tempfile, threading
from playwright.sync_api import sync_playwright

DEPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KOK = sys.argv[1] if len(sys.argv) > 1 else (DEPO + '/gh/kesit-python' if os.path.isdir(DEPO + '/gh/kesit-python') else DEPO)
ANAHTAR = 'pythonpatika.v1'
DERS, ALISTIRMA = 'kurulum-windows', 'windows-k1'


class Sessiz(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def ta_yaz(pg, sec, kod):
    pg.evaluate("([s, v]) => { const t = document.querySelector(s); t.value = v; t.dispatchEvent(new Event('input', {bubbles: true})); }", [sec, kod])


def main():
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Sessiz, directory=KOK))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    adres = f'http://127.0.0.1:{srv.server_address[1]}/'
    hatalar, sorun = [], []
    sec = f'#ta-{DERS}_{ALISTIRMA}'
    with sync_playwright() as p:
        tarayici = p.chromium.launch()
        ctx = tarayici.new_context(service_workers='block')
        ctx.route('**/cdn.jsdelivr.net/**', lambda r: r.abort())  # motor gerekmez
        b = ctx.new_page(); b.on('pageerror', lambda e: hatalar.append(str(e)))
        b.goto(adres + f'#/lesson/{DERS}'); b.wait_for_timeout(2500)
        b.get_by_role('button', name='Alıştırmalar').first.click(); b.wait_for_selector(sec, state='attached')
        a = ctx.new_page(); a.on('pageerror', lambda e: hatalar.append(str(e)))
        a.goto(adres); a.wait_for_timeout(1500)
        a.evaluate("""(k) => { const o = JSON.parse(localStorage.getItem(k) || '{}'); o.ex = Object.assign({}, o.ex, {'iki-sekme#a': '2026-12-18'});
          o.xp = (o.xp || 0) + 15; localStorage.setItem(k, JSON.stringify(o)); }""", ANAHTAR)
        b.wait_for_timeout(500)
        ta_yaz(b, sec, 'print("iki sekme")'); b.wait_for_timeout(1500)  # taslak 600 ms sonra kaydedilir
        son = json.loads(a.evaluate('(k) => localStorage.getItem(k)', ANAHTAR) or '{}')
        if 'iki-sekme#a' not in (son.get('ex') or {}):
            sorun.append("B sekmesinin kaydı A sekmesinde çözülen alıştırmayı sildi (ex['iki-sekme#a'] yok)")
        if not any('iki sekme' in str(v) for v in (son.get('pg') or {}).values()):
            sorun.append('B sekmesinin kendi taslağı kaydedilmedi (test B tarafında kayıt tetikleyemedi)')
        if (son.get('xp') or 0) < 15:
            sorun.append(f"XP düştü: {son.get('xp')}")
        # Sekme adı: ders açıkken ders adı yazar (24 Aralık 2026; sekmede hep "Kesit Python" yazıyordu)
        ad = b.evaluate("() => (window.PY_CORE.LMAP[location.hash.split('/')[2]] || {}).title || '?'")
        if ad not in b.title():
            sorun.append(f'sekmede ders adı yok: {b.title()!r} (ders: {ad!r})')
        # Sıfırla geri alınabilir mi
        yazilan = 'print("uzun emek")'
        ta_yaz(b, sec, yazilan); b.wait_for_timeout(200)
        b.evaluate("(s) => document.querySelector(s).closest('[data-exwrap]').querySelector('[data-act=\"ex-reset\"]').click()", sec)
        b.wait_for_timeout(300)
        geri_var = b.evaluate("(s) => !!document.querySelector(s).closest('[data-exwrap]').querySelector('[data-act=\"ex-undo\"]')", sec)
        if geri_var:
            b.evaluate("(s) => document.querySelector(s).closest('[data-exwrap]').querySelector('[data-act=\"ex-undo\"]').click()", sec)
            b.wait_for_timeout(300)
        sonra = b.evaluate('(s) => document.querySelector(s).value', sec)
        if sonra != yazilan:
            sorun.append(f'Sıfırla yazılan kodu geri alınamaz biçimde sildi (Geri al düğmesi: {geri_var}, sonra: {sonra!r})')
        # 3) Bozuk yedek reddedilmeli, sonraki kayıt yazılabilmeli
        c = ctx.new_page(); c.on('pageerror', lambda e: hatalar.append(str(e)))
        c.goto(adres); c.evaluate('() => localStorage.clear()'); c.goto(adres + '#/profile'); c.reload(); c.wait_for_timeout(2000)
        for yedek in ('{"app":"kesit-python","data":{"done":{"python-nedir":"2026-12-01"},"xp":"abc"}}', '{"app":"kesit-python","data":{"done":{"python-nedir":"2026-12-01"},"xp":1e309}}'):
            f = tempfile.mktemp(suffix='.json'); open(f, 'w').write(yedek)
            c.set_input_files('input[data-act=prog-import]', f); c.wait_for_timeout(800)
        c.goto(adres + '#/lesson/kosullar'); c.wait_for_timeout(1500)
        c.click('[data-act=l-read]'); c.wait_for_timeout(600)  # "Okudum, tamam": kayıt tetikler
        kayit = json.loads(c.evaluate('(k) => localStorage.getItem(k)', ANAHTAR) or '{}')
        if (kayit.get('done') or {}).get('python-nedir'):
            sorun.append('bozuk yedek (xp metin/sonsuz) reddedilmedi')
        if not (kayit.get('read') or {}).get('kosullar'):
            sorun.append('bozuk yedekten sonra ilerleme kaydedilemiyor (oturumdaki ilerleme kaybolur)')
        # 4) Dev taslak: 6 MB yapıştırılır, sonraki kayıt yine yazılmalı
        b.goto(adres + f'#/lesson/{DERS}'); b.wait_for_timeout(1500)
        b.get_by_role('button', name='Alıştırmalar').first.click(); b.wait_for_selector(sec, state='attached')
        ta_yaz(b, sec, '# ' + 'x' * (6 * 1024 * 1024)); b.wait_for_timeout(1500)
        b.goto(adres + '#/lesson/fonksiyonlar'); b.wait_for_timeout(1500)
        b.click('[data-act=l-read]'); b.wait_for_timeout(600)
        kayit = json.loads(b.evaluate('(k) => localStorage.getItem(k)', ANAHTAR) or '{}')
        if not (kayit.get('read') or {}).get('fonksiyonlar'):
            sorun.append('dev taslaktan sonra ilerleme kaydedilemiyor')
        # 5) Her sayfadan ders araması (KPY-06): Ctrl+K kutuya gider, sonuç dersi açar; bulunamayan söylenir
        g = ctx.new_page(); g.on('pageerror', lambda e: hatalar.append(str(e)))
        g.set_viewport_size({'width': 1280, 'height': 800}); g.goto(adres + '#/home'); g.wait_for_timeout(1500)
        g.keyboard.press('Control+k')
        if g.evaluate('document.activeElement.id') != 'sideQ':
            sorun.append('Ctrl+K ana sayfada ders aramasına gitmiyor')
        else:
            g.keyboard.type('generator'); g.wait_for_timeout(300); g.locator('#sideRes button').first.click(); g.wait_for_timeout(800)
            if g.evaluate('location.hash') != '#/lesson/iteratorler-uretecler' or g.is_visible('#sideRes'):
                sorun.append(f"aramadan ders açılmadı ya da liste açık kaldı: {g.evaluate('location.hash')}")
            g.keyboard.press('Control+k'); g.keyboard.type('zzzz')
            if 'Sonuç yok' not in g.locator('#sideRes').text_content():
                sorun.append('bulunamayan aramada "Sonuç yok" yazmıyor')
        # 6) Telefonda uzun listeler (KSQ-04 türdeşi): bölümler kapalı, kaldığın bölüm açık; aramada düz liste
        g.set_viewport_size({'width': 390, 'height': 844})
        for ekran in ('lessons', 'practice'):
            g.goto(adres + '#/' + ekran); g.reload(); g.wait_for_selector('.lessons .litem', state='attached'); g.wait_for_timeout(400)
            boy, bolum, acik = g.evaluate('document.documentElement.scrollHeight / innerHeight'), g.locator('.moddet').count(), g.locator('.moddet[open]').count()
            if boy > 12 or bolum < 10 or acik != 1:
                sorun.append(f'telefonda {ekran} listesi uzun ya da bölümsüz: {boy:.0f} ekran, {bolum} bölüm, {acik} açık (beklenen: en çok 12 ekran, yalnız kaldığın bölüm açık)')
        g.keyboard.press('Control+k'); g.wait_for_timeout(300); g.keyboard.type('pandas'); g.wait_for_timeout(700)
        if g.locator('.moddet').count() or not g.locator('.lessons .litem').count():
            sorun.append('telefonda aramada sonuçlar kapalı bölümde kaldı ya da Ctrl+K arama kutusuna gitmedi')
        tarayici.close()
    srv.shutdown()
    if hatalar:
        sorun.append('sayfa hatası: ' + hatalar[0][:200])
    if sorun:
        print('TARAYICI ÖN TEST: KIRMIZI\n- ' + '\n- '.join(sorun)); sys.exit(1)
    print('TARAYICI ÖN TEST: TEMİZ (iki sekme, Sıfırla, bozuk yedek, dev taslak, Ctrl+K ders araması, telefonda liste boyu)')


if __name__ == '__main__':
    main()
