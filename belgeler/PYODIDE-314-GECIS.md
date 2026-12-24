# Pyodide 0.27.8 → 314 geçiş planı

Hazırlayan: Güncellik Radarı, 30 Kasım 2026 (madde 2). Durum: **uygulanmadı**; 24 Aralık 2026'da denendi, 10 görev geçmedi (aşağıda).

## Deneme (24 Aralık 2026, Pyodide 314.0.8, KPY-05)

Bütün içerik `tools/pyodide_verify.mjs` ile Node içinde iki motorda koştu. Yalnız 314'te düşen 10 görev, dört nedenle:

| Neden | Görevler | Ne gerekir |
|---|---|---|
| `hashlib.pbkdf2_hmac` yok. `hashlib` ve `openssl` paketleri 314'te bulunmuyor | `web-guvenlik` #6, -2, -10, -13 ve `bank#b-394` | Saf Python karşılığı ya da görevlerin değişmesi |
| `sqlite3` artık ayrı paket değil. `loadPackage(['pandas','sqlite3'])` bütünüyle düşüyor, pandas da yüklenmiyor | `proje-oto-mutabakat-1`, `proje-oto-stok-1`, `proje-rapor-ajani-1` | `pyworker.js` › `ensureData` ve `run` içinde listeden çıkarmak |
| pandas 3 saat dilimi için `tzdata` istiyor; motor bunu yalnız kodda `zoneinfo` geçerse yüklüyor | `pandas-zaman-serisi-13` | `tz_convert` / `tz_localize` görülünce de yüklemek |
| polars Parquet yazarken iş parçacığı açmaya çalışıyor | `spark-dagitik-3` | `_pp_polars_patch` kapsamını genişletmek |

Bunların önünde iki sabit değişiklik gerekti: `BaseDefaultEventLoopPolicy` 3.14'te `_BaseDefaultEventLoopPolicy` oldu; JavaScript `null` artık `None` değil `JsNull` geliyor (`raw` için `undefined` verilmeli). Arena'da `a-159` ile `a-163` arasındaki dosya (`arena_02.js`) motoru "Maximum call stack size exceeded" ile kapattı; Node yığını mı motor mu olduğu ayrıştırılmadı. Tarayıcıda (module worker, service worker, kurum paketi) hiç denenmedi.

## Neden

- Pyodide 0.x numaralamayı bıraktı. 314.0 Haziran 2026'da çıktı, son yama 314.0.3. Python 3.14 ve Emscripten 5 ile geliyor. Paket seti pandas 3, NumPy 2.4 ve matplotlib 3.10 içeriyor (stlite 314.0.3 geçiş notu).
- Site bugün Pyodide 0.27.8 (Python 3.12, pandas 2.2) kullanıyor. Öğrencinin kendi bilgisayarında pandas 3.1 çalışıyor; `pandas-3` dersi bu farkı anlatıyor.
- 22.11.2026 denetimi (NASIL.md): içerik CPython 3.13 + pandas 3.0.5 ve Windows + Python 3.14 + pandas 3.1.1 ile geçti. Yani **içerik hazır**. Asıl iş motor tarafında.

## Kırılan noktalar

| Konu | 0.27.8 | 314 | Etkilenen dosya |
|---|---|---|---|
| Worker türü | Klasik worker, `importScripts` | Yalnız module worker (`type: "module"`), `import` | `kaynak/pyworker.js`, işçiyi başlatan `kaynak/engine.js` |
| Motor dosyası | `pyodide.asm.js` | `pyodide.asm.mjs` | `pyworker.js`, `kaynak/gh/static/sw.js` önbellek listesi |
| Önbellek anahtarı | `kesit-python-motor-0.27.8` | yeni anahtar (ör. `kesit-python-motor-314.0.3`) | `sw.js`, `engine.js` (`cached`), `pyworker.js` birlikte |
| CDN yolu | `cdn.jsdelivr.net/pyodide/v0.27.8/full/` | `.../v314.0.3/full/` | `pyworker.js`, araçlar |
| Node araçları | `npm i pyodide@0.27.8` | `pyodide@314.0.3`, ESM | `tools/pyodide_verify.mjs`, `tools/pyodide_examples.mjs`, `package.json` |
| PRELUDE yamaları | polars, hashlib, asyncio, thread geçici çözümleri | Her biri yeniden denenmeli; bazıları gereksizleşebilir | `pyworker.js` PRELUDE |
| `pypaket/` tekerlekleri | py3-none-any | Saf Python olanlar çalışır; sürümleri gözden geçir | `pypaket/LISANSLAR.md` |
| Tarayıcı desteği | Klasik worker her yerde | Module worker: Firefox 114 ve öncesi açılmaz | Bilinen sınırlar sayfası |

