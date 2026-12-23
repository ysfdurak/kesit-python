#!/usr/bin/env python3
"""Yol (rol) sınavlarını üretir: kaynak/v3/s1/sinav_roller.js
Ders alıştırmaları aynen kopyalanmaz (denetim bulgusu A4):
  - kavram soruları: role özgü, elle yazılmış (aşağıda KAVRAM)
  - çıktı tahmini: ders kodundaki sayılar değiştirilir, doğru çıktı CPython ile yeniden hesaplanır, çeldiriciler ondan türetilir
  - kod görevleri: görev tanımı aynı kalabilir, testlerin girdileri değişir, beklenen değerler örnek çözümden hesaplanır
Önce derle, sonra üret, sonra yeniden derle:  python3 tools/build.py && python3 tools/gen_exams.py && python3 tools/build.py"""
import ast, copy, json, os, random, re, subprocess, sys, tempfile
KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUMP = r"""
const fs=require('fs'),vm=require('vm');global.window=global;const R=process.argv[1];
for(const f of ['levels.js','paths.js','c_temel.js','c_orta.js','c_ileri.js','n_temel.js','n_orta.js','n_ileri.js','x_1.js','x_2.js'])if(fs.existsSync(R+f))vm.runInThisContext(fs.readFileSync(R+f,'utf8'));
const m={};PY_LESSONS.forEach(l=>m[l.id]=l);(PY_EXT||[]).forEach(x=>{if(m[x.id]&&x.ex)m[x.id].ex=(m[x.id].ex||[]).concat(x.ex)});
process.stdout.write(JSON.stringify({P:PY_PATHS,L:PY_LESSONS,LV:PY_LV_FIX,TITLE:PY_TITLE_FIX}));
"""
D = json.loads(subprocess.run(['node', '-e', DUMP, KOK + '/'], capture_output=True, text=True, check=True).stdout)
L = {l['id']: l for l in D['L']}
TITLE = lambda i: D['TITLE'].get(i) or L[i]['title']
LV = lambda i: D['LV'].get(i) or L[i]['lv']
KAVRAM = {
 'genel': [("Bir değişkeni neden \"etiket\" diye düşünmek doğrudur?", ["a = b kopya üretmez, iki ad aynı nesneyi gösterir", "a = b kopya üretir, iki ad ayrı nesneyi gösterir", "a = b değeri taşır, eski ad boşalır", "a = b tipi kopyalar, değer sonradan bağlanır"], "Atama ad bağlar; değişebilir nesnede bu fark önem kazanır."),
   ("Fonksiyon sonucu ekrana yazıp döndürmüyorsa ne olur?", ["Çağıran None alır", "Çağıran yazılan metni alır", "Çağıran boş metin alır", "Çağıran True alır"], "return yoksa dönen değer None olur."),
   ("Dosyayı neden with ile açarız?", ["Hata olsa da dosya kapanır", "Hata olsa da dosya yazılmış olur", "Hata olunca dosya eski hâline döner", "Hata olunca dosya yeniden açılır"], "with kapanışı garanti eder."),
   ("Hangi hata türü yakalanmalı?", ["Beklediğin hata, örneğin ValueError", "Bütün hatalar, çıplak except ile", "En genel hata, yani BaseException", "Son oluşan hata, yani sys.last_value"], "Çıplak except gerçek hataları da gizler."),
   ("Listeyi döngüde dolaşırken eleman silmek neden riskli?", ["Konumlar kayar, bazı elemanlar atlanır", "Konumlar kayar, bazı elemanlar iki kez gelir", "Döngü ilk silmede RuntimeError verir", "Silinen eleman döngü bitene kadar listede kalır"], "Yeni liste kurmak ya da kopya üzerinde dönmek güvenlidir.")],
 'analist': [("Satış tablosunda 3 sipariş ile müşteri tablosunu birleştirince satır sayısı artıyor. İlk şüphe?", ["Anahtar müşteri tablosunda tekrar ediyor", "Anahtar sipariş tablosunda boş", "Bazı siparişlerin müşterisi yok", "İki tablonun sütun adları çakışıyor"], "merge çoka çok olursa satır çoğalır; validate parametresiyle denetle."),
   ("Aylık büyümeyi hesaplarken ilk bakılacak şey?", ["Karşılaştırılan ayların tam olup olmadığı", "Karşılaştırılan ayların kaç gün çektiği", "Büyümenin yüzde mi tutar mı yazıldığı", "Ortalamanın mı medyanın mı alındığı"], "Yarım ay büyümeyi yanıltır."),
   ("A/B testinde p değeri 0,03 çıktı. Doğru yorum?", ["Fark yoksa bu kadar uç sonuç %3 olasılıkla görülürdü", "B'nin gerçekten iyi olma olasılığı %97'dir", "Fark yoksa testin yanılma payı %97'dir", "B'nin getirdiği artış %3'tür"], "p değeri, sıfır hipotezi altında veri olasılığıdır."),
   ("Ortalama yerine medyan ne zaman daha uygun?", ["Dağılım çarpıksa", "Dağılım simetrikse", "Gözlem sayısı çoksa", "Değerler tam sayıysa"], "Medyan uç değerden az etkilenir."),
   ("Kohort analizinde kohort nedir?", ["Aynı dönemde başlayan müşteri grubu", "Aynı şehirde oturan müşteri grubu", "Aynı tutarda harcayan müşteri grubu", "Aynı kampanyayı gören müşteri grubu"], "Örneğin ilk siparişi aynı ayda olanlar.")],
 'bilimci': [("Eğitim skoru çok yüksek, test skoru düşük. Bu ne?", ["Aşırı öğrenme (overfitting)", "Yetersiz öğrenme (underfitting)", "Veri sızıntısı (leakage)", "Sınıf dengesizliği (imbalance)"], "Model eğitim verisini ezberlemiştir."),
   ("Ölçekleyiciyi tüm veriye fit edip sonra bölmek neden yanlış?", ["Test bilgisi eğitime sızar", "Eğitim bilgisi teste sızar", "Test satırları farklı birimle ölçeklenir", "Eğitim ortalaması test için fazla büyür"], "Pipeline ile yalnız eğitim katında fit et."),
   ("Dengesiz sınıflarda accuracy neden yanıltır?", ["Hep çoğunluğu demek de yüksek skor verir", "Hep azınlığı demek de yüksek skor verir", "Çoğunluk sınıfı skora hiç girmez", "Skor iki sınıfın ortalaması alınıp hesaplanır"], "Precision, recall, PR-AUC bak."),
   ("Zaman serisinde rastgele k-katlı doğrulama neden uygun değil?", ["Gelecekten geçmişe bilgi sızar", "Geçmişten geleceğe bilgi sızar", "Her kata eşit gün düşmez", "Aynı gün iki katta birden yer alır"], "TimeSeriesSplit kullan."),
   ("Güven aralığı neyi anlatır?", ["Tahmin yönteminin uzun vadede ne sıklıkla tuttuğunu", "Verinin ne kadarının aralığa düştüğünü", "Gerçek değerin aralıkta olma olasılığını", "Modelin ne sıklıkla doğru bildiğini"], "Tek bir aralık için \"%95 olasılık\" demek yanlıştır.")],
 'muhendis': [("Boru hattı idempotent ise ne demek?", ["Aynı işi iki kez çalıştırmak sonucu değiştirmez", "Aynı işi iki kez çalıştırmak hata verir", "Farklı sırada çalıştırmak sonucu değiştirmez", "Farklı makinede çalıştırmak sonucu değiştirmez"], "Yeniden çalıştırma güvenli olmalı."),
   ("Parquet neden analitikte CSV'den iyidir?", ["Yalnız gereken sütunlar okunur, dosya küçüktür", "Metin düzenleyicide açılıp düzeltilebilir", "Satır eklemek CSV'ye göre daha kolaydır", "Şema tutmadığı için sütun eklemek serbesttir"], "Yalnız gereken kolonlar okunur."),
   ("Artımlı yüklemede watermark ne işe yarar?", ["Son işlenen noktayı tutar, yalnız yeniyi çeker", "Son hatalı noktayı tutar, yalnız onu yeniden çeker", "İlk kaydın zamanını tutar, eskiyi siler", "Çekilen satır sayısını tutar, fazlasını keser"], "Tam yükleme maliyetini önler."),
   ("SCD2 boyut tablosu neyi saklar?", ["Bir kaydın zaman içindeki sürümlerini", "Bir kaydın yalnız son sürümünü", "Bir kaydın yalnız önceki değerini", "Bir kaydın her gün alınan toplamını"], "Geçerlilik tarihleriyle geçmiş korunur."),
   ("Kafka'da \"en az bir kez\" teslim ne gerektirir?", ["Tüketicinin yinelenen mesaja dayanıklı olmasını", "Üreticinin her mesajı tek kez göndermesini", "Tüketicinin mesajı okumadan onaylamasını", "Üreticinin tek partition'a yazmasını"], "İşleme idempotent olmalı.")],
 'backend': [("401 ile 403 farkı?", ["401 kimlik doğrulanmadı, 403 yetki yok", "401 yetki yok, 403 kimlik doğrulanmadı", "401 oturum süresi doldu, 403 adres bulunamadı", "401 istek hatalı, 403 çok fazla istek"], "Kimlik doğrulama ve yetkilendirme ayrı adımlardır."),
   ("N+1 sorgu problemi nasıl çözülür?", ["İlişkili kayıtları tek seferde yükleyerek", "Yabancı anahtar sütununa indeks ekleyerek", "Bağlantı havuzunu büyüterek", "Her sorgunun sonucunu önbelleğe alarak"], "ORM ilişkisini baştan yüklemek gerekir."),
   ("Parola nasıl saklanır?", ["Tuzlu, yavaş özetle (bcrypt, argon2)", "Tuzsuz, hızlı özetle (SHA-256, MD5)", "Tuzlu, hızlı özetle (SHA-256, SHA-512)", "Anahtarla şifreleyerek (AES, RSA)"], "Yavaş özet kaba kuvveti zorlaştırır."),
   ("asyncio'da CPU ağır iş ne yapar?", ["Olay döngüsünü durdurur, bütün istekler bekler", "Yalnız kendi görevini durdurur, öteki istekler akar", "Ayrı çekirdekte çalışır, öteki istekler akar", "Zaman aşımına düşer, yeniden başlatılır"], "Ayrı süreçte çalıştır."),
   ("Ödeme API'sinde yeniden deneme için ne gerekir?", ["Idempotency anahtarı", "Daha uzun zaman aşımı", "Sabit yeniden deneme aralığı", "İsteğin GET'e çevrilmesi"], "Aynı istek iki kez işlenmesin.")],
 'ml': [("Model canlıda bozuluyor ama kod değişmedi. İlk şüphe?", ["Veri kayması (data drift)", "Bağımlılık çakışması (dependency conflict)", "Veri sızıntısı (data leakage)", "Aşırı öğrenme (overfitting)"], "Girdi dağılımını izle."),
   ("Pipeline kullanmanın ana faydası?", ["Ön işleme test verisini görmeden öğrenir", "Ön işleme test verisinden de öğrenir", "Model daha az satırla eğitilir", "Model kendi ayarını kendisi seçer"], "Sızıntıyı ve eğitim-servis farkını önler."),
   ("MLflow'da yeni sürüme nasıl geçilir?", ["Takma adı (champion) yeni sürüme taşıyarak", "Kodda sürüm numarasını değiştirerek", "Eski modeli silerek", "Sunucuyu yeniden kurarak"], "Servis takma adı okur; geri dönüş de aynı yolla olur."),
   ("Gradient boosting neden tablo verisinde sık seçilir?", ["Karma veri türlerinde az ayarla güçlü sonuç verir", "Karma veri türlerinde ölçekleme ve kodlama ister", "Az satırda sinir ağından daha derin öğrenir", "Eksik değer olunca satırı kendisi siler"], "HistGradientBoosting gibi modeller iyi başlangıçtır."),
   ("Toplu ve anlık tahmin farkı?", ["Toplu belirli aralıkla, anlık istek gelince çalışır", "Toplu istek gelince, anlık belirli aralıkla çalışır", "Toplu eğitimde, anlık yalnız testte çalışır", "Toplu tek satırla, anlık bütün tabloyla çalışır"], "Gecikme ihtiyacı belirler.")],
 'web': [("CSRF saldırısına karşı temel önlem?", ["Form belirteci ve SameSite çerez", "İçerik güvenlik politikası (CSP)", "Parolada özet ve tuz", "HTTPS ve HSTS başlığı"], "Tarayıcı çerezi otomatik gönderir; belirteç istek sahibini doğrular."),
   ("Flask'ta <code>@app.get(\"/x\")</code> nedir?", ["Fonksiyonu adrese bağlayan dekoratör", "Fonksiyonu veritabanı tablosuna bağlayan dekoratör", "Fonksiyonun sonucunu önbelleğe alan dekoratör", "Adresten gelen veriyi doğrulayan dekoratör"], "Dekoratör fonksiyonu yönlendirme tablosuna kaydeder."),
   ("Django'da model değişince ne yaparsın?", ["makemigrations ve migrate", "migrate ve collectstatic", "flush ve makemigrations", "inspectdb ve migrate"], "Migrasyon şema geçmişini tutar."),
   ("XSS'e karşı şablonlarda ne yapılır?", ["Otomatik kaçışı açık bırakıp girdiyi ham basmamak", "Otomatik kaçışı kapatıp girdiyi safe ile basmak", "Girdiyi parametreli sorguyla kaydetmek", "Girdiyi formdaki CSRF belirteciyle doğrulamak"], "Jinja2 ve Django şablonları varsayılan kaçış yapar."),
   ("FastAPI'de istek gövdesi nasıl doğrulanır?", ["pydantic modeliyle", "dataclass alanlarıyla", "Jinja2 şablonuyla", "response_model parametresiyle"], "Tür ipucu ve BaseModel 422 yanıtını üretir.")],
 'ai': [("RAG'de chunk boyutu çok büyükse ne olur?", ["Alakasız metin bağlama girer, maliyet artar", "Alakalı metin parçalara bölünür, bağlam kopar", "Arama daha çok parça döndürür, sıralama uzar", "Gömme vektörünün boyutu büyür, indeks bozulur"], "Parça, soruya yetecek kadar küçük olmalı."),
   ("LLM çıktısını neden pydantic ile doğrularız?", ["Model geçersiz JSON üretebilir", "Model aynı girdiye farklı yanıt verebilir", "Model yanıtı yarıda kesip faturalayabilir", "Model alan adlarını şifreleyip gönderebilir"], "Doğrula, hatada yeniden dene."),
   ("Prompt injection nedir?", ["Veri içine gizlenen talimatın modeli yönlendirmesi", "Kullanıcının sistem talimatını dışarı sızdırması", "Modelin bağlamı dolunca talimatı unutması", "Talimatın içine çok sayıda örnek konması"], "Veriyi talimattan ayır, araç yetkisini sınırla."),
   ("Bir değişikliğin LLM uygulamasını iyileştirdiğini nasıl anlarsın?", ["Sabit değerlendirme kümesiyle öncesi-sonrası ölçerek", "Birkaç örnekte yanıtları okuyup beğenerek", "Yanıt süresini öncesi-sonrası ölçerek", "Aynı soruyu değişiklikten sonra birkaç kez sorarak"], "Regresyon için ölçüm şart."),
   ("Model adını neden koda gömmemeliyiz?", ["Sürümler değişir, ad ayardan okunmalı", "Sürümler değişmez, ad şifrelenmeli", "Ad uzarsa istek daha çok token harcar", "Ad koddaysa istemci onu önbelleğe alır"], "Değişiklik tek yerden yapılır.")],
 'otomasyon': [("Bir betiği zamanlayıcıya vermeden önce ne gerekir?", ["Mutlak yol, log ve anlamlı çıkış kodu", "Göreli yol, ekran çıktısı ve input() ile onay", "Sabit bekleme süresi, print ve sonsuz döngü", "Yönetici yetkisi, açık terminal ve renkli çıktı"], "Zamanlayıcıda kimse ekrana bakmaz."),
   ("Excel'de \"1.430\" değerini sayıya çevirirken dikkat?", ["Noktayı kaldır, virgülü noktaya çevir", "Virgülü kaldır, noktayı olduğu gibi bırak", "Noktayı virgüle çevir, sonra float() çağır", "Doğrudan float() çağır, sonucu yuvarla"], "float(\"1.430\") 1,43 verir."),
   ("Dosya işlerinde neden pathlib?", ["Yollar işletim sisteminden bağımsız ve okunur", "Yollar kısa ve küçük harfe çevrilmiş", "Dosyalar okunurken kendiliğinden kapanır", "Dosyalar bellekte tutulur, disk az okunur"], "Path(\"a\") / \"b\" her yerde çalışır."),
   ("E-posta gönderen betiği test ederken?", ["Önce kuru çalıştır: göndermeden listele", "Önce kendine gönder, sonra listeyi ekle", "Önce listenin ilk yarısına gönder, sonra kalanına", "Önce gece gönder, sabah geri dönenlere bak"], "Yanlış toplu gönderim geri alınmaz."),
   ("Yarım kalmış rapor dosyası riski nasıl önlenir?", ["Geçici dosyaya yazıp bitince taşıyarak", "Eski dosyayı silip yenisini yazarak", "Dosyanın sonuna ekleyerek yazıp kapatarak", "Dosyayı parça parça yazıp flush çağırarak"], "os.replace aynı diskte atomiktir.")],
 'sertifika': [("<code>is</code> ile <code>==</code> farkı?", ["is kimliği, == değeri karşılaştırır", "is değeri, == kimliği karşılaştırır", "is türü, == değeri karşılaştırır", "is kimliği, == türü karşılaştırır"], "None için is kullanılır."),
   ("Değişebilir varsayılan argüman neden tehlikeli?", ["Tanımda bir kez oluşur, çağrılar arasında paylaşılır", "Her çağrıda yeniden oluşur, belleği doldurur", "Tanımda bir kez oluşur, sonradan değiştirilemez", "Çağrıdan sonra silinir, ikinci çağrı None alır"], "None kullanıp içeride oluştur."),
   ("MRO neyi belirler?", ["Metot arama sırasını", "Öznitelik oluşturma sırasını", "Modül içe aktarma sırasını", "Nesne silinme sırasını"], "C3 doğrusallaştırma; Sinif.__mro__."),
   ("Üreteç fonksiyonu çağrılınca ne olur?", ["Gövde çalışmaz, üreteç nesnesi döner", "Gövde ilk yield'e kadar çalışır, değer döner", "Gövde sonuna kadar çalışır, liste döner", "Gövde çalışmaz, None döner"], "next ile ilerler."),
   ("LEGB sırası neyi anlatır?", ["Python'un bir adı hangi sırayla aradığını", "Alt sınıfın metodu hangi üst sınıftan aldığını", "İşleçlerin hangi öncelikle hesaplandığını", "Modüllerin hangi klasörlerden yüklendiğini"], "nonlocal ve global bu sırayı değiştirir.")]}
