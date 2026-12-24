# Kesit Python — Kesit Python

Sıfırdan ileri seviyeye, tarayıcıda **gerçek Python** çalıştırarak Türkçe Python öğrenme uygulaması. Kurulum gerektirmez: Python, [Pyodide](https://pyodide.org) (WebAssembly'e derlenmiş CPython 3.12) ile sayfanın içinde çalışır; pandas, numpy, scikit-learn, polars, DuckDB, statsmodels gibi paketler ihtiyaç anında yüklenir.

[Kesit SQL](https://github.com/ysfdurak/kesit-sql) ve [Kesit Power BI](https://github.com/ysfdurak/kesit-powerbi) ile aynı kurgusal şirket verilerini kullanır; [Kesit İstatistik](https://github.com/ysfdurak/kesit-istatistik) aynı verilerle istatistik vakaları içerir.

## İçerik

| Bölüm | Kapsam |
|---|---|
| Dersler | 159 ders, 3.288 otomatik testli alıştırma (Temel / Orta / İleri) |
| Öğrenme yolları | 11 rol: Python Temelleri, Veri Analisti, Veri Bilimci, Veri Mühendisi, Backend, Makine Öğrenmesi, Web, Yapay Zekâ ile Python, Otomasyon, BT İş Analisti (isteğe bağlı), Sertifika ve Mülakat |
| Yapay Zekâ | LLM API, istem mühendisliği, embedding ve vektör arama, RAG, ajanlar, üretimde ajan, MCP, karar odaklı mimari, LLM değerlendirme, yerel modeller, YZ bitirme projesi + ML dersleri |
| Pratik | 562 seviyeli görev (140'ı gerçek veri setleriyle) |
| Kodlama Arenası | 250 HackerRank tarzı problem: stdin/stdout, gizli testler, puan ve rütbe, süreli yarışma |
| Sınavlar | 18 sınav: seviye testi, seviye bitirme, kodlama, PCEP/PCAP tarzı deneme (resmî değil), 10 yol sınavı |
| Bitirme projeleri | 18 otomatik denetlenen proje dersi; yeni: iade kararı ve raporlama ajanı, aylık mutabakat, fatura ayıklama, stok uyarısı, API'den günlük rapor, onaylı satın alma; Veri Analisti için Kanat gecikme analizi, Veri Mühendisi için web olayları ETL, BT İş Analisti için kupon mutabakatı; role göre portföy önerileri |
| Mülakat | 292 yalnız Python mülakat sorusu, role göre; model cevap, takip soruları, kart modu ve 45 dk simülasyon |
| Sık hatalar | 160 katalog kaydı + derslerdeki hata örnekleri (hatalı kod → gerçek çıktı → doğru kod → kural) |
| Veri setleri | 8 set, 78 tablo: Anadolu Market, Ilgaz Bank, Pusula İK, Lezzet Kurye, Kanat Havayolları, Pedal İzmir, Kesit BI modeli, kirli veri |

Dersler ve alıştırmalar veri setlerine `import veri` ile erişir:

```python
import veri
df = veri.oku("anadolu_market", "orders")          # pandas DataFrame
con = veri.baglan("lezzet_kurye")                  # bellek içi SQLite
```

## Çalıştırma

Derlenmiş site deponun kökündedir (GitHub Pages: *Settings → Pages → Branch: main, / (root)*). Yerelde:

```bash
python3 -m http.server 8000
# http://localhost:8000
```

İlerleme tarayıcıda saklanır; Profil'den JSON yedeği alınıp geri yüklenebilir.

## Klasör yapısı

```
index.html, *.js              derlenmiş site (tools/build.py üretir; elle düzenleme, kaynak/ altında değiştir)
data/                         CSV veri setleri + manifest.json (site ve araçlar ortak kullanır)
kaynak/
  index.html, app.js, app2.js arayüz (görünümler, arena, mülakat, sık hatalar, veri setleri, yapay zekâ)
  engine.js                   Pyodide motoru: uyumluluk katmanı (asyncio, thread, polars), test çalıştırıcı
  levels.js, paths.js         seviyeler, ders sırası, patikalar, müfredat
  c_*.js, bank.js, exams.js   çekirdek dersler, pratik bankası, sınavlar
  v2/                         ek dersler (n*, t*, o*, i*), ders uzantıları (e*, x*), pratik görevleri (b*)
  v3/                         arena (a*), mülakat (m*), sık hatalar (h*), veri seti görevleri (d*), patika sınavları (s1)
tools/                        derleme ve doğrulama araçları; tools/pylib/veri.py
belgeler/                     içerik şemaları ve uzman denetim raporu
```

## Uçtan uca vaka: depo toplama süresi
Dört Kesit uygulaması tek bir iş sorusunda birleşir: Anadolu Market Gebze deposunda raf düzeni değişti; toplama süresi kısaldı mı, kısaldıysa yaymaya yeter mi? SQL → Python → Power BI → İstatistik. Her adım öncekinin beklenen çıktısıyla başlar ve sonrakini açar; ilerleme tarayıcıda `kesit.vaka.depo` anahtarında ortaktır.

- Bu uygulamadaki adım: [/python/vaka/depo/](https://kesit.ysfdurak.com/python/vaka/depo/). 2. adım: SQL çıktısını pandas ile denetle (temizlik, vardiya karışımı, vardiya içi fark). Sayfa uygulamanın Python motorunu (`pyworker.js`) kullanır; çözüm `tests/vaka_depo.py` ile CI'da CPython + pandas ile denetlenir.
- Veri ve sayfa üreteci: [ysfdurak.github.io › vaka/depo-kaynak](https://github.com/ysfdurak/ysfdurak.github.io/tree/main/vaka/depo-kaynak). Sayfayı elle düzenleme; üreteçte değiştirip dört depoya yeniden yaz.

- `vaka/depo/` kökte durur ve `tools/build.py` tarafından üretilmez; `main`'e olduğu gibi kopyalanır.

## Derleme ve doğrulama

```bash
python3 tools/build.py                 # kaynak/ parçalarını birleştirir → kök (site)
python3 tools/verify.py [dosyalar]     # her alıştırmayı CPython'da çalıştırır (çözüm geçmeli, başlangıç kodu kalmalı)
python3 tools/sinir.py                 # sınır hatası olan kod (>= yerine >) testleri geçmemeli
python3 tools/examples.py <dosyalar>   # ders gövdesindeki örnek kodları çalıştırır
npm install                            # pyodide
node tools/pyodide_verify.mjs <dosya>  # aynı denetimi gerçek tarayıcı motoruyla yapar
node tools/pyodide_examples.mjs <dosya>
python3 tools/uitest.py                # Playwright ile tüm görünümleri açar
node tools/gen_exams.mjs > kaynak/v3/s1/sinav_roller.js   # patika sınavlarını doğrulanmış alıştırmalardan derler
```

`pyodide_verify.mjs` pandas gibi paketleri Pyodide CDN'inden indirir; ağ yoksa tam Pyodide sürümünü ([0.27.8](https://github.com/pyodide/pyodide/releases/tag/0.27.8)) indirip `.whl` dosyalarını `node_modules/pyodide/` içine kopyalayın.

Yayımlanan içeriğin tamamı iki ortamda doğrulanmıştır: yerel CPython ve tarayıcıdaki Pyodide.

## Kurumda kurulum

Tarayıcıda çalışır; kurum ağındaki herhangi bir web sunucusuna (IIS, nginx) kopyalanması yeter, sunucu programı ya da
veritabanı gerekmez. Kurum paketinde kullanım ölçümü yoktur. Adımlar ve BT için "veri nerede, dışarıya ne gider"
tablosu: [KURULUM.md](KURULUM.md) · paketler: [Sürümler](https://github.com/ysfdurak/kesit-python/releases).
Kurumunuzda kullanıyorsanız haber verirseniz sevinirim: iletisim@ysfdurak.com

**Organisation install:** runs in the browser; copy the release package to any internal web server. See
[KURULUM.md](KURULUM.md) (English summary at the end).
