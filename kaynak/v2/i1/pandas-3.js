/* Kesit Python — v2/i1: pandas 3'te ne değişti (Copy-on-Write, str türü, inplace, pd.col, tarih çözünürlüğü) */
(function (W) {
'use strict';
const L = W.PY_LESSONS = W.PY_LESSONS || [];
L.push(
  {
    id: 'pandas-3',
    lv: 'ileri',
    mod: 'Veri Bilimi Araçları',
    min: 45,
    needs: ['pandas'],
    title: 'pandas 3\'te ne değişti: Copy-on-Write, str türü, inplace ve pd.col',
    sum: 'Bilgisayarındaki pandas 3.x ile bu sayfadaki pandas 2.2 arasındaki farklar: zincirleme atamanın sessizce etkisiz kalması, varsayılan str türü, pandas 3.1\'de kullanımdan kalkan inplace, pd.col ifadeleri, DataFrame.select ve tarih sütunlarının nanosaniyeden mikrosaniyeye geçmesi. İki sürümde de aynı sonucu veren kod yazma alışkanlığı.',
    goals: [
      'Copy-on-Write yüzünden etkisiz kalan zincirleme atamayı tanıyıp .loc ile tek adımda yazabilirim',
      'pandas 3\'ün varsayılan str türünü bilerek metin sütunlarını iki sürümde de aynı sonucu verecek biçimde seçebilirim',
      'inplace=True kullanan kodu atamalı zincire çevirip Pandas4Warning uyarılarını temizleyebilirim',
      'pd.col ifadelerinin, DataFrame.select ve filter(cond=...) yöntemlerinin ne işe yaradığını ve pandas 2.2\'deki karşılıklarını açıklayabilirim',
      'Tarih sütunlarının pandas 3\'te [us] çözünürlükte geldiğini bilip epoch dönüşümünü ve tür seçimini iki sürümde de doğru yapabilirim',
      'Eski bir analiz betiğini pandas 3\'e taşırken neleri, hangi sırayla denetleyeceğimi bilirim'
    ],
    body: `<h2>Neden bu ders?</h2>
<p>Bu sayfadaki Python motoru (Pyodide) <b>pandas 2.2</b> kullanır. Kendi bilgisayarına bugün <code>pip install pandas</code> yazarsan <b>pandas 3.x</b> gelir: 3.0 Ocak 2026'da, 3.1 Ekim 2026'da çıktı. Bu derslerdeki alıştırmalar iki sürümde de aynı sonucu verecek biçimde yazıldı. Ama iş yerinde eline geçecek eski betikler öyle değil: Anadolu Market'in 2023'te yazılmış aylık ciro raporu pandas 3'te hata vermeden çalışır, ama bir sütunu <b>sessizce</b> güncellemeyebilir. Bu ders, o tür sürprizleri önceden tanıman için.</p>
<div class="tbl-wrap"><table>
<tr><th>Değişiklik</th><th>Sürüm</th><th>Kodunu nasıl etkiler?</th></tr>
<tr><td>Copy-on-Write (CoW) her zaman açık</td><td>3.0</td><td>Zincirleme atama artık asıl tabloyu hiç değiştirmez</td></tr>
<tr><td>Metin sütunları varsayılan <code>str</code> türü</td><td>3.0</td><td><code>dtype == object</code> kontrolü metin sütunlarını kaçırır; <code>select_dtypes("object")</code> uyarı verir</td></tr>
<tr><td><code>pd.col()</code> ifadeleri</td><td>3.0</td><td><code>assign</code> ve <code>loc</code> içinde lambda yerine okunur ifade</td></tr>
<tr><td><code>DataFrame.select()</code>, <code>filter(cond=...)</code></td><td>3.1</td><td>Polars'a benzer sütun seçme ve satır süzme</td></tr>
<tr><td>11 yöntemde <code>inplace</code> kullanımdan kalktı</td><td>3.1</td><td>Her çağrıda <code>Pandas4Warning</code>; pandas 4.0'da silinecek</td></tr>
<tr><td>Metinden okunan tarihler <code>datetime64[us]</code></td><td>3.0</td><td><code>astype("int64")</code> nanosaniye değil mikrosaniye sayısı verir</td></tr>
<tr><td>Sayıdan kurulan tarihler de <code>[us]</code> (<code>unit="s"</code> dahil)</td><td>3.1</td><td>Epoch saniyesinden tarih kurup geri çeviren kod 1000 kat sapar</td></tr>
</table></div>

<h2>1. Copy-on-Write: zincirleme atama sessizce boşa gider</h2>
<p>Copy-on-Write (yazınca kopyala) şu demektir: bir DataFrame'den seçtiğin her parça, sen ona yazana kadar bellek paylaşır; yazdığın an kendi kopyasını alır. Sonuç: bir parçaya yazmak <b>asıl tabloyu asla değiştirmez</b>. pandas 2'de bu durum bazen işe yarıyor, bazen <code>SettingWithCopyWarning</code> veriyordu. pandas 3'te hiç işe yaramaz.</p>
<pre class="code"># pandas 3: asıl tablo DEĞİŞMEZ (ChainedAssignmentError uyarısı)
siparis[siparis["sehir"] == "İzmir"]["kargo"] = 0</pre>
<p>Doğrusu tek adımda <code>.loc[satır_koşulu, sütun]</code> ile yazmaktır. Bu kalıp her sürümde aynı çalışır:</p>
<pre class="py">import pandas as pd

siparis = pd.DataFrame({
    "sehir": ["İzmir", "Ankara", "İzmir", "Bursa"],
    "tutar": [420, 150, 980, 300],
    "kargo": [39, 39, 39, 39],
})

# İzmir'e kargo bedava kampanyası: koşul ve sütun TEK .loc çağrısında
siparis.loc[siparis["sehir"] == "İzmir", "kargo"] = 0
print(siparis)
print("Toplam kargo geliri:", siparis["kargo"].sum())</pre>
<p>Bir fonksiyon, kendisine verilen tabloyu değiştirmemeli. Önce <code>copy()</code> al, sonra kopyaya yaz. CoW sayesinde <code>copy()</code> artık ucuzdur: gerçek kopyalama yalnız yazdığında olur.</p>
<pre class="py">import pandas as pd

def kampanya_uygula(df, sehir):
    sonuc = df.copy()
    sonuc.loc[sonuc["sehir"] == sehir, "kargo"] = 0
    return sonuc

siparis = pd.DataFrame({"sehir": ["İzmir", "Ankara"], "kargo": [39, 39]})
yeni = kampanya_uygula(siparis, "İzmir")
print("yeni:", yeni["kargo"].tolist(), "| asıl:", siparis["kargo"].tolist())</pre>
<div class="warn"><b>Sütunu seçip yerinde güncellemek de zincirdir</b><code>df["fiyat"].fillna(0, inplace=True)</code> ya da <code>df["fiyat"].replace(...)</code> sonucunu atamamak, pandas 3'te asıl tabloyu değiştirmez. Her zaman sonucu geri ata: <code>df["fiyat"] = df["fiyat"].fillna(0)</code>.</div>

<h2>2. Varsayılan str türü</h2>
<p>pandas 2'de metin sütunlarının türü <code>object</code> idi: içine her şey konabilen genel bir kutu. pandas 3'te metin sütunları kendi türünü alır: <code>str</code>. Sütun yalnız metin ve eksik değer tutar, eksik değer <code>NaN</code> olarak görünür. Sorun, eski kodda sık görülen şu kontrollerdedir:</p>
<pre class="code"># pandas 3'te False: metin sütununun türü artık str
if df["sehir"].dtype == object: ...

# pandas 3.1 metin sütunlarını şimdilik yine seçer ama uyarı verir;
# bu geriye uyumluluk ileride kalkacak ve sütunlar sessizce dışarıda kalacak
metinler = df.select_dtypes(include="object").columns</pre>
<p>İki sürümde de uyarısız ve aynı sonucu veren yol, pandas'ın geçiş kılavuzunun da önerdiği gibi iki türü birlikte istemektir: <code>select_dtypes(include=["object", "string"])</code>. pandas 2.2'de metin <code>object</code> türündedir, pandas 3'te <code>"string"</code> seçimi <code>str</code> sütunlarını da kapsar:</p>
<pre class="py">import pandas as pd

musteri = pd.DataFrame({
    "ad": ["Ece", "Can", None],
    "sehir": ["İzmir", "Bursa", "Ankara"],
    "yas": [31, 45, 28],
    "kayit": pd.to_datetime(["2025-01-10", "2025-03-02", "2025-06-18"]),
})

print(musteri.dtypes.astype(str).to_dict())
metin = list(musteri.select_dtypes(include=["object", "string"]).columns)
print("Metin sütunları:", metin)

# Tuzak: pandas 2.2'de eksik değer içeren object sütununu metin saymaz
print("is_string_dtype:", [s for s in musteri.columns if pd.api.types.is_string_dtype(musteri[s])])</pre>
<p>Son satır bir tuzağı gösterir: <code>pd.api.types.is_string_dtype</code> pandas 3'te iki metin sütununu da bulur, ama pandas 2.2'de içinde <code>None</code> olan <code>ad</code> sütununu metin saymaz. Bu sayfada çalıştırınca yalnız <code>sehir</code> görürsün. Sürüm farkına dayanıklı seçim için <code>select_dtypes(include=["object", "string"])</code> kullan.</p>
<div class="tip"><b>Neden önemli?</b>Metin sütunlarını bulup kırpan, büyük harfe çeviren ya da maskeleyen bir temizlik fonksiyonu <code>dtype == object</code> kontrolü yapıyorsa, pandas 3'te hiçbir sütunu işlemez ve hata da vermez. Rapor "temizlendi" görünür, ama veri temizlenmemiştir. <code>select_dtypes("object")</code> kullanan kod da aynı sona gidiyor: bugün yalnız uyarı veriyor.</div>

<h2>3. inplace kullanımdan kalktı (pandas 3.1)</h2>
<p><code>drop</code>, <code>rename</code>, <code>sort_values</code>, <code>reset_index</code>, <code>set_index</code>, <code>dropna</code>, <code>drop_duplicates</code> gibi 11 yöntemde <code>inplace=True</code>, pandas 3.1'den beri her çağrıda <code>Pandas4Warning</code> verir; pandas 4.0'da kaldırılacak. <code>inplace</code> zaten hız kazandırmıyordu: arka planda yine yeni nesne üretiliyordu. Düzeltmesi mekaniktir: sonucu ata. Birden çok adım varsa zincir kur:</p>
<pre class="code"># ESKİ (pandas 3.1'de her satır uyarı verir)
df.drop_duplicates(inplace=True)
df.rename(columns={"Tutar": "tutar"}, inplace=True)
df.sort_values("tutar", ascending=False, inplace=True)
df.reset_index(drop=True, inplace=True)</pre>
<pre class="py">import pandas as pd

ham = pd.DataFrame({"Siparis": [3, 1, 3, 2], "Tutar": [120, 80, 120, 300]})

temiz = (
    ham.drop_duplicates()
       .rename(columns={"Siparis": "siparis", "Tutar": "tutar"})
       .sort_values("tutar", ascending=False)
       .reset_index(drop=True)
)
print(temiz)</pre>

<h2>4. pd.col, select ve filter(cond=...)</h2>
<p>pandas 3.0, sütunu bir <b>ifade</b> (expression) olarak yazmayı getirdi: <code>pd.col("tutar") * 1.2</code>. Lambda'nın yerini alır ve Polars ya da SQL bilenlere tanıdık gelir. 3.1 bunu iki yönteme taşıdı: sütun seçip hesaplayan <code>DataFrame.select()</code> ve satır süzen <code>filter(cond=...)</code>. Bu sayfadaki pandas 2.2'de bu sözdizimi yok; aşağıdaki kutu yalnız kendi bilgisayarında çalışır:</p>
<pre class="code"># pandas 3.1+ (kendi bilgisayarında)
import pandas as pd
rapor = (
    siparis
    .assign(kdvli=pd.col("tutar") * 1.2)
    .filter(cond=pd.col("tutar") &gt; 200)
    .select("sehir", "kdvli", kargo_payi=pd.col("kargo") / pd.col("tutar"))
)</pre>
<p>Aynı zinciri pandas 2.2'de lambda ve <code>loc</code> ile yazarsın. Sonuç birebir aynıdır; bu yüzden ikisini de okuyabilmen yeter:</p>
<pre class="py">import pandas as pd

siparis = pd.DataFrame({
    "sehir": ["İzmir", "Ankara", "İzmir", "Bursa"],
    "tutar": [420, 150, 980, 300],
    "kargo": [0, 39, 0, 39],
})

rapor = (
    siparis
    .assign(kdvli=lambda d: d["tutar"] * 1.2)
    .loc[lambda d: d["tutar"] &gt; 200]
    .assign(kargo_payi=lambda d: d["kargo"] / d["tutar"])
    [["sehir", "kdvli", "kargo_payi"]]
)
print(rapor.round(3))</pre>
<div class="warn"><b>filter iki farklı iş yapar</b>Eski <code>filter(items=..., like=..., regex=...)</code> sütun ya da satır <b>etiketlerini</b> seçer. Yeni <code>filter(cond=...)</code> satırları <b>değere göre</b> süzer. <code>df.filter([True, False])</code> gibi konum bazlı bir boolean listesi hâlâ etiket seçimi sayılır; maskeyi her zaman <code>cond=</code> ile ver.</div>

<h2>5. Tarih sütunları artık mikrosaniye: [us]</h2>
<p>Bir tarih sütunu içeride "1970-01-01'den bu yana kaç birim geçti" diye tek bir tam sayı olarak saklanır. Birimin adı <b>çözünürlüktür</b> (resolution). pandas 2'de bu birim her zaman nanosaniyeydi: <code>datetime64[ns]</code>. pandas 3.0'dan beri metinden okunan tarihler <b>mikrosaniye</b> çözünürlükte gelir: <code>datetime64[us]</code>. pandas 3.1 aynı kuralı sayıdan kurulan tarihlere de uyguladı; <code>pd.to_datetime(saniyeler, unit="s")</code> artık <code>[us]</code> döndürür.</p>
<p>Neden değişti? 64 bitlik bir sayıyla nanosaniye sayınca ancak 1677 ile 2262 yılları arasını tutabiliyorsun. 1500 yılından bir arşiv kaydı ya da 2300'e uzanan bir kira sözleşmesi <code>OutOfBoundsDatetime</code> hatası veriyordu. Mikrosaniye ile aralık yüz binlerce yıla çıkar ve günlük işte mikrosaniyeden ince bir ayrıma neredeyse hiç gerek olmaz.</p>
<div class="tbl-wrap"><table>
<tr><th>Kod</th><th>pandas 2.2 (bu sayfa)</th><th>pandas 3.1 (bilgisayarın)</th></tr>
<tr><td><code>pd.to_datetime(s).dtype</code></td><td><code>datetime64[ns]</code></td><td><code>datetime64[us]</code></td></tr>
<tr><td><code>pd.to_datetime(sayilar, unit="s").dtype</code></td><td><code>datetime64[ns]</code></td><td><code>datetime64[us]</code></td></tr>
<tr><td><code>.astype("int64")</code> ile 1 Aralık 2026 08:30</td><td>1796113800000000000</td><td>1796113800000000</td></tr>
<tr><td><code>select_dtypes("datetime64[ns]")</code></td><td>tarih sütununu seçer</td><td>seçmez (3.1'de yalnız ns sütunları)</td></tr>
</table></div>
<p>Tarihleri karşılaştırmak, sıralamak, <code>.dt.month</code> almak, iki tarihi çıkarmak, <code>merge</code> ve <code>concat</code> etkilenmez: pandas farklı çözünürlükleri kendisi eşler. Sorun, tarihi <b>ham sayıya</b> çevirdiğin yerde çıkar. Eski betiklerde sık görülen kalıp şudur:</p>
<pre class="code"># pandas 2'de doğru, pandas 3'te 1000 kat küçük sonuç verir
siparis["epoch"] = siparis["zaman"].astype("int64") // 10**9</pre>
<p>Hata vermez; yalnız 1,79 milyar yerine 1,79 milyon üretir. Bu sayı bir API'ye ya da veritabanına gidiyorsa tarih 1970'in ocak ayına düşer. İki sürümde de aynı sonucu veren yol, birimi <b>kendin söylemektir</b>: <code>.dt.as_unit("s")</code> sütunu saniye çözünürlüğüne çevirir, sonra tam sayıya geçersin.</p>
<pre class="py">import pandas as pd

siparis = pd.DataFrame({
    "no": [1001, 1002],
    "zaman": pd.to_datetime(["2026-12-01 08:30", "2026-12-02 17:45"]),
})
print("çözünürlük:", siparis["zaman"].dtype)

# birimi açıkça söyle: iki sürümde de saniye cinsinden aynı sayı
siparis["epoch"] = siparis["zaman"].dt.as_unit("s").astype("int64")
print(siparis)</pre>
<p>Tür seçerken de birimi bağlama. <code>select_dtypes("datetime64")</code> birimsiz yazıldığında her çözünürlükteki tarih sütununu seçer:</p>
<pre class="py">import pandas as pd

df = pd.DataFrame({
    "teslim": pd.to_datetime(["2026-12-01", "2026-12-03"]),
    "adet": [3, 5],
})
print(list(df.select_dtypes("datetime64").columns))</pre>
<div class="warn"><b>Ters yön de aynı tuzağa düşer</b>Elindeki sayılar milisaniye ise <code>pd.to_datetime(ms, unit="ms")</code> yaz; birimi atlayıp sayıyı nanosaniye sanılmasına bırakma. Sonra çözünürlüğü merak edersen <code>.dt.unit</code> ile sor.</div>

<h2>6. Eski bir betiği pandas 3'e taşımak</h2>
<div class="steps-list"><ol>
<li>Sanal ortamda pandas 3.1'i kur ve betiği uyarılar hataya dönecek biçimde çalıştır: <code>python -W error::FutureWarning -W error::DeprecationWarning rapor.py</code>.</li>
<li><code>inplace=True</code> geçen her satırı atamaya çevir (arama: <code>inplace=True</code>).</li>
<li><code>df[...][...] =</code> ve sonucu atanmayan <code>df["x"].fillna(...)</code> gibi zincirleri <code>.loc</code> ya da atamayla yaz.</li>
<li><code>dtype == object</code> ve <code>select_dtypes("object")</code> kullanan yerleri <code>select_dtypes(include=["object", "string"])</code> ile değiştir.</li>
<li><code>astype("int64")</code>, <code>// 10**9</code>, <code>.view("int64")</code> ve <code>"datetime64[ns]"</code> geçen yerleri ara; tarihi sayıya çeviren her satırda birimi <code>.dt.as_unit(...)</code> ile açıkça söyle.</li>
<li>Çıktıyı eski sürümün çıktısıyla karşılaştır: aynı girdiyle iki CSV üret ve <code>pd.testing.assert_frame_equal</code> ile kıyasla. Fark yoksa taşıma bitti.</li>
</ol></div>

<section class="deep"><span class="eyebrow">Uzmanlaş</span>
<h3>Uyarıyı CI'da hataya çevir</h3>
<p>pandas 3.1'deki <code>Pandas4Warning</code> bir <code>DeprecationWarning</code> alt sınıfıdır. pytest'te <code>pyproject.toml</code> içine <code>filterwarnings = ["error::pandas.errors.Pandas4Warning"]</code> yazarsan, yeni eklenen her <code>inplace</code> testi kırar. Böylece ekip 4.0'a hazırlanırken geri adım atmaz.</p>
<h3>Uyarı senin kodundan mı, kütüphaneden mi?</h3>
<p>Uyarının yığın izi (stack trace) çoğu zaman kullandığın bir kütüphaneye çıkar. O durumda kendi kodunu değiştirmek işe yaramaz; kütüphanenin yeni sürümünü bekle ya da uyarıyı yalnız o modül için sustur: <code>warnings.filterwarnings("ignore", category=Pandas4Warning, module="eski_kutuphane")</code>.</p>
<h3>Bu sayfadaki motor ne zaman pandas 3'e geçecek?</h3>
<p>Tarayıcı motorunun yeni sürümü (Pyodide 314, Python 3.14) çıktı; geçiş planlanıyor. O zamana kadar bu derslerde iki sürümde de aynı çalışan kalıplar kullanılıyor: <code>.loc</code> ile atama, <code>inplace</code> yok, metin sütunu seçimi <code>select_dtypes(include=["object", "string"])</code> ile, tarihten sayıya geçiş <code>.dt.as_unit(...)</code> ile.</p>
</section>`,
    ex: [
      { t: 'mc',
        id: 'pandas-3-1',
        stage: 'Isınma',
        q: 'pandas 3.1 kurulu bir bilgisayarda <code>df.drop(columns=["not"], inplace=True)</code> çalıştırınca ne olur?',
        o: ['Sütun silinir ama Pandas4Warning uyarısı çıkar; pandas 4.0\'da bu kullanım kalkacak', 'TypeError verir; inplace parametresi 3.1\'de silindi', 'Sütun silinmez, hata da çıkmaz', 'Yalnız Copy-on-Write kapalıysa çalışır'],
        a: 0,
        why: 'pandas 3.1, inplace\'i 11 yöntemde kullanımdan kaldırdı (deprecation): kod hâlâ çalışır ama her çağrıda Pandas4Warning verir. Silinmesi 4.0\'da olacak. Düzeltme: df = df.drop(columns=["not"]). Copy-on-Write 3.0\'dan beri hep açıktır, kapatılamaz.' },
      { t: 'mc',
        id: 'pandas-3-2',
        stage: 'Isınma',
        q: 'pandas 3\'te <code>siparis[siparis["sehir"] == "İzmir"]["kargo"] = 0</code> satırından sonra <code>siparis</code> tablosunda ne değişir?',
        o: ['İzmir satırlarının kargosu 0 olur', 'Tüm satırların kargosu 0 olur', 'Hiçbir şey; atama ara kopyaya yapılır ve pandas uyarı verir', 'KeyError verir'],
        a: 2,
        why: 'Copy-on-Write ile ilk köşeli parantez yeni bir nesne üretir; ikinci atama o nesneye yazar ve asıl tablo değişmez. pandas bunun için ChainedAssignmentError uyarısı verir. Doğrusu: siparis.loc[siparis["sehir"] == "İzmir", "kargo"] = 0.' },
      { t: 'mc',
        id: 'pandas-3-3',
        stage: 'Isınma',
        q: 'Metin sütunlarını kırpan bir temizlik fonksiyonu her sütun için <code>if df[s].dtype == object:</code> kontrolü yapıyor. pandas 3\'te ne olur?',
        o: ['Her şey eskisi gibi çalışır', 'Metin sütunları str türünde olduğu için koşul False olur; fonksiyon hata vermeden hiçbir sütunu temizlemez', 'dtype karşılaştırması pandas 3\'te TypeError verir', 'Sayısal sütunlar da yanlışlıkla temizlenir'],
        a: 1,
        why: 'pandas 3\'te metin sütunlarının varsayılan türü str\'dir, object değil; karşılaştırma False döner ve hata çıkmaz. Bu yüzden sessiz bir hatadır. İki sürümde de çalışan seçim: df.select_dtypes(include=["object", "string"]).' },
      { t: 'code',
        id: 'pandas-3-4',
        stage: 'Rehberli',
        needs: ['pandas'],
        q: '<p>Anadolu Market İzmir\'e kargo bedava kampanyası başlatıyor. <code>kampanya(df)</code> fonksiyonunu yaz: <code>sehir</code> sütunu <code>"İzmir"</code> olan satırlarda <code>kargo</code> 0 olsun, diğer satırlar aynı kalsın. Fonksiyon <b>verilen tabloyu değiştirmesin</b>, yeni bir DataFrame döndürsün. Zincirleme atama (<code>df[...][...] = </code>) kullanma; <code>.loc</code> ile tek adımda yaz.</p>',
        start: 'import pandas as pd\n\ndef kampanya(df):\n    # önce kopya al, sonra .loc ile İzmir satırlarının kargosunu 0 yap\n    pass\n\nsiparis = pd.DataFrame({\n    "sehir": ["İzmir", "Ankara", "İzmir", "Bursa"],\n    "kargo": [39, 39, 49, 39],\n})\nprint(kampanya(siparis))\n',
        sol: 'import pandas as pd\n\ndef kampanya(df):\n    sonuc = df.copy()\n    sonuc.loc[sonuc["sehir"] == "İzmir", "kargo"] = 0\n    return sonuc\n\nsiparis = pd.DataFrame({\n    "sehir": ["İzmir", "Ankara", "İzmir", "Bursa"],\n    "kargo": [39, 39, 49, 39],\n})\nprint(kampanya(siparis))\n',
        tests: '_g = pd.DataFrame({"sehir": ["İzmir", "Ankara", "İzmir", "Bursa"], "kargo": [39, 39, 49, 39]})\n_s = kampanya(_g)\nassert isinstance(_s, pd.DataFrame), "kampanya bir DataFrame döndürmeli"\nassert _s["kargo"].tolist() == [0, 39, 0, 39], "İzmir satırlarının kargosu 0, diğerleri aynı olmalı: " + str(_s["kargo"].tolist())\nassert _g["kargo"].tolist() == [39, 39, 49, 39], "Verilen tablo değişmemeli; önce copy() al"\nassert ".loc" in __kod__, ".loc ile tek adımda ata"\n',
        hints: ['sonuc = df.copy() ile başla.', 'Koşul ve sütun aynı .loc çağrısına girer: sonuc.loc[koşul, "kargo"] = 0'],
        why: 'copy() sayesinde fonksiyon yan etki üretmez; .loc[koşul, sütun] ise tek adımlı atama olduğu için Copy-on-Write altında da asıl nesneye yazar. Bu kalıp pandas 2.2 ve 3.x\'te aynı sonucu verir.' },
      { t: 'code',
        id: 'pandas-3-5',
        stage: 'Kendin yaz',
        needs: ['pandas'],
        q: '<p>Eski bir betikte şu dört satır var ve pandas 3.1\'de her biri uyarı veriyor:</p><pre class="code">df.drop_duplicates(inplace=True)\ndf.rename(columns={"Tutar": "tutar"}, inplace=True)\ndf.sort_values("tutar", ascending=False, inplace=True)\ndf.reset_index(drop=True, inplace=True)</pre><p>Aynı işi yapan <code>temizle(df)</code> fonksiyonunu <b>inplace kullanmadan</b>, zincirle yaz ve yeni DataFrame döndür. Sonuçta yinelenen satır olmasın, sütun adı <code>tutar</code> olsun, tutar büyükten küçüğe sıralansın ve index 0\'dan başlasın.</p>',
        start: 'import pandas as pd\n\ndef temizle(df):\n    # drop_duplicates → rename → sort_values → reset_index zinciri\n    pass\n\nham = pd.DataFrame({"Siparis": [3, 1, 3, 2], "Tutar": [120, 80, 120, 300]})\nprint(temizle(ham))\n',
        sol: 'import pandas as pd\n\ndef temizle(df):\n    return (\n        df.drop_duplicates()\n          .rename(columns={"Tutar": "tutar"})\n          .sort_values("tutar", ascending=False)\n          .reset_index(drop=True)\n    )\n\nham = pd.DataFrame({"Siparis": [3, 1, 3, 2], "Tutar": [120, 80, 120, 300]})\nprint(temizle(ham))\n',
        tests: '_h = pd.DataFrame({"Siparis": [3, 1, 3, 2], "Tutar": [120, 80, 120, 300]})\n_t = temizle(_h)\nassert isinstance(_t, pd.DataFrame), "temizle bir DataFrame döndürmeli"\nassert "inplace" not in __kod__, "inplace kullanma; sonucu ata ya da zincir kur"\nassert list(_t.columns) == ["Siparis", "tutar"], "Sütunlar Siparis ve tutar olmalı: " + str(list(_t.columns))\nassert _t["tutar"].tolist() == [300, 120, 80], "Yinelenen satır silinmeli ve tutar büyükten küçüğe sıralanmalı: " + str(_t["tutar"].tolist())\nassert _t.index.tolist() == [0, 1, 2], "reset_index(drop=True) ile index 0, 1, 2 olmalı"\nassert len(_h) == 4, "Verilen tablo değişmemeli"\n',
        hints: ['Her yöntem yeni bir DataFrame döndürür; bir sonrakini onun üzerine çağır.', 'Uzun zinciri parantez içine alıp her yöntemi ayrı satıra yazabilirsin.'],
        why: 'inplace hız kazandırmaz ve pandas 3.1\'de kullanımdan kalktı. Zincir hem uyarısız çalışır hem de adımları yukarıdan aşağı okunur kılar; verilen tabloya da dokunmaz.' },
      { t: 'code',
        id: 'pandas-3-6',
        stage: 'Kendin yaz',
        needs: ['pandas'],
        q: '<p>Müşteri tablosundaki metin sütunlarının adlarını liste olarak döndüren <code>metin_sutunlari(df)</code> fonksiyonunu yaz. Fonksiyon pandas 2.2\'de (metin <code>object</code> türünde) ve pandas 3\'te (metin <code>str</code> türünde) aynı sonucu vermeli; eksik değer içeren metin sütununu da bulmalı. <code>dtype == object</code> kullanma; <code>select_dtypes</code> ile hem <code>"object"</code> hem <code>"string"</code> türünü iste. Sıra, tablodaki sütun sırası olsun.</p>',
        start: 'import pandas as pd\n\ndef metin_sutunlari(df):\n    # select_dtypes(include=[...]) ile iki türü birlikte iste, sütun adlarını liste yap\n    pass\n\nmusteri = pd.DataFrame({\n    "ad": ["Ece", "Can", None],\n    "yas": [31, 45, 28],\n    "sehir": ["İzmir", "Bursa", "Ankara"],\n    "puan": [4.5, 3.0, 5.0],\n})\nprint(metin_sutunlari(musteri))\n',
        sol: 'import pandas as pd\n\ndef metin_sutunlari(df):\n    return list(df.select_dtypes(include=["object", "string"]).columns)\n\nmusteri = pd.DataFrame({\n    "ad": ["Ece", "Can", None],\n    "yas": [31, 45, 28],\n    "sehir": ["İzmir", "Bursa", "Ankara"],\n    "puan": [4.5, 3.0, 5.0],\n})\nprint(metin_sutunlari(musteri))\n',
        tests: '_m = pd.DataFrame({"ad": ["Ece", "Can", None], "yas": [31, 45, 28], "sehir": ["İzmir", "Bursa", "Ankara"], "puan": [4.5, 3.0, 5.0], "kayit": pd.to_datetime(["2025-01-10", "2025-03-02", "2025-06-18"])})\n_r = metin_sutunlari(_m)\nassert list(_r) == ["ad", "sehir"], "Metin sütunları ad ve sehir olmalı: " + str(list(_r))\nassert "select_dtypes" in __kod__, "select_dtypes ile seç"\nassert "\\"string\\"" in __source__ or "\'string\'" in __source__, "include listesine \\"string\\" de ekle; yalnız \\"object\\" pandas 3\'te uyarı verir ve ileride metin sütunlarını kaçıracak"\nassert "==object" not in __source__.replace(" ", ""), "dtype == object kontrolü pandas 3\'te False döner"\n_m2 = _m.astype({"sehir": "string"})\nassert list(metin_sutunlari(_m2)) == ["ad", "sehir"], "string türündeki sütun da metin sayılmalı"\n',
        hints: ['df.select_dtypes(include=["object", "string"]) metin sütunlarını içeren bir DataFrame verir.', 'Sütun adlarını list(... .columns) ile listeye çevir.'],
        why: 'pandas 2.2\'de metin object türündedir; pandas 3\'te "string" seçimi str sütunlarını da kapsar. İkisini birlikte istemek her iki sürümde uyarısız aynı sonucu verir. pd.api.types.is_string_dtype ise pandas 2.2\'de None içeren object sütununu metin saymaz; bu yüzden bu görevde tuzaktır.' },
      { t: 'mc',
        id: 'pandas-3-7',
        stage: 'Isınma',
        q: 'Bilgisayarında pandas 3.1 var. <code>pd.to_datetime(pd.Series(["2026-12-01 08:30"])).astype("int64")</code> ne verir?',
        o: ['1796113800000000: 1970\'ten bu yana geçen mikrosaniye', '1796113800000000000: 1970\'ten bu yana geçen nanosaniye', '1796113800: 1970\'ten bu yana geçen saniye', 'TypeError; tarih tam sayıya çevrilemez'],
        a: 0,
        why: 'pandas 3.0\'dan beri metinden okunan tarihler datetime64[us] gelir; astype("int64") da o birimdeki sayıyı verir. pandas 2.2\'de aynı satır nanosaniye sayar ve 1000 kat büyük sonuç verir. Birimi sabitlemek için önce .dt.as_unit("s") ya da "ns" çağır.' },
      { t: 'mc',
        id: 'pandas-3-8',
        stage: 'Teşhis',
        q: 'Bir temizlik betiği tarih sütunlarını <code>df.select_dtypes("datetime64[ns]")</code> ile buluyor. pandas 3.1\'e geçince <code>teslim</code> sütunu artık hiç işlenmiyor, hata da yok. Neden ve doğrusu ne?',
        o: ['3.1\'de "datetime64[ns]" yalnız nanosaniye sütunlarını seçer; teslim [us] olduğu için dışarıda kalır. Birimsiz "datetime64" yaz', 'select_dtypes 3.1\'de kaldırıldı; filter kullanılmalı', 'teslim sütunu str türüne döndü; to_datetime yeniden çağrılmalı', 'Copy-on-Write yüzünden seçim kopyaya yapılıyor; .loc kullanılmalı'],
        a: 0,
        why: 'pandas 3.1, "datetime64[ns]" yazımını yalnız ns çözünürlüğü olarak yorumlar. Metinden okunan tarihler [us] olduğu için seçime girmez ve sessizce atlanır. select_dtypes("datetime64") her çözünürlüğü seçer ve pandas 2.2\'de de aynı çalışır.' },
      { t: 'code',
        id: 'pandas-3-9',
        stage: 'Kendin yaz',
        needs: ['pandas'],
        q: '<p>Anadolu Market sipariş zamanlarını kargo firmasının sistemine <b>epoch saniyesi</b> (1970-01-01 00:00\'dan bu yana geçen saniye, tam sayı) olarak gönderiyor. <code>epoch_saniye(zaman)</code> fonksiyonunu yaz: bir tarih Series\'i alsın, aynı sırada tam sayı (<code>int64</code>) Series döndürsün. Fonksiyon bu sayfadaki pandas 2.2\'de ve bilgisayarındaki pandas 3.1\'de <b>aynı sayıları</b> vermeli. Çözünürlüğe güvenip <code>10**9</code> ya da <code>10**6</code> ile bölme; birimi <code>.dt.as_unit</code> ile açıkça söyle.</p>',
        start: 'import pandas as pd\n\ndef epoch_saniye(zaman):\n    # birimi .dt.as_unit ile saniyeye çevir, sonra int64 yap\n    pass\n\nzaman = pd.to_datetime(pd.Series(["2026-12-01 08:30", "2026-12-02 17:45"]))\nprint(epoch_saniye(zaman).tolist())\n',
        sol: 'import pandas as pd\n\ndef epoch_saniye(zaman):\n    return zaman.dt.as_unit("s").astype("int64")\n\nzaman = pd.to_datetime(pd.Series(["2026-12-01 08:30", "2026-12-02 17:45"]))\nprint(epoch_saniye(zaman).tolist())\n',
        tests: '_z = pd.to_datetime(pd.Series(["2026-12-01 08:30", "2026-12-02 17:45", "1999-12-31 23:59"]))\n_r = epoch_saniye(_z)\nassert isinstance(_r, pd.Series), "Fonksiyon bir Series döndürmeli"\nassert str(_r.dtype) == "int64", "Sonuç int64 olmalı: " + str(_r.dtype)\nassert _r.tolist() == [1796113800, 1796233500, 946684740], "Epoch saniyeleri yanlış: " + str(_r.tolist())\n_n = epoch_saniye(_z.dt.as_unit("ns"))\n_u = epoch_saniye(_z.dt.as_unit("us"))\nassert _n.tolist() == _u.tolist() == [1796113800, 1796233500, 946684740], "ns ve us çözünürlüklü girdide aynı sonuç çıkmalı"\nassert "as_unit" in __kod__, "Birimi .dt.as_unit ile açıkça söyle"\n_k = __kod__.replace(" ", "")\nassert "10**9" not in _k and "10**6" not in _k and "1e9" not in _k, "Çözünürlüğe güvenip sabit sayıyla bölme; pandas 3\'te birim değişti"\n',
        hints: ['zaman.dt.as_unit("s") sütunu saniye çözünürlüğüne çevirir.', 'Ardından .astype("int64") ile 1970\'ten bu yana geçen saniyeyi tam sayı olarak alırsın.'],
        why: 'as_unit("s") birimi sabitler; girdi ns de olsa us da olsa astype("int64") artık saniye sayar. astype("int64") // 10**9 kalıbı pandas 2\'de doğruydu ama pandas 3\'te [us] sütunda 1000 kat küçük ve sessizce yanlış sonuç verir.' }
    ],
    faq: [
      { q: 'Bilgisayarımda pandas 2.2\'de kalsam olmaz mı?',
        a: 'Olur, ama uzun sürmez: pandas 3.1 Python 3.11–3.15 için yayımlanıyor, yeni kütüphaneler pandas 3\'ü varsayacak. En güvenli yol, bu dersteki kalıplarla iki sürümde de çalışan kod yazmak ve sürümü requirements.txt içinde açıkça sabitlemek (ör. pandas==3.1.1).' },
      { q: 'SettingWithCopyWarning\'i hiç görmeyecek miyim?',
        a: 'pandas 3\'te görmezsin; Copy-on-Write ile bu uyarı kaldırıldı. Onun yerine zincirleme atamada ChainedAssignmentError uyarısı çıkar. pandas 2.2\'de ise eski uyarı hâlâ görünür.' },
      { q: 'pd.col mu, lambda mı?',
        a: 'pandas 3 kullanan ekipte pd.col daha okunur ve Polars bilenler için tanıdıktır. Kod pandas 2.2\'de de çalışmak zorundaysa lambda kullan; sonuç aynıdır.' }
    ],
    mistakes: [
      { bad: 'df[df["sehir"] == "İzmir"]["kargo"] = 0',
        good: 'df.loc[df["sehir"] == "İzmir", "kargo"] = 0',
        why: 'Copy-on-Write ile zincirleme atama ara kopyaya yazar; asıl tablo değişmez. .loc tek adımda asıl tabloya yazar.' },
      { bad: 'df.sort_values("tutar", inplace=True)',
        good: 'df = df.sort_values("tutar")',
        why: 'pandas 3.1\'de inplace kullanımdan kalktı ve Pandas4Warning verir; zaten hız kazandırmıyordu.' },
      { bad: 'metinler = df.select_dtypes(include="object").columns',
        good: 'metinler = df.select_dtypes(include=["object", "string"]).columns',
        why: 'pandas 3\'te metin sütunları str türündedir; 3.1 bunları object seçimine şimdilik uyarıyla katıyor, ileride katmayacak. İki türü birlikte istemek iki sürümde de aynı sonucu verir.' },
      { bad: 'df["epoch"] = df["zaman"].astype("int64") // 10**9',
        good: 'df["epoch"] = df["zaman"].dt.as_unit("s").astype("int64")',
        why: 'pandas 3\'te metinden okunan tarihler [us] çözünürlüktedir; 10**9 ile bölmek 1000 kat küçük epoch üretir. as_unit birimi açıkça sabitler.' }
    ]
  }
);
})(window);
