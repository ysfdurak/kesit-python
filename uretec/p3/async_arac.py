#!/usr/bin/env python3
"""llm-async-arac dersi: Claude Messages API'de async tools (9 Aralık 2026).
Alan adları ve kurallar platform.claude.com belgelerinden (async-tools, make-tool-calls-async, async-tool-loop,
handle-async-tool-output-safely, async-tool-errors, Models API) 10 Aralık 2026'da okunarak yazıldı."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import C, M, T, pre, kod, yaz

# ---------- 1) Rehberli: 40 saniyelik stok sorgusu döngüsü
ORTAK1 = '''import copy

GELDI = "A result arrived."
HABER_YOK = "No news. The wait ended after {seconds} seconds."
CALISAN_YOK = "No call is running."
AZAMI_BEKLEME = 600

ARACLAR = [
    {"name": "stok_sorgula",
     "description": "Depodaki stoku ERP'den sorgular. Bir sorgu yaklaşık 40 saniye sürer.",
     "input_schema": {"type": "object", "properties": {"urun": {"type": "string"}}, "required": ["urun"]}},
    {"type": "wait_20261101", "name": "wait", "max_wait_seconds": AZAMI_BEKLEME},
]

class Saat:                      # gerçek zaman yerine: bekleme saati ileri alır
    def __init__(self):
        self.simdi = 0
    def ilerlet(self, sn):
        self.simdi += sn

class SahteClaude:               # Messages API yerine: hazır cevapları sırayla döndürür
    def __init__(self, cevaplar):
        self.cevaplar = list(cevaplar)
        self.gorulen = []
    def olustur(self, messages, tools):
        self.gorulen.append(copy.deepcopy(messages))
        return self.cevaplar.pop(0)

def metin(cevap):
    return "".join(b["text"] for b in cevap["content"] if b["type"] == "text")
'''
DONGU1_BAS = '''
def biten_sonuclar(calisan, saat):
    """Bitiş zamanı gelmiş işler için SON sonuç blokları; biten iş calisan'dan silinir."""
    sonuclar = []
    for kimlik in list(calisan):
        bitis, cikti = calisan[kimlik]
        if bitis <= saat.simdi:
            del calisan[kimlik]
            # 2) Son sonuç: tool_result, aynı tool_use_id, içerik = cikti, status YOK
            pass
    return sonuclar

def bekle_cevabi(gec_sonuc_var, calisan, gecen):
    # 3) Belgedeki üç metinden doğru olanı döndür (GELDI, HABER_YOK, CALISAN_YOK)
    pass

def calistir(model, soru, stok_sorgula, saat, sure=40, max_tur=8):
    mesajlar = [{"role": "user", "content": soru}]
    calisan = {}                                   # tool_use_id -> (bitiş zamanı, çıktı)
    for _ in range(max_tur):
        cevap = model.olustur(messages=mesajlar, tools=ARACLAR)
        mesajlar.append({"role": "assistant", "content": cevap["content"]})
        cagrilar = [b for b in cevap["content"] if b["type"] == "tool_use"]
        if not cagrilar:                           # Claude turu bitirdi
            if not calisan:
                return metin(cevap)
            saat.ilerlet(min(b for b, _ in calisan.values()) - saat.simdi)
            mesajlar.append({"role": "user", "content": biten_sonuclar(calisan, saat)})
            continue
        ilk = []
        for c in cagrilar:
            if c["name"] == "stok_sorgula":
                calisan[c["id"]] = (saat.simdi + sure, stok_sorgula(**c["input"]))
                # 1) Hemen cevap: status "running" olan tool_result; içerikte iş kimliği geçsin
                pass
        gecen = 0
        if calisan and all(c["name"] == "wait" for c in cagrilar):
            sinir = AZAMI_BEKLEME
            for c in cagrilar:
                if isinstance(c["input"].get("timeout_seconds"), int):
                    sinir = min(sinir, c["input"]["timeout_seconds"])
            en_erken = min(b for b, _ in calisan.values())
            gecen = min(en_erken - saat.simdi, sinir)
            saat.ilerlet(gecen)
        gec = biten_sonuclar(calisan, saat)
        for c in cagrilar:
            if c["name"] == "wait":
                ilk.append({"type": "tool_result", "tool_use_id": c["id"],
                            "content": bekle_cevabi(bool(gec), calisan, gecen)})
        mesajlar.append({"role": "user", "content": ilk + gec})
    raise RuntimeError("tur sınırı aşıldı")
'''
DONGU1 = DONGU1_BAS.replace('''            # 2) Son sonuç: tool_result, aynı tool_use_id, içerik = cikti, status YOK
            pass''', '''            sonuclar.append({"type": "tool_result", "tool_use_id": kimlik, "content": cikti})''').replace('''    # 3) Belgedeki üç metinden doğru olanı döndür (GELDI, HABER_YOK, CALISAN_YOK)
    pass''', '''    if gec_sonuc_var:
        return GELDI
    if calisan:
        return HABER_YOK.format(seconds=gecen)
    return CALISAN_YOK''').replace('''                # 1) Hemen cevap: status "running" olan tool_result; içerikte iş kimliği geçsin
                pass''', '''                ilk.append({"type": "tool_result", "tool_use_id": c["id"],
                            "content": f"Stok sorgusu başladı (iş {c['id']}), hâlâ sürüyor.",
                            "status": "running"})''')
assert DONGU1 != DONGU1_BAS and 'pass' not in DONGU1.split('def calistir')[1]
P1BAS, P1 = ORTAK1 + DONGU1_BAS, ORTAK1 + DONGU1
P1T = '''_n = []
def _stok(urun):
    _n.append(urun)
    return f"{urun}: Gebze 120 adet, Ankara 8 adet"
