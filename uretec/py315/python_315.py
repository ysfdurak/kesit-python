#!/usr/bin/env python3
"""kaynak/v2/o1/python-315.js üretir: "Python 3.15'te yeni" okuma dersi (PEP 810, 814, 661, 798).
Kaynak: docs.python.org/3.15/whatsnew/3.15.html (Python 3.15, 9 Ekim 2026). Bu sayfadaki motor Python 3.12
(Pyodide 0.27.8) olduğu için 3.15 kodları <pre class="code"> kutusunda; kod görevleri 3.12 eşdeğerini yazdırır.
Kullanım: python3 uretec/py315/python_315.py   (ardından tools/verify.py ve tools/examples.py ile denetle)"""
import os

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HEDEF = os.path.join(KOK, 'kaynak', 'v2', 'o1', 'python-315.js')


def js(s):
    return "'" + s.replace('\\', '\\\\').replace("'", "\\'").replace('\n', '\\n') + "'"


def liste(xs, girinti='        '):
    return '[\n' + ',\n'.join(girinti + '  ' + js(x) for x in xs) + '\n' + girinti + ']'


GOVDE = r'''<h2>Bu ders neden okuma dersi?</h2>
<p>Python 3.15, <b>9 Ekim 2026</b>'da çıktı. Bu sayfadaki Python motoru (Pyodide 0.27.8) ise <b>Python 3.12</b> çalıştırır. Bu yüzden bu dersteki 3.15 kodları <b>burada çalışmaz</b>: yeni sözdizimi (<code>lazy import</code>, comprehension içinde <code>*</code>) 3.12'de <code>SyntaxError</code>, yeni yerleşik adlar (<code>frozendict</code>, <code>sentinel</code>) <code>NameError</code> verir. Gri kutulardaki kodu bilgisayarındaki Python 3.15 ile dene. Yeşil "burada çalışır" kutuları ve kod görevleri aynı işi bugün 3.12'de nasıl yaptığını gösterir; iş yerinde eski sürümlerle çalışan kodu okurken de bunlarla karşılaşacaksın.</p>
<div class="tbl-wrap"><table>
<tr><th>Yenilik</th><th>PEP</th><th>Ne işe yarar?</th><th>3.12'deki karşılığı</th></tr>
<tr><td><code>lazy import</code></td><td>810</td><td>Modülü ancak adı ilk kullanılınca yükler; açılış hızlanır</td><td>import'u fonksiyonun içine taşımak</td></tr>
<tr><td><code>frozendict</code></td><td>814</td><td>Değiştirilemeyen, hash'lenebilen sözlük</td><td><code>types.MappingProxyType</code> (salt okunur görünüm)</td></tr>
<tr><td><code>sentinel</code></td><td>661</td><td>"Değer verilmedi" gibi özel durumlar için okunur adlı, tekil nesne</td><td><code>EKSIK = object()</code></td></tr>
<tr><td><code>[*x for x in ...]</code></td><td>798</td><td>Comprehension içinde yıldızla açma: düzleştirme ve birleştirme</td><td>İç içe iki <code>for</code>'lu comprehension</td></tr>
</table></div>

<h2>1. Açık tembel import: <code>lazy import</code> (PEP 810)</h2>
<p>Büyük bir programı başlatınca Python dosyanın başındaki her <code>import</code>'u hemen yükler: dosyayı bulur, derler ve modülün üst düzey kodunu çalıştırır. Kullanıcı yalnız <code>--help</code> yazsa bile pandas ve matplotlib yüklenir, komut saniyelerce bekletir. 3.15'teki <code>lazy</code> sözcüğü (yumuşak anahtar sözcük, soft keyword) yüklemeyi adın <b>ilk kullanıldığı ana</b> erteler. İmportlar yine dosyanın başında, okunur biçimde durur.</p>
<pre class="code">lazy import json
lazy from pathlib import Path

print("Başlıyor...")          # json ve pathlib henüz yüklenmedi

veri = json.loads('{"sehir": "İzmir"}')   # json burada yüklenir
klasor = Path(".")                       # pathlib burada yüklenir</pre>
<p>Bilmen gereken kurallar:</p>
<ul>
<li>Modül yoksa <code>ModuleNotFoundError</code> import satırında değil, adın <b>ilk kullanıldığı satırda</b> çıkar. Hata izinde (traceback) iki yer de görünür.</li>
<li><code>lazy</code> yalnız <b>modülün en üst düzeyinde</b> yazılabilir. Fonksiyon ya da sınıf gövdesinde, <code>try</code>/<code>except</code>/<code>finally</code> bloğunda yazmak <code>SyntaxError</code> verir. <code>lazy from modul import *</code> ve <code>lazy from __future__ import ...</code> da geçersizdir.</li>
<li>Eski sürümlerde de çalışması gereken kodda sözcüğü yazamazsın (eski Python dosyayı hiç ayrıştıramaz). Onun yerine modülün başına <code>__lazy_modules__ = ["json", "pathlib"]</code> yazılır: 3.15 bu listedeki normal importları tembel yapar, eski sürümler listeyi görmezden gelir.</li>
<li>Kodu değiştirmeden denemek için <code>python -X lazy_imports=all</code> ya da <code>PYTHON_LAZY_IMPORTS=all</code> uygun importların hepsini tembel yapar.</li>
</ul>
<p>Bugün 3.12'de aynı etkinin yolu, ağır importu yalnız onu kullanan fonksiyonun içine taşımaktır. Modül ilk çağrıda yüklenir, sonraki çağrılarda <code>sys.modules</code> önbelleğinden gelir:</p>
<pre class="py">import sys

def rapor_yaz(satirlar):
    import csv, io          # yalnız rapor istenince yüklenir
    tampon = io.StringIO()
    csv.writer(tampon).writerows(satirlar)
    return tampon.getvalue()

print("csv yüklü mü?", "csv" in sys.modules)
print(rapor_yaz([["sehir", "ciro"], ["İzmir", 1590]]).strip())
print("csv yüklü mü?", "csv" in sys.modules)</pre>
<p class="muted"><small>Bu tarayıcıdaki Python açılışta bazı modülleri kendisi yüklediği için ilk satır sende <code>True</code> da çıkabilir; kendi bilgisayarında <code>python -X importtime betik.py</code> hangi importun ne kadar sürdüğünü gösterir.</small></p>

<h2>2. Değişmez sözlük: <code>frozendict</code> (PEP 814)</h2>
<p><code>frozendict</code>, oluşturulduktan sonra değiştirilemeyen yerleşik bir sözlük türüdür. <code>frozenset</code>'in <code>set</code>'e olduğu şey, <code>frozendict</code>'in <code>dict</code>'e olduğudur:</p>
<ul>
<li>Anahtar ekleme, silme ya da değer değiştirme <code>TypeError</code> verir.</li>
<li>Bütün anahtar ve değerleri hash'lenebilirse kendisi de <b>hash'lenebilir</b>: sözlük anahtarı, küme elemanı ya da <code>functools.cache</code> argümanı olabilir.</li>
<li>Ekleme sırasını korur ama <b>karşılaştırmada sıraya bakmaz</b>: <code>frozendict(x=1, y=2) == frozendict(y=2, x=1)</code> doğrudur.</li>
<li><code>dict</code>'in alt sınıfı <b>değildir</b>. <code>isinstance(ayar, dict)</code> denetimi frozendict'i reddeder; ikisini de kabul etmek için <code>isinstance(ayar, (dict, frozendict))</code> ya da <code>collections.abc.Mapping</code> kullan. <code>json</code>, <code>copy</code>, <code>pickle</code> ve <code>pprint</code> frozendict'i tanır.</li>
</ul>
<pre class="code">AYAR = frozendict(ucretsiz_esik=750, kargo_ucreti=49.9)
AYAR["ucretsiz_esik"] = 0
# TypeError: 'frozendict' object does not support item assignment

fiyat_onbellegi = {frozendict(sehir="İzmir", tur="ekspres"): 89.9}   # anahtar olabilir</pre>
<p>3.12'deki en yakın karşılık <code>types.MappingProxyType</code>: bir sözlüğün <b>salt okunur görünümü</b>. Görünüme yazamazsın, ama arkadaki sözlük değişirse görünüm de değişir; bu yüzden önce kopyala. Görünüm hash'lenemez, yani anahtar olarak kullanılamaz.</p>
<pre class="py">from types import MappingProxyType

ham = {"ucretsiz_esik": 750, "kargo_ucreti": 49.9}
AYAR = MappingProxyType(dict(ham))     # kopyanın salt okunur görünümü
try:
    AYAR["ucretsiz_esik"] = 0
except TypeError as hata:
    print("yazılamaz:", hata)
ham["ucretsiz_esik"] = 0               # kaynağı değiştirmek kopyayı etkilemez
print(AYAR["ucretsiz_esik"])</pre>

<h2>3. Tekil işaret nesnesi: <code>sentinel</code> (PEP 661)</h2>
<p>Bir fonksiyonda "argüman hiç verilmedi" durumunu <code>None</code> ile işaretlemek, <code>None</code>'un kendisi anlamlı bir değer olduğunda hataya yol açar. Müşteri kaydını güncelleyen bir fonksiyon düşün: telefon verilmezse eskisi kalmalı, <code>None</code> verilirse numara silinmeli. Varsayılan <code>None</code> olunca iki durum ayırt edilemez. Bunun için yıllardır <code>EKSIK = object()</code> yazılırdı; ekrana <code>&lt;object object at 0x7f...&gt;</code> gibi okunmaz bir şey basar ve kopyalanınca ya da pickle ile taşınınca kimliğini koruyacağı garanti değildir. 3.15'teki yerleşik <code>sentinel</code> bunu düzeltir:</p>
<pre class="code">EKSIK = sentinel("EKSIK")
print(EKSIK)                       # EKSIK

def guncelle(kayit, telefon: str | None | EKSIK = EKSIK):
    yeni = dict(kayit)
    if telefon is not EKSIK:       # sentinel'ler is ile karşılaştırılır
        yeni["telefon"] = telefon
    return yeni</pre>
<p>Sentinel nesnesi yalnız kendisine eşittir, mantıksal değeri <code>True</code>'dur, <code>copy</code> ve <code>deepcopy</code> aynı nesneyi döndürür, tip ipucunda <code>|</code> ile kullanılabilir ve modülde aynı adla tanımlıysa pickle ile taşınabilir. <code>repr="&lt;EKSIK&gt;"</code> argümanı ekrandaki yazımı değiştirir. 3.12'de aynı mantık:</p>
<pre class="py">EKSIK = object()      # Python 3.15: EKSIK = sentinel("EKSIK")

def guncelle(kayit, telefon=EKSIK):
    yeni = dict(kayit)
    if telefon is not EKSIK:
        yeni["telefon"] = telefon
    return yeni

musteri = {"ad": "Ece", "telefon": "0532 000 00 00"}
print(guncelle(musteri))                  # telefon verilmedi: eskisi kalır
print(guncelle(musteri, telefon=None))    # açıkça silindi</pre>

<h2>4. Comprehension içinde yıldızla açma (PEP 798)</h2>
<p><code>[*a, *b]</code> ile listeleri, <code>{**a, **b}</code> ile sözlükleri birleştirmeyi biliyorsun. 3.15 aynı yıldızı comprehension'ın içine taşır; listelerin listesini düzleştirmek tek okunur ifadeye iner:</p>
<pre class="code">sepetler = [["elma", "armut"], [], ["elma"]]
[*s for s in sepetler]              # ['elma', 'armut', 'elma']
{*s for s in sepetler}              # {'elma', 'armut'}

ayarlar = [{"kargo": 49}, {"indirim": 10}, {"kargo": 0}]
{**d for d in ayarlar}              # {'kargo': 0, 'indirim': 10}  (sonraki kazanır)

(*s for s in sepetler)              # üreteç: elemanları tek tek verir</pre>
<p>3.12'de aynı sonuç iç içe iki <code>for</code>'lu comprehension ya da <code>itertools.chain.from_iterable</code> ile alınır. İç içe comprehension'da <code>for</code>'lar, normal döngüdeki sırayla yazılır: önce dıştaki, sonra içteki.</p>
<pre class="py">from itertools import chain

sepetler = [["elma", "armut"], [], ["elma"]]
print([urun for s in sepetler for urun in s])
print(sorted({urun for s in sepetler for urun in s}))
print(list(chain.from_iterable(sepetler)))

ayarlar = [{"kargo": 49}, {"indirim": 10}, {"kargo": 0}]
print({k: v for d in ayarlar for k, v in d.items()})</pre>

<h2>Projende ne zaman kullanırsın?</h2>
<ul>
<li><b>Sözdizimi yenilikleri</b> (<code>lazy import</code>, comprehension içinde <code>*</code>) eski Python'da dosyanın <b>hiç açılmamasına</b> yol açar: hata ilk satırda değil, dosya ayrıştırılırken çıkar. Bunları yalnız <code>pyproject.toml</code>'da <code>requires-python = "&gt;=3.15"</code> yazan projede kullan.</li>
<li><b>Yerleşik yeni adlar</b> (<code>frozendict</code>, <code>sentinel</code>) eski sürümde yalnız o satıra gelince <code>NameError</code> verir. Kütüphane yazıyorsan 3.12 karşılıklarını kullan ya da sürüme göre seç.</li>
<li>Tembel importu bir kütüphane yazarken eski sürümleri de desteklemen gerekiyorsa <code>__lazy_modules__</code> listesiyle aç.</li>
</ul>
<p class="muted"><small>Kaynak: Python belgeleri, "What's New In Python 3.15" (Python 3.15, 9 Ekim 2026).</small></p>'''

