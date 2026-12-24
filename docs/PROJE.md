# Kesit Python · Proje rehberi

Yaşayan belge: kod değişince aynı PR'da güncellenir. Amaç, kodu yazmamış olsan da projeyi açıp anlatabilmen ve kararlarını savunabilmen. Komutların tam listesi `NASIL.md` içindedir. Bilmediğin sözcük için 14. bölümdeki sözlüğe bak. Doğrulanmamış bilgi **[doğrulanacak]** diye işaretlidir.

**Nasıl okunur:** 15 dakikan varsa 1, 2 ve 11. bölüm. Bir saatin varsa buna 3, 5 ve 6'yı ekle. Kalanı iş çıktıkça.

## 1. Bir bakışta

| | |
|---|---|
| **Ne** | Tarayıcıda gerçek Python ile Türkçe Python eğitimi: ders, otomatik testli alıştırma, pratik, Python Arena, mülakat, sınav, öğrenme yolları |
| **Kimin için** | İlk satırını yazacak olandan veri analisti, otomasyon, web, makine öğrenmesi ve yapay zekâ uygulaması yazana |
| **Canlı adres** | https://kesit.ysfdurak.com/python/ |
| **Depo** | `ysfdurak/kesit-python`; `kaynak` dalı = düzenlenen kaynak + araçlar + belgeler, `main` dalı = yayınlanan paket |
| **Sayılar** (24 Aralık 2026, dosyalardan sayıldı) | 159 ders, 3.288 ders içi alıştırma (1.975 kod, 627 çoktan seçmeli, 480 çıktı tahmini, 169 sıralama, 37 kendi bilgisayarında), 562 pratik, 250 Arena problemi, 292 mülakat sorusu, 160 sık hata, 18 sınav |
| **Sunucu** | Uygulama sunucusu yok. Python, Pyodide 0.27.8 ile kullanıcının tarayıcısında çalışır |
| **İlerleme** | Tarayıcının kendi deposunda (`localStorage`, `pythonpatika.v1`); hesap yok |
| **Lisans** | Kod, ders içeriği ve veri: PolyForm Shield 1.0.0 |

## 2. Sorun ve kararlar

**Sorun.** Python öğrenmek isteyen kişi ilk gün dil değil kurulum öğrenir: sürüm, PATH, paket hatası. Kurum bilgisayarında kurulum izni de olmayabilir. Kodu çalıştırmadan metnine bakan alıştırmalar ise farklı yazılmış doğru kodu reddeder.

| Karar | Neden | Bedeli |
|---|---|---|
| **Gerçek Python, sahte değil** | Öğrenci gördüğü hatayı işyerinde de görecek | Motor ve paketler ilk çalıştırmada iner; ilk seferde bekletir |
| **Testle denetle** | Testler sonucu ölçer, yazılışı değil | Her göreve test yazılır; testin kendisi de hatalı olabilir (6. bölüm, akış 2) |
| **Kod ayrı iş parçacığında** | Sonsuz döngü sayfayı dondurmaz, Durdur düğmesi çalışır | `input()` girdileri önceden verilir; o anda soru sorulamaz |
| **Çalışmayanı söyle** | FastAPI, Spark, bulut tarayıcıda çalışmaz; görev "Benzetim" ya da "Kendi bilgisayarında" etiketi taşır | Etiketli görevlerde sonuç otomatik ölçülmez ya da taklide dayanır |
| **Beklenen değer veriden hesaplanır** | Elle yazılan sayı veri değişince yanlış olur | İçerik üreteç betiklerinden geçer (`uretec/`), eski betiklerin yolları güncellenmeli |
| **Açılışta yalnız ders listesi iner** (Kasım 2026) | Bütün dersler 12 MB idi | Ders açılınca kısa bir "Ders yükleniyor" anı |
| **Motorun kurumda paketle gelmesi** (22 Aralık 2026) | Kapalı ağda motor dışarıdan inemiyor, ders çalışmıyordu | Kurum paketi büyür |