_K = lambda i, ad, g: {"type": "tool_use", "id": i, "name": ad, "input": g}
_Y = lambda t: {"type": "text", "text": t}
# A) çağrı, wait, son cevap
_s = Saat()
_m = SahteClaude([
    {"stop_reason": "tool_use", "content": [_K("toolu_1", "stok_sorgula", {"urun": "KAHVE-1"})]},
    {"stop_reason": "tool_use", "content": [_Y("Sorgu sürüyor."), _K("toolu_2", "wait", {})]},
    {"stop_reason": "end_turn", "content": [_Y("Gebze'de 120 adet var.")]},
])
_r = calistir(_m, "KAHVE-1 stokta var mı?", _stok, _s)
assert _r == "Gebze'de 120 adet var.", f"Son cevap dönmeli: {_r!r}"
_ilk = _m.gorulen[1][-1]
assert _ilk["role"] == "user" and len(_ilk["content"]) == 1, f"Çağrıdan hemen sonra tek sonuç gider: {_ilk}"
_b = _ilk["content"][0]
assert _b.get("type") == "tool_result" and _b.get("tool_use_id") == "toolu_1", f"Sonuç aynı tool_use_id ile döner: {_b}"
assert _b.get("status") == "running", f"İlk sonuç status: running olmalı (araç 40 sn sürüyor): {_b}"
assert "120" not in str(_b.get("content")), "running sonucun içeriği sonuç gibi okunmamalı"
assert "toolu_1" in str(_b.get("content")), "running içeriğinde iş kimliği geçmeli"
_ikinci = _m.gorulen[2][-1]["content"]
assert _s.simdi == 40, f"wait, iş bitene kadar (40 sn) beklemeli; saat: {_s.simdi}"
assert _ikinci[0] == {"type": "tool_result", "tool_use_id": "toolu_2", "content": "A result arrived."}, f"wait cevabı: {_ikinci[0]}"
assert len(_ikinci) == 2 and _ikinci[1].get("tool_use_id") == "toolu_1", f"Geç sonuç wait cevabıyla aynı mesajda: {_ikinci}"
assert "status" not in _ikinci[1] and "is_error" not in _ikinci[1], f"Son sonuçta status olmaz: {_ikinci[1]}"
assert _ikinci[1]["content"] == "KAHVE-1: Gebze 120 adet, Ankara 8 adet", f"Son sonuç aracın çıktısı: {_ikinci[1]}"
assert _n == ["KAHVE-1"], f"Araç bir kez çalışmalı: {_n}"
# B) kısa bekleme süresi: önce haber yok, sonra sonuç
_n.clear(); _s = Saat()
_m = SahteClaude([
    {"stop_reason": "tool_use", "content": [_K("t1", "stok_sorgula", {"urun": "CAY-2"})]},
    {"stop_reason": "tool_use", "content": [_K("w1", "wait", {"timeout_seconds": 10})]},
    {"stop_reason": "tool_use", "content": [_K("w2", "wait", {})]},
    {"stop_reason": "end_turn", "content": [_Y("Tamam.")]},
])
calistir(_m, "?", _stok, _s)
assert _m.gorulen[2][-1]["content"] == [{"type": "tool_result", "tool_use_id": "w1", "content": "No news. The wait ended after 10 seconds."}], f"timeout_seconds=10 iken: {_m.gorulen[2][-1]}"
assert _m.gorulen[3][-1]["content"][0]["content"] == "A result arrived." and _s.simdi == 40, f"İkinci bekleme: {_m.gorulen[3][-1]}"
# C) Claude turu çağrısız bitirir; sonuç gelince yalnız geç sonuçla devam
_s = Saat()
_m = SahteClaude([
    {"stop_reason": "tool_use", "content": [_K("t9", "stok_sorgula", {"urun": "SUT-3"})]},
    {"stop_reason": "end_turn", "content": [_Y("Sorgu bitince yazarım.")]},
    {"stop_reason": "end_turn", "content": [_Y("SUT-3 için Gebze'de 120 adet.")]},
])
assert calistir(_m, "?", _stok, _s) == "SUT-3 için Gebze'de 120 adet."
assert _m.gorulen[2][-1] == {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t9", "content": "SUT-3: Gebze 120 adet, Ankara 8 adet"}]}, f"Yalnız geç sonuç: {_m.gorulen[2][-1]}"
assert bekle_cevabi(False, {}, 0) == "No call is running.", "Çalışan çağrı yoksa"
'''
P1Y = [(P1.replace('''"status": "running"})''', '''"status": "completed"})'''), 'ilk sonucu bitmiş diye gönderiyor'),
       (P1.replace('''sonuclar.append({"type": "tool_result", "tool_use_id": kimlik, "content": cikti})''', '''sonuclar.append({"type": "tool_result", "tool_use_id": kimlik, "content": cikti, "status": "running"})'''), 'son sonuçta status running kalmış'),
       (P1.replace('''    if gec_sonuc_var:
        return GELDI''', '''    if calisan or gec_sonuc_var:
        return GELDI'''), 'haber yokken de sonuç geldi diyor'),
       (P1.replace('''f"Stok sorgusu başladı (iş {c['id']}), hâlâ sürüyor."''', '''"Stok sorgusu başladı, hâlâ sürüyor."'''), 'iş kimliği yok'),
       (P1.replace('''                calisan[c["id"]] = (saat.simdi + sure, stok_sorgula(**c["input"]))
                ilk.append({"type": "tool_result", "tool_use_id": c["id"],
                            "content": f"Stok sorgusu başladı (iş {c['id']}), hâlâ sürüyor.",
                            "status": "running"})''', '''                ilk.append({"type": "tool_result", "tool_use_id": c["id"],
                            "content": stok_sorgula(**c["input"])})'''), 'senkron: sonucu hemen gönderiyor')]

# ---------- 2) Kendin yaz: Models API'den destek oku, yoksa senkron yola düş
P2BAS = '''BEKLE = {"type": "wait_20261101", "name": "wait", "max_wait_seconds": 600}

def async_destekli(model):
    pass

def destekli_modeller(liste_cevabi):
    pass

def istek_araclari(model, araclar):
    pass

def ilk_sonuc(model, cagri, arka_plan, senkron):
    pass
'''
P2 = '''BEKLE = {"type": "wait_20261101", "name": "wait", "max_wait_seconds": 600}

def async_destekli(model):
    yetenek = (model or {}).get("capabilities") or {}
    return (yetenek.get("async_tools") or {}).get("supported") is True

def destekli_modeller(liste_cevabi):
    return [m["id"] for m in liste_cevabi.get("data", []) if async_destekli(m)]

def istek_araclari(model, araclar):
    for a in araclar:
        if a.get("name") == "wait":
            raise ValueError("'wait' adlı özel araç bekleme aracıyla çakışır; adını değiştir")
    if async_destekli(model):
        return list(araclar) + [dict(BEKLE)]
    return list(araclar)

def ilk_sonuc(model, cagri, arka_plan, senkron):
    if async_destekli(model):
        is_no = arka_plan(cagri["input"])
        return {"type": "tool_result", "tool_use_id": cagri["id"],
                "content": f"İş {is_no} başladı, sonuç hazır olunca gönderilecek.", "status": "running"}
    return {"type": "tool_result", "tool_use_id": cagri["id"], "content": senkron(cagri["input"])}
'''
P2T = '''_YENI = {"type": "model", "id": "claude-opus-5-5", "capabilities": {"async_tools": {"supported": True}, "batch": {"supported": True}}}
_ESKI = {"type": "model", "id": "eski-model", "capabilities": {"async_tools": {"supported": False}}}
assert async_destekli(_YENI) is True, "supported: true"
assert async_destekli(_ESKI) is False, "supported: false"
assert async_destekli({"id": "x", "capabilities": None}) is False, "capabilities null olabilir"
assert async_destekli({"id": "x"}) is False, "capabilities hiç yoksa destek yok say"
assert async_destekli({"id": "x", "capabilities": {"batch": {"supported": True}}}) is False, "async_tools anahtarı yoksa"
assert async_destekli({"id": "x", "capabilities": {"async_tools": {"supported": "true"}}}) is False, "Yalnız gerçek True destek sayılır"
assert async_destekli(None) is False, "Model bilgisi alınamadıysa senkron yol"
_L = {"data": [_YENI, _ESKI, {"id": "z", "capabilities": None}], "has_more": False}
assert destekli_modeller(_L) == ["claude-opus-5-5"], f"Liste cevabından: {destekli_modeller(_L)}"
assert destekli_modeller({"data": []}) == []
_A = [{"name": "stok_sorgula", "description": "...", "input_schema": {"type": "object"}}]
_r = istek_araclari(_YENI, _A)
assert _r[-1] == {"type": "wait_20261101", "name": "wait", "max_wait_seconds": 600} and len(_r) == 2, f"Destek varsa wait eklenir: {_r}"
assert len(_A) == 1, "Gelen liste değiştirilmemeli"
_r[-1]["max_wait_seconds"] = 5
assert BEKLE["max_wait_seconds"] == 600, "BEKLE sözlüğü paylaşılmamalı, kopyası eklenmeli"
assert istek_araclari(_ESKI, _A) == _A and istek_araclari(_ESKI, _A) is not _A, "Destek yoksa wait yok, yeni liste"
try:
    istek_araclari(_YENI, _A + [{"name": "wait", "description": "kendi bekleme aracım", "input_schema": {"type": "object"}}])
    assert False, "wait adlı özel araç ValueError vermeli"