EX = [
    dict(t='mc', id='python-315-1', stage='Isınma',
         q='Python 3.15\'te modülün başında <code>lazy import olmayan_paket</code> yazılı ve bu paket kurulu değil. <code>ModuleNotFoundError</code> hangi anda fırlatılır?',
         o=['Modül yüklenirken, import satırında', 'Adın ilk kullanıldığı satırda; hata izinde import satırı da görünür', 'Hiç fırlatılmaz; ad None olarak kalır', 'Program bittiğinde, bütün tembel importlar denetlenirken'],
         a=1,
         why='lazy import modülü yüklemez, yerine hafif bir vekil nesne koyar. Yükleme adın ilk kullanıldığı anda olur; modül bulunamazsa hata da orada çıkar. Hata izi hem kullanım satırını hem asıl import satırını gösterir, bu yüzden nedenini bulmak kolaydır.'),
    dict(t='mc', id='python-315-2', stage='Isınma',
         q='Aşağıdakilerden hangisi Python 3.15\'te <b>SyntaxError</b> verir?',
         o=['Modülün en üstünde <code>lazy import json</code>', 'Modülün en üstünde <code>lazy from pathlib import Path</code>', '<code>def oku():</code> gövdesinde <code>lazy import json</code>', 'Modülün başında <code>__lazy_modules__ = ["json"]</code>, ardından <code>import json</code>'],
         a=2,
         why='lazy yalnız modülün en üst düzeyinde yazılabilir; fonksiyon ya da sınıf gövdesinde ve try/except/finally bloğunda SyntaxError verir. Fonksiyonun içindeki normal import zaten yalnız fonksiyon çağrılınca çalışır. __lazy_modules__ listesi, sözcüğü yazamayan (eski sürümleri de destekleyen) kod için aynı etkiyi verir.'),
    dict(t='mc', id='python-315-3', stage='Isınma',
         q='Python 3.15\'te <code>a = frozendict(x=1, y=2)</code> ve <code>b = frozendict(y=2, x=1)</code> tanımlı. Hangisi <b>doğrudur</b>?',
         o=['a == b True ve hash(a) == hash(b); ikisi de sözlük anahtarı ya da küme elemanı olabilir', 'a == b False; frozendict anahtarların sırasını da karşılaştırır', 'isinstance(a, dict) True; frozendict dict\'in alt sınıfıdır', 'a["z"] = 3 çalışır: yeni anahtar eklenebilir, yalnız var olan değer değiştirilemez'],
         a=0,
         why='frozendict ekleme sırasını korur ama karşılaştırmada sıraya bakmaz; içindekiler hash\'lenebilir olduğu için kendisi de hash\'lenebilir. dict\'in alt sınıfı değildir, doğrudan object\'ten türer; isinstance(a, dict) False döner. Hiçbir değişikliğe izin vermez: a["z"] = 3 TypeError verir.'),
    dict(t='mc', id='python-315-4', stage='Teşhis',
         q='<code>guncelle(kayit, telefon=None)</code> fonksiyonu telefon verilmezse eski numarayı korur. Müşteri "numaramı silin" deyince <code>guncelle(kayit, telefon=None)</code> çağrılıyor ama numara silinmiyor. Neden, ve Python 3.15\'teki temiz çözüm hangisi?',
         o=['None hem "verilmedi" hem "boşalt" anlamında kullanılıyor; EKSIK = sentinel("EKSIK") varsayılanı ve "telefon is not EKSIK" denetimi iki durumu ayırır', 'None karşılaştırması is ile değil == ile yapılmalı', 'Varsayılan değer çağrılar arasında paylaşıldığı için; telefon=[] yazılmalı', 'Kayıt frozendict olmadığı için değişiklik kaybolur'],
         a=0,
         why='Varsayılan None olunca fonksiyon "hiç verilmedi" ile "None verildi"yi ayıramaz. Ayrı, tekil bir işaret nesnesi gerekir. 3.15\'te sentinel("EKSIK") hem okunur görünür hem kopyalanınca kimliğini korur; 3.12\'de EKSIK = object() aynı mantıkla çalışır. Karşılaştırma her zaman is ile yapılır.'),
    dict(t='mc', id='python-315-5', stage='Kodu oku',
         q='Python 3.15\'te <code>sepetler = [["elma", "armut"], [], ["elma"]]</code> için <code>[*s for s in sepetler]</code> ve <code>{*s for s in sepetler}</code> hangi nesneleri üretir?',
         o=['["elma", "armut", "elma"] ve {"elma", "armut"}', '[["elma", "armut"], [], ["elma"]] ve {"elma", "armut"}', '["elma", "armut", "elma"] ve SyntaxError; küme comprehension\'ında yıldız olmaz', '["elma", "armut", "", "elma"] ve {"elma", "armut", ""}'],
         a=0,
         why='Yıldız her iç listeyi açar; boş liste hiçbir eleman eklemez. Liste comprehension\'ı tekrarları korur, küme comprehension\'ı tekrarları atar. 3.12\'deki karşılığı [u for s in sepetler for u in s] ve {u for s in sepetler for u in s}.'),
    dict(t='code', id='python-315-6', stage='Rehberli',
         q='<p>Kargo modülü ayarları bir sözlükte tutuyor ve bir fonksiyon yanlışlıkla <code>AYAR["ucretsiz_esik"] = 0</code> yazıp herkese bedava kargo verdi. Python 3.15\'te çözüm <code>AYAR = frozendict(...)</code>. Bu sayfadaki Python 3.12\'de frozendict yok; en yakın karşılığı <code>types.MappingProxyType</code>, yani sözlüğün <b>salt okunur görünümü</b>. <code>ayar_kilitle(d)</code> fonksiyonunu yaz: <code>d</code>\'nin <b>kopyasının</b> salt okunur görünümünü döndürsün. Sonuca yazmak <code>TypeError</code> versin; sonradan <code>d</code>\'yi değiştirmek de sonucu etkilemesin.</p>',
         start='from types import MappingProxyType\n\n\ndef ayar_kilitle(d):\n    # TODO: d\'nin kopyasını al (dict(d)), MappingProxyType ile salt okunur yap\n    return d\n\n\nham = {"ucretsiz_esik": 750, "kargo_ucreti": 49.9}\nAYAR = ayar_kilitle(ham)\nprint(AYAR["ucretsiz_esik"])\n',
         sol='from types import MappingProxyType\n\n\ndef ayar_kilitle(d):\n    return MappingProxyType(dict(d))   # Python 3.15: return frozendict(d)\n\n\nham = {"ucretsiz_esik": 750, "kargo_ucreti": 49.9}\nAYAR = ayar_kilitle(ham)\nprint(AYAR["ucretsiz_esik"])\n',
         tests='_h = {"ucretsiz_esik": 750, "kargo_ucreti": 49.9}\n_a = ayar_kilitle(_h)\nassert _a["ucretsiz_esik"] == 750 and len(_a) == 2, "ayarlar okunabilmeli"\ntry:\n    _a["ucretsiz_esik"] = 0\nexcept TypeError:\n    pass\nelse:\n    raise AssertionError("ayara yazmak TypeError vermeli: salt okunur görünüm döndür (MappingProxyType)")\n_h["ucretsiz_esik"] = 0\nassert _a["ucretsiz_esik"] == 750, "kaynak sözlük sonradan değişince kilitli ayar değişmemeli; önce kopyala: dict(d)"\nassert _a is not _h, "aynı sözlüğü değil, kopyanın görünümünü döndür"\n',
         hints=['MappingProxyType(sozluk) sözlüğün salt okunur görünümünü verir.', 'Görünüm arkadaki sözlüğü izler; bağı koparmak için önce dict(d) ile kopyala.'],
         why='MappingProxyType yazmayı engeller ama arkadaki sözlüğe bağlıdır; dict(d) ile kopyalamak bu bağı koparır. 3.15\'teki frozendict(d) ikisini birden yapar ve üstelik hash\'lenebilir, yani sözlük anahtarı ya da önbellek argümanı olabilir. Görünüm hash\'lenemez.'),
    dict(t='code', id='python-315-7', stage='Hata avı',
         q='<p><code>guncelle(kayit, telefon)</code> şöyle çalışmalı: telefon <b>verilmezse</b> eski numara kalsın, <code>None</code> verilirse numara silinsin (<code>None</code> yazılsın), başka bir değer verilirse o yazılsın. Şimdiki kod <code>None</code> ile "verilmedi"yi ayıramıyor. Python 3.15\'te <code>EKSIK = sentinel("EKSIK")</code> yazardın; burada (3.12) aynı işi <code>EKSIK = object()</code> görür. Modül düzeyinde <code>EKSIK</code> tanımla, varsayılanı <code>EKSIK</code> yap ve <code>is</code> ile denetle. Fonksiyon verilen kaydı değiştirmesin, yeni sözlük döndürsün.</p>',
         start='def guncelle(kayit, telefon=None):\n    yeni = dict(kayit)\n    if telefon is not None:\n        yeni["telefon"] = telefon\n    return yeni\n\n\nmusteri = {"ad": "Ece", "telefon": "0532 000 00 00"}\nprint(guncelle(musteri))\nprint(guncelle(musteri, telefon=None))\n',
         sol='EKSIK = object()   # Python 3.15: EKSIK = sentinel("EKSIK")\n\n\ndef guncelle(kayit, telefon=EKSIK):\n    yeni = dict(kayit)\n    if telefon is not EKSIK:\n        yeni["telefon"] = telefon\n    return yeni\n\n\nmusteri = {"ad": "Ece", "telefon": "0532 000 00 00"}\nprint(guncelle(musteri))\nprint(guncelle(musteri, telefon=None))\n',
         tests='_m = {"ad": "Ece", "telefon": "0532 000 00 00"}\nassert guncelle(_m) == _m, "telefon verilmezse eski numara kalmalı"\nassert guncelle(_m, telefon=None)["telefon"] is None, "telefon=None numarayı silmeli (None yazmalı)"\nassert guncelle(_m, telefon="0555 111 11 11")["telefon"] == "0555 111 11 11", "verilen numara yazılmalı"\nassert _m["telefon"] == "0532 000 00 00", "verilen kayıt değişmemeli; dict(kayit) ile kopyala"\nassert guncelle({"ad": "Can"}) == {"ad": "Can"}, "telefonu olmayan kayda telefon alanı eklenmemeli"\nassert "EKSIK" in globals() and EKSIK is not None, "modül düzeyinde EKSIK adında ayrı bir nesne tanımla"\nimport inspect as _i\nassert _i.signature(guncelle).parameters["telefon"].default is EKSIK, "telefon parametresinin varsayılanı EKSIK olmalı"\n',
         hints=['Fonksiyonun üstüne EKSIK = object() yaz.', 'def guncelle(kayit, telefon=EKSIK): ve içeride if telefon is not EKSIK:'],
         why='None burada anlamlı bir değer (numarayı sil), bu yüzden "verilmedi" için ayrı bir işaret gerekir. object() her çağrıldığında yeni ve tekil bir nesne üretir; is ile karşılaştırma yalnız o nesneyi tanır. 3.15\'teki sentinel("EKSIK") aynı işi okunur bir adla ve kopyalamaya dayanıklı biçimde yapar.'),
    dict(t='code', id='python-315-8', stage='Kendin yaz',
         q='<p>Python 3.15\'te <code>[*s for s in sepetler]</code> listelerin listesini düzleştirir, <code>{**d for d in sozlukler}</code> sözlükleri birleştirir. Bu sayfadaki 3.12\'de bu yazım <code>SyntaxError</code> verir. Aynı işi 3.12 karşılığıyla yaz:</p><ul><li><code>duzlestir(sepetler)</code>: iç listelerdeki ürünleri sırayla tek listede döndürsün.</li><li><code>birlestir(sozlukler)</code>: sözlükleri tek sözlükte birleştirsin; aynı anahtarda <b>sonraki</b> sözlüğün değeri kazansın.</li></ul><p>İkisini de tek bir comprehension ile, iç içe iki <code>for</code> kullanarak yaz.</p>',
         start='def duzlestir(sepetler):\n    # Python 3.15: return [*s for s in sepetler]\n    pass\n\n\ndef birlestir(sozlukler):\n    # Python 3.15: return {**d for d in sozlukler}\n    pass\n\n\nprint(duzlestir([["elma", "armut"], [], ["elma"]]))\nprint(birlestir([{"kargo": 49}, {"indirim": 10}, {"kargo": 0}]))\n',
         sol='def duzlestir(sepetler):\n    return [urun for s in sepetler for urun in s]\n\n\ndef birlestir(sozlukler):\n    return {k: v for d in sozlukler for k, v in d.items()}\n\n\nprint(duzlestir([["elma", "armut"], [], ["elma"]]))\nprint(birlestir([{"kargo": 49}, {"indirim": 10}, {"kargo": 0}]))\n',
         tests='assert duzlestir([["elma", "armut"], [], ["elma"]]) == ["elma", "armut", "elma"], "iç listelerin elemanları sırayla tek listede olmalı"\nassert duzlestir([]) == [], "boş girdide boş liste"\nassert duzlestir([(1, 2), range(3, 5)]) == [1, 2, 3, 4], "her yinelenebilir iç öğe açılmalı"\nassert birlestir([{"kargo": 49}, {"indirim": 10}, {"kargo": 0}]) == {"kargo": 0, "indirim": 10}, "aynı anahtarda sonraki sözlük kazanmalı"\nassert list(birlestir([{"b": 1}, {"a": 2}])) == ["b", "a"], "anahtarlar ilk görüldükleri sırayla gelmeli"\nassert birlestir([]) == {}, "boş girdide boş sözlük"\nassert __kod__.count("for") >= 4, "ikisini de iç içe iki for\'lu comprehension ile yaz"\n',
         hints=['Düzleştirme: [urun for s in sepetler for urun in s]. for\'lar normal döngüdeki sırayla yazılır.', 'Birleştirme: {k: v for d in sozlukler for k, v in d.items()}; sonraki atama öncekinin üzerine yazar.'],
         why='İç içe comprehension, 3.15\'teki yıldızlı yazımın birebir karşılığıdır: önce dış döngü, sonra iç döngü. Sözlükte aynı anahtara sonradan yapılan atama öncekini ezer, bu yüzden son sözlük kazanır; anahtarın yeri ise ilk göründüğü yerde kalır. itertools.chain.from_iterable(sepetler) de düzleştirir ve büyük veride listeyi bellekte kurmadan akıtır.'),
]