## 3. Mimari ve veri akışı

```mermaid
flowchart LR
  K[kaynak/ v2, v3<br/>ders, uzantı, banka parçaları] -->|tools/build.py| D[kökteki c_*, n_*, x_*, bank.js]
  D -->|tools/ghpack.py| G[gh/kesit-python<br/>yayın paketi]
  D -->|tools/govde.cjs| DZ[dersler.js<br/>hafif liste]
  D -->|tools/govde.cjs| GV[govde/ 29 dosya<br/>ders metni + görevler]
  G --> M[main dalı → Cloudflare]
  A[app.js<br/>arayüz] -->|ders açılınca| GV
  A --> E[engine.js<br/>süre sınırı, Durdur]
  E -->|mesaj| W[pyworker.js<br/>Pyodide, Web Worker]
  A --> L[(localStorage<br/>ilerleme)]
```

**Benzetme:** Sayfa ofis, Web Worker üretim hattı. Ofis iş emri gönderir, hat çalışır, sonuç fişle döner. Hat takılırsa ofis çalışmaya devam eder; takılan hattı kapatıp yenisini açar.

**Bir cevabın yolculuğu:**

```
Öğrenci kodu yazar → Kontrol et
  mountCodeEx                      app.js: kod + testler + hazır kod gönderilir
    E.run({ code, tests, start })  engine.js: 60 saniyelik sayaç
      worker: paketler iner        pyworker.js: import satırlarından bulunur
      _pp_run                      öğrencinin kodu çalışır
      _pp_hazir_import             testin andığı eksik import tamamlanır
      testler çalışır              aynı ad alanında
  Hata yoksa ve beklenen çıktı tutuyorsa: "Tüm testler geçti"
```

## 4. Veri modeli

**Ders kaydı:** `id`, seviye (`lv`), modül (`mod`), başlık, gövde (HTML) ve alıştırma listesi (`ex`).

**Alıştırma türleri:**

| `t` | Ne yapılır | Nasıl denetlenir |
|---|---|---|
| `code` | Kod yazılır | `tests` çalışır; `expect` varsa ekran çıktısı birebir karşılaştırılır |
| `predict` | Çıktı tahmin edilir | Kod gerçekten çalıştırılır, doğru şık çıktıyla aynı olmalı |
| `order` | Satırlar sıralanır | Sıralanmış kod çalışır |
| `mc` | Şık seçilir | Doğru şıkkın numarası |
| `local` | Kendi bilgisayarında yapılır | Öğrenci işaretler |

Kod görevinin alanları: `start` (editörde hazır gelen kod), `sol` (örnek çözüm), `tests`, `stdin` (önceden verilen girdiler), `needs` (paketler), `hints`, `why`. Testler öğrencinin kodundan sonra, aynı ad alanında çalışır. Üç özel ad görürler: `__source__` (yorumsuz kod), `__kod__` (metin içleri de ayıklanmış kod) ve `__cikti__` (ekrana yazılan her şey).

**Veri setleri:** `data/` altında 8 set, CSV olarak. Banka, İK, teslimat, havayolu ve bisiklet Kesit SQL'dekiyle satır satır aynıdır; burada elle değiştirilmez.

**İlerleme anahtarı:** Çözülen görev, kimliğiyle (`ilk-program-2` gibi) kaydedilir. Kimlik değişirse öğrencinin kaydı boşa düşer; bu yüzden var olan kimliğe dokunulmaz.

**İlerlemeyi kim yazıyor?** `kaynak/kesit-kayit.js`. Bu dosya beş Kesit'te aynıdır, kaynağı ysfdurak.com deposunda `sablonlar/kesit-cekirdek/`. Beş mağazanın aynı kasayı kullanması gibi: kasa bir yerde onarılır, hepsinde düzelir. Kopyayı elle değiştirirsen `tests/kesit-cekirdek.cjs` durdurur. Tarayıcının yeri dolarsa önce yarım taslaklar kayıttan çıkar, ilerleme yazılır ve ekranda söylenir. 30 gündür yedek almayan kişiye sayfanın üstünde şerit çıkar.

