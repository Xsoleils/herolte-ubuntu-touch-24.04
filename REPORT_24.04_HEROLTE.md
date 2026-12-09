# Ubuntu Touch `24.04-1.x` (Noble) Porting & Full QA Audit Report — Samsung Galaxy S7 (`herolte`)

* **Device:** Samsung Galaxy S7 Exynos (`SM-G930F` / `herolte`)
* **OS / Build:** `Ubuntu 24.04.5 LTS` (`24.04-1.x/arm64/android9plus/daily`, build `1021`, `2026-12-06`)
* **Kernel:** `3.18.140-ge697e3acd8b2` (`halium-11.0-4.2-bt-focal`, boot `20230827-12038`, device `20261024-11791`)
* **Baseband:** `G930FXXS8ETCA`
* **Audit Date:** `2026-12-06`
* **Test Condition:** No SIM card inserted (cellular radio HAL checked; live SIM/call/SMS/LTE data left untested)

---

## 1. Executive Summary

Ubuntu Touch `24.04-1.x` (`daily` build `1021`) boots cleanly on `samsung-herolte` with `0` failed systemd system or user units, all Exynos 8890 device-hack services running (`8890bluetooth`, `8890boostpulse`, `anti_flicker`, `mini_usbmoded`, `nl80211_event_handler`, `aidl_perf_boost`), `1.2G` free on `/` (`/dev/sda14`, `71%` used) and `22G` free on `/userdata` (`/dev/sda18`, `14%` used). Real photo (`4032x3024`, `2592x1458`) and MP4 video (`15.84 MB`) capture work, live microphone PCM capture (`48000 Hz`) works, Wi-Fi/Bluetooth/NFC/sensors/vibrator/battery/MTP operate, and the Libertine `focal` container was repaired in-session so VS Code `1.149.0` and container DNS work again.

Deep QA auditing across `systemd`, `journalctl` (`270` system `err`, `551` `warning..emerg`), `dmesg` (`198` warning/error lines), `/proc/config.gz`, `udev` rules, CPU/thermal/ZRAM sysfs, PulseAudio profiles, Libertine, and `.mo` localization catalogs uncovered **one critical regression (`adbd`), multiple high/medium port & app bugs, and concrete upstream/Weblate targets** detailed below by severity.

---

## 2. Severity-Ranked Bug & Anomaly Register

### CRITICAL

#### [CRIT-1] USB ADB Permanently `offline` (`UsbFfs: failed to submit read: Invalid argument`)
* **Target:** UBports `adbd` (`1:14.0.0+r45-0ubports1+0~20250723174015.5+ubports~dev~1.gbp05a118`) and `kernel-samsung-universal8890` (`3.18.140`)
* **Impact:** USB `adb` enumerates (`VID_04E8&PID_6860`, `/dev/usb-ffs/adb` mounted, `mini_usbmoded` sets `mtp_adb`), but fails immediately on USB connection (`offline`), breaking developer shell/logcat access over USB on `24.04`. (Worked on `20.04` with the same `boot.img`.)
* **Observed Log (`journalctl -u adbd.service`):**
  ```text
  adbd[3687]: 12-06 19:29:00.264  3687  3706 I adbd    : usb.cpp:300 USB event: FUNCTIONFS_BIND
  adbd[3687]: 12-06 19:36:09.597  3687  3706 I adbd    : usb.cpp:300 USB event: FUNCTIONFS_ENABLE
  adbd[3687]: 12-06 19:36:09.599  3687  9943 I adbd    : usb.cpp:407 UsbFfs-worker thread spawned
  adbd[3687]: 12-06 19:36:09.599  3687  9943 I adbd    : transport.cpp:1248 UsbFfs: connection terminated: failed to submit read: Invalid argument
  adbd[3687]: 12-06 19:36:09.599  3687  3687 I adbd    : adb.cpp:173 UsbFfs: already offline
  ```
* **Kernel & Binary Proof:**
  * Checked `/proc/config.gz` and `exynos8890-herolte_defconfig`: `CONFIG_AIO=y` and `CONFIG_USB_G_ANDROID=y` are enabled (`# CONFIG_USB_CONFIGFS is not set`, `# CONFIG_USB_FUNCTIONFS is not set`).
  * `drivers/usb/gadget/function/f_fs.c` (`59326` bytes) in `halium-11.0-4.2-bt-focal` only implements synchronous `ffs_epfile_io()` without `aio_read`/`aio_write` or `read_iter`/`write_iter`.
  * `adbd` `1:14.0.0+r45` only constructs `UsbFfsConnection` (async Linux AIO `io_submit`) and lacks the legacy `aio_compat` synchronous fallback, causing `io_submit` to return `-EINVAL`.
