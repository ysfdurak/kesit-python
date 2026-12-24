# NASIL — derleme, doğrulama ve yayın

Bu dal (`kaynak`), `main`'deki her şeye ek olarak içeriği üretmekte kullanılan geçici betikleri (`uretec/`) ve içerik yazdırma talimatlarını (`belgeler/ajan-talimatlari/`) içerir.

## Klasörler

| Yol | Ne |
|---|---|
| `kaynak/` | Düzenlenecek kaynak: `index.html`, `app.js`, `app2.js`, `engine.js` (sayfa tarafı), `pyworker.js` (Python motoru, Web Worker), `sync.js`, `levels.js` (ders sırası `PY_ORDER`, modül, seviye ve başlık düzeltmeleri, isteğe bağlı dersler, ön koşul), `paths.js` (öğrenme yolları, portföy önerileri, müfredat), `bilinen-sinirlar.js` (Veri setleri sayfasındaki notlar), `ex_anahtar.js` (kimliksiz alıştırmaların eski ilerleme anahtarları, `tools/exkey.py` üretir), `c_*.js` (çekirdek dersler), `bank.js`, `exams.js`, `v2/` (ek dersler, uzantılar, pratik), `v3/` (arena, mülakat, sık hatalar, veri görevleri, yol sınavları) |
| kök (`index.html`, `*.js`) | Derlenmiş site; elle düzenleme, `tools/build.py` üretir |
| `data/` | 8 veri seti, CSV + `manifest.json` (site ve araçlar ortak kullanır) |
| `tools/` | Derleme ve doğrulama araçları (yollar depoya göreli) |
| `tools/pylib/veri.py` | `import veri` modülü (`PP_VERI` ortam değişkeni veri klasörünü gösterir) |
| `uretec/` | İçerik üreteçleri ve yardımcı betikler (aşağıya bakın) |
| `belgeler/` | `SCHEMA.md`, `SCHEMA3.md` (içerik şemaları), `AUDIT.md` (rol uzmanı denetimi), `ajan-talimatlari/` |

## Gereksinimler

- Python 3.13; doğrulama için: `pip install -r tools/gereksinim.txt` (alıştırmaların kullandığı paketler, CI ile aynı sürümler)
- Node.js 18+ (`node --check` ve Pyodide araçları için)
- `npm install` → `pyodide@0.27.8`
- Arayüz testi için: `pip install playwright && playwright install chromium`

## Derleme

```bash
python3 tools/build.py
```

`kaynak/v2/*/*.js` ve `kaynak/v3/*/*.js` parçalarını türüne göre (`PY_LESSONS`, `PY_EXT`, `PY_BANK`, `PY_EXAMS`, `PY_ARENA`, `PY_INTERVIEW`, `PY_MISTAKES`) birleştirir, her paketi `node --check` ile denetler ve köke yazar: `c_*.js`, `n_temel/orta/ileri.js` (yeni dersler), `x_*.js` (uzantılar), `bank.js`, `exams.js`, `arena.js`, `interview.js`, `mistakes.js`, `index.html`.
Yeni bir dersi siteye almak için ders id'sini `kaynak/levels.js` içindeki `PY_ORDER`'a ve ilgili öğrenme yoluna (`kaynak/paths.js`) ekleyin.

Yol sınavları derlenmiş dersler üzerinden üretilir (önce derle, sonra üret, sonra tekrar derle). Kavram soruları betiğin içinde elle yazılıdır; kod soruları ders kodunun değiştirilmiş hâlidir:

```bash
python3 tools/build.py
python3 tools/gen_exams.py
python3 tools/build.py
```

Yeni alıştırma türleri: `t: 'local'` (kendi bilgisayarında görevi: `steps`, `file`, `fname`, `cmd`, `expect`), `t: 'order', plain: true` (kod olmayan adım sıralama). `erken: true` etiketi: henüz görülmemiş yapı kullanan görev; "Erken meydan okuma" olarak görünür, dersi bitirmek için gerekmez. Testlerde `__source__` yorumsuz kaynaktır, `__kod__` yorum ve metin içleri ayıklanmış koddur; yasak yapı denetimlerinde `__kod__` kullan. `__cikti__` öğrencinin ekrana yazdığı her şeydir: "yazdır" diyen görevde yazılış serbestse `expect` yerine onunla sına (`print(toplam)` da `print("Toplam:", toplam)` da doğrudur).