**Tekrar (24 Aralık 2026):** Çözülen her ders ve pratik görevi 1, 3, 7, 16 ve 35 gün sonra yeniden gelir (`kaynak/kesit-tekrar.js`). Yanlış yapılan ertesi güne döner.

- **Yanlış yol:** yalnız yanlış yapılanı sormak. Python öyleydi; ilk seferde doğru çözülen görev bir daha hiç gelmiyor, yanlış da üç doğrudan sonra siliniyordu. Oysa üç hafta sonra unutulan şey çoğu zaman bir kez doğru yapılmış olandır. Depo sayımı gibi: yalnız eksik çıkan rafı değil, her rafı aralıklı sayarsın.
- **Eski kayıt:** `{due, iv, n, ok}` biçimindeki yanlış listesi açılışta yeni biçime çevrilir. Gelecek gün ve yanlış sayısı aynı kalır. Daha önce çözülmüş görevler günde 10'ar dağıtılır.
- **Girmeyenler:** Sınav sorusu yalnız yanlış yapılınca girer. "Kendi bilgisayarında yap" görevi denetlenemediği için girmez.
- **Çözülmüş kod görevi boş açılır:** Eski çözüm ekranda dursaydı tekrar değil kopya olurdu. Derste yazdığın çözüm yerinde kalır.

## 5. Teknoloji seçimleri