* **Fix Paths:** Backport FunctionFS AIO (`kiocb`/`read_iter`/`write_iter`) into `kernel-samsung-universal8890` `f_fs.c`, or restore synchronous FunctionFS fallback in UBports `adbd` (benefits all Halium `< 4.4` legacy kernels).

---

### HIGH

#### [HIGH-1] Camera App (`4.2.1`) Segfaults on Session Stop + Kernel `fimc_is` `-EINVAL` Errors
* **Target:** `camera.ubports` (`4.2.1`), `media-hub-server`, Exynos `fimc_is` camera driver
* **Observed Evidence:**
  * Media files ARE produced validly (`image20261206_195041142.jpg` `4032x3024`, `image20261206_195116276.jpg` `2592x1458`, `image20261206_195125348.jpg` `4032x3024` with EXIF + EOI; `video20261206_195133545.mp4` `15,837,724` bytes with `ftyp/moov/free/mdat`).
  * However, stopping the app triggers a crash (`SIGSEGV`) and QML/media-hub/kernel errors:
    ```text
    lomiri-camera-app ... camera-app.qml:73:5: Unable to assign [undefined] to int
    media-hub-server[4756]: QObject::connect: Cannot queue arguments of type 'Player::Client'
    systemd[4185]: lomiri-app-launch--application-click--camera.ubports_camera_4.2.1--.service: Main process exited, code=killed, status=11/SEGV
    sensorfwd[3524]: sensorfw: [SocketHandler]: Socket error: QLocalSocket::PeerClosedError
    ```
  * `dmesg` logs `69` Exynos ISP `-22` (`-EINVAL`) errors during teardown/mode transitions (`32x fimc_is_ischain_isp_buffer_finish`, `32x fimc_is_ixs_buffer_finish`, `3x fimc_is_ssx_buffer_finish`, `1x fimc_is_video_dqbuf`, `1x fimc_is_ssx_video_dqbuf`) plus `7x vdd_dispcam: Failed to create debugfs directory`.

#### [HIGH-2] Libertine `focal` Upgrade Breakage (`/etc/resolv.conf`) & Missing `tr_TR.utf8` Container Locale
* **Target:** `libertine` (`ChrootContainer.py:211`), `bubblewrap` (`0.9.0-1ubuntu0.3`)
* **Issue A (Blocking Launch — Fixed Locally):** On `24.04`, `ChrootContainer.py:211` passes `--ro-bind /etc/resolv.conf /etc/resolv.conf`. Containers migrated from `20.04` contain a symlink `rootfs/etc/resolv.conf -> ../run/systemd/resolve/stub-resolv.conf` that dangles under `--tmpfs /run`, causing `bwrap: Can't create file at /etc/resolv.conf: No such file or directory`.
  * *Applied Workaround & Verification:* Replaced `.../focal/rootfs/etc/resolv.conf` with an empty file. Re-verified `libertine-launch -i focal /usr/bin/code --no-sandbox --version` -> **`1.149.0`** (`arm64`, `RC=0`) and `getent hosts ubuntu.com` -> resolved (`RC=0`).
* **Issue B (Locale Breakage on Turkish Host):** `locale -a` inside `focal` only contains `C`, `C.UTF-8`, `POSIX`, and `en_*.utf8` (no `tr_TR.utf8`). Launching locale-strict Python binaries such as `/usr/local/bin/kitty-ut --version` prints:
  ```text
  locale: Cannot set LC_CTYPE to default locale: No such file or directory
  locale.Error: unsupported locale setting
  Failed to read login shell via getpwuid() for current user, falling back to /bin/sh
  ```

#### [HIGH-3] `70-exynos8890.rules` References Missing Android Users/Groups on Ubuntu 24.04 (`11` Rule Failures)
* **Target:** `herolte` device adaptation (`/usr/lib/udev/rules.d/70-exynos8890.rules`)
* **Impact:** `systemd-udevd` ignores device ownership/group permissions for multimedia, ISP/scaler, and RIL nodes because Android AID names do not exist in host `/etc/passwd` or `/etc/group`.
* **Observed Errors (`journalctl -b -p err`) & Lines:**
  * Lines `3, 4, 11, 44, 47`: `Unknown group 'graphics'` (`/dev/ump`, `/dev/exynos-mem`, `/dev/media1`, `/dev/m2m1shot_scaler0`, `/dev/fimg2d`)
  * Line `10`: `Unknown group 'camera'` (`/dev/media0`)
  * Line `44`: `Unknown user 'mediacodec'` (`/dev/m2m1shot_scaler0`)
  * Line `45`: `Unknown user/group 'cameraserver'` (`/dev/m2m1shot_scaler1`)
  * Lines `102, 103`: `Unknown user/group 'media'` (`/dev/media2`, `/dev/m2m1shot_jpeg`)
  * Line `115`: `Unknown group 'loop_radio'` (`/dev/umts_csd`)

