# Ubuntu Touch `24.04` Türkçe Çeviri Katkı Paketi (Weblate)

Bu klasördeki `.po` dosyaları, Samsung Galaxy S7 (`herolte`) üzerindeki Ubuntu Touch `24.04-1.x` (build `1021`) sisteminde `/usr/share/locale/tr/LC_MESSAGES/*.mo` ile `de.mo` katalogları karşılaştırılarak çıkarılan eksik tüm Türkçe dizeleri içerir.

## Dahil Edilen Dosyalar

| Dosya | Bileşen / Weblate Bileşeni | Eksik Dize Sayısı |
| :--- | :--- | ---: |
| `lomiri-system-settings-tr.po` | [lomiri / lomiri-system-settings (tr)](https://hosted.weblate.org/projects/lomiri/lomiri-system-settings/tr/) | `48` (`47` tekil + `1` çoğul) |
| `lomiri-tr.po` | [lomiri / lomiri (tr)](https://hosted.weblate.org/projects/lomiri/lomiri/tr/) | `46` |
| `lomiri-indicator-network-tr.po` | [lomiri / lomiri-indicator-network (tr)](https://hosted.weblate.org/projects/lomiri/lomiri-indicator-network/tr/) | `113` |
| `lomiri-settings-components-tr.po` | [lomiri / lomiri-settings-components (tr)](https://hosted.weblate.org/projects/lomiri/lomiri-settings-components/tr/) | `96` |

## Weblate Üzerinden Güvenli Yükleme Adımları

Mevcut çevirileri bozmadan yalnızca eksik satırları eklemek için:

1. [https://hosted.weblate.org/projects/ubports/](https://hosted.weblate.org/projects/ubports/) veya doğrudan yukarıdaki bileşen bağlantılarından kendi hesabınızla giriş yapın.
2. İlgili bileşenin **Turkish (`tr`)** sayfasında **Files -> Upload translation** (Dosyalar -> Çeviri yükle) menüsünü açın.
3. **File upload mode (Yükleme kipi)** olarak **"Add as translation"** *(mevcutları ezmeden yalnızca çevrilmemişlere ekle)* veya yetki seviyenize göre **"Add as suggestion"** *(öneri olarak ekle)* seçeneğini işaretleyin. **Overwrite** seçeneğini kapalı tutun.
4. Yukarıdaki 4 `.po` dosyasını tek tek yükleyin.

## Uygulanan Sözlük Standartları
* `Passcode` → `Şifre`
* `Passphrase` → `Parola`
* `Fingerprint` → `Parmak izi`
* `Encryption` → `Şifreleme`
* `Hotspot` → `Taşınabilir Wi-Fi Hotspot`
* Yer tutucular (`%1`, `%2`), bağlamsal anahtarlar (`msgctxt`) ve baştaki/sondaki boşluklar ile noktalama işaretleri (`…`, `“%1”`, `• `) birebir korunmuştur.