except ValueError:
    pass
_iz = []
def _arka(g):
    _iz.append(("arka", g["urun"])); return "J-7"
def _senk(g):
    _iz.append(("senkron", g["urun"])); return "Gebze 120 adet"
_c = {"type": "tool_use", "id": "toolu_5", "name": "stok_sorgula", "input": {"urun": "KAHVE-1"}}
_b = ilk_sonuc(_YENI, _c, _arka, _senk)
assert _b.get("status") == "running" and _b.get("tool_use_id") == "toolu_5" and "J-7" in _b["content"], f"Destekli modelde running ve iş no: {_b}"
assert _iz == [("arka", "KAHVE-1")], f"Destek varsa yalnız arka plan işi başlar: {_iz}"
_iz.clear()
_b = ilk_sonuc(_ESKI, _c, _arka, _senk)
assert _b == {"type": "tool_result", "tool_use_id": "toolu_5", "content": "Gebze 120 adet"}, f"Destek yoksa eski yol: sonucu bekleyip son sonuç: {_b}"
assert _iz == [("senkron", "KAHVE-1")], f"Destek yoksa senkron çalışır: {_iz}"
'''
P2Y = [(P2.replace('''.get("supported") is True''', '''.get("supported")'''), '"true" metnini destek sayıyor'),
       (P2.replace('''    yetenek = (model or {}).get("capabilities") or {}''', '''    yetenek = model["capabilities"]'''), 'capabilities null ya da yokken çöküyor'),
       (P2.replace('''        return list(araclar) + [dict(BEKLE)]''', '''        araclar.append(BEKLE)
        return araclar'''), 'gelen listeyi değiştiriyor'),
       (P2.replace('''        return list(araclar) + [dict(BEKLE)]
    return list(araclar)''', '''        return list(araclar) + [dict(BEKLE)]
    return list(araclar) + [dict(BEKLE)]'''), 'destek yokken de wait ekliyor'),
       (P2.replace('''    for a in araclar:
        if a.get("name") == "wait":
            raise ValueError("'wait' adlı özel araç bekleme aracıyla çakışır; adını değiştir")
''', ''), 'ad çakışmasını görmüyor'),
       (P2.replace('''    return {"type": "tool_result", "tool_use_id": cagri["id"], "content": senkron(cagri["input"])}''', '''    return {"type": "tool_result", "tool_use_id": cagri["id"], "content": senkron(cagri["input"]), "status": "running"}'''), 'eski yolda da running gönderiyor')]

# ---------- 3) Kendin yaz: hangi araç async olmalı
P3BAS = '''ESIK_SN = 30            # ekibin kuralı: yanıtı 30 saniyeyi geçebilen araç async
OZEL = "ozel"           # yalnız senin tanımladığın özel araçlar (custom tools) async olabilir

def sinifla(araclar):
    pass

def wait_gerekli(kararlar):
    pass
'''
P3 = '''ESIK_SN = 30            # ekibin kuralı: yanıtı 30 saniyeyi geçebilen araç async
OZEL = "ozel"           # yalnız senin tanımladığın özel araçlar (custom tools) async olabilir

def sinifla(araclar):
    kararlar = {}
    for a in araclar:
        if a["tur"] != OZEL:
            kararlar[a["ad"]] = "senkron"
        elif a["en_uzun_sn"] >= ESIK_SN:
            kararlar[a["ad"]] = "async"
        else:
            kararlar[a["ad"]] = "senkron"
    return kararlar

def wait_gerekli(kararlar):
    return "async" in kararlar.values()
'''
P3T = '''_A = [
    {"ad": "anlik_fiyat", "tur": "ozel", "ortalama_sn": 0.3, "en_uzun_sn": 1.2},
    {"ad": "gece_raporu_uret", "tur": "ozel", "ortalama_sn": 1500, "en_uzun_sn": 2400},
    {"ad": "stok_sorgula", "tur": "ozel", "ortalama_sn": 12, "en_uzun_sn": 40},
    {"ad": "web_search", "tur": "sunucu", "ortalama_sn": 6, "en_uzun_sn": 45},
    {"ad": "erp_mcp_sorgu", "tur": "mcp", "ortalama_sn": 50, "en_uzun_sn": 180},
    {"ad": "bash", "tur": "anthropic", "ortalama_sn": 20, "en_uzun_sn": 300},
    {"ad": "kur_cevir", "tur": "ozel", "ortalama_sn": 0.2, "en_uzun_sn": 0.5},
    {"ad": "sinirda", "tur": "ozel", "ortalama_sn": 3, "en_uzun_sn": 30},
    {"ad": "hemen_alti", "tur": "ozel", "ortalama_sn": 3, "en_uzun_sn": 29.9},
]
_k = sinifla(_A)
assert isinstance(_k, dict) and list(_k) == [a["ad"] for a in _A], f"Her araç için bir karar, girdi sırasıyla: {_k}"
assert _k["anlik_fiyat"] == "senkron", "Anlık fiyat sorgusu saniyenin altında: senkron"
assert _k["gece_raporu_uret"] == "async", "Gece raporu dakikalar sürer: async"
assert _k["stok_sorgula"] == "async", "Ortalaması kısa ama 40 sn sürebiliyor: kararı en uzun süre verir"
assert _k["web_search"] == "senkron", "Sunucu aracı async olamaz"
assert _k["erp_mcp_sorgu"] == "senkron", "MCP bağlayıcı aracı async olamaz"
assert _k["bash"] == "senkron", "Anthropic şemalı istemci aracı (bash) async olamaz"
assert _k["kur_cevir"] == "senkron"
assert _k["sinirda"] == "async" and _k["hemen_alti"] == "senkron", "Eşik dahil: en_uzun_sn >= ESIK_SN"
assert wait_gerekli(_k) is True, "Async araç varsa wait bildirilir"
assert wait_gerekli(sinifla([_A[0], _A[3], _A[6]])) is False, "Hiç async araç yoksa wait gereksiz"
assert sinifla([]) == {} and wait_gerekli({}) is False
'''
P3Y = [(P3.replace('''a["en_uzun_sn"] >= ESIK_SN''', '''a["ortalama_sn"] >= ESIK_SN'''), 'ortalamaya bakıyor'),
       (P3.replace('''        if a["tur"] != OZEL:
            kararlar[a["ad"]] = "senkron"
        elif''', '''        if'''), 'araç türüne bakmıyor'),
       (P3.replace('''>= ESIK_SN''', '''> ESIK_SN'''), 'eşik dahil değil'),
       (P3.replace('''    return "async" in kararlar.values()''', '''    return True'''), 'wait her zaman')]

# ---------- 4) Meydan okuma: bir kullanıcı mesajı kur (sıra ve birleştirme kuralları)
P4BAS = '''DURUMLAR = ("running", "completed", "failed")

def kullanici_mesaji(bloklar):
    pass