**Hazır import (24 Aralık 2026, KPY-02):** Test, hazır koddaki import'un adını kullanabilir. Öğrenci o satırı silip başka yoldan çözerse eksik ad test başlamadan tamamlanır (`kaynak/pyworker.js` › `_pp_hazir_import`; `tools/verify.py` aynı bölümü okur). Öğrenci adı kodunda kullanıp import etmediyse tamamlanmaz, `NameError` alır. Sayfa hazır kodu `E.run({ start })` ile gönderir. Denetim: `python3 tests/hazir_import.py` (CI), bütün görevler için `TAM=1`.

## Doğrulama

Hepsi FAIL=0 / hata=0 vermelidir. Testler geçici bir klasörde çalışır; büyük dosya listelerinde makineyi zorlamamak için `VW` (iş parçacığı, varsayılan 8) ve `VT` (zaman aşımı çarpanı, varsayılan 1 → 60 sn) kullanın.

```bash
# 1) CPython: her alıştırmanın çözümü testleri geçmeli, başlangıç kodu geçmemeli; predict/order çıktıları, arena (örnek + gizli + gen testleri), mülakat kod çıktıları, sık hata kayıtları
#    Dosya verilmezse içeriğin tamamı; PARCA=1/4 dörtte biri. CI (icerik-denetimi.yml) kaynak dalına gelen her içerik değişikliğinde dört parçayı koşar.
VW=2 VT=4 python3 tools/verify.py

# 1b) Sınır denetimi (KPY-01): çözümde >= yerine > gibi kaydırılmış kod testleri geçmemeli, ters yazılmış doğru kod geçmeli (CI, iki parça)
#     "YENİ AÇIK" çıkarsa: metin sınırı açıkça söylüyorsa göreve tam sınır değeriyle assert ekle; söylemiyorsa --yaz ile listeye al
python3 tools/sinir.py            # açık listesi: tools/sinir_acik.json

# 2) Ders gövdelerindeki <pre class="py"> örnekleri (ders başına ortak ad alanında, sırayla)
python3 tools/examples.py c_temel.js c_orta.js c_ileri.js n_temel.js n_orta.js n_ileri.js x_1.js x_2.js

# 3) Aynı denetimler GERÇEK tarayıcı motoruyla (Pyodide 0.27.8, Node içinde) — dosya dosya çalıştırın (tek süreçte çok paket belleği doldurur)
node --max-old-space-size=4000 tools/pyodide_verify.mjs kaynak/v2/n1/sql-analitik.js
node --max-old-space-size=4000 tools/pyodide_examples.mjs kaynak/v2/n1/sql-analitik.js
#    ONLY='regex' yalnız eşleşen öğeleri, TRACE=1 her öğeyi yazdırır, START=n n. öğeden başlar, NOPKG=1 üçüncü taraf paket isteyenleri atlar

# 4) Arayüz: tüm dersleri, görünümleri, pratik görevlerini ve sınavları headless Chromium'da açar
python3 tools/uitest.py        # "UI testi: TEMİZ" beklenir

# 5) Vurgulayıcı özellik testi: tüm kodda un(hl(x)) === x
node tools/hltest.js

# 6) Temel seviyede öğretilmemiş yapı ölçümü: "ihlal 0" beklenir
python3 tools/olcum_temel.py
```

Pyodide paketleri (pandas, scikit-learn, polars…) varsayılan olarak `cdn.jsdelivr.net/pyodide/v0.27.8/full/` adresinden iner. Ağ kısıtlıysa tam sürümü indirip tekerlekleri yerel pakete kopyalayın:

```bash
curl -L -o pyodide.tar.bz2 https://github.com/pyodide/pyodide/releases/download/0.27.8/pyodide-0.27.8.tar.bz2
mkdir pyfull && tar -xjf pyodide.tar.bz2 -C pyfull --wildcards 'pyodide/*.whl' 'pyodide/*.zip'
cp -n pyfull/pyodide/*.whl pyfull/pyodide/*.zip node_modules/pyodide/
```

### Gerçek Python ve Windows'la karşılaştırma (Kasım 2026)

Site Pyodide'da (Python 3.12, pandas 2.2) çalışır; öğrenci kodunu kendi bilgisayarında güncel Python'la çalıştırır. İki ortamı karşılaştırmak için:

```bash
# Ders örneklerinin çıktıları: Pyodide ve CPython
OUTJSON=/tmp/pyo.json node --max-old-space-size=4000 tools/pyodide_examples.mjs kaynak/c_*.js kaynak/v2/*/*.js
python3 tools/cpy_outs.py /tmp/cpy.json kaynak/c_*.js kaynak/v2/*/*.js

# Node olmayan makine (ör. Windows) için içeriği önceden dök, sonra orada çalıştır
DUMPITEMS=items_verify.json python3 tools/verify.py kaynak/c_*.js kaynak/bank.js kaynak/exams.js kaynak/v2/*/*.js kaynak/v3/*/*.js
ITEMS=items_verify.json python tools/verify.py -q

# "Bilgisayarında dene" (t: 'local') görevlerini gerçekten çalıştır: dosyaları yazar, paketleri kurar, sunucuları başlatır
python3 tools/local_run.py local_tasks.json sonuc.json --kur
```

`local_run.py` çok satırlı komutları `&&` ile birleştirir (Windows'ta cmd.exe yalnız ilk satırı çalıştırır), dış hesap ya da grafik arayüz isteyen görevleri `ATLA` listesinde atlar.

Windows'ta görülen farklar ve kurallar:
- Metin modunda `\n` diske `\r\n` yazılır. Bayt sayısı ya da özet ölçen testlerde dosyayı `write_bytes` veya `"wb"` ile yaz.
- Windows yolları ters eğik çizgilidir ve `Path` sıralaması büyük/küçük harfe duyarsızdır. Çıktıda yol gösterirken `as_posix()`, sıralarken `key=lambda p: p.name` kullan.
- `open()` kodlama verilmezse Türkçe Windows'ta cp1254 kullanır; her zaman `encoding="utf-8"` yaz.
- PowerShell 5.1: `&&` yok, `where` ve `curl` takma addır (`where.exe`, `curl.exe` kullan), `echo ... > dosya` UTF-16 yazar, çıkış kodu `$LASTEXITCODE`'dur.
- Python 3.14'te sınıfın tip açıklamaları `cls.__dict__` içinde durmaz; `inspect.get_annotations(cls)` kullan.

Dosya başına toplu çalıştırma betikleri: `uretec/vf/chain.sh cp|pyo <dosyalar>` (verify veya pyodide_verify, her dosya ayrı süreç, log klasörüne yazar) ve `uretec/vf/exchain.sh <dosyalar>` (pyodide_examples). Bu iki betik eski ortamın mutlak yollarını kullanır; çalıştırmadan önce içindeki `V=` ve `cd` yollarını düzeltin.


**pandas 3 durumu (22.11.2026):** Tarayıcı motoru Pyodide 0.27.8 (pandas 2.2) olarak kalıyor. Aynı içerik CPython 3.13 + pandas 3.0.5 ile `tools/verify.py` (PASS=4866, FAIL=0) ve `tools/examples.py` (1.224 örnek, yalnız bilerek hata veren 1 örnek) ile; Windows'ta Python 3.14 + pandas 3.1.1 ile de denendi ve geçti. Yani alıştırmaların beklenen çıktıları iki pandas sürümünde de aynı; motor yükseltmesi (Pyodide 314.x, pandas 3.0) zorunlu değil. Yükseltilirse önce bu iki komut ve `pyodide_verify.mjs` tüm dosyalarla çalıştırılmalı.

**Windows kendi bilgisayarında görevleri (37 görev):** 22.11.2026'da Windows 11 + PowerShell 5.1 + Python 3.14 ile 23 görev geçti, 14'ü dış servis/hesap gerektirdiği için atlandı (Docker, Redis, Spark, bulut hesapları, grafik pencere vb.), fark yok. PowerShell yoklaması: `&&` geçersiz, `where` sessiz (`where.exe` gerekir), `curl` = `Invoke-WebRequest`, `echo > dosya` UTF-16 yazar, `$?` False ve `$LASTEXITCODE` 3, cmd'de `echo ".venv/"` tırnakları da yazar, `git init` varsayılan dalı `master`.

## Terim parantezi ve süre

`kaynak/app.js` içindeki `termify`, `PY_TERMS` terimlerine ilk geçişte İngilizce karşılık ekler. Yalnız kök + izinli ad eki eşleşir. Çok anlamlı sözcükler (istem, getirme, kapanış) listeye girmez, derste elle yazılır. `tools/metinval.js` her otomatik biçimi `tools/gloss_onayli.json` ile karşılaştırır; yeni biçim çıkınca bağlamı okunup eklenir. `GLOSS_ONLY=1 node tools/metinval.js` yalnız bu denetimi yapar.

Süre: `sureDk`, `dkAralik`, `saatAralik`: okuma (600 karakter/dk, en az 3 dk) + kod görevi başına 2-3 dk + çoktan seçmeli, tahmin ve sıralama başına 0,5-1 dk. Üç uygulamada aynı formül; ölçülmüş değildir.

## Pilot özeti ve çevrimdışı
`P.pilot` (`pythonpatika.v1` içinde): `tests` en fazla 20 seviye testi, ilk test silinmez; `aktifDk` sayfa görünür ve son 60 saniyede etkileşim varken dakika sayacı (bir dakikayı doldurmayan oturum sayılmaz); `dersBaslangic`, `dersBitis`. Yedek, içe aktarma ve sıfırlama bu alanla çalışır. Profil'deki "Özeti kopyala" `uygulama, surum, tests, aktifDk, tamamlananDers, cozulenAlistirma, sonDers, enCokTakilinan` verir; ağ isteği yoktur. `surum`: `kaynak/app.js` içindeki `APP_SURUM`, elle güncellenir.

Service worker (`kaynak/gh/static/sw.js`) jsDelivr'daki sürümlü Pyodide dosyalarını ayrı önbellekte (`kesit-python-motor-0.27.8`) tutar: motor ve kullanılan paketler bir kez inince internetsiz çalışır. Pyodide sürümü değişirse `sw.js`, `engine.js` (`cached`) ve `pyworker.js` birlikte güncellenir.

## pypaket: yerel Python paketleri
Pyodide'ın kendi paketlerinde olmayanlar `pypaket/` klasöründen gerekince iner: openpyxl, XlsxWriter, pypdf, python-docx, reportlab, seaborn, plotly. Sürüm, boyut ve lisans `pypaket/LISANSLAR.md` içinde. Tanım `kaynak/pyworker.js` içindeki `YEREL` ve `yerelGerek` (kod metninden bulur); `tools/pyodide_verify.mjs` ve `pyodide_examples.mjs` aynı tanımı okur, `tools/ghpack.py` klasörü pakete kopyalar. Service worker açılışta indirmez, inince sürüm değişse de silinmeyen motor önbelleğinde tutar. CPython doğrulaması için `pip install openpyxl xlsxwriter pypdf python-docx reportlab seaborn plotly sqlalchemy`.

## Yayın

`python3 tools/ghpack.py` Pages paketini `gh/kesit-python/` altında üretir. Yayın için gereken yapılandırma, lisanslar, görseller ve yerel yazı tipleri `kaynak/gh/` içinde sürümlenir; kökte üretilen `/gh/` çıktısı git dışında tutulur. Mevcut `main` dalına paket uygulanırken `ders/` ve `sitemap.xml` gibi önceki kalıcı yayın sayfaları korunur.

**Ders gövdeleri modül modül (Kasım 2026):** `ghpack.py`, `tools/govde.cjs`'i çalıştırır. Bu betik `app.js`'in açılış hazırlığını (uzantı birleştirme, alıştırma aşaması ve ilerleme anahtarı, terim ve bağlantı) derlemede bir kez yapar ve paketi böler:
- `dersler.js` (~250 KB): bütün derslerin hafif kaydı (gövdesiz; alıştırmalar yalnız `t`, `stage`, `id`, `_k`, `erken`), `PY_HAZIR = true`. `c_*`, `n_*`, `x_*`, `ex_anahtar.js` pakette yüklenmez.
- `govde/<modül>.js` (29 dosya, ortalama ~350 KB): ders açılınca ya da tekrar ekranında gerekince `app.js` › `govdeYukle` indirir; boştayken son dersin ve sıradakinin modülü önceden iner.
- Açılış: 12,1 MB / 3,5 MB gzip → 2,1 MB / 0,6 MB gzip. Kaynak sürümünde (`index.html` kökte) her şey eskisi gibi açılışta yüklüdür; `PY_HAZIR` yoktur.
- Denetim: iki sürümde 156 dersin alıştırma anahtarları, sırası ve gövde uzunlukları birebir aynı (Playwright karşılaştırması); `UI_KOK=gh/kesit-python python3 tools/uitest.py` → TEMİZ.
- **Dikkat:** `app.js`'in hazırlık satırları (`const LEVELS` → `termify` satırı ve `sureDk`) `govde.cjs` tarafından metin olarak okunur. Bu bölümü değiştirirsen `node tools/govde.cjs /tmp/x` ile dene; satırlar bulunamazsa betik durur.
- **Statik ders sayfaları:** aynı betik `tools/statik.cjs` ile `ders/<id>/` sayfalarını, ders dizinini ve `sitemap.xml`'i her derlemede üretir (biçim Kesit SQL'in `araclar/statik.js`'iyle aynı). Daha önce elle çalıştırıldığı için 11 ders sayfası eksikti.

- **GitHub Pages:** Settings → Pages → Branch `main`, `/ (root)`.
- **claude.ai artifact:** kökteki `index.html` sayfa, diğer kök `*.js` dosyaları, `data/**` (CSV + manifest) ve `pypaket/**` ek dosya olarak yayımlanır (yaklaşık 110 dosya, 43 MB). `pypaket/` atlanırsa Excel, Word, PDF, seaborn ve plotly görevleri "Bu paket inemedi" der; `.whl` dosyalarının artifact olarak yayımlanması denenmedi. Yayından önce U+FFFD karakteri olmadığını denetleyin: `grep -c $'\xef\xbf\xbd' *.js index.html`.

## Bilinen tarayıcı (Pyodide) farkları — `kaynak/pyworker.js` PRELUDE'unda çözüldü

- Motor Web Worker'da çalışır (`pyworker.js`): sayfa donmaz, Durdur ve süre sınırı işçiyi sonlandırıp yenisini başlatır. input() girdileri önceden verilir; matplotlib şekilleri Agg ile PNG olarak sayfaya gelir.
- asyncio JSPI'siz döngüyle; thread'ler ertelenmiş çalıştırılır (`start` sıraya koyar; `join`, boş `Queue.get`, `Queue.join` veya program sonu çalıştırır); `ThreadPoolExecutor`/`ProcessPoolExecutor` eşzamanlı.
- polars: `scan_csv`/`scan_parquet`/`read_parquet`/`write_parquet` yok veya çöküyor → `_pp_polars_patch()` eager okuma + `.lazy()` ve pyarrow ile sağlar; `to_arrow`/`to_pandas` taşma paniğinde Python listeleri üzerinden aktarır; pyarrow sonradan yüklenince `_pp_fix_lazy()` polars bayraklarını günceller.
- `hashlib.pbkdf2_hmac` için `hashlib` paketi yüklenir ve önbellekteki `hashlib/hmac/secrets` modülleri atılır.
- SQLite 3.39 `ROUND` ve pandas/scikit-learn/statsmodels sürüm farkları: testler eşitlik ve yuvarlamada toleranslı yazılmalı.

## `uretec/` — içerik üreteçleri

İçerik alt ajanlarla, her ders/dosya için bir Python üretici betikle yazıldı; betik testlerdeki beklenen değerleri gerçek veriden hesaplayıp `.js` dosyasını üretir. Bir dosyayı düzeltmek için JS'i elle değil, üreticisini düzenleyip yeniden çalıştırmak en güvenlisidir. Betikler eski çalışma ortamının mutlak yollarını (`/home/claude/py/...`, `/tmp/claude-0/.../scratchpad/...`) içerir; çalıştırmadan önce bu yolları depodaki karşılıklarına (`kaynak/...`, `uretec/...`) çevirin.

| Klasör / dosya | Ürettiği |
|---|---|
| `n1/` | `kaynak/v2/n1`: sql-analitik, eda-kesifsel, is-metrikleri, veri-mulakat |
| `gen/` (`L1–L4.py`, `build.py`, `vwrap.py`) | `v2/n2` (özellik müh., MLOps, zaman serisi, derin öğrenme), `v2/n5` (`l1–l4.py`, `emit.py`), `v2/n7` ve `v3/d2` veri görevleri (`pusula.py`, `lezzet.py`, `kanat.py`, `pedal.py`) |
| `n3gen/`, `n4gen/`, `n8gen/` | `v2/n3`, `v2/n4`, `v2/n8` (RAG, yerel modeller, YZ bitirme projesi) |
| `x1/` (`c_*.py`, `seqv.py`), `x2gen/` (`slow.py`), `src/` + `gen.py` | Ders uzantıları `v2/x1`, `v2/x2`, `v2/x3` |
| `arena_a1/`, `a2gen/`, `a3gen/`, `a4gen/` | Python Arena `v3/a1–a4` |
| `m1gen/`, `m2gen/`, `m3gen/`, `m4/` | Mülakat soruları `v3/m1–m4` |
| `h1gen/` | Sık hatalar `v3/h1` |
| `p3/` | `kaynak/v2/p3` (ajan-uretimde, mcp-protokolu, karar-mimarisi, iade ve rapor ajanı, otomasyon-isletim, beş otomasyon projesi), `kaynak/v3/m5/mulakat_m5_02.js`, `kaynak/v2/b3/bank_ileri_ajan.js`. Her ders ayrı betik (`python3 uretec/p3/ajan.py`). `ortak.py` üretirken her görevde çözümü, başlangıcı ve listedeki yanlış çözümleri çalıştırır; sorun varsa ekrana yazar. `P3_YANLIS=<klasör>` yanlış çözüm listelerini tarayıcı denemesi için dışa yazar, `P3_Y=<klasör>` yerel betikleri çıkarır. |
| `p1/` | `kaynak/v2/p1` (proje-etl, proje-analist, proje-mutabakat), `kaynak/v3/m5` ve `kaynak/v2/b3/bank_ileri_etl.js`. Depo içi yollarla çalışır (`python3 uretec/p1/proje_etl.py`); beklenen sayılar her çalıştırmada gerçek veriden hesaplanır, `pcap-ortak.js` elle yazılıdır |
| `py315/` | `kaynak/v2/o1/python-315.js` (Python 3.15 okuma dersi). Depo içi yollarla çalışır: `python3 uretec/py315/python_315.py` |
| `e1`–`e7`, `t1gen`, `gen_t4`, `i1agent`, `i2gen`, `o3`, `o5b`, `b`, `b3`, kökteki `l_*.py`, `g_*.py`, `*_N.py` | Önceki sürümlerin dersleri, uzantıları ve pratik bankası parçaları |
| `vf/` | Doğrulama zincirleri (`chain.sh`, `exchain.sh`), `pyrun.mjs` (bir .py dosyasını veri ile Pyodide'de çalıştırır), `showex.js` (bir alıştırmanın çözüm/testini yazdırır) |
| `dom.py`, `shots.py`, `ut2.py`, `ut3.py` | Playwright ile ekran görüntüsü ve etkileşim denetimleri |
| `eski-parcalar/` | İlk sürümün ders parçaları (`frag`, `frag2`) ve kullanılmayan `c_temel1.js` |

Mülakat bankası temizliği `kaynak/v3/mz/mulakat_temizlik.js` içindedir: davranışsal sorular ve Python'a dayanmayan sorular derleme sırasında listeden çıkarılır (dosya adı `mz`, diğer `m*` klasörlerinden sonra yüklensin diye).

## Ortak veri setleri
`data/` altındaki Ilgaz Bank, Kanat Havayolları, Lezzet Kurye, Pusula İK ve Pedal İzmir CSV'leri Kesit SQL üreteçlerinden gelir (Kesit SQL `NASIL.md` → Ortak veri setleri). Python'da elle düzenlenmez: Power BI `scratchpad/ds/csv` dosyasının BOM'suz kopyasıdır. Kopyalamadan sonra `data/manifest.json` içinde `rows` ve `bytes` güncellenir; `name` alanları (`Anadolu Market (Power BI modeli)`, `Kirli veri` kaynağı dahil) elle verilmiştir, korunur. Kanat ve Pedal'a `hv_repositioning` ve `bk_rebalancing` eklendi; `web_events` de Kesit SQL'den gelir (`ds/csv/db`). Beklenen değerler `kaynak/` içindeki testlerde sabit yazılıdır: veri değişince `tools/verify.py` hangi görevlerin değiştiğini gösterir; `uretec/` betikleri eskimiş olabilir, doğrudan `kaynak/` düzenlenir.

## Uçtan uca depo vakası (vaka/depo/)
`vaka/depo/` dört uygulamalı vakanın 2. adımıdır; `tools/build.py` üretmez, kökte durur ve `main`'e olduğu gibi kopyalanır. Sayfa `pyworker.js` motorunu kullanır. Üreteç `ysfdurak.github.io` deposunda `vaka/depo-kaynak/`. Denetim `python tests/vaka_depo.py` (CPython + pandas, CI).

## Kurulum derslerine kod görevleri (Kasım 2026)
`kaynak/v3/k1/kurulum_kod.js`: 8 kurulum ve araç dersine tarayıcıda çalışan 15 kod görevi (sürüm metni, pathlib ile Windows/macOS yolları, PATH, `pip freeze`, VS Code `settings.json`, `.ipynb` JSON, `git status --porcelain`, `.gitignore` kalıpları, argparse). CPython ve Pyodide'da PASS=15.