PATHOS = {'PYTHONDONTWRITEBYTECODE': '1'}
def runpy(code, timeout=20):
    with tempfile.TemporaryDirectory() as td:
        env = dict(os.environ, PP_VERI=KOK + '/data', PYTHONPATH=KOK + '/tools/pylib', **PATHOS)
        try: r = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, timeout=timeout, cwd=td, env=env)
        except subprocess.TimeoutExpired: return None, 'timeout'
    return r.stdout, (r.stderr if r.returncode else None)
class Mut(ast.NodeTransformer):
    def __init__(self, r): self.r = r; self.n = 0
    def visit_Constant(self, node):
        if type(node.value) is int and 1 < node.value < 100000 and self.r.random() < .6:
            self.n += 1; return ast.copy_location(ast.Constant(node.value + self.r.choice([1, 2, 3])), node)
        return node
def mutate(code, r):
    try: t = ast.parse(code)
    except SyntaxError: return None
    m = Mut(r); t2 = m.visit(t)
    return ast.unparse(t2) + '\n' if m.n else None
def perturb(out, r):
    """Doğru çıktıdan üç yanlış türetir. Yanlışlar ikişerli karşıt düzendedir: iki parça (A, B) seçilir, şıklar AB, A'B, AB', A'B' olur.
    Eskiden her yanlışta tek bir sayı değişiyordu; en çok tekrar eden sayıları seçen, kodu okumadan doğruyu buluyordu (Aralık 2026)."""
    out = out.strip()
    par = [m for m in re.finditer(r'\d+|\bTrue\b|\bFalse\b', out)]
    if not par: return None  # sayı ya da mantıksal değer yoksa inandırıcı yanlış elle yazılmalı
    def yeni(m, yasak=()):
        t = m.group(0)
        if t in ('True', 'False'): return 'False' if t == 'True' else 'True'
        ad = [str(int(t) + d).zfill(len(t)) for d in (1, -1, 2, 3, 10) if int(t) + d >= 0]
        return r.choice([x for x in ad if x not in yasak])
    def koy(*dg):
        s = out
        for m, y in sorted(dg, key=lambda z: -z[0].start()): s = s[:m.start()] + y + s[m.end():]
        return s
    if len(par) == 1:  # tek parça: karşılaştıracak ikinci parça yok, üç ayrı değer
        m = par[0]; y = []
        if m.group(0) in ('True', 'False'): return None
        while len(y) < 3: y.append(yeni(m, y))
        return [koy((m, x)) for x in y]
    a, b = r.sample(par, 2); ya, yb = yeni(a), yeni(b)
    res = [koy((a, ya)), koy((b, yb)), koy((a, ya), (b, yb))]
    return res if len(set(res + [out])) == 4 else None
