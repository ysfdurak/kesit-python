# Durum

Bu tablo projenin şu anki gerçek durumudur; ayrıntı `NASIL.md` ve `docs/` altındadır.
Bu dosya `kaynak` dalında tutulur (`main` derlenmiş sitedir). `tools/durum-kontrol.mjs` CI'da tutarlılığını denetler (şablon: ysfdurak.com/sablonlar/durum).

| Alan | Değer |
|---|---|
| **Sürüm** | sürüm numarası yok, yayın tarihi `release-manifest.json` içinde |
| **Son doğrulama** | 2026-12-01 · GitHub proje denetim kaydı (GH-001…038) gözden geçirmesi, CI yeşil |
| **Test** | `progress-quality.yml` (ilerleme kurtarma, alıştırma çözümlerinin gerçek Python denetimi) |
| **Demo** | https://ysfdurak.github.io/kesit-python/ |
| **Yayın** | `kaynak` dalı düzenlenir; derlenen site `main` dalına alınır, GitHub Pages yayınlar |
| **Bilinen sınır** | Pyodide ilk açılışta büyük indirme yapar; ilk kullanım çevrimdışı olmaz. |
| **Sonraki adım** | Belirli bir iş yok; haftalık güncellik taramasında gözden geçirilir. |

Commit bilgisi bilerek bu tabloda yok: belge kendi commit'ini yazamaz; doğrulanan commit, CI çalıştırmasının özetinde görünür.
