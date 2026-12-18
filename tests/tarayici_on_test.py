"""Tarayıcı ön test denetimleri (ön test 18 Aralık 2026). Çalıştırma: python3 tests/tarayici_on_test.py [klasör]
(varsayılan: depo kökü; kaynak dalında derlenmiş paket gh/kesit-python). Playwright Chromium ister; Python motoru gerekmez.
1) İki sekme: aynı tarayıcıda iki sekme açıkken bir sekmenin kaydı öbüründe çözülen alıştırmayı silmemeli. Eskiden her sekme
   kendi bellekteki kopyasını yazıyordu: son yazan kazanıyor, öbürünün ilerlemesi kayboluyordu.
2) Sıfırla: alıştırmada yazılan kod "Sıfırla" ile sorulmadan siliniyordu; artık "Geri al" ile geri gelir."""
import functools, http.server, json, os, sys, threading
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
        tarayici.close()
    srv.shutdown()
    if hatalar:
        sorun.append('sayfa hatası: ' + hatalar[0][:200])
    if sorun:
        print('TARAYICI ÖN TEST: KIRMIZI\n- ' + '\n- '.join(sorun)); sys.exit(1)
    print('TARAYICI ÖN TEST: TEMİZ (iki sekmede ilerleme korunuyor, Sıfırla geri alınabiliyor)')


if __name__ == '__main__':
    main()