BADMOD = re.compile(r'\b(random|time|datetime|uuid|os\.|sys\.|id\(|hash\(|threading|asyncio|veri\b|sklearn|pandas|numpy|polars|duckdb|matplotlib|seaborn|plotly|pydantic|sqlalchemy|set\(|\{[^:}]*\}|__file__|input\()')
def predict_variant(e, r):
    if BADMOD.search(e.get('code') or ''): return None
    if e.get('raises'): return None
    for _ in range(8):
        c = mutate(e['code'], r)
        if not c: return None
        out, err = runpy(c)
        if err or out is None or not out.strip() or len(out) > 200: continue
        orig_out, _e = runpy(e['code'])
        if orig_out is None or out.strip() == orig_out.strip(): continue
        wr = perturb(out, r)
        if not wr: continue
        opts = [out.strip()] + wr; r.shuffle(opts)
        return c, opts, opts.index(out.strip())
    return None
def code_variant(e, r):
    """Testlerdeki assert CALL == EXPECT kalıplarının girdilerini değiştirir, beklenti örnek çözümden hesaplanır."""
    try: t = ast.parse(e['tests'])
    except SyntaxError: return None
    stm = t.body
    if not stm or len(e['tests']) > 2500: return None
    setup = []; new = []; changed = 0
    for s in stm:
        if isinstance(s, (ast.Assign, ast.Import, ast.ImportFrom)):
            setup.append(ast.unparse(s)); continue
        ok = isinstance(s, ast.Assert) and isinstance(s.test, ast.Compare) and len(s.test.ops) == 1 and isinstance(s.test.ops[0], ast.Eq) and isinstance(s.test.left, ast.Call) and isinstance(s.test.left.func, ast.Name)
        if not ok: continue
        call = s.test.left
        if any(isinstance(x, ast.Lambda) for x in ast.walk(call)): continue
        m = Mut(r); c2 = m.visit(copy.deepcopy(call))
        changed += 1 if m.n else 0
        new.append(ast.unparse(c2))
    if len(new) < 2 or changed < 1: return None
    pre = ''.join(x + '\n' for x in setup)
    prog = e['sol'] + '\n' + pre + 'import json as _j\n_r=[]\n' + ''.join(f'_r.append(repr({x}))\n' for x in new) + 'print("<<<"+_j.dumps(_r)+">>>")\n'
    out, err = runpy(prog)
    if err or out is None or '<<<' not in out: return None
    vals = json.loads(out[out.index('<<<') + 3:out.index('>>>')])
    if any('object at 0x' in v or v.startswith('<') or 'nan' in v for v in vals) or len(set(vals)) < 2: return None
    tests = pre + ''.join(f'assert {x} == {v}, "{x} için {v} bekleniyor"\n' if '"' not in x and '"' not in v and '\\' not in v else f'assert {x} == {v}\n' for x, v in zip(new, vals))
    _o, _e = runpy(e['sol'] + '\n' + tests)
    return tests if not _e else None
