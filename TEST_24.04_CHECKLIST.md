# Samsung Galaxy S7 (`SM-G930F` / `herolte`) — Ubuntu Touch `24.04-1.x` Tam QA Test Kontrol Listesi

* **Hedef Sürüm:** `24.04-1.x/arm64/android9plus/daily` — build `1021` (`2026-12-06`, Ubuntu `24.04.5 LTS` Noble Numbat)
* **Çekirdek / Halium Tabanı:** Linux `3.18.140-ge697e3acd8b2` (`halium-11.0-4.2-bt-focal`, boot `20230827-12038`, device `20261024-11791`)
* **Bölümler & Disk:** `/dev/sda14` (`/`, `2.9G / 4.1G`, `%71`, `1.2G` boş, `%25` inode) · `/dev/sda18` (`/userdata`, `3.2G / 25G`, `%14`, `22G` boş, `%4` inode) · `/dev/sda4` (`PARAM`)
* **Son QA Denetim Tarihi:** `2026-12-06` (`ssh s7` üzerinden tam donanım, servis, günlük, çekirdek ve yerelleştirme taraması)

---

## Özet Durum Tablosu

| Kategori | Durum | Gözlemlenen Kanıt |
| :--- | :--- | :--- |
| **Açılış & Lomiri UI** | **PASS** | `lomiri-system-compositor` + `lomiri --mode=full-greeter` aktif; `/run/user/32011/mir_socket`, `wayland-0`, `/tmp/.X11-unix/X0` açık; parlaklık `365/365`; LED düğümleri (`led_r/g/b/w`, `leds-sec1`, `torch-light`) hazır *(Dokunmatik tuş `/sys/class/sec/sec_touchkey/brightness` okuma `Input/output error` veriyor, ancak `s7-navkeys` çalışıyor)* |
| **Sistem & Cihaz Servisleri** | **PASS** | `systemctl --failed` → **0**, `systemctl --user --failed` → **0**; S7 servisleri (`8890bluetooth`, `8890boostpulse`, `anti_flicker`, `mini_usbmoded`, `nl80211_event_handler`, `aidl_perf_boost`, `s7-navkeys`, `hfd-service`) `active (running)` |
| **Wi-Fi & İnternet** | **PASS** | `wlan0` (`5540 MHz`, `-78 dBm`), `ping 1.1.1.1` `%0` kayıp, DNS (`ubports.com`) çözümlendi *(Not: `wpa_supplicant` `bgscan simple` hatası + `nl80211_event_handler` sürekli tarama logu basıyor)* |
| **Bluetooth** | **PASS (Radyo/Tarama)** | `bcm4359` / `hci0` `Powered: yes`, `bluetoothctl scan on` çalıştı *(Log: `bluetoothd` eski 3.18 mgmt nedeniyle `Adv Monitors` / `SAP` uyarıları veriyor; A2DP ses eşleştirmesi elle denenmedi)* |
| **NFC** | **PASS (Servis/Cihaz)** | `nfcd.service` `active (running)`, `/dev/sec-nfc` mevcut, `org.sailfishos.nfc.daemon` D-Bus yanıtı `int32 4`, hata logu yok *(Fiziksel kart okutma elle denenmedi)* |
| **Ses & Mikrofon** | **PASS (PCM Kaydı)** | `PulseAudio 16.1` (`droid_card.primary`, `48000Hz`), profiller (`default`, `voicecall`, `communication`, `ringtone`) ve portlar (`earpiece`, `speaker`, `builtin_mic`, `back_mic`, `bluetooth_sco`) hazır; `parec` canlı kaydı `58.694` bayt (`29.347` örnek, `peak=218`, `rms=36.53`) *(3.5 mm kulaklık takılı değil)* |
| **Kamera & Video** | **KISMİ (Çekim OK / Kapanış Çökmesi)** | **Canlı çekim doğrulandı:** 3 JPEG (`4032x3024` / `2592x1458`, EXIF+EOI sağlam) ve `15.84 MB` MP4 (`ftyp/moov/free/mdat` sağlam). **Bulunan hata:** uygulama çıkışında `camera.ubports_camera_4.2.1` **`status=11/SEGV`** + `camera-app.qml:73` QML hatası + `fimc_is_*_buffer_finish is fail(-22)` çekirdek hataları + AppArmor Libertine D-Bus reddi |
| **Sensörler, GPS & Parmak İzi** | **PASS (Servis/Düğüm)** | `12` sensör (`/sys/class/sensors/*`), `sensorfwd`, `biometryd` (`/dev/vfsspi`, hata yok), `lomiri-location-service`, `hfd-service` aktif |
| **Pil, Termal & CPU/RAM** | **PASS (Detaylı Not)** | Şarj `Charging`, `%98`, `4.325V`, `32.4°C`; 8 termal bölge `32.0–42.0°C`; RAM `3.7Gi` (`1.6Gi` boş) + `2.0Gi` `/dev/zram0` (`lz4`, `72Mi` kullanımda). **Not:** `possible=0-7`, anlık **`online=0-5` / `offline=6-7`** (`6-7` büyük çekirdekler hotplug ile kapalı) |
| **USB MTP** | **PASS** | `mtp-server` aktif, Windows `SM-G930F` MTP aygıtı görüldü |
| **USB ADB (`adbd`)** | **FAIL (Regresyon)** | `adbd` (`1:14.0.0+r45`) `UsbFfs: failed to submit read: Invalid argument` (`EINVAL`) ile `offline` kalıyor (`CONFIG_AIO=y` var, fakat 3.18 `f_fs.c` AIO `read_iter/write_iter` yok) |
| **Libertine (`focal`)** | **KISMİ / DÜZELTİLDİ** | Kırık `/etc/resolv.conf` symlink'i düzeltildi → VS Code `1.149.0` (`RC=0`) ve `getent hosts ubuntu.com` (`RC=0`) çalışıyor. **Yeni bulgu:** `focal` içinde **`tr_TR.utf8` locale üretilmemiş**, bu yüzden `kitty-ut` Python 3.8'de `locale.Error: unsupported locale setting` basıyor |
| **Udev & LXC Uyumu** | **FAIL (Port / 24.04 Uyum)** | `70-exynos8890.rules` tanınmayan Android user/grup adları (`graphics`, `media`, `camera`, `mediacodec`, `cameraserver`, `loop_radio`) nedeniyle `11` kural hatası veriyor; `lxc-start` **`Unsupported config key "lxc.seccomp"`** uyarısını boot sırasında **`242` kez** ve `/dev/binderfs` mount hatasını `1` kez basıyor |
| **Python 3.12 Uyumu** | **UYARI (Minör)** | Taranan `43` betikten yalnızca `hciattach_manager_udev.py:172` dosyasında `SyntaxWarning: invalid escape sequence '\['` tespit edildi; çalışan çökme yok |
| **Güvenlik & Waydroid Hazırlığı** | **HAZIR (Başlatılmadı)** | AppArmor etkin (`aa-enabled` → `Evet`), `CONFIG_ANDROID_BINDER_IPC=y`, `CONFIG_ASHMEM=y`, `CONFIG_OVERLAY_FS=y`, `CONFIG_USER_NS=y`, `CONFIG_SECCOMP=y`, `/dev/binder` & `/dev/ashmem` mevcut; `waydroid status` kurulu fakat `waydroid init` yapılmamış |
| **Türkçe Dil Desteği** | **KISMİ** | `LANG=tr_TR.UTF-8` doğru; `.mo` kataloglarında `de`/`fr` karşısında eksikler var (`libertine` 249, `lomiri-indicator-network` 113, `lomiri-messaging-app` 110, `morph-browser` 101, `lomiri-settings-components` 96, `lomiri-system-settings` 47, `lomiri` 46 eksik anahtar) |
| **Hücresel Modem (HAL)** | **HAZIR (SIM Yok)** | `ofonod` `/ril_0` `Online: true`, `Powered: true`, baseband `G930FXXS8ETCA` *(Log: `USSDManager` + `repowerd` `UnknownMethod` reddi; SIM takılı değil)* |
| **SIM / Arama / SMS / 4G** | **TEST EDİLMEDİ** | **SIM kart takılı değil** — SIM takılınca elle test edilecek |