FAQ = [
    ('Bilgisayarıma hemen Python 3.15 kurmalı mıyım?',
     'Yeni proje başlatıyorsan evet; 3.15 en güncel kararlı sürüm. İş yerindeki projeyi yükseltmeden önce bağımlılıkların 3.15 tekerleklerinin (wheel) çıktığını denetle ve testleri 3.15 ile çalıştır. Bu derslerdeki kodlar 3.12 ile yazıldı ve 3.15\'te de çalışır.'),
    ('lazy import her şeyi hızlandırır mı?',
     'Yalnız açılışı. Modül yine yüklenir, sadece daha sonra; programın her çalışmasında kullandığın modül için kazanç yoktur. En çok yarayan yer, birçok alt komutu olan ve her çalışmada küçük bir kısmını kullanan komut satırı araçlarıdır.'),
    ('frozendict varken MappingProxyType\'ı neden öğreneyim?',
     'Kütüphane ve iş yeri kodu yıllarca 3.12 ve öncesini destekler; o kodu okurken MappingProxyType ile karşılaşırsın. Ayrıca görünümün arkadaki sözlüğü izlemesi bazen istenen davranıştır: bir sınıfın iç sözlüğünü dışarıya salt okunur açmak gibi.'),
]

MISTAKES = [
    ('def oku():\n    lazy import json\n    return json.load(open("a.json"))',
     'lazy import json\n\ndef oku():\n    return json.load(open("a.json"))',
     'lazy yalnız modülün en üst düzeyinde yazılabilir; fonksiyon içinde SyntaxError verir. Fonksiyonun içindeki normal import zaten tembeldir.'),
    ('if isinstance(ayar, dict):\n    ...',
     'from collections.abc import Mapping\nif isinstance(ayar, Mapping):\n    ...',
     'frozendict dict\'in alt sınıfı değildir; dict denetimi frozendict\'i ve MappingProxyType\'ı reddeder.'),
    ('def guncelle(kayit, telefon=None):\n    if telefon is not None: ...',
     'EKSIK = object()   # 3.15: sentinel("EKSIK")\ndef guncelle(kayit, telefon=EKSIK):\n    if telefon is not EKSIK: ...',
     'None anlamlı bir değerse "verilmedi" için ayrı bir işaret nesnesi kullan.'),
]


