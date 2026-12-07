# Ubuntu Touch `24.04` Türkçe Çeviri Katkı Paketi (Weblate)

Bu klasördeki `.po` dosyaları ve `weblate-100pct-followup/` eki, Samsung Galaxy S7 (`herolte`) üzerindeki Ubuntu Touch `24.04-1.x` (build `1021`) denetimi ve ardından Hosted Weblate kalite denetimi kapsamında hazırlanmış tüm Türkçe (`tr`) çeviri katkılarını içerir.

## Canlı Weblate Durumu (`2026-12-07`, `Soleil @Xsoleils`)

| Bileşen | Başlangıç (İlk Yükleme) | Final Canlı Durum | Kalan Denetim Uyarıları |
| :--- | :--- | :--- | :--- |
| [lomiri / lomiri-indicator-network (tr)](https://hosted.weblate.org/projects/lomiri/lomiri-indicator-network/tr/) | `113` dize (`translations-tr/lomiri-indicator-network-tr.po`) | **209/209 (%100.0)** (`+16` takip paketi) | **0** *(tamamı çözüldü)* |
| [lomiri / lomiri-settings-components (tr)](https://hosted.weblate.org/projects/lomiri/lomiri-settings-components/tr/) | `96` dize (`translations-tr/lomiri-settings-components-tr.po`) | **108/108 (%100.0)** | **0** |
| [lomiri / lomiri-system-settings (tr)](https://hosted.weblate.org/projects/lomiri/lomiri-system-settings/tr/) | `48` dize (`translations-tr/lomiri-system-settings-tr.po`) | **757/757 (%100.0)** (`+6` takip paketi) | **6** *(teknik terim/kısaltmalar: `usb`, `mtp`, `rndis`, `Waydroid`, `SKT:`)* |
| [lomiri / lomiri (tr)](https://hosted.weblate.org/projects/lomiri/lomiri/tr/) | `46` dize (`translations-tr/lomiri-tr.po`) | **218/218 (%100.0)** (`+27` takip paketi) | **7** *(`PrtScr`/`Super`/`Ctrl` tuş adları ve Türkçede `%1 dakika` / `%1 saniye`)* |

## Klasör Düzeni

* İlk eksik dize paketleri: `lomiri-indicator-network-tr.po`, `lomiri-settings-components-tr.po`, `lomiri-system-settings-tr.po`, `lomiri-tr.po`
* `%100.0` tamamlama ve denetim düzeltme paketleri (`weblate-100pct-followup/`):
  * `lomiri-indicator-network-tr.po` (`16` dize: `WPA3`, `Ethernet*`, durum dizgeleri, `…` üç nokta ve `Sinyal` yazım düzeltmeleri)
  * `lomiri-system-settings-tr.po` (`6` dize: `%1 ağına bağlan`, `Tarih ve Saat`, `Gelişmiş ayarlar`, `Uygulamalar:`, `boş alan`, şifreleme uyarısı)
  * `lomiri-tr.po` (`27` dize: `Stages`/`Bölmeler`, çalışma alanı/ekran kısayolları, `Restart to Recovery`, `…` üç nokta ve `Enter the passcode again` bağlamı)

## Uygulanan Sözlük Standartları
* `Passcode` → `Şifre`
* `Passphrase` → `Parola`
* `Fingerprint` → `Parmak izi`
* `Encryption` → `Şifreleme`
* `Hotspot` → `Taşınabilir Wi-Fi Hotspot`
* Yer tutucular (`%1`, `%2`, `%{1}`), bağlamsal anahtarlar (`msgctxt`) ve noktalama (`…`) birebir korunmuştur.