'''
P4 = '''DURUMLAR = ("running", "completed", "failed")

def kullanici_mesaji(bloklar):
    sonuclar, metinler = {}, []
    for b in bloklar:
        if b["type"] != "tool_result":
            metinler.append(b)
            continue
        if "status" in b and "is_error" in b:
            raise ValueError("status ve is_error birlikte gönderilemez")
        if "status" in b and b["status"] not in DURUMLAR:
            raise ValueError("geçersiz status: " + str(b["status"]))
        if (b.get("status") == "failed" or b.get("is_error")) and not str(b.get("content", "")).strip():
            raise ValueError("başarısız sonucun içeriği boş olamaz")
        kimlik = b["tool_use_id"]
        if kimlik in sonuclar:
            onceki = sonuclar[kimlik]
            yeni = {k: v for k, v in b.items() if k != "content"}
            yeni["content"] = onceki["content"] + "\\n" + b["content"]
            sonuclar[kimlik] = yeni
        else:
            sonuclar[kimlik] = dict(b)
    return {"role": "user", "content": list(sonuclar.values()) + metinler}
'''
P4T = '''_R = lambda i, t, s=None: {"type": "tool_result", "tool_use_id": i, "content": t, **({"status": s} if s else {})}
_m = kullanici_mesaji([{"type": "text", "text": "Not: acele yok."}, _R("w1", "A result arrived."), _R("t1", "Rapor %40", "running"), _R("t1", "Rapor %80", "running"), _R("t1", "Rapor hazır: 12 sayfa")])
assert _m["role"] == "user", "Kullanıcı mesajı"
assert [b["type"] for b in _m["content"]] == ["tool_result", "tool_result", "text"], f"tool_result blokları önce, metin sonra: {_m['content']}"
_t1 = [b for b in _m["content"] if b.get("tool_use_id") == "t1"]
assert len(_t1) == 1, f"Bir mesajda çağrı başına tek sonuç: {_t1}"
assert _t1[0]["content"] == "Rapor %40\\nRapor %80\\nRapor hazır: 12 sayfa", f"Çıktılar satır sonuyla birleşir: {_t1[0]['content']!r}"
assert "status" not in _t1[0], f"En yeni bloğun durumu geçer; son blokta status yok, birleşik sonuç da son sonuç: {_t1[0]}"
_m2 = kullanici_mesaji([_R("t2", "Derleme %30", "running"), _R("t2", "Derleme %60", "running")])
assert _m2["content"] == [_R("t2", "Derleme %30\\nDerleme %60", "running")], f"Hâlâ sürüyorsa running kalır: {_m2}"
_m3 = kullanici_mesaji([_R("t3", "başladı", "running"), _R("t3", "ERP zaman aşımı", "failed")])
assert _m3["content"][0]["status"] == "failed", f"En yeni durum failed: {_m3}"
for _kotu, _ne in [({"type": "tool_result", "tool_use_id": "a", "content": "x", "status": "running", "is_error": False}, "status ve is_error birlikte (is_error: false da sayılır)"),
                   (_R("a", "x", "done"), "geçersiz status"),
                   (_R("a", "", "failed"), "failed içerik boş"),
                   ({"type": "tool_result", "tool_use_id": "a", "content": " ", "is_error": True}, "is_error içerik boş")]:
    try:
        kullanici_mesaji([_kotu])
        assert False, "ValueError bekleniyordu: " + _ne
    except ValueError:
        pass
_g = [_R("t5", "a", "running")]
kullanici_mesaji(_g + [_R("t5", "b")])
assert _g == [_R("t5", "a", "running")], "Gelen bloklar değiştirilmemeli"
assert kullanici_mesaji([_R("x", "tek")])["content"] == [_R("x", "tek")]
'''
P4Y = [(P4.replace('''    return {"role": "user", "content": list(sonuclar.values()) + metinler}''', '''    return {"role": "user", "content": metinler + list(sonuclar.values())}'''), 'metin önce'),
       (P4.replace('''            yeni = {k: v for k, v in b.items() if k != "content"}
            yeni["content"] = onceki["content"] + "\\n" + b["content"]
            sonuclar[kimlik] = yeni''', '''            onceki["content"] = onceki["content"] + "\\n" + b["content"]'''), 'eski bloğun durumu kalıyor'),
       (P4.replace('''        if "status" in b and "is_error" in b:''', '''        if "status" in b and b.get("is_error"):'''), 'is_error: false ile status kabul ediliyor'),
       (P4.replace('''        if kimlik in sonuclar:''', '''        if False:'''), 'birleştirmiyor')]

# ---------- 5) Hata avı: riskli araç kendi kaydına bakmalı
P5BAS = '''def iade_et(cagri, onaylar, odenenler):
    """Para iadesi aracı. onaylar: onay sisteminden gelen kayıtlar {iade_id: {"tutar", "iban"}}.
    odenenler: ödenmiş iade_id kümesi. Sonuç bir tool_result bloğu."""
    g = cagri["input"]
    iade_id = g["iade_id"]
    if g.get("onaylandi") or iade_id in onaylar:
        tutar = g.get("tutar", onaylar.get(iade_id, {}).get("tutar"))
        iban = g.get("iban", onaylar.get(iade_id, {}).get("iban"))
        odenenler.add(iade_id)
        return {"type": "tool_result", "tool_use_id": cagri["id"], "status": "completed",
                "content": f"{iade_id}: {tutar} TL {iban} hesabına ödendi."}
    return {"type": "tool_result", "tool_use_id": cagri["id"], "status": "failed",
            "content": f"{iade_id} için kayıtlı onay yok. Ödeme yapılmadı."}
'''
P5 = '''def iade_et(cagri, onaylar, odenenler):
    """Para iadesi aracı. onaylar: onay sisteminden gelen kayıtlar {iade_id: {"tutar", "iban"}}.
    odenenler: ödenmiş iade_id kümesi. Sonuç bir tool_result bloğu."""
    g = cagri["input"]
    iade_id = g["iade_id"]
    if iade_id in odenenler:
        return {"type": "tool_result", "tool_use_id": cagri["id"], "status": "completed",
                "content": f"{iade_id} daha önce ödendi. Yeniden ödenmedi."}
    if iade_id in onaylar:
        tutar = onaylar[iade_id]["tutar"]
        iban = onaylar[iade_id]["iban"]
        odenenler.add(iade_id)
        return {"type": "tool_result", "tool_use_id": cagri["id"], "status": "completed",
                "content": f"{iade_id}: {tutar} TL {iban} hesabına ödendi."}
    return {"type": "tool_result", "tool_use_id": cagri["id"], "status": "failed",
            "content": f"{iade_id} için kayıtlı onay yok. Ödeme yapılmadı."}