---

## Detaylı Kontrol Listesi

### 1. Açılış ve Temel Arayüz
- [x] İlk açılış (`POWERED BY soleil` → Ubuntu Touch açılış ekranı → Lomiri kilit ekranı) ve `systemd` servisleri (`0` failed unit) doğrulandı (`PASS`)
- [x] Ekran parlaklığı (`/sys/class/backlight/panel`, `365/365`), kompozitör (`mir_socket`, `wayland-0`, `X0`) ve bildirim LED'leri (`led_r/g/b/w`, `leds-sec1`) aktif (`PASS`)
- [ ] Otomatik ekran döndürme ve otomatik parlaklık davranışı *(elle doğrulama)*

### 2. Kablosuz Bağlantılar
- [x] Wi-Fi `wlan0` (`5 GHz`, `5540 MHz`, `-78 dBm`), `1.1.1.1` ping (`%0` kayıp) ve DNS (`ubports.com`) doğrulandı (`PASS`)
- [ ] Wi-Fi Hotspot (erişim noktası) *(elle doğrulama — `ssh s7` bağlantısını kesmemek için atlandı)*
- [x] Bluetooth `bcm4359` / `hci0` `Powered: yes` ve `bluetoothctl scan on` doğrulandı (`PASS`; minör `Adv Monitors` / `SAP` uyarıları)
- [ ] Bluetooth A2DP kulaklık eşleştirme/ses aktarımı *(elle doğrulama)*
- [x] NFC `nfcd.service` (`active`), `/dev/sec-nfc` ve D-Bus (`int32 4`) hata vermeden doğrulandı (`PASS`)