| Seçim | Neden | Elenen ve nedeni |
|---|---|---|
| **Pyodide** (CPython'ın WebAssembly derlemesi) | Gerçek Python; pandas ve scikit-learn çalışır | Skulpt, Brython: hafif ama bilimsel paket yok. Sunucuda çalıştırmak: başkasının kodunu çalıştırmak güvenlik ve maliyet işi |
| **Web Worker** | Sayfa donmaz, takılan kod sonlandırılabilir | Aynı parçacıkta çalıştırmak: sonsuz döngüde sekme ölür |
| **Motoru jsDelivr'dan indirmek** | Büyük dosyalar depoda durmaz, sürüm sabit | Her şeyi depoya koymak: depo şişer. Kurum paketinde yine de koyuyoruz (`tools/motor-paketle.py`) |
| **Modül başına ders dosyası** | 29 dosya, ortalama 350 KB; ders açınca biri iner | Seviye başına 3 dosya: biri yaklaşık 6 MB. Ders başına 159 dosya: çok küçük istek |
| **Hazırlığı derlemede yapmak** | Gövde sonradan geldiği için tarayıcı bütün dersleri göremez | Tarayıcıda her modülde yeniden hazırlık: ilerleme anahtarı liste çizilirken gerekli |
| **Pyodide 0.27.8'de kalmak** | Alıştırmaların çıktıları pandas 2.2 ve 3 sürümünde aynı çıktı (22 Kasım 2026 denetimi); yükseltmek zorunlu değil | Yeni sürüm: önce bütün denetimin yeniden koşması gerekir |
| **localStorage** | Hesap ve sunucu gerekmez | Hesaplı ilerleme: KVKK, parola, sunucu |

## 6. Kod turu

### Akış 1: Kod çalıştırmak ve durdurmak

**Neden var:** Öğrenci `while True:` yazar. Bu olağan bir hatadır, sayfayı götürmemeli.

`kaynak/engine.js`:

```js
const LIMIT_MS = 60000;
function armTimer(ms) { clearTimeout(S.timer); S.timer = setTimeout(() => halt('sure'), ms); }
```

- `run()` işi Worker'a yollar ama sayacı hemen başlatmaz.
- Worker paketleri indirip kodu gerçekten başlatınca `started` mesajı yollar; sayaç o an kurulur. Yoksa yavaş internette paket indirmek 60 saniyeden yer, kod haksız yere kesilirdi.
- `halt()` Worker'ı sonlandırır, o ana kadarki çıktıyı gösterir ve yeni bir Worker hazırlar.

### Akış 2: Hazır import'u değiştiren doğru çözüm

**Neden var:** `paketleme-dagitim` dersinin 16. alıştırmasında hazır kodda `from pathlib import Path` duruyor. Testler de `Path` adını kullanıyor. Öğrenci dosya işini `os.path` ile çözüp o satırı silince kodu doğru çalışıyor, ama test `name 'Path' is not defined` diye düşüyordu. Öğrenci hatayı kendi kodunda arıyordu. Testi hazır koddaki import'un adını anan 409 görev var.

**İçeride ne oluyor:** Testlerden hemen önce `kaynak/pyworker.js` › `_pp_hazir_import` çalışır:

```python
for a in n.names:
    ad = (a.asname or a.name).split(".")[0]
    if a.name == "*" or ad in ns or ad not in istenen or ad in kullanilan: continue
```

Hazır koddaki her import için üç soru sorar:

1. `ad in ns`: ad zaten var mı? Varsa dokunma; öğrencinin kendi tanımı ezilmez.
2. `ad not in istenen`: testler bu adı anmıyor mu? O zaman gerekmez.
3. `ad in kullanilan`: öğrenci bu adı kodunda kullanıyor mu? Kullanıyor ama import etmemişse bu gerçek bir hatadır, `NameError` almalı.

**Yanlış / doğru:** Hazır koddaki bütün import'ları koşulsuz eklemek uygun değildi: `Path`'i import etmeyi unutan öğrencinin kodu geçerdi. Üçüncü soru bunu önler.

**Tek yerde kural:** `tools/verify.py` (gerçek Python denetimi) bu bölümü `pyworker.js` dosyasından okuyup kullanır. Kopyalasaydık iki sürüm zamanla ayrışırdı.

### Akış 3: "Yazdır" diyen görev

Üç başlangıç görevi "yazdır" diyordu ama test yalnız değişkene bakıyordu; `print` yazmayan da geçiyordu. İlk öneri beklenen çıktıyı (`expect`) eklemekti. Uygun değildi: `print(toplam)` yazan da `print("Toplam:", toplam)` yazan da haklı, birebir karşılaştırma birini reddederdi. Bunun yerine teste ekran çıktısı verildi:

```python
assert "1750" in __cikti__.replace(".", "").replace(",", ""), "toplam değerini print ile ekrana yazdır"
```

Sayı ekranda geçiyorsa yazılış serbesttir.

### Akış 3b: Sınır hatası (24 Aralık 2026)

Görev "500 ve üzeri" derken `> 500` yazan kod bütün testleri geçiyordu, çünkü testlerin hiçbiri tam 500'ü denemiyordu. Depoda "en az 10 koli" kuralını yalnız 3 ve 50 koliyle denemek gibi: tam 10 gelince ne olacağını bilmezsin.

`tools/sinir.py` bunu makineye buldurur: her çözümde `>=` işaretini `>` yapar ve testleri koşar. Geçiyorsa testte delik vardır. Bulunan deliklerden metni sınırı **açıkça** söyleyen 186 göreve sınır değeriyle bir test yazıldı:

```python
assert stok_dus({"U-9": {"ad": "Su", "stok": 6}}, ...) == [], "Sınır: stok tam 5 ise listeye girmez ('5'in altına düşen')"
```

**Neden kalanlar açık?** 1.473 kaydırmanın 986'sı yakalanıyor; listede 463 kayıt duruyor (aynı karşılaştırma birden çok yerde geçince tek kayıttır). 235'i öğrencinin yazmadığı hazır kodda. 228'inde ya metin sınırı söylemiyor ya sonuç değişmiyor (ör. en büyüğü ararken `>` da `>=` de aynı değeri verir) ya da sınır gerçek veride hiç oluşmuyor. Metnin söylemediği sınırı sınamak doğru cevabı reddetmek olurdu. Liste `tools/sinir_acik.json` içinde; listede olmayan yeni bir delik CI'yı kırmızı yapar.

### Akış 4: Ders açılınca ne iner?

`app.js` açılışta yalnız `dersler.js`'i (yaklaşık 260 KB) okur. Ders açılınca `govdeYukle` o modülün dosyasını ister, ekran bir an "Ders yükleniyor…" der, sonra yeniden çizilir. Boş kalınca son dersin ve sıradakinin modülü önceden iner.

### Öteki dosyalar

| Dosya | İşi |
|---|---|
| `kaynak/app.js` | Ekranlar, alıştırma, ilerleme, gezinme |
| `kaynak/app2.js` | Arena, mülakat, sık hatalar, veri setleri |
| `kaynak/levels.js`, `paths.js` | Ders sırası, ön koşullar, 11 öğrenme yolu |
| `kaynak/c_*.js`, `v2/`, `v3/` | İçerik |
| `pypaket/` | Pyodide'da olmayan paketler (openpyxl, python-docx, plotly gibi) |
| `tools/verify.py` | Bütün çözümleri gerçek Python'da çalıştırır |
| `tools/pyodide_verify.mjs` | Aynı denetimi tarayıcıdaki motorla yapar |

## 7. "Şunu değiştirmek istersem"

| İstek | Sıra |
|---|---|
| Alıştırma metni ya da testi | `kaynak/` altındaki dosya → `python3 tools/verify.py <dosya>` → `python3 tools/build.py`. Kökteki `c_*.js` elle düzenlenmez |
| Yeni ders | `kaynak/v2/<grup>/` → `levels.js` › `PY_ORDER` → `paths.js` → derle |
| Yeni kütüphane | Pyodide'da varsa göreve `needs`; yoksa `pypaket/` ve `pyworker.js` › `YEREL` |
| Süre sınırı | `engine.js` › `LIMIT_MS` |
| Yayın paketi | `python3 tools/ghpack.py` → `gh/kesit-python/` içeriği `main` dalına |
| Pyodide sürümü | `pyworker.js`, `engine.js` (`cached`), `sw.js`, `tools/motor-paketle.py` birlikte; önce bütün denetim |
| `app.js` açılış satırları | `govde.cjs` bu satırları metin olarak okur; ardından `node tools/govde.cjs /tmp/x` |

## 8. Yayın

1. `kaynak/` değişir, `build.py` köke derler, PR `kaynak` dalına girer.
2. `ghpack.py` yayın paketini üretir. İçerik özetinden service worker sürümünü ve sayfa içi betiklerin CSP özetini kendisi yazar.
3. Paket ikinci bir PR ile `main` dalına alınır. `main`'e özgü dosyalar (`tests/`, `tools/`, `wrangler.jsonc`, `_headers`, `KURULUM.md`) korunur, `release-manifest.json` özetleri yenilenir.
4. `main` birleşince Cloudflare `kesit.ysfdurak.com/python/` altında yayınlar.

## 9. Testler

| Test | Neyi korur | Nerede koşar |
|---|---|---|
| `tests/hazir_import.py` | Hazır import'u değiştiren doğru çözüm geçer, import'suz kullanım düşer; "yazdır" diyen görev yazdırmadan geçmez | `kaynak` CI |
| `tests/soru-denetimi.cjs` | Konuyu bilmeyen biri şıkların biçiminden cevabı bulamaz | `kaynak` CI |
| `tests/vaka_depo.py` | Depo vakasının çözümü | İki dalda da |
| `tests/tarayici_on_test.py` | İki sekme, geri alma, bozuk yedek (gerçek tarayıcı) | İki dalda da |
| `tests/kayit_test.py` | Önceki yayının dolu kaydı (2.028 alıştırma, 155 yanlış) ve yedeği eksiksiz açılır, tekrar kuralı, dolu depo, iki sekme, yedek hatırlatması | İki dalda da |
| `tests/kesit-cekirdek.cjs` | Ortak kayıt ve tekrar dosyaları kaynakla aynı | İki dalda da |
| `tests/motor_paketi.py` | Kurum paketi internet kesikken çalışır | `main` CI |
| `tests/ekran/` | Ekranlar telefonda ve bilgisayarda; taşma, sayı eşitliği, dil | İki dalda da |
| `tools/verify.py` | Bütün çözümler geçer, hazır kod tek başına geçmez | CI, dört paralel iş (`icerik-denetimi.yml`, kaynak dalı) |
| `tools/sinir.py` | İşareti kaydırılmış yanlış kod yakalanır, ters yazılmış doğru kod geçer | CI, iki paralel iş |
| `tools/pyodide_verify.mjs` | Bütün arena tarayıcı motorunda (Pyodide) | CI, `icerik-denetimi.yml` › `motor`; öteki içerik elle |

> **Şöyle daha iyi olur:** CI tarayıcı motorunda (Pyodide) yalnız arenayı denetler; ders ve pratik görevleri orada elle koşuluyor (`tools/pyodide_verify.mjs`).

### Ölçülmüş sayılar

| Ne | Sonuç | Kaynak |
|---|---|---|
| Açılışta inen dosya | 12,1 MB → 2,1 MB (gzip 3,5 → 0,6 MB) | `NASIL.md`, Kasım 2026 |
| Gerçek Python denetimi, bütün içerik | 4.866 geçti, 0 kaldı | `NASIL.md`, 22 Kasım 2026 |
| Aynı çözüm, hazır import'un adı olmadan (24 Aralık 2026) | 376 görev denendi: 24'ü bu makinede kurulu olmayan paketleri (sqlalchemy, duckdb, polars, plotly) istediği için sınanamadı, kalanı geçti | `TAM=1 python3 tests/hazir_import.py` |
| Bütün içerik (ders, pratik, sınav, arena, mülakat, sık hata) | 4.914 öğe | CI `icerik-denetimi.yml`, 24 Aralık 2026 |
| Sınır kaydırmaları | 1.473'ün 986'sı yakalanıyor (önce 733) | `tools/sinir.py` |
| Konuyu bilmeyen çözücü | %28 (şans %25) | `DURUM.md`, 23 Aralık 2026 |
| Telefonda mobil veriyle ilk açılış | Ölçülmedi | **[doğrulanacak]** |

## 10. Sorun giderme ve sınırlar

| Belirti | Olası neden | Ne yapmalı |
|---|---|---|
| "Python motoru indirilemedi" | Ağ jsDelivr'ı engelliyor | Kurumda motorlu paketi kur (`KURULUM.md`) |
| "Test başarısız (NameError)" ve ad öğrencinin kodunda yok | Test, hazır koddan gelmeyen bir adı anıyor | Teste kendi import'unu ekle |
| Ders "yükleniyor"da kalıyor | `govde/` dosyası gelmedi | Dosya yayında mı, CSP izin veriyor mu |
| Sayfa hiç açılmıyor | CSP özeti eski | Paketi elle düzeltme; `ghpack.py` çalıştır |
| Yerelde geçen test tarayıcıda düşüyor | Sürüm farkı (yuvarlama, SQLite 3.39) | `pyodide_verify.mjs`; testi toleranslı yaz |
| Durdur'a basınca değişkenler kayboldu | Beklenen davranış, motor yeniden başlar | Hücreleri baştan çalıştır |

**Bilinen sınırlar**

- Gerçek iş parçacığı, süreç ve doğrudan ağ bağlantısı yok.
- `input()` girdileri önceden verilir.
- Çevrimdışıyken yalnız daha önce açılmış modüller çalışır.
- Sınır değeri denetlenmez: "500 ve üstü" diyen görevde `> 500` yazan kimi kodlar testleri geçiyor (denetim bulgusu KPY-01, ayrı iş).

**Ya şöyle olsaydı?** *Bin kişi aynı anda gelirse:* kod herkesin kendi bilgisayarında çalışır, bizde yük artmaz. *jsDelivr kapanırsa:* önbelleği olan devam eder, yeni gelen motoru indiremez; kurum paketi etkilenmez. *Hesap eklenseydi:* sunucu, parola, KVKK ve yedek işi gelirdi.

## 11. Mülakat soruları

1. **Python tarayıcıda nasıl çalışıyor?** CPython WebAssembly'ye derlenmiş (Pyodide). Ayrı bir iş parçacığında çalışıyor, sayfayla mesajlaşıyor.
2. **Sonsuz döngü yazarsam?** 60 saniyede ya da Durdur'a basınca iş parçacığı sonlandırılıyor, yenisi açılıyor. O ana kadarki çıktı ekranda kalıyor.
3. **Cevabı nasıl denetliyorsun?** Öğrencinin kodundan sonra testler aynı ortamda çalışıyor. Yazılışa değil sonuca bakıyorlar.
4. **Doğru çözümü reddettiğin oldu mu?** Oldu. Test, hazır koddaki import'un adını kullanıyordu; o satırı değiştiren öğrenci anlamsız bir hata alıyordu. Eksik adı test başlamadan tamamlıyoruz, ama öğrencinin gerçekten unuttuğu import hâlâ hata.
5. **Açılışı nasıl küçülttün?** Ders metinlerini modül dosyalarına böldük. Açılışta yalnız ders listesi iniyor: gzip ile 3,5 MB'tan 0,6 MB'a.
6. **Bölünce ilerleme bozulmadı mı?** Hazırlık adımları derlemede bir kez yapılıyor. İki sürümde bütün alıştırma anahtarları karşılaştırıldı, birebir aynı çıktı.
7. **Kodu yapay zekâ yazdıysa sen ne yaptın?** Ürün kararlarını ve kapsamı ben belirledim; kod ve içerik Claude ile geliştirildi. README'de açıkça yazıyor.
8. **En zayıf yeri?** Tam denetim elle koşuyor ve test yazarken sınır değerini unutmak kolay. İlk düzelteceğim bu ikisi.

## 12. Kendini test et

<details><summary>`PY_HAZIR` nedir?</summary>Yayın paketindeki ders listesinin derlemede hazırlandığını söyler. Tarayıcı aynı hazırlığı ikinci kez yapmaz; yoksa terim açıklamaları iki kez eklenirdi.</details>

<details><summary>Süre sayacı neden kod gönderilince değil, Worker "başladım" deyince kuruluyor?</summary>Paket indirme süresi kodun süresinden sayılmasın diye.</details>

<details><summary>Öğrenci `Path` kullandı ama import etmedi. Hazır kodda import vardı, silmiş. Ne olur?</summary>`NameError` alır. Ad kendi kodunda geçtiği için tamamlanmaz.</details>

<details><summary>Kökteki `c_temel.js`'i düzelttin, bir sonraki derlemede değişiklik kayboldu. Neden?</summary>Kök dosyalar üretilir. Kaynak `kaynak/c_temel.js`'tir.</details>

## 13. Elle alıştırma

**Kod (15 dk):** `kaynak/v3/k1/kurulum_kod.js` içinde `vscode` dersine ikinci bir görev ekle: `launch.json` metninden `"program"` alanını oku. Sonra `python3 tools/verify.py kaynak/v3/k1/kurulum_kod.js`.

**Bozarak öğren:** Yerel kopyada `pyworker.js` › `_pp_hazir_import` içinden `or ad in kullanilan` parçasını sil, `python3 tests/hazir_import.py` çalıştır. Beklenen: "Path import edilmeden kullanılıyor · reddedilmeliydi". Geri al.

**5 dakikalık demo:** (1) Ağ sekmesi açıkken siteyi aç, inen boyutu göster. (2) Bir derse gir, tek bir `govde/` dosyası insin. (3) Bir kod görevini çalıştır. (4) `while True: pass` yaz, Durdur'a bas. (5) Yanlış cevapla test iletisini göster.

**Kendi cümlenle anlat:** Worker, hazır import kuralı, ders dosyalarının bölünmesi, iki dallı yayın.

## 14. Kavram sözlüğü

| Terim | Sade anlamı |
|---|---|
| **Pyodide** | Tarayıcıda çalışan gerçek Python |
| **WebAssembly** | Başka dillerde yazılmış programı tarayıcıda çalıştıran biçim |
| **Web Worker** | Sayfadan ayrı çalışan iş parçacığı; ofisten ayrı üretim hattı |
| **Ad alanı** | Kodun tanıdığı adların listesi; raf etiketleri gibi. Etiket yoksa ürün bulunamaz (`NameError`) |
| **import** | Hazır bir kütüphaneyi ada bağlayıp koda getirmek |
| **Test (assert)** | "Bu doğru olmalı" diyen satır; değilse hata verir |
| **CDN (jsDelivr)** | Büyük dosyaları dünyanın her yerinden hızlı indiren depo ağı |
| **gzip** | Dosyayı yolda sıkıştırmak |
| **CSP** | Tarayıcıya "yalnız şu betikleri çalıştır" diyen kural |
| **Service worker** | Siteyi çevrimdışı da açabilen, tarayıcıda duran küçük aracı |

## 15. Ortak gezinme (24 Aralık 2026, kullanıcı kararı)

Sol üstte "‹ Kesit", her dersin sonunda Önceki/Sonraki. Kaldığın ders `kesit.son.python` anahtarına yazılır; Kesit ana sayfasındaki kart o dersi açar. Anahtar ilerleme kaydından ayrıdır, bozulursa yalnız kart sadeleşir. Uygulama başka bir adreste kuruluysa düğme gizlenir, kullanıcı kurum ağının dışına çıkmaz.

## 16. Değişiklik günlüğü

| Tarih | Değişiklik |
|---|---|
| 2026-11-22 | pandas 3 denetimi; Windows'ta kendi bilgisayarında görevleri |
| 2026-11-27 | Ders gövdeleri modül modül, statik ders sayfaları derlemede, kurulum derslerine 15 kod görevi, bu rehberin ilk hâli |
| 2026-12-10 | Yeni ders `llm-async-arac` |
| 2026-12-21 | Yeni ders `python-315`; `polars-duckdb` dersine Polars 2 ve DuckDB 2.0 bölümleri |
| 2026-12-22 | Seri tarihi cihazın gününe göre |
| 2026-12-24 | Ortak gezinme |
| 2026-12-24 | Hazır import tamamlama, "yazdır" diyen üç görevde çıktı denetimi, sekmede ders adı; bu belge `PROJE_REHBERI.md` yerine `PROJE.md` oldu ve baştan yazıldı |
| 2026-12-24 | Sınır denetimi: 186 göreve sınır testi, `tools/sinir.py`; bütün içerik CI'da; yan menüde Ctrl+K ders araması; telefonda Dersler ve Pratik katlanıyor (60 → 4, 70 → 9 ekran boyu) |
| 2026-12-24 | Arena: büyük girdili gizli testin girdisi 2 milyon karakterde kesiliyordu, 21 problemde doğru çözüm kabul edilmiyordu; düzeldi. Pyodide 314 denendi, 11 görev geçmediği için yükseltilmedi (`belgeler/PYODIDE-314-GECIS.md`) |
| 2026-12-24 | Tekrar beş Kesit'in ortak kuralına geçti: çözülen her görev gelir, yalnız yanlışlar değil. Ortak kayıt parçası, 30 günlük yedek hatırlatması. Ders: kayıt biçimi değişmeden önce yayındaki sürümün kendi koduyla dolu bir kayıt yazdırıldı ve yeni sürümde alan alan karşılaştırıldı |