---

### MEDIUM

#### [MED-1] `lxc.seccomp` Invalid Config Key Spam (`242x`) + Missing `/dev/binderfs` Error on Boot
* **Target:** `lxc` (`1:5.0.3-2ubuntu7.3`), `lxc-android-config` (`1.1+0~20261020180443.13+ubports24.04.1~1.gbp9754c7`)
* **Observed Evidence:** `242` of `270` (`89.6%`) system `err` log entries in a single boot are:
  ```text
  lxc-start[2969]: android: confile - ../src/lxc/confile.c:get_config_unsupported_key:170 - Invalid argument - Unsupported config key "lxc.seccomp"
  ```
  (Note: `/var/lib/lxc/android/config` itself does not set `lxc.seccomp`, and `/usr/share/lxc/config/common.conf:82` uses `lxc.seccomp.profile`.)
* Also logged `1x`: `Failed to mount "/dev/binderfs" onto "/usr/lib/aarch64-linux-gnu/lxc/rootfs/dev/binderfs"` (kernel `3.18` provides `/dev/binder`, `/dev/hwbinder`, `/dev/vndbinder` rather than `binderfs`).

#### [MED-2] Incomplete Turkish (`tr`) `.mo` Catalogs Across Core Shell & Apps
* `LANG=tr_TR.UTF-8` and `LANGUAGE=tr_TR` are set properly, but direct inspection of `/usr/share/locale/tr/LC_MESSAGES/*.mo` vs `de`/`fr` shows large gaps (samples extracted with `gettext.GNUTranslations`):
  * **`libertine`:** `tr=49` vs `de=298` (**249** missing)
  * **`lomiri-indicator-network`:** `tr=88` vs `de=201` (**113** missing, e.g., `'Advanced'`, `'Accept'`, `'128-bit (most secure)'`, `'AES-256-CBC'`, `'Allow BSD data compression'`)
  * **`lomiri-messaging-app`:** `110` vs `220` (**110** missing)
  * **`morph-browser`:** `164` vs `265` (**101** missing)
  * **`lomiri-settings-components`:** `12` vs `108` (**96** missing)
  * **`lomiri-system-settings`:** `tr=710` vs `de=759` (**47** key strings missing vs `de`, e.g., `'Enable dark mode for apps'`, `'Enable dark mode for the environment'`, `'Encrypt device'`, `'Charging only'`, `'Calendar reminder sound:'`, `'Custom sounds'`)
  * **`lomiri`:** `tr=162` vs `de=208` (**46** missing, e.g., `'%1 until full'`, `'Enter passcode to unlock'`, `'Failed to authenticate'`, `'Guest Session'`)
  * Also trailing behind: `lomiri-keyboard` (`26`), `lomiri-system-settings-system-update` (`19`), `lomiri-download-manager` (`8`), `lomiri-ui-extras` (`7`), `lomiri-system-settings-cellular` (`6`), `lomiri-indicator-transfer` (`6`), `lomiri-mediaplayer-app` (`4`), `lomiri-addressbook-app` (`3`), `lomiri-online-accounts-plugins` (`2`).
  * Upstream contribution target: [https://hosted.weblate.org/projects/ubports/](https://hosted.weblate.org/projects/ubports/)

#### [MED-3] `repowerd` Missing Logind Session (`41x`) + `pam_fscrypt` Group Failure (`4x`) + `snapd` Timeout (`4x`)
* `repowerd[3516]`: `41x` `LogindSessionTracker: dbus_get_session_by_pid() failed: GDBus.Error:org.freedesktop.login1.NoSessionForPID` for PIDs `3805`, `4965` (`lomiri`), `4756` (`media-hub-server`), `5605`.
* `pam_fscrypt`: `4x` `Authenticate(map[]) failed: setting groups: operation not permitted` (the sole `_UID=32011` `err` entry).
* `lomiri[4965]`: `4x` `Unable to get interface information: snapd HTTP server returned an error: Timeout was reached`.
* `com.lomiri.content.dbus.Service[5319]`: `20x + 6x + 4x` failed app lookups for legacy names `"messaging-app"`, `"address-book-app"`, `"mediaplayer-app"`.
* `com.lomiri.applications.Downloader[5495]`: `4x` `COULD NOT CREATE LOGFILE` (`File exists` in `/var/log/lomiri-download-manager`).

---

### LOW / OBSERVATIONAL

#### [LOW-1] Python 3.12 `SyntaxWarning` in `hciattach_manager_udev.py`
* Out of `43` inspected Python files under `/usr/libexec/lxc-android-config`, `/usr/local/bin`, and `libertine`, only `/usr/libexec/lxc-android-config/device-hacks.d/hciattach_manager_udev.py:172` emits `SyntaxWarning: invalid escape sequence '\['` (should use a raw string `r"..."`).

#### [LOW-2] Minor Driver/Daemon Warnings & CPU/Sysfs Notes
* **CPUs `6-7` offline (`online: 0-5`, `possible: 0-7`):** Two big cores are hotplugged offline at idle; `cpu0-3` run `interactive` at `442 MHz`, `cpu4-5` at `728–1664 MHz`.
* **`sec_touchkey/brightness`:** Reading `/sys/class/sec/sec_touchkey/brightness` returns `Input/output error` (though `s7-navkeys.service` works normally on `event11`).
* **`/sys/power/wakeup_count`:** Reading blocks indefinitely while active wake sources exist (`pm_get_wakeup_count` wait).
* **`nl80211_event_handler.service`:** Prints Wi-Fi scan channels and nearby SSIDs to the journal roughly every `34s`.
* **`bluetoothd` / `wpa_supplicant` / `ofonod` / `NetworkManager` / `systemd-tmpfiles`:** `bluetoothd` logs expected legacy-kernel errors (`Adv Monitors Unknown Command`, `SAP driver initialization failed`); `wpa_supplicant` logs `bgscan simple` unsupported (`2x`); `ofonod` hits D-Bus `UnknownMethod` replies to `repowerd`; `NetworkManager` logs RO rootfs `/etc/.resolv.conf.NetworkManager` (`1x`) + `nm-device.c:5427` assertions (`16x`); `systemd-tmpfiles` hits `4x` read-only rootfs warnings (`/var`, `/var/lib`, `/etc/mtab`, `/etc/default/locale`).
* **Two preinstalled Click packages still carry `20.04` version strings:** `gallery.ubports` (`3.2.2+ubuntu-sdk-20.04`) and `openstore.openstore-team` (`4.2.0-20.04`).

---

## 3. Complete Subsystem & Environment Telemetry

| Subsystem | Observed State / Metrics |
| :--- | :--- |
| **Systemd Units** | `0` failed system units, `0` failed user units (`lxc@android.service` inactive as expected — `start-android-container` manages container; `usb-moded.service` masked in favor of `mini_usbmoded.service`) |
| **Thermal Zones** | `thermal_zone0` (`max77854-fuelgauge`): `32.0°C` · `therm_zone0..4`: `39.0–42.0°C` · `ac`: `34.3°C` · `battery`: `32.0°C` |
| **Memory & Swap/ZRAM** | RAM `3.7Gi` (`1.6Gi` available); `/dev/zram0` `2.0Gi` `lz4` (`72Mi` used, prio `32767`); `# CONFIG_ZSWAP is not set` |
| **Kernel Security & Waydroid** | AppArmor enabled (`aa-enabled` = `Evet`); cgroups v1 (`systemd`, `memory`, `cpuset`, `cpu`); `CONFIG_ANDROID_BINDER_IPC=y`, `CONFIG_ASHMEM=y`, `CONFIG_OVERLAY_FS=y`, `CONFIG_USER_NS=y`, `CONFIG_SECCOMP=y`; `/dev/binder`, `/dev/hwbinder`, `/dev/vndbinder`, `/dev/ashmem` (`0666`); `waydroid` installed, not initialized |
| **Audio (`PulseAudio 16.1`)** | `droid_card.primary` (`48000 Hz` `sink.primary-out` / `source.primary-in`), profiles `default/voicecall/voicecall-record/communication/ringtone/off`, `parec` test `58694` bytes (`peak=218`, `rms=36.53`) |
| **LEDs** | `led_r/g/b/w` (`max=255`), `leds-sec1` (`max=15`), `torch-light` (`max=15`) |
| **Storage & Cleanliness** | `/` `2.9G/4.1G` (`71%`, `25%` inodes), `/userdata` `3.2G/25G` (`14%`, `4%` inodes), `/tmp` `23` files (`28K`), `/var/log` `13M`, `~/.cache` `2.8G`, `dpkg --audit` clean |
| **Custom Additions** | `s7-navkeys.service` `active`, `agy 1.5.25` intact, `PARAM` `POWERED BY soleil` preserved, Libertine `focal` VS Code `1.149.0` + DNS operational |

---

## 4. Post-Audit Resolutions (`2026-12-07`)

* **`[CRIT-1]` USB ADB `offline` (`adbd#8`) — RESOLVED & MERGED UPSTREAM:**
  * FunctionFS AIO (`read_iter`/`write_iter`, `io_completion_wq`, `ffs_aio_cancel`, and `set_fs(USER_DS)` in `ffs_user_copy_worker` for `CONFIG_ARM64_PAN=y`) was built via Halium 11 GCC 4.9 ([CI Run `47690544890`](https://github.com/Xsoleils/herolte-ubuntu-touch-24.04/actions/runs/47690544890)), flashed to `SM-G930F`, and verified with `adb devices` online, 5 consecutive `adb shell` checks, `1 MiB` push/pull SHA-256 match (`92f36f0b...`), and zero panics (`uptime -s` unchanged).
  * Submitted and merged upstream into [`kernel-samsung-universal8890!1`](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/kernel-samsung-universal8890/-/merge_requests/1) (commit `236c7132` by `@NotKit`), and linked on [`adbd#8`](https://gitlab.com/ubports/development/core/packaging/adbd/-/work_items/8#note_4409548630).
* **`[HIGH-2]` Libertine `focal` (`libertine#137`) — FIXED LOCALLY & REPORTED:**
  * Beyond replacing the dangling `/etc/resolv.conf` symlink, uncommented `tr_TR.UTF-8 UTF-8` in `focal/rootfs/etc/locale.gen`, added `phablet` (`32011`) entries to `focal/rootfs/etc/passwd` and `etc/group`, and ran `localedef -i tr_TR -f UTF-8 tr_TR.UTF-8`. Confirmed `kitty-ut --version` (`kitty 0.15.0`, `RC=0`) and `code --no-sandbox --version` (`1.149.0`, `RC=0`) run cleanly with zero locale or `getpwuid` warnings. Reported in [`libertine#137`](https://gitlab.com/ubports/development/core/libertine/-/work_items/137).
* **`[HIGH-3]` & `[LOW-1]` `70-exynos8890.rules` + `hciattach_manager_udev.py` — MERGED IN [`samsung-exynos8890!2`](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/samsung-exynos8890/-/merge_requests/2):**
  * Updated `70-exynos8890.rules` (`e8d201fa`) to use only named users/groups present on Ubuntu Touch host (`/etc/passwd` + `/etc/group`: `system`, `video`, `android_graphics`, `android_media`, `radio`), leaving zero numeric UID/GID assignments, plus raw regex fix in `hciattach_manager_udev.py` (`2db0c999`). Merged onto `focal` by `@NotKit`.
* **`[MED-2]` Turkish (`tr`) Weblate Localization — 100.0% ACROSS ALL 5 COMPONENTS:**
  * Uploaded follow-up fixes to Hosted Weblate so `lomiri-indicator-network` (`209/209`, `0` checks), `lomiri-settings-components` (`108/108`, `0` checks), `lomiri-system-settings` (`757/757`, `0` checks), `lomiri` (`218/218`, `0` checks), and `address-book-app` (`117/117`, `0` checks) all reached **100.0%** completion (`weblate:commit` synced).
* **Follow-Up Upstream & Device Resolutions (`2026-12-08` – `2026-12-09`):**
  * **Kernel `halium-11.0-4.2-bt-focal` MR ([`kernel-samsung-universal8890!2`](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/kernel-samsung-universal8890/-/merge_requests/2)) — MERGED (`2026-12-09`):** Opened & hardened MR (`46f6bcf7`, porting `!1` `236c7132` onto `halium-11.0-4.2-bt-focal` `e697e3ac` used by `deviceinfo_herolte`), adding `eps_lock`-serialized `kiocb->private = NULL` clearance between `ffs_user_copy_worker()` and `ffs_aio_cancel()` plus `atomic_inc_not_zero(&io_data->mm->mm_users)` / `mmput()` guards before `use_mm()`. Verified with Halium 11 GCC `4.9` (`0` gadget warnings, [CI Run `48135525176`](https://github.com/Xsoleils/herolte-ubuntu-touch-24.04/actions/runs/48135525176)) and **merged by `@NotKit` as [`71309f85`](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/kernel-samsung-universal8890/-/commit/71309f857e27c33097f0933466973d86da566531)**. *(Daily OTA `1024` still ships `boot=20230827-12038`, so keep `1021` + AIO `boot.img` until a new `boot` build lands.)*
  * **Upstream CI MR ([`samsung-exynos8890!3`](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/samsung-exynos8890/-/merge_requests/3)) — CLOSED:** Closed (`#note_4439192012`) because forcing `default: tags: [ubports]` stalls community fork pipelines that lack `ubports`-tagged runners (`#3170754727`), whereas unmodified `.gitlab-ci.yml` passes cleanly on shared runners.
  * **`24.04` Compatibility Workaround MR ([`samsung-exynos8890!4`](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/samsung-exynos8890/-/merge_requests/4)) & [`lxc-android-config#57`](https://gitlab.com/ubports/development/core/hybris-support/lxc-android-config/-/work_items/57#note_4429606045):** Traced `device-hacks.service` (`2min 33.235s`), `120x` GNSS kills, and `242x` `lxc.seccomp` boot spam to `android_shell.sh lshal` (`lxc-attach` `same_ns: 529 Permission denied - Failed to open 4(ns/user)` under LXC `5.0.3`). Framed `!4` (`7c87bf42`, `08dd07a8`, CI [`#3171235372`](https://gitlab.com/Xsoleils/samsung-exynos8890/-/pipelines/3171235372) **Passed**) explicitly as a **`24.04` compatibility workaround** calling host `/system/bin/lshal`, logging `$lshal_rc` on 120-retry timeout, and returning `unknown` instead of `down` on empty `lshal` output to prevent false GNSS kills. Posted live `uid_map`, `CapEff`, `yama.ptrace_scope`, `CONFIG_*`, `/etc/apparmor.d/lxc-attach` (`abi <abi/4.0>` on Linux `3.18.140`), and `liblxc.so.1.7.0` diagnostics on `#57`.
  * **Libertine Rebase, Hardening & Unit Tests ([`libertine!151`](https://gitlab.com/ubports/development/core/libertine/-/merge_requests/151#note_4429559380)):** Rebased onto upstream `main` (`c2add2f`, status `Ready to merge`, `@UBportsJenkinsService` DEB build **SUCCESS** [`#note_4429947282`](https://gitlab.com/ubports/development/core/libertine/-/merge_requests/151#note_4429947282)) and updated (`c085e60d`, `afbe02c4`) so `_ensure_resolv_conf_mountpoint()` only unlinks `/run`, root-escaping, looping, or container-relative broken symlinks (without `os.path.realpath()` host leaks) with race-safe creation + `tests/unit/test_chroot_container.py` (`5/5 OK` via `python3 -m unittest` on Ubuntu Touch `24.04`).
  * **`devices.ubuntu-touch.io!698` & `lomiri-camera-app!251`:** `!698` is **`Ready to merge`** (in fork CI `#18809390513`, `stylelint`/`eslint`/`astro build` pass; only `getRepositoryActivity` hits GitLab's unauthenticated API `429` rate limit without upstream `Pushserver authcode`); `!251` CI pipeline `#3166048856` **Passed** (`Reviewers needed`).
  * **Local Device Workarounds (`SM-G930F`):** Unupstreamed local workarounds include `s7-navkeys.service`, `s7-bt-sbc.service` forcing `sbc` on `bluez_card.*` (eliminating `ldac_hq` crackle on the `921600`-baud `ttySAC1` UART), uninstalling `onboard` (`11/SEGV` on Wayland), and `vim-ut`/`lxterminal-ut`/`kitty-ut` wrappers (`GTK_IM_MODULE=Maliit`, dynamic `DISPLAY`) plus host `/home/phablet/.local/bin/vim` for native Maliit OSK support.
* **Remaining Open Upstream Issues:** [`lomiri-camera-app#226`](https://gitlab.com/ubports/development/apps/lomiri-camera-app/-/work_items/226) (`[HIGH-1]`), [`lxc-android-config#57`](https://gitlab.com/ubports/development/core/hybris-support/lxc-android-config/-/work_items/57) (`[MED-1]`).