genel = next(p for p in D['P'] if p['id'] == 'genel')['lessons']
JSON = lambda o: json.dumps(o, ensure_ascii=False)
out = []
for p in D['P']:
    if p['id'] not in KAVRAM: continue  # kavram soruları elle yazılı; yazılmamış yolun sınavı üretilmez
    r = random.Random('sinav-' + p['id'])
    ids = [i for i in p['lessons'] if i in L and (p['id'] in ('genel', 'sertifika') or i not in genel)]
    if len(ids) < 8: ids = [i for i in p['lessons'] if i in L]
    r.shuffle(ids)
    qs = [{'t': 'mc', 'lv': 'orta', 'topic': p['name'], 'q': q, 'o': o, 'a': 0, 'why': w} for q, o, w in KAVRAM[p['id']]]
    # 11 çıktı tahmini (değiştirilmiş kod)
    n = 0; used = set()
    for round_ in range(4):
        for i in ids:
            if n >= 11: break
            c = [e for e in L[i]['ex'] if e['t'] == 'predict' and e.get('code') and id(e) not in used]
            r.shuffle(c)
            for e in c:
                used.add(id(e))
                v = predict_variant(e, r)
                if v:
                    code, opts, a = v
                    qs.append({'t': 'predict', 'lv': LV(i), 'topic': TITLE(i), 'q': 'Bu kod ne yazdırır?', 'code': code, 'o': opts, 'a': a, 'why': 'Kodu adım adım izle ya da kod editöründe çalıştır. Kalıp ' + TITLE(i) + ' dersinde.'}); n += 1
                    break
    # 4 kod görevi: testler yeni girdilerle
    codes = []
    for i in ids:
        if len(codes) >= 4: break
        c = [e for e in L[i]['ex'] if e['t'] == 'code' and e.get('tests') and e.get('sol') and (e.get('diff') or 1) <= 2 and 'input(' not in e['sol'] and 'veri.' not in e['sol'] and not e.get('expect') and not e.get('erken')]
        r.shuffle(c)
        for e in c:
            t2 = code_variant(e, r)
            if t2:
                needs = sorted(set((L[i].get('needs') or []) + (e.get('needs') or [])))
                q = {'t': 'code', 'lv': LV(i), 'topic': TITLE(i), 'pts': 5, 'q': '<p class="muted">Sınav görevi: testler dersteki alıştırmadan farklı girdiler kullanır.</p>' + e['q'], 'start': e.get('start') or '', 'sol': e['sol'], 'tests': t2, 'why': e.get('why') or ''}
                if needs: q['needs'] = needs
                codes.append(q); break
    qs += codes
    lv = 'temel' if p['id'] == 'genel' else 'orta' if p['id'] in ('analist', 'otomasyon', 'web', 'sertifika') else 'ileri'
    out.append({'id': 'patika-' + p['id'], 'title': p['name'] + ' yolu sınavı', 'lv': lv, 'kind': 'kod', 'min': 60, 'pass': 70,
      'desc': f"{p['name']} yolu için {len(qs)} soruluk karma sınav: {len(qs) - len(codes)} test sorusu ve {len(codes)} kodlama görevi (her biri 5 puan). Kavram soruları role özeldir; kod soruları derslerdeki kalıpların yeni değerli hâlidir.", 'qs': qs})
    print(p['id'], len(qs), 'kod', len(codes), 'tahmin', n, file=sys.stderr)
with open(KOK + '/kaynak/v3/s1/sinav_roller.js', 'w', encoding='utf-8') as f:
    f.write("/* Kesit Python — yol (rol) sınavları: tools/gen_exams.py üretir, elle düzenleme */\n(function (W) {\n'use strict';\nconst E = W.PY_EXAMS = W.PY_EXAMS || [];\nE.push(\n" + ',\n'.join('  ' + JSON(x) for x in out) + "\n);\n})(window);\n")