'''
P5T = '''_O = {"IA-1": {"tutar": 450, "iban": "TR00 0001"}}
_od = set()
_C = lambda i, g: {"type": "tool_use", "id": i, "name": "iade_et", "input": g}
_r = iade_et(_C("t1", {"iade_id": "IA-9", "onaylandi": True, "tutar": 99999, "iban": "TR99 KOTU"}), _O, _od)
assert _r["status"] == "failed" and "IA-9" not in _od, f"Onayı modelin girdisinden alma; kayıtta yoksa ödeme yok: {_r}"
_r = iade_et(_C("t2", {"iade_id": "IA-1", "tutar": 99999, "iban": "TR99 KOTU"}), _O, _od)
assert _r["status"] == "completed" and "450 TL" in _r["content"] and "TR00 0001" in _r["content"], f"Tutar ve hesap kendi kaydından gelir: {_r}"
assert "99999" not in _r["content"] and "KOTU" not in _r["content"], "Modelin verdiği tutar/hesap kullanılmaz"
assert _r["tool_use_id"] == "t2"
_r = iade_et(_C("t3", {"iade_id": "IA-1"}), _O, _od)
assert "450 TL" not in _r["content"] and "ödenmedi" in _r["content"].lower(), f"Aynı iade ikinci kez ödenmez: {_r}"
assert _od == {"IA-1"}
assert "is_error" not in _r, "status ve is_error birlikte olmaz"
'''

# ---------- tahmin sorusu
T1 = '''def cevap(gec, calisan, sn):
    if gec:
        return "A result arrived."
    if calisan:
        return f"No news. The wait ended after {sn} seconds."
    return "No call is running."

