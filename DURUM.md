# Durum

Bu tablo projenin şu anki gerçek durumudur; ayrıntı `NASIL.md` ve `docs/` altındadır.
Bu dosya `kaynak` dalında tutulur (`main` derlenmiş sitedir). `tools/durum-kontrol.mjs` CI'da tutarlılığını denetler (şablon: ysfdurak.com/sablonlar/durum).

| Alan | Değer |
|---|---|
| **Sürüm** | sürüm numarası yok, yayın tarihi `release-manifest.json` içinde |
| **Son doğrulama** | 2026-12-24 · hazır import'u değiştiren doğru çözüm artık NameError almıyor, "yazdır" diyen üç görev yazdırmadan geçmiyor, sekmede ders adı yazıyor (`tests/hazir_import.py`; gerçek tarayıcıda Pyodide ile denendi) · önceki: 2026-12-24 · ortak gezinme: “‹ Kesit”, her derste Önceki/Sonraki, kaldığın ders ana sayfa kartında; beş uygulama ve ana sayfa telefonda uçtan uca denendi (ysfdurak.github.io `tests/gezinme`) · önceki: 2026-12-23 · yedinci tur: “ne yazdırır?” sorularında en çok tekrar eden sayıları seçen kodu okumadan doğruyu buluyordu; 180 soru ikişerli karşıt düzene çevrildi (%54 → %35), 162 kavram sorusu yeniden yazıldı, sınav üreticisi düzeltildi; konuyu bilmeyen çözücü %31 → %28 (şans %25) · önceki: 2026-12-23 · kör çözücü ölçümü artık birkaç karışımın ortalaması: %31 (şans %25) · önceki: 2026-12-22 · ikinci tur: 180 satırda soru şıkkı yeniden yazıldı, tek sözcüklük çeldiriciler gerçek yanılgılarla değişti; konuyu bilmeyen çözücü %34 → %31 (şans %25) · önceki: doğru şıkkı ele veren noktalı virgül 174 soruda kaldırıldı; konuyu bilmeyen çözücü %34 (şans %25), `tests/soru-denetimi.cjs` CI’da · önceki: 2026-12-21 · Güncellik: python-315 dersi, polars-duckdb dersine Polars 2 ve DuckDB 2.0 LTS bölümleri: verify.py (CPython 3.13) ve pyodide_verify PASS, uitest TEMİZ · önceki: 2026-12-15 · yeni adrese geçiş: yönlendirme, ilerleme aktarımı ve çevrimdışı açılış Chrome'da denendi · önceki: 2026-12-10 · Yeni ders llm-async-arac (Claude async tools): verify.py ve pyodide_verify PASS, uitest TEMİZ · önceki: 2026-12-08 · Pages paketinde CSP satır içi betikleri 'unsafe-inline' yerine SHA-256 özetiyle izinli (tools/ghpack.py üretir, satır içi işleyici varsa paket durur); paket tarayıcıda konsol hatasız, Pyodide CSP altında kod çalıştırıyor · önceki: 2026-12-01 · GitHub proje denetim kaydı (GH-001…038) gözden geçirmesi, CI yeşil |
| **Test** | `progress-quality.yml` (ilerleme kurtarma, hazır import ve yazdırma kuralı, şık denetimi, ekran testleri); bütün çözümlerin gerçek Python denetimi `tools/verify.py` ile elle |
| **Demo** | https://kesit.ysfdurak.com/python/ |
| **Yayın** | `kaynak` dalı düzenlenir; derlenen site `main` dalına alınır, Cloudflare Workers yayınlar. GitHub Pages açık kalır: eski adresten yönlendirme ve ilerleme aktarımı (`tasima.js`) oradan çalışır |
| **Bilinen sınır** | Pyodide ilk açılışta büyük indirme yapar; ilk kullanım çevrimdışı olmaz. |
| **Sonraki adım** | Belirli bir iş yok; haftalık güncellik taramasında gözden geçirilir. |

Commit bilgisi bilerek bu tabloda yok: belge kendi commit'ini yazamaz; doğrulanan commit, CI çalıştırmasının özetinde görünür.