def ex_js(e):
    alan = []
    for k in ('t', 'id', 'stage'):
        alan.append(f'{k}: {js(e[k])}')
    if e['t'] == 'code':
        alan.append('diff: 1' if e['stage'] == 'Rehberli' else 'diff: 2')
    alan.append(f'q: {js(e["q"])}')
    if e['t'] == 'mc':
        alan.append(f'o: {liste(e["o"])}')
        alan.append(f'a: {e["a"]}')
    else:
        for k in ('start', 'sol', 'tests'):
            alan.append(f'{k}: {js(e[k])}')
        alan.append(f'hints: {liste(e["hints"])}')
    alan.append(f'why: {js(e["why"])}')
    return '      { ' + ',\n        '.join(alan) + ' }'


def main():
    assert '`' not in GOVDE and '${' not in GOVDE
    goals = [
        'lazy import ile importu ilk kullanıma ertelemeyi, kısıtlarını ve 3.12\'deki karşılığını açıklayabilirim',
        'frozendict ile dict ve MappingProxyType arasındaki farkları (değişmezlik, hash, isinstance) bilirim',
        'None anlamlı olduğunda "değer verilmedi" durumunu sentinel (3.12\'de object()) ile ayırabilirim',
        'Comprehension içinde yıldızla açmayı okuyup 3.12\'de iç içe comprehension ile aynı sonucu yazabilirim',
        'Bir yeniliğin sözdizimi mi yoksa yerleşik ad mı olduğuna bakarak eski Python sürümlerinde nasıl kırılacağını öngörebilirim',
    ]
    s = []
    s.append("/* Kesit Python — v2/o1: Python 3.15'te yeni (PEP 810 lazy import, 814 frozendict, 661 sentinel, 798 yıldızla açma). Üreteç: uretec/py315/python_315.py */")
    s.append('(function (W) {\n\'use strict\';\nconst L = W.PY_LESSONS = W.PY_LESSONS || [];\nL.push(\n  {')
    s.append("    id: 'python-315',\n    lv: 'orta',\n    mod: 'Pythonic kod',\n    min: 30,\n    needs: [],")
    s.append("    title: " + js("Python 3.15'te yeni: lazy import, frozendict, sentinel ve comprehension içinde yıldız") + ",")
    s.append("    sum: " + js("9 Ekim 2026'da çıkan Python 3.15'in dört yeniliğini okursun: açık tembel import (PEP 810), değişmez sözlük frozendict (PEP 814), tekil işaret nesnesi sentinel (PEP 661) ve comprehension içinde * ile açma (PEP 798). Bu sayfadaki motor Python 3.12 olduğu için 3.15 kodları burada çalışmaz; alıştırmalar aynı işi 3.12'de yazdırır.") + ",")
    s.append('    goals: ' + liste(goals, '    ') + ',')
    s.append('    body: `' + GOVDE + '`,')
    s.append('    ex: [\n' + ',\n'.join(ex_js(e) for e in EX) + '\n    ],')
    s.append('    faq: [\n' + ',\n'.join(f'      {{ q: {js(q)},\n        a: {js(a)} }}' for q, a in FAQ) + '\n    ],')
    s.append('    mistakes: [\n' + ',\n'.join(f'      {{ bad: {js(b)},\n        good: {js(g)},\n        why: {js(w)} }}' for b, g, w in MISTAKES) + '\n    ]')
    s.append('  }\n);\n})(window);\n')
    open(HEDEF, 'w', encoding='utf-8').write('\n'.join(s))
    print('yazıldı:', os.path.relpath(HEDEF, KOK), len(EX), 'alıştırma')


if __name__ == '__main__':
    main()