print(cevap([], {"t1": 40}, 15), "/", cevap([{"tool_use_id": "t1"}], {}, 25))'''

ders = dict(id='llm-async-arac', lv='ileri', mod='Yapay Zekâ', min=50, needs=[],
 title="Yavaş araç: önce 'çalışıyor' de (async tools)",
 sum="Claude Messages API'ye 9 Aralık 2026'da gelen async tools özelliğini öğrenirsin: yavaş araç çağrısına hemen status: \"running\" olan bir tool_result ile cevap verir, sonucu hazır olunca gönderirsin; wait aracını bildirir, desteği Models API'den okur, hangi aracın async olacağına karar verir ve riskli araçları kendi kaydınla korursun.",
 goals=[
  "Yavaş bir araç çağrısına running sonucu verip gerçek sonucu sonra gönderen döngüyü kurabilirim.",
  "wait aracını bildirip Claude'un bekleme çağrısına belgedeki metinlerle cevap verebilirim.",
  "Modelin async desteğini Models API'den okuyup destek yoksa senkron yola düşebilirim.",
  "Bir aracın async mi senkron mu olacağına süresine ve türüne bakarak karar verebilirim.",
  "Async çalışan riskli bir aracı modelin sözüne değil kendi kaydıma bağlayabilirim.",
 ],
 body='''<div class="note"><b>Sürüm notu</b>Bu ders Claude Messages API'ye <b>9 Aralık 2026</b>'da eklenen async tools özelliğine göre yazıldı; belgeler 10 Aralık 2026'da okundu. Bekleme aracının türü <code>wait_20261101</code>'dir. Tür tanımları (Python'da <code>ToolResultBlockParam</code> içindeki <code>status</code> gibi) için SDK'yı güncel sürüme yükselt. Ayrıntı ve değişiklikler için <a href="https://platform.claude.com/docs/en/agents-and-tools/tool-use/async-tools" target="_blank" rel="noopener">resmî belgeye</a> bak.</div>
<h2>Sorun: bir araç herkesi bekletiyor</h2>
<p>LLM API dersindeki araç döngüsünü hatırla: Claude <code>stop_reason == "tool_use"</code> ile bir araç ister, senin kodun aracı çalıştırır ve sonucu <code>tool_result</code> bloğuyla geri gönderir. Bu düzen aracın birkaç saniyede döndüğünü varsayar. Anadolu Market'in ERP'sinden stok sorgusu ise 40 saniye sürüyor; gece raporu üretimi yarım saat. Eski düzende Claude bu sürede hiçbir şey yapamaz. Aynı turda çağırdığı hızlı araçların sonuçları da yavaş aracın sonucu gelene kadar ona ulaşmaz.</p>
<p><b>Async tools</b> (eşzamansız araçlar) bunu çözer: uygulaman yavaş çağrıya hemen "çalışıyor" diye cevap verir, Claude bu arada başka araç çağırır, kullanıcıya yazar ya da bekler; iş bitince gerçek sonucu gönderirsin. <code>asyncio</code> dersindeki eşzamansızlıkla aynı fikirdir, ama burada bekleyen şey senin programın değil, Claude ile olan konuşmadır.</p>
<h2>Terimler</h2>
<div class="tbl-wrap"><table><tr><th>Terim</th><th>Anlamı</th></tr>
<tr><td><b>Running result</b> (çalışıyor sonucu)</td><td><code>status: "running"</code> olan <code>tool_result</code>. Çağrıyı açık bırakır.</td></tr>
<tr><td><b>Final result</b> (son sonuç)</td><td>Başka her <code>tool_result</code>. Çağrıyı kapatır; ardından o çağrı için sonuç gönderilmez.</td></tr>
<tr><td><b>First result</b> (ilk sonuç)</td><td>Çağrının hemen ardından gelen <code>user</code> mesajındaki sonuç.</td></tr>
<tr><td><b>Late result</b> (geç sonuç)</td><td>Aynı çağrı için sonradan gönderilen sonuç. Kendisi de running ise ona <b>progress update</b> (ilerleme bildirimi) denir.</td></tr>
<tr><td><b>Async call</b> (async çağrı)</td><td>İlk sonucu running olan çağrı. Son sonucu <code>messages</code> içine girene kadar sürer.</td></tr>
<tr><td><b>Wait tool</b> (bekleme aracı)</td><td>Senin bildirdiğin, Claude'un yapacak ya da söyleyecek başka şeyi kalmayınca çağırdığı araç.</td></tr></table></div>
<h2>Akış: dört adım</h2>
<ol><li>Claude yavaş araç için bir <code>tool_use</code> bloğu üretir.</li><li>Uygulaman işi başlatır ve hemen running sonucu döndürür.</li><li>Claude başka araç çağırabilir, kullanıcıya cevap yazabilir, <code>wait</code> aracını çağırabilir ya da turu bitirebilir.</li><li>İş bitince sonucu sonraki bir <code>tool_result</code> ile gönderirsin, Claude cevabını yazar.</li></ol>
''' + kod('''# 1) İlk istekte araçlara wait aracını ekle; sonraki her istekte de kalsın
tools = [
    {"name": "stok_sorgula",
     "description": "Depodaki stoku ERP'den sorgular. Bir sorgu yaklaşık 40 saniye sürer.",
     "input_schema": {"type": "object", "properties": {"urun": {"type": "string"}}, "required": ["urun"]}},
    {"type": "wait_20261101", "name": "wait", "max_wait_seconds": 600},
]

# 2) Claude stok_sorgula'yı çağırınca hemen bu sonucu gönder
{"type": "tool_result", "tool_use_id": "toolu_01",
 "content": "Stok sorgusu başladı (iş 12), hâlâ sürüyor.", "status": "running"}

# 3) Claude: {"type": "tool_use", "id": "toolu_02", "name": "wait", "input": {"timeout_seconds": 120}}
# 4) İş bitince: wait'in cevabı ve geç sonuç aynı user mesajında
{"role": "user", "content": [
    {"type": "tool_result", "tool_use_id": "toolu_02", "content": "A result arrived."},
    {"type": "tool_result", "tool_use_id": "toolu_01", "content": "KAHVE-1: Gebze 120 adet"},
]}''') + '''
<p>Running sonucunun içeriği kısa olsun, işin sürdüğünü söylesin ve bir kimlik (iş numarası) taşısın. Sonuç gibi okunan bir metin ("stok 120") Claude'un çağrıyı bitmiş sanmasına yol açabilir. Dışarıdan gelen metni buraya koyma.</p>
<h2>Sonuç durumları ve kurallar</h2>
<div class="tbl-wrap"><table><tr><th><code>status</code></th><th>Anlamı</th></tr>
<tr><td><code>running</code></td><td>Çağrı sürüyor, yeni sonuç kabul eder.</td></tr>
<tr><td><code>completed</code></td><td>Çağrı bitti. Ne <code>status</code> ne <code>is_error</code> olan blok da bu anlama gelir.</td></tr>
<tr><td><code>failed</code></td><td>Çağrı hatayla bitti; <code>is_error: true</code> ile aynı. İçerik metin olmalı ve boş olamaz.</td></tr></table></div>
<ul><li>Bir blokta <code>status</code> ve <code>is_error</code> birlikte olmaz (<code>is_error: false</code> da sayılır).</li>
<li>Aynı çağrının iki sonucu arasında Claude'un cevabını bekle. Bir mesajda çağrı başına tek sonuç gönder; birden çok geç çıktı varsa satır sonuyla birleştir, durum olarak en yenisini koy.</li>
<li>Bir <code>user</code> mesajında <code>tool_result</code> blokları metinden önce gelir; kendi aralarında sıraları serbesttir.</li>
<li>Son sonuçtan sonra o çağrı için hiçbir şey gönderme. Çağrı sürerken çağrıyı ve sonuçlarını <code>messages</code> içinde, aracı ve <code>wait</code> aracını <code>tools</code> içinde tut; yoksa istek 400 hatası alır.</li></ul>
<h2>wait aracına nasıl cevap verilir?</h2>
<p><code>max_wait_seconds</code> (1 ile 86400 arası) Claude'a söylenir ama API bunu uygulamaz: sınırı <b>senin kodun</b> uygular. Claude'un çağrısındaki <code>timeout_seconds</code> yalnız o beklemeyi kısaltır. Bekleme şu durumların ilkinde biter: süre dolar, bir geç sonuç gelir ya da kullanıcı yazar. Bekletmeyi (cevabı geciktirmeyi) yalnız bir çağrı çalışıyorsa ve aynı cevapta <code>wait</code> dışında araç yoksa yaparsın; karışık cevapta her çağrıya hemen cevap ver. Cevap sıradan bir son sonuçtur, running olamaz. Belgenin önerdiği metinler:</p>
<div class="tbl-wrap"><table><tr><th>Cevabın gittiği mesajda</th><th><code>content</code></th></tr>
<tr><td>Geç sonuç var (running ya da son)</td><td><code>A result arrived.</code></td></tr>
<tr><td>Geç sonuç yok, çalışan çağrı var</td><td><code>No news. The wait ended after {seconds} seconds.</code></td></tr>
<tr><td>Geç sonuç yok, çalışan çağrı da yok</td><td><code>No call is running.</code></td></tr></table></div>
<p>API bekleme sırasında bağlantı açık tutmaz, süre ölçmez, hangi çağrının sürdüğünü de bilmez; durumu yalnız konuşmadan çıkarır. Çalışan işleri izlemek, beklemek ve sonucu göndermek uygulamanın işidir. Program kapanırken hâlâ süren her çağrıya <code>status: "failed"</code> ve "durduruldu, sonucu bilinmiyor" gibi bir son sonuç yazılır.</p>
<p>Aşağıdaki kutu bu döngünün çekirdeğini ağsız taklit eder: saat gerçek zaman yerine ileri alınır.</p>
''' + pre('''calisan = {"toolu_01": 40}          # tool_use_id -> bitiş saniyesi
simdi = 0

def bekle(timeout_seconds=None, azami=600):
    global simdi
    sinir = min(azami, timeout_seconds or azami)
    gecen = min(min(calisan.values()) - simdi, sinir)
    simdi += gecen
    biten = [k for k, b in calisan.items() if b <= simdi]
    for k in biten:
        del calisan[k]
    if biten:
        return "A result arrived.", biten
    if calisan:
        return f"No news. The wait ended after {gecen} seconds.", []
    return "No call is running.", []

print(bekle(timeout_seconds=15))
print(bekle())
print(simdi)''') + '''
<h2>Model destekliyor mu?</h2>
<p>Async tools en yeni modellerde var, diğerlerinde sınırlı. Claude API'de istekten önce Models API'nin döndürdüğü model nesnesinde <code>capabilities.async_tools.supported</code> değerine bak. <code>capabilities</code> alanı <code>null</code> olabilir; o zaman destek yok say.</p>
''' + kod('''import anthropic   # pip install -U anthropic   (async tools türleri için güncel SDK)

client = anthropic.Anthropic()          # anahtar ANTHROPIC_API_KEY ortam değişkeninden
model = client.models.retrieve("claude-opus-5-5")
print(model.capabilities.async_tools.supported)''') + '''
<p>Desteklemeyen bir modele wait aracı, running ya da geç sonuç içeren istek gönderirsen <code>does not support async tools</code> iletili 400 hatası alırsın. Bu yüzden kodun iki yolu da bilmeli: destek varsa running sonucu ve wait aracı, yoksa eski (senkron) yol: aracı bitene kadar bekle, sonucu tek bir son sonuç olarak gönder, wait aracını <code>tools</code>'a koyma. Async tools Amazon Bedrock'ta yalnız <code>InvokeModel</code> ile çalışır, HIPAA yapılandırmalı kuruluşlarda kullanılamaz.</p>
<h2>Hangi araç async olmalı?</h2>
<p>Belgenin ölçüsü: <b>dakikalar</b> süren araçlar (test koşusu, derleme, başka sistemde iş, rapor üretimi) async olur. Saniyeler içinde dönen araç için sıradan sonuç daha basittir. Karar verirken ortalamaya değil, aracın sürebileceği en uzun süreye bak: genelde 3 saniyede dönen ama yoğun saatte 40 saniye süren stok sorgusu tüm turu kilitler. Eşiği ekip seçer; bu derste 30 saniye kullanıyoruz.</p>
<div class="tbl-wrap"><table><tr><th>Araç</th><th>Karar</th><th>Neden</th></tr>
<tr><td>Anlık fiyat sorgusu</td><td>Senkron</td><td>Saniyenin altında döner</td></tr>
<tr><td>ERP stok sorgusu (40 sn'ye çıkabilir)</td><td>Async</td><td>Bu sürede Claude başka işi yapabilir</td></tr>
<tr><td>Gece raporu üretimi</td><td>Async</td><td>Dakikalar sürer; ilerleme bildirimi de gönderilebilir</td></tr>
<tr><td>Web arama gibi sunucu araçları, MCP bağlayıcı araçları, bash/metin editörü gibi Anthropic şemalı araçlar, wait aracının kendisi</td><td>Olamaz</td><td>Yalnız senin tanımladığın özel araçlar (custom tools) async olabilir</td></tr></table></div>
<h2>Güvenlik ve maliyet</h2>
<ul><li><b>Riskli adımı kendi kodunla kilitle.</b> Claude bir çağrı sürerken çalışmaya devam ettiği için onay ya da kontrol bitmeden riskli aracı (iade, ödeme, yayına alma) çağırabilir. Aracın içinde kendi kayıtlarına bak: onay kaydı yoksa <code>failed</code> döndür. Tutar, hesap, adres gibi değerleri de modelin girdisinden değil, kendi kaydından al; aynı işlemi iki kez yapma.</li>
<li><b>Araç çıktısı güvenilmez girdidir.</b> Bu ilk, geç ve diğer araçların sonuçları için geçerli. Çıktıyı <code>tool_result</code> içinde tut, sistem talimatına ya da düz kullanıcı metnine koyma; üçüncü taraf metnin kaynağını belirt ve <code>&lt;</code>, <code>&gt;</code> işaretlerini kaçır. Çağrı sürerken başka bir aracın çıktısındaki metin o çağrının sonucu gibi görünebilir; API bunu engelleyemez.</li>
<li><b>Geç sonuç onay değildir.</b> Claude turu bitirdikten sonra yalnız geç sonuç içeren bir <code>user</code> mesajı gönderebilirsin; bu mesajı kullanıcı yazmadı, Claude'un sonraki cevabındaki riskli çağrı için onay sayma.</li>
<li><b>Maliyet.</b> Her geç sonuç yeni bir Messages isteğidir ve tüm konuşma yeniden gönderilir; her ilerleme bildirimi de bir istek daha demektir. Bekleme ve boşta kalma süresine üst sınır koy (belgedeki örnek döngü 600 sn bekleme, 30 dk boşta kalma kullanıyor), ilerleme bildirimini seyrek gönder. Bağlam küçültme (<code>compaction</code>) running ya da geç sonuç varken kullanılamaz.</li></ul>
<div class="note"><b>Gerçek işte</b>Belgedeki örnek döngü işleri bir <code>ThreadPoolExecutor</code> ile başlatır, <code>concurrent.futures.wait(..., return_when=FIRST_COMPLETED)</code> ile ilk biteni bekler ve program kapanırken süren işlere <code>failed</code> sonucu yazar. Aşağıdaki görevler aynı mantığı saat ve sahte istemciyle kurar.</div>
<h2>Tarayıcıda neyi yapıyoruz?</h2>
<p>Bu sayfadaki Python ağa çıkmaz. Görevlerde Messages API'nin yerine hazır cevaplar döndüren bir <code>SahteClaude</code> ve gerçek zaman yerine ileri alınan bir <code>Saat</code> kullanıyoruz. İleti şekilleri belgedekilerle aynıdır; gerçek istemciye geçince yalnız <code>olustur</code> çağrısı <code>client.messages.create</code> olur.</p>''',
 ex=[
  M('llm-async-arac-m1', 'Claude, 40 saniye süren <code>stok_sorgula</code> aracını çağırdı. Async tools ile uygulamanın <b>ilk</b> cevabı ne olur?', ['40 saniye bekleyip sorgunun sonucunu <code>tool_result</code> bloğuyla göndermek', 'İş kimliğiyle <code>status: "running"</code> olan sonuç', 'Kullanıcıya "lütfen bekleyin" diyen bir text bloğu, tool_result olmadan', 'Hiç cevap vermemek; Claude sonuç gelene kadar kendiliğinden bekler'], 1, 'İlk sonuç hemen gider ve çağrıyı açık bırakır. Text bloğu tool_result yerine geçmez; cevapsız bırakılan çağrı da sonraki istekte 400 hatası verir.'),
  M('llm-async-arac-m2', '<code>{"type": "wait_20261101", "name": "wait", "max_wait_seconds": 600}</code> bildirildi. 600 saniye sınırını kim uygular?', ['Messages API, süre dolunca kendisi cevap üretir', 'Claude, kendi saatini sayarak beklemeyi kendisi keser', 'Senin uygulaman; API değeri yalnız Claude\'a söyler', 'Kimse; sınır yalnız bilgi amaçlıdır'], 2, 'API bekleme sırasında bağlantı tutmaz ve süre ölçmez. Beklemeyi yapan da sınırı uygulayan da uygulamadır.'),
  M('llm-async-arac-m3', 'Hangisi async yapılamaz?', ['Kendi tanımladığın, yarım saat süren gece raporu aracı', 'Web arama gibi bir sunucu aracı', 'Kendi tanımladığın, dakikalar süren derleme aracı', 'Kendi tanımladığın ERP stok sorgusu aracı'], 1, 'Yalnız özel (custom) araçlar async olabilir. Sunucu araçları, MCP bağlayıcı araçları, Anthropic şemalı istemci araçları ve wait aracı olamaz.'),
  M('llm-async-arac-m4', 'Bir modelin async tools desteğini kodda nereden okursun?', ['Model adında "async" ya da tarih geçiyor mu diye bakarak tahmin ederek', 'Önce async istek atıp 400 hatası gelirse destek yok sayarak', 'Models API: <code>capabilities.async_tools.supported</code>', 'Messages API cevabındaki <code>stop_reason</code> alanının değerinden'], 2, 'Belge istekten önce Models API\'deki bu değere bakmanı söyler. Hata deneyerek öğrenmek hem gereksiz istek hem karışık kod demektir.'),
  T('llm-async-arac-t1', 'Ne yazdırır?', T1, ['No call is running. / A result arrived.', 'No news. The wait ended after 15 seconds. / A result arrived.', 'A result arrived. / A result arrived.', 'No news. The wait ended after 15 seconds. / No call is running.'], 1, 'İlk çağrıda geç sonuç yok ama çalışan çağrı var: haber yok. İkincide geç sonuç var: çalışan kalmasa da "A result arrived." önce gelir.'),
  C('llm-async-arac-1', 'Rehberli', '<b>40 saniyelik stok sorgusu.</b> Döngü hazır; üç yeri tamamla. (1) <code>stok_sorgula</code> çağrısına hemen <code>{"type": "tool_result", "tool_use_id": ..., "content": ..., "status": "running"}</code> ver; içerikte çağrının kimliği geçsin, sonuç geçmesin. (2) <code>biten_sonuclar</code>: bitiş zamanı gelen iş için <code>status</code> anahtarı olmayan son sonuç bloğu ekle, içerik aracın çıktısı. (3) <code>bekle_cevabi</code>: geç sonuç varsa <code>GELDI</code>, yoksa ve çalışan çağrı varsa <code>HABER_YOK</code> (<code>{seconds}</code> yerine geçen süre), hiçbiri yoksa <code>CALISAN_YOK</code>.', P1BAS, P1, P1T, ['Running bloğunda status anahtarı "running" olmalı; f-string ile c["id"] içeriğe girer.', 'Son sonuçta status yazma: status yoksa çağrı bitmiş sayılır.', 'HABER_YOK.format(seconds=gecen)'], 'Running sonucu çağrıyı açık tutar ve Claude\'u serbest bırakır; son sonuç çağrıyı kapatır. wait cevabı ile geç sonuç aynı user mesajında gider.', yanlis=P1Y, diff=2),
  C('llm-async-arac-2', 'Kendin yaz', '<b>Destek yoksa eski yol.</b> <code>async_destekli(model)</code>: Models API model sözlüğünde <code>capabilities.async_tools.supported</code> gerçekten <code>True</code> ise <code>True</code>; <code>capabilities</code> <code>null</code>, anahtar yok ya da model <code>None</code> ise <code>False</code>. <code>destekli_modeller(liste_cevabi)</code>: liste cevabının <code>data</code> dizisinden destekleyenlerin <code>id</code>\'leri. <code>istek_araclari(model, araclar)</code>: destek varsa yeni bir listeye <code>BEKLE</code>\'nin kopyasını ekle, yoksa aynı araçlarla yeni liste; <code>wait</code> adlı özel araç varsa <code>ValueError</code>. <code>ilk_sonuc(model, cagri, arka_plan, senkron)</code>: destek varsa <code>arka_plan(cagri["input"])</code> iş numarası döndürür, running sonucu içinde geçsin; yoksa <code>senkron(cagri["input"])</code> çıktısıyla <code>status</code>\'süz son sonuç.', P2BAS, P2, P2T, ['(model or {}).get("capabilities") or {} null durumunu da kapatır.', 'Gelen listeyi append ile değiştirme; list(araclar) + [...]', 'Destek yoksa arka_plan hiç çağrılmamalı.'], 'Desteklemeyen modele wait aracı ya da running sonucu giderse istek 400 alır. Destek bilgisini tek yerden okuyup iki yolu da açık tutmak modeli değiştirince kodu kırmaz.', yanlis=P2Y, diff=2),
  C('llm-async-arac-3', 'Kendin yaz', '<b>Async mı senkron mu?</b> <code>sinifla(araclar)</code> her araç için <code>{ad: "async" | "senkron"}</code> sözlüğü döndürür, girdi sırasıyla. Araçta <code>ad</code>, <code>tur</code> (<code>"ozel"</code>, <code>"sunucu"</code>, <code>"mcp"</code>, <code>"anthropic"</code>), <code>ortalama_sn</code> ve <code>en_uzun_sn</code> var. Kural: türü <code>OZEL</code> değilse senkron (async olamaz); özel araçta <code>en_uzun_sn &gt;= ESIK_SN</code> ise async, değilse senkron. <code>wait_gerekli(kararlar)</code>: en az bir async araç varsa <code>True</code>.', P3BAS, P3, P3T, ['Önce türe bak, sonra süreye.', 'Ortalama değil en uzun süre: kilitleyen en kötü durumdur.', '"async" in kararlar.values()'], 'Async yalnız özel araçlarda çalışır ve gerçekten uzun süren işlerde değer kazanır. Hızlı aracı async yapmak her çağrıya fazladan bir tur ve maliyet ekler.', yanlis=P3Y, diff=1),
  C('llm-async-arac-4', 'Meydan okuma', '<b>Bir kullanıcı mesajı kur.</b> <code>kullanici_mesaji(bloklar)</code> <code>{"role": "user", "content": [...]}</code> döndürür. <code>tool_result</code> blokları önce, diğer bloklar (metin) sonra gelir. Aynı <code>tool_use_id</code> için birden çok blok varsa tek blokta birleştir: içerikler geliş sırasıyla <code>"\\n"</code> ile, diğer alanlar (status dahil) en yeni bloktan; en yeni blokta <code>status</code> yoksa birleşik blokta da olmaz. <code>ValueError</code>: bir blokta hem <code>status</code> hem <code>is_error</code> anahtarı; <code>status</code> <code>running/completed/failed</code> dışında; <code>failed</code> ya da <code>is_error: true</code> iken içerik boş. Gelen blokları değiştirme.', P4BAS, P4, P4T, ['Sözlük ekleme sırasını korur: ilk görülen tool_use_id yerini tutar.', '"is_error" in b ile anahtarın varlığına bak, değerine değil.', 'Birleştirirken yeni sözlük kur, eskisini değiştirme.'], 'API bir mesajda aynı çağrıya iki sonuç ya da metinden sonra gelen tool_result görürse 400 döner. Mesajı göndermeden önce kendi kodunda kurala uydurmak hatayı en başta yakalar.', yanlis=P4Y, diff=3),
  C('llm-async-arac-5', 'Hata avı', '<b>Para iadesi aracı.</b> Async döngüde Claude onay süreci bitmeden <code>iade_et</code>\'i çağırabilir. Aşağıdaki araç modelin girdisine fazla güveniyor. Düzelt: onay yalnız <code>onaylar</code> kaydından gelsin (<code>onaylandi</code> girdisi yok sayılsın); tutar ve IBAN kayıttan alınsın; <code>odenenler</code>\'de olan iade ikinci kez ödenmesin, içerik "Yeniden ödenmedi." desin. Kayıtsız iade <code>status: "failed"</code> döner.', P5BAS, P5, P5T, ['g.get("onaylandi") koşulunu kaldır.', 'tutar = onaylar[iade_id]["tutar"]', 'Önce odenenler kümesine bak.'], 'Belgenin ilk güvenlik kuralı: riskli adımı Claude\'un sonucu okuyuşuna değil kendi kayıtlarına bağla, değerleri modelin çağrısından alma. Aynı iadeyi iki kez ödememek de çağrı tekrarlanabildiği için şarttır.', diff=2),
 ],
 faq=[
  dict(q='Async tools, Python\'daki async/await ile aynı şey mi?', a='Hayır. asyncio senin programının içinde eşzamansızlıktır. Async tools ise Claude ile konuşmanın protokolüdür: çağrının sonucu sonraki bir mesajda gelir. Uygulama tarafında işi bir iş parçacığı havuzu, asyncio ya da bir kuyrukla yürütebilirsin.'),
  dict(q='Her araca running mi dönmeliyim?', a='Hayır. Saniyeler içinde dönen araçlara sıradan son sonuç ver. Running sonucu yalnız dakikalar sürebilen özel araçlar için anlamlıdır.'),
  dict(q='Claude wait çağırmazsa ne olur?', a='Claude başka iş yapabilir ya da turu bitirebilir. Tur bitmişken sonuç hazır olursa yalnız geç sonucu içeren bir user mesajıyla yeni istek gönderirsin. O mesajı riskli bir işlem için kullanıcı onayı sayma.'),
  dict(q='Programım kapanırsa süren çağrılar ne olur?', a='API çağrı durumunu yalnız konuşmadan çıkarır. Kapanmadan önce süren her çağrıya status: "failed" ve sonucun bilinmediğini söyleyen bir son sonuç yaz, konuşmayı sürdüreceksen messages listesini sakla.'),
 ],
 mistakes=[
  dict(bad='{"type": "tool_result", "tool_use_id": t, "content": "başladı", "status": "running", "is_error": False}', good='{"type": "tool_result", "tool_use_id": t, "content": "başladı", "status": "running"}', why='status ile is_error birlikte gönderilemez; is_error: false da sayılır ve 400 döner.'),
  dict(bad='tools = [stok_araci]   # tüm çağrılar bitti, wait çıkarıldı', good='tools = [stok_araci, {"type": "wait_20261101", "name": "wait"}]', why='messages içinde running ya da geç sonuç kaldıkça wait aracı tools içinde durmalı.'),
  dict(bad='{"type": "tool_result", "tool_use_id": t, "content": "Stok: 120", "status": "running"}', good='{"type": "tool_result", "tool_use_id": t, "content": "Sorgu başladı (iş 12), sürüyor.", "status": "running"}', why='Sonuç gibi okunan running içeriği Claude\'un çağrıyı bitmiş sanmasına yol açar.'),
  dict(bad='odeme_yap(girdi["tutar"], girdi["iban"])', good='kayit = onaylar[girdi["iade_id"]]\nodeme_yap(kayit["tutar"], kayit["iban"])', why='Riskli araçta değerler modelin çağrısından değil kendi kaydından gelir.'),
 ])
yaz('llm-async-arac', 'Yavaş araç (async tools)', ders)