### 3. Hücresel Ağ, Arama ve SMS *(SIM Takılı Değil)*
- [x] `ofonod` modem `/ril_0` tanındı (`Online: true`, `Powered: true`, `G930FXXS8ETCA`) (`PASS - HAL`)
- [ ] SIM kart algılama, PIN, 4G/LTE mobil veri, sesli arama, SMS *(Test edilmedi — SIM takılı değil)*

### 4. Ses ve Medya
- [x] `PulseAudio 16.1`, `droid_card.primary` profilleri (`default`, `voicecall`, `communication`, `ringtone`) ve portları (`earpiece`, `speaker`, `builtin_mic`, `back_mic`) doğrulandı (`PASS`)
- [x] `parec` ile canlı mikrofon PCM yakalama (`58.694` bayt, `29.347` örnek, `peak=218`, `rms=36.53`) doğrulandı (`PASS`)
- [ ] 3.5 mm kulaklık girişi ve kulaklık mikrofonu *(elle doğrulama)*

### 5. Kamera ve Fener
- [x] **Fotoğraf & Video Çekimi:** `4032x3024` arka kamera ve `2592x1458` kamera JPEG'leri (EXIF+EOI sağlam) ile `15.84 MB` MP4 (`ftyp/moov/free/mdat` sağlam) doğrulandı (`PASS`)
- [ ] **HATA (`SEGV` + `fimc_is`):** `camera.ubports` `4.2.1` kapanışında `status=11/SEGV`, `camera-app.qml:73` QML hatası ve çekirdekte `69` adet `fimc_is_*` `-22` hatası var → [`lomiri-camera-app#226`](https://gitlab.com/ubports/development/apps/lomiri-camera-app/-/work_items/226)

### 6. Sensörler, Biyometri, Termal ve Performans
- [x] `12` donanım sensörü, `sensorfwd`, `biometryd` (`/dev/vfsspi`), `lomiri-location-service` ve `hfd-service` aktif (`PASS`)
- [x] Termal (`32.0–42.0°C`), RAM (`3.7Gi`) ve `/dev/zram0` (`2.0Gi` `lz4`) sağlıklı (`PASS`); CPU `6-7` hotplug offline (`possible 0-7`, `online 0-5`)
- [ ] Açık alanda GPS uydu kilidi ve parmak izi kayıt/açma testi *(elle doğrulama)*

### 7. USB, Depolama, Libertine ve Ekosistem
- [x] Şarj/pil (`Charging`, `%98`, `4.325V`, `32.4°C`), `mtp-server`, `/tmp` (`23` dosya, `28K`), `/var/log` (`13M`), `dpkg --audit` ve `11` click uygulaması sağlıklı (`PASS`)
- [x] Libertine `focal` `/etc/resolv.conf`, `tr_TR.utf8` locale ve `phablet` passwd/group düzeltildi → VS Code `1.149.0` ve `kitty-ut 0.15.0` (`RC=0`) doğrulandı; üst hata bildirildi → [`libertine#137`](https://gitlab.com/ubports/development/core/libertine/-/work_items/137)
- [x] **ÇÖZÜLDÜ & MERGE EDİLDİ (`CRITICAL`):** `f_fs.c` AIO + `ARM64 PAN` `set_fs(USER_DS)` yaması canlı `SM-G930F` üzerinde `1 MiB` `adb push`/`pull` SHA-256 ve çoklu `adb shell` testinden sıfır panic ile geçti → [`kernel-samsung-universal8890!1`](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/kernel-samsung-universal8890/-/merge_requests/1) (`236c7132`) · [`adbd#8`](https://gitlab.com/ubports/development/core/packaging/adbd/-/work_items/8)
- [x] **GÜNCELLENDİ (`HIGH`):** `70-exynos8890.rules` (`system`, `video`, `android_graphics`, `android_media`, `radio`) + `hciattach_manager_udev.py` MR'ı `@NotKit` incelemesine göre yenilendi (`7eee5713`) → [`samsung-exynos8890!2`](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/samsung-exynos8890/-/merge_requests/2)
- [x] **TAMAMLANDI (`%100.0`):** Hosted Weblate Türkçe (`tr`) çevirileri (`lomiri-indicator-network`, `lomiri-settings-components`, `lomiri-system-settings`, `lomiri`) `4/4` `%100.0` seviyesine getirildi
- [ ] **AÇIK (`MEDIUM`):** `lxc.seccomp` log taşması (`242x`) → [`lxc-android-config#57`](https://gitlab.com/ubports/development/core/hybris-support/lxc-android-config/-/work_items/57) + `pam_fscrypt` / `repowerd` / `content-hub` uyarıları
- [ ] Waydroid kurulumu (`waydroid init`) ve derin uyku (gece pil tüketimi) *(elle doğrulama)*
