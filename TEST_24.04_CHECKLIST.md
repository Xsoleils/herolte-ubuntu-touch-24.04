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
| **Wi-Fi, İnternet & Uçak Modu** | **PASS** | `wlan0` (`5540 MHz`, `-78 dBm`), `ping 1.1.1.1` `%0` kayıp, DNS (`ubports.com`) çözümlendi; uçak modu (`flightMode`) kullanıcı tarafından doğrulandı *(Not: `wpa_supplicant` `bgscan simple` hatası + `nl80211_event_handler` sürekli tarama logu basıyor)* |
| **Bluetooth** | **PASS (Radyo/Tarama)** | `bcm4359` / `hci0` `Powered: yes`, `bluetoothctl scan on` çalıştı *(Log: `bluetoothd` eski 3.18 mgmt nedeniyle `Adv Monitors` / `SAP` uyarıları veriyor; A2DP ses eşleştirmesi elle denenmedi)* |
| **NFC** | **PASS (Servis/Cihaz)** | `nfcd.service` `active (running)`, `/dev/sec-nfc` mevcut, `org.sailfishos.nfc.daemon` D-Bus yanıtı `int32 4`, hata logu yok *(Fiziksel kart okutma elle denenmedi)* |
| **Ses & Mikrofon** | **PASS (Hoparlör & Mikrofon)** | `PulseAudio 16.1`, `paplay --device=sink.primary-out` (`RC=0`) ve `parec` canlı kaydı `58.694` bayt (`peak=218`, `rms=36.53`) doğrulandı *(3.5 mm kulaklık takılı değil)* |
| **Kamera & Video** | **KISMİ (Çekim OK / MR Açıldı)** | **Canlı çekim doğrulandı:** 3 JPEG (`4032x3024` / `2592x1458`) ve `15.84 MB` MP4 sağlam; `camera-app.qml:73` QML hatası için [`!251`](https://gitlab.com/ubports/development/apps/lomiri-camera-app/-/merge_requests/251) açıldı (`SEGV` + `fimc_is` için [`#226`](https://gitlab.com/ubports/development/apps/lomiri-camera-app/-/work_items/226)) |
| **Sensörler, GPS & Parmak İzi** | **PASS (Parmak İzi, Döndürme, Ot. Parlaklık)** | `12` sensör, `sensorfwd`, `biometryd` (`/dev/vfsspi`) aktif; **parmak izi, otomatik döndürme ve otomatik parlaklık** doğrulandı *(GPS açık alan testi elle yapılacak)* |
| **Pil, Termal & CPU/RAM** | **PASS (Detaylı Not)** | Şarj `Charging`, `%98`, `4.325V`, `32.4°C`; 8 termal bölge `32.0–42.0°C`; RAM `3.7Gi` (`1.6Gi` boş) + `2.0Gi` `/dev/zram0` (`lz4`, `72Mi` kullanımda). **Not:** `possible=0-7`, anlık **`online=0-5` / `offline=6-7`** (`6-7` büyük çekirdekler hotplug ile kapalı) |
| **USB MTP** | **PASS** | `mtp-server` aktif, Windows `SM-G930F` MTP aygıtı görüldü |
| **USB ADB (`adbd`)** | **PASS (ÇÖZÜLDÜ & MERGE EDİLDİ)** | İlk `EINVAL` hatası `f_fs.c` AIO + `ARM64 PAN` (`set_fs(USER_DS)`) yamasıyla çözüldü; `1 MiB` `push`/`pull` SHA-256 doğrulandı → [`kernel-samsung-universal8890!1`](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/kernel-samsung-universal8890/-/merge_requests/1) |
| **Libertine (`focal`)** | **PASS (Yerel Düzeltildi / MR Açık)** | `/etc/resolv.conf`, `tr_TR.utf8` locale, `phablet` passwd/group ve sarıcılar (`kitty-ut` `LD_PRELOAD` temizliği, `vim-ut` `/usr/bin/vim.tiny`, `code-ut` `--ozone-platform=x11` + stdout borusu ile `SIGABRT` çözümü, `firefox-ut` `Maliit`/`XINPUT2`) düzeltildi → [`libertine!151`](https://gitlab.com/ubports/development/core/libertine/-/merge_requests/151) (Jenkins DEB `SUCCESS`) |
| **Udev & LXC Uyumu** | **KISMİ (`!2` Onaylandı)** | `70-exynos8890.rules` (`system`, `video`, `android_graphics`, `android_media`, `radio`) `@NotKit` tarafından onaylandı → [`!2`](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/samsung-exynos8890/-/merge_requests/2); `lxc.seccomp` (`242x`) → [`lxc-android-config#57`](https://gitlab.com/ubports/development/core/hybris-support/lxc-android-config/-/work_items/57) |
| **Python 3.12 Uyumu** | **PASS (MR Onaylı)** | `hciattach_manager_udev.py:172` raw regex yaması `!2` içine alındı |
| **Güvenlik & Waydroid Hazırlığı** | **HAZIR (Başlatılmadı)** | AppArmor etkin (`aa-enabled` → `Evet`), `CONFIG_ANDROID_BINDER_IPC=y`, `CONFIG_ASHMEM=y`, `CONFIG_OVERLAY_FS=y`, `CONFIG_USER_NS=y`, `CONFIG_SECCOMP=y`, `/dev/binder` & `/dev/ashmem` mevcut; `waydroid status` kurulu fakat `waydroid init` yapılmamış |
| **Türkçe Dil Desteği** | **PASS (`4/4` `%100.0`)** | Hosted Weblate üzerinde `lomiri-indicator-network`, `lomiri-settings-components`, `lomiri-system-settings` ve `lomiri` `tr` çevirileri **`%100.0`** tamamlandı |
| **Hücresel Modem (HAL)** | **HAZIR (SIM Yok)** | `ofonod` `/ril_0` `Online: true`, `Powered: true`, baseband `G930FXXS8ETCA` *(Log: `USSDManager` + `repowerd` `UnknownMethod` reddi; SIM takılı değil)* |
| **SIM / Arama / SMS / 4G** | **TEST EDİLMEDİ** | **SIM kart takılı değil** — SIM takılınca elle test edilecek |

---

## Detaylı Kontrol Listesi

### 1. Açılış ve Temel Arayüz
- [x] İlk açılış (`POWERED BY soleil` → Ubuntu Touch açılış ekranı → Lomiri kilit ekranı) ve `systemd` servisleri (`0` failed unit) doğrulandı (`PASS`)
- [x] Ekran parlaklığı (`/sys/class/backlight/panel`, `365/365`), kompozitör (`mir_socket`, `wayland-0`, `X0`), bildirim LED'leri (`led_r/g/b/w`, `leds-sec1`) ve **alt kapasitif tuş ışıkları (`sec_touchkey` 5s zaman aşımı + `EVIOCGRAB` düzeltmeli `s7-navkeys`: kısa karede `Shift`-maskeli yan menüsüz Spread `Meta+W`, uzun karede Maliit OSK aç/kapat)** aktif (`PASS`)
- [x] Otomatik ekran döndürme (`rotation`) ve otomatik parlaklık (`autoBrightness` / `light_sensor`) davranışı kullanıcı tarafından doğrulandı (`PASS`)

### 2. Kablosuz Bağlantılar
- [x] Wi-Fi `wlan0` (`5 GHz`, `5540 MHz`, `-78 dBm`), `1.1.1.1` ping (`%0` kayıp) ve DNS (`ubports.com`) doğrulandı (`PASS`)
- [x] Uçak modu (`flightMode`) aç/kapat kullanıcı tarafından doğrulandı (`PASS`)
- [ ] Wi-Fi Hotspot (erişim noktası) *(elle doğrulama — `ssh s7` bağlantısını kesmemek için atlandı)*
- [x] Bluetooth `bcm4359` / `hci0` `Powered: yes` ve `bluetoothctl scan on` doğrulandı (`PASS`; minör `Adv Monitors` / `SAP` uyarıları)
- [ ] Bluetooth A2DP kulaklık eşleştirme/ses aktarımı *(elle doğrulama)*
- [x] NFC `nfcd.service` (`active`), `/dev/sec-nfc` ve D-Bus (`int32 4`) hata vermeden doğrulandı (`PASS`)

### 3. Hücresel Ağ, Arama ve SMS *(SIM Takılı Değil)*
- [x] `ofonod` modem `/ril_0` tanındı (`Online: true`, `Powered: true`, `G930FXXS8ETCA`) (`PASS - HAL`)
- [ ] SIM kart algılama, PIN, 4G/LTE mobil veri, sesli arama, SMS *(Test edilmedi — SIM takılı değil)*

### 4. Ses ve Medya
- [x] `PulseAudio 16.1`, `droid_card.primary` profilleri (`default`, `voicecall`, `communication`, `ringtone`) ve portları (`earpiece`, `speaker`, `builtin_mic`, `back_mic`) doğrulandı (`PASS`)
- [x] Hoparlör çıkışı (`paplay --device=sink.primary-out`, `RC=0`) ve `parec` ile canlı mikrofon PCM yakalama (`58.694` bayt, `29.347` örnek, `peak=218`, `rms=36.53`) doğrulandı (`PASS`)
- [ ] 3.5 mm kulaklık girişi ve kulaklık mikrofonu *(elle doğrulama)*

### 5. Kamera ve Fener
- [x] **Fotoğraf & Video Çekimi:** `4032x3024` arka kamera ve `2592x1458` kamera JPEG'leri (EXIF+EOI sağlam) ile `15.84 MB` MP4 (`ftyp/moov/free/mdat` sağlam) doğrulandı (`PASS`)
- [x] **QML yönelim düzeltmesi MR açıldı:** `camera-app.qml:73` `[undefined]` hatası için [`lomiri-camera-app!251`](https://gitlab.com/ubports/development/apps/lomiri-camera-app/-/merge_requests/251) açıldı
- [ ] **HATA (`SEGV` + `fimc_is`):** `camera.ubports` `4.2.1` kapanışında `status=11/SEGV` ve çekirdekte `69` adet `fimc_is_*` `-22` hatası var → [`lomiri-camera-app#226`](https://gitlab.com/ubports/development/apps/lomiri-camera-app/-/work_items/226)

### 6. Sensörler, Biyometri, Termal ve Performans
- [x] `12` donanım sensörü, `sensorfwd` (`/SensorManager/{proximitysensor,orientationsensor,alssensor,magnetometersensor}`), `biometryd` (`/dev/vfsspi`), `lomiri-location-service` ve `hfd-service` aktif (`PASS`)
- [x] **Parmak izi (`fingerprint`)** kayıt/kilit açma kullanıcı tarafından doğrulandı (`PASS`)
- [x] Termal (`32.0–42.0°C`), RAM (`3.7Gi`) ve `/dev/zram0` (`2.0Gi` `lz4`) sağlıklı (`PASS`); CPU `6-7` hotplug offline (`possible 0-7`, `online 0-5`)
- [ ] Açık alanda GPS uydu kilidi testi *(elle doğrulama)*

### 7. USB, Depolama, Libertine ve Ekosistem
- [x] Şarj/pil (`Charging`, `%98`, `4.325V`, `32.4°C`), `mtp-server`, `/tmp` (`23` dosya, `28K`), `/var/log` (`13M`), `dpkg --audit` ve `11` click uygulaması sağlıklı (`PASS`)
- [x] Libertine `focal` `/etc/resolv.conf`, `tr_TR.utf8` locale, `phablet` passwd/group ve sarıcılar (`kitty-ut` `unset LD_PRELOAD`, `vim-ut` `/usr/bin/vim.tiny`, `code-ut` `--ozone-platform=x11` + `2>&1 | cat >/dev/null` ile `SIGABRT` çözümü, `firefox-ut` `Maliit`/`XINPUT2`/`user.js`) doğrulandı → [`libertine!151`](https://gitlab.com/ubports/development/core/libertine/-/merge_requests/151) (Jenkins DEB `SUCCESS`) · [`libertine#137`](https://gitlab.com/ubports/development/core/libertine/-/work_items/137)
- [x] **ÇÖZÜLDÜ & MERGE EDİLDİ (`CRITICAL`):** `f_fs.c` AIO + `ARM64 PAN` `set_fs(USER_DS)` yaması canlı `SM-G930F` üzerinde `1 MiB` `adb push`/`pull` SHA-256 ve çoklu `adb shell` testinden sıfır panic ile geçti → [`kernel-samsung-universal8890!1`](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/kernel-samsung-universal8890/-/merge_requests/1) (`236c7132`) · [`adbd#8`](https://gitlab.com/ubports/development/core/packaging/adbd/-/work_items/8)
- [x] **ONAYLANDI (`HIGH`):** `70-exynos8890.rules` (`system`, `video`, `android_graphics`, `android_media`, `radio`) + `hciattach_manager_udev.py` MR'ı `@NotKit` tarafından onaylandı ve squash etkinleştirildi → [`samsung-exynos8890!2`](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/samsung-exynos8890/-/merge_requests/2)
- [x] **CİHAZ SİTESİ MR GÜNCELLENDİ:** `herolte` için `24.04 (noble)` matrisi (`fingerprint`, `rotation`, `autoBrightness`, `loudspeaker`, `flightMode` `+`) ve `Yusuf (Soleil)` aktif maintainer eklemesi → [`devices.ubuntu-touch.io!698`](https://gitlab.com/ubports/infrastructure/devices.ubuntu-touch.io/-/merge_requests/698) (`425b5c10`)
- [x] **TAMAMLANDI (`%100.0`):** Hosted Weblate Türkçe (`tr`) çevirileri (`lomiri-indicator-network`, `lomiri-settings-components`, `lomiri-system-settings`, `lomiri`) `4/4` `%100.0` seviyesine getirildi
- [ ] **AÇIK (`MEDIUM`):** `lxc.seccomp` log taşması (`242x`) → [`lxc-android-config#57`](https://gitlab.com/ubports/development/core/hybris-support/lxc-android-config/-/work_items/57) + `pam_fscrypt` / `repowerd` / `content-hub` uyarıları
- [ ] Waydroid kurulumu (`waydroid init`) ve derin uyku (gece pil tüketimi) *(elle doğrulama)*