## Adımlar

1. **Paket listesini doğrula.** 314.0.3 `pyodide-lock.json` içinde pandas, scikit-learn, statsmodels, polars, duckdb, pyarrow, scipy, matplotlib ve seaborn sürümlerine bak. Eksik paket varsa o dersin alıştırmalarını "Kendi bilgisayarında" türüne çevirme listesine al.
2. **Dal aç:** `kaynak` üzerinde `pyodide-314`. `npm i pyodide@314.0.3`.
3. **İşçiyi modüle çevir.** `new Worker("pyworker.js", { type: "module" })`; `importScripts` yerine `import { loadPyodide } from ".../pyodide.mjs"`. Durdurma (işçiyi sonlandırıp yenisini başlatma) mantığı değişmez.
4. **Service worker.** Motor önbelleğinin adını ve dosya listesini (`.mjs`) güncelle. Eski `kesit-python-motor-0.27.8` önbelleği `activate` sırasında silinsin; yoksa öğrencinin diskinde iki motor kalır (~30 MB).
5. **Araçlar.** `pyodide_verify.mjs` ve `pyodide_examples.mjs` ESM içe aktarmaya geçer. `YEREL` / `yerelGerek` tanımı aynı kalır.
6. **Tam doğrulama** (NASIL.md › Doğrulama). Tümü FAIL=0 olmalı:
   - `tools/verify.py` (CPython) ve `tools/examples.py`
   - `tools/pyodide_verify.mjs` ve `tools/pyodide_examples.mjs` **dosya dosya**, 3.240 alıştırmanın hepsi
   - `tools/uitest.py` ve `UI_KOK=gh/kesit-python python3 tools/uitest.py`
   - Pyodide ile CPython çıktı karşılaştırması (`OUTJSON` + `cpy_outs.py`): fark 0
7. **İçerik düzeltmeleri.** Dersler "tarayıcıda pandas 2.2" diyen yerleri günceller (`c_ileri.js` › Sürüm uyumu notu, `pandas-3` dersi › Uzmanlaş, NASIL.md). `pandas-3` dersindeki `pd.col` / `select` örnekleri o zaman `<pre class="py">` (çalıştırılabilir) yapılabilir.
8. **Gerçek cihaz denemesi.** Android Chrome, masaüstü Chrome, Firefox ve Safari'de ilk açılış (motor inişi), çevrimdışı açılış, Durdur düğmesi, uzun süren görevde süre sınırı.
9. **Yayın.** `kaynak` PR'ı → `tools/ghpack.py` → `main` PR'ı. Sürüm notuna "ilk açılışta motor yeniden iner (~30 MB)" yaz.

## Risk ve geri dönüş

- En büyük risk PRELUDE geçici çözümleri: polars `scan_*` ve thread ertelemesi davranış değiştirebilir. Bunlar için önce ilgili dersleri (`polars-duckdb`, `eszamanlilik`, `async`) tek başına doğrula.
- Geri dönüş: `main`'i önceki commit'e döndürmek yeter. Service worker eski motor önbelleğini sildiyse öğrenci motoru bir kez daha indirir; veri (ilerleme) etkilenmez.

## Tahmini efor

L: motor değişikliği 1 gün; tam doğrulama zinciri makineye göre 4–8 saat; düzeltmeler doğrulama sonucuna bağlı.
