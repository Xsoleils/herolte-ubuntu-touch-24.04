# Samsung Galaxy S7 (`SM-G930F` / `herolte`) — Ubuntu Touch `24.04-1.x` QA, Kernel Fixes & Tools

[![Verify QA Patches & Tools](https://github.com/Xsoleils/herolte-ubuntu-touch-24.04/actions/workflows/verify-repo.yml/badge.svg)](https://github.com/Xsoleils/herolte-ubuntu-touch-24.04/actions/workflows/verify-repo.yml)
[![Release v4-2026-12-14](https://img.shields.io/badge/release-v4--2026--12--14-blue)](https://github.com/Xsoleils/herolte-ubuntu-touch-24.04/releases/tag/v4-2026-12-14)
[![License: MIT / GPL-2.0](https://img.shields.io/badge/license-MIT%20%2F%20GPL--2.0--only-green)](./LICENSE)

> **Scope:** Real-hardware QA campaign, upstreamed Linux `3.18.140` kernel & Halium 11 adaptation patches, reproducible build/verification tools, and UBports Core bug fixes developed on a **Samsung Galaxy S7 Exynos (`SM-G930F` / `herolte`)** running **Ubuntu Touch `24.04-1.x` (`Ubuntu 24.04.5 LTS`, Halium 11)**.  
> *Note: This repository tracks QA, patches, and tools on top of UBports' existing Halium 11 port rather than an OS port from scratch. `hero2lte` (S7 Edge) and `gracerlte` share `samsung-exynos8890` but have not been hardware-tested here.*

---

## System Stack & Intervention Map

```text
┌─────────────────────────────────────────────────────────────────────────┐
│ Ubuntu Touch 24.04-1.x (Noble) · Lomiri · Morph Browser · Camera · MTP  │
│  ↳ apparmor-easyprof-ubuntu!67 · lomiri-camera-app!251 · libertine!151  │
│  ↳ pulseaudio!25 (BlueZ5 SIGABRT) · mtp!5 (init return + RestartSec)    │
├─────────────────────────────────────────────────────────────────────────┤
│ Halium 11 Adaptation · LXC 5.0 · libhybris · oFono · sensorfwd · BlueZ  │
│  ↳ samsung-exynos8890!2 (udev/Py3.12), !4 (host lshal), !5 (BT 3 Mbps)  │
│  ↳ lxc-android-config#57 (AppArmor 4.0 userns root cause isolated)      │
├─────────────────────────────────────────────────────────────────────────┤
│ Linux 3.18.140 (Exynos 8890 ARM64, CONFIG_ARM64_PAN=y, GCC 4.9)         │
│  ↳ kernel!1 & !2 (FunctionFS AIO + USER_DS + eps_lock cancel hardening) │
│  ↳ kernel!3 (5-file Exynos FIMC-IS2 V4L2 video_drvdata panic fix)       │
├─────────────────────────────────────────────────────────────────────────┤
│ Samsung Galaxy S7 (SM-G930F / herolte) · Exynos 8890 · 4 GB RAM · BCM4359│
└─────────────────────────────────────────────────────────────────────────┘
```

---

## Upstream Contributions (`6` Merged · `6` Open)

### Merged Upstream (`@NotKit`)

| Repository | MR / Issue | Summary |
| :--- | :--- | :--- |
| **`kernel-samsung-universal8890`** | [!1](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/kernel-samsung-universal8890/-/merge_requests/1) · [!2](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/kernel-samsung-universal8890/-/merge_requests/2) | Backported USB FunctionFS AIO (`read_iter`/`write_iter`) + `ARM64 PAN` `set_fs(USER_DS)` + `eps_lock` `kiocb->private` cancel-race & `mm_users`/`mmput` hardening into `lineage-18.1` and `halium-11.0-4.2-bt-focal` (`71309f85`), fixing `adbd 14.0` `UsbFfs EINVAL` (`adbd#8`). |
| **`kernel-samsung-universal8890`** | [!3](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/kernel-samsung-universal8890/-/merge_requests/3) · [#1](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/kernel-samsung-universal8890/-/work_items/1) *(Closed)* | Fixed `video_drvdata()` type confusion (`struct fimc_is_core *` vs `struct fimc_is_video *`) across 5 `fimc-is2` V4L2 drivers (`a9ab4ca2`), eliminating instant kernel panic on `/dev/video150` `VIDIOC_QUERYCAP`. |
| **`samsung-exynos8890`** | [!2](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/samsung-exynos8890/-/merge_requests/2) | Replaced numeric Android UIDs/GIDs in `70-exynos8890.rules` with named host users/groups and fixed Python `3.12` regex `SyntaxWarning` (`2db0c999`). |
| **`samsung-exynos8890`** | [!4](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/samsung-exynos8890/-/merge_requests/4) | `24.04` compatibility workaround invoking host `/system/bin/lshal` directly (`d3fd8b8f`), avoiding `lxc-attach` `ns/user` `EACCES` boot delay (`lxc-android-config#57`). |
| **`samsung-exynos8890`** | [!5](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/samsung-exynos8890/-/merge_requests/5) · [#14](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/samsung-exynos8890/-/work_items/14) *(Closed)* | Raised BCM4359 Bluetooth `hciattach` UART baud on `/dev/ttySAC1` from `921600` (`~737 kbit/s`) to `3000000` (`~2,400 kbit/s`), live-verified with `000 000 000 000` UART errors (`c1ae7e7f`). |

### Open Upstream MRs & Issues

| Repository | Link | CI / Build | Summary |
| :--- | :--- | :--- | :--- |
| **`devices.ubuntu-touch.io`** | [!698](https://gitlab.com/ubports/infrastructure/devices.ubuntu-touch.io/-/merge_requests/698) | `mergeable` | Add `24.04 (noble)` feature status (`noble.md`) & active `herolte` maintainer (`data.md`), backed by live cellular, deep-sleep, sensor, and BT QA. |
| **`apparmor-easyprof-ubuntu`** | [!67](https://gitlab.com/ubports/development/core/apparmor-easyprof-ubuntu/-/merge_requests/67) · [morph#658](https://gitlab.com/ubports/development/core/morph-browser/-/work_items/658) | Jenkins DEB `SUCCESS` | Allow read-only SoC-nested PCIe sysfs paths (`/sys/devices/{,**/}pci[0-9]*/**/`) in `webview` policygroup (`20.04`–`26.04.1`), fixing `morph-browser` `libpci` `exit(1)` → `SIGSEGV`. |
| **`packaging/pulseaudio`** | [!25](https://gitlab.com/ubports/development/core/packaging/pulseaudio/-/merge_requests/25) | Jenkins DEB `SUCCESS` | Quilt patch `0918`: avoid `SIGABRT` in `pa_bluetooth_device_switch_codec()` (`bluez5-util.c:470`) and pre-validate `choose_remote_endpoint()` in `module-bluez5-device.c`. |
| **`mtp`** | [!5](https://gitlab.com/ubports/development/core/mtp/-/merge_requests/5) | Jenkins DEB `SUCCESS` | Add missing `return 1;` in `server/server.cpp` `catch (std::exception&)` and `RestartSec=1` in `mtp-server.user.service` (`+2` lines). |
| **`libertine`** | [!151](https://gitlab.com/ubports/development/core/libertine/-/merge_requests/151) · [#137](https://gitlab.com/ubports/development/core/libertine/-/work_items/137) | Jenkins DEB `SUCCESS` | `ChrootContainer` fix restricting `/etc/resolv.conf` replacement to `/run`/escaping/broken symlinks + race-safe creation + `5/5` unit tests. |
| **`lomiri-camera-app`** | [!251](https://gitlab.com/ubports/development/apps/lomiri-camera-app/-/merge_requests/251) · [#226](https://gitlab.com/ubports/development/apps/lomiri-camera-app/-/work_items/226) | GitLab CI `Passed` | QML guard for `sensorOrientationAngle` on `FaceUp`/`FaceDown`/`Undefined`; teardown `SIGSEGV` isolated via core dump to `cameraplugin-aal` (fixed in `qtubuntu-camera!32`). |
| **`lxc-android-config`** | [#57](https://gitlab.com/ubports/development/core/hybris-support/lxc-android-config/-/work_items/57) | Issue Open | Isolated `lxc-attach` `ns/user` `EACCES` via A/B test to AppArmor `4.0` on Linux `3.18` lacking `policy/unconfined_restrictions/userns`. |
| **Hosted Weblate (`tr`)** | [Lomiri `tr`](https://hosted.weblate.org/projects/lomiri/-/tr/) | `0` checks | 5 targeted Turkish components brought to `100.0%` (`lomiri`, `lomiri-system-settings`, `lomiri-settings-components`, `lomiri-indicator-network`, `address-book-app`). |

---

## Live Hardware Verification Summary (`SM-G930F` / `herolte`)

| Subsystem | Status | Verified Evidence |
| :--- | :--- | :--- |
| **USB ADB (FunctionFS AIO)** | ✅ Verified | `adb_aio_race_test.py` `5/5` mid-transfer `4 MiB` kill + `adb kill-server` + `3x1 MiB` SHA-256 match, `0` panics (`v4` kernel). |
| **V4L2 Camera (`/dev/video150`)** | ✅ Verified | `QUERYCAP_OK` on `/dev/video130`, `/dev/video140`, `/dev/video150` (`0` panics, `0` reboots). |
| **Cellular / Modem / RIL** | ✅ Verified | SIM PIN unlock, LTE registration & `rmnet1` data (`0%` loss, `63.7 ms` min RTT), SMS, incoming & outgoing voice calls, earpiece/speaker switching (`audioRoutings`), in-call volume control. *(Cosmetic oFono `Strength: 0` indicator noted.)* |
| **Bluetooth UART (`BCM4359`)** | ✅ Verified | `/dev/ttySAC1` at `3000000` baud, clean 48 kHz stereo A2DP playback, `error_cnt = 000 000 000 000`. |
| **Deep Sleep (`mem` Suspend)** | ✅ Verified | `autosleep=mem`, `suspend_stats success: 5, failed: 0`, `92.5 ms` suspend / `102–107 ms` resume, `-145 mA → -68 mA` (with Waydroid stopped). |
| **Sensors & GNSS HAL** | ✅ Verified | `9/9` `sensorfw` sensors returning live physical values (`error=0`); `test_gps` (`gps.samsungP6android`) engine on & tracking started. |
| **AppArmor & Container Isolation** | ✅ Verified | `aa-status`: `159` loaded, `65` enforced (including click apps & `lxc-start`), `0` `DENIED` on boot; `/dev/{,anbox-}*binder` & `/dev/ashmem` active. |
| **Untested (`?` on `!698`)** | ⏳ Pending | VoLTE, Dual-SIM, Hotspot, 3.5 mm earphones, microSD, NFC, wireless charging, outdoor GNSS 3D TTFF. |

---

## Prebuilt Verified `v4` Kernel & Reproducibility

Because `samsung-exynos8890` `focal` upstream CI is currently blocked by GitLab `ci_quota_exceeded` (so UBports Daily OTA `1035` still ships the `2023-08-27` boot image), the live-verified `v4` `boot.img` and kernel `Image` are permanently archived in **[GitHub Release `v4-2026-12-14`](https://github.com/Xsoleils/herolte-ubuntu-touch-24.04/releases/tag/v4-2026-12-14)** with full commit SHAs and SHA-256 checksums in **[`BUILD_MANIFEST.md`](./BUILD_MANIFEST.md)**.

To verify repository patches, udev rules, and boot repacking locally:
```bash
python3 tools/repack_boot.py --self-test
python3 tools/adb_aio_stress_test.py
python3 tools/adb_aio_race_test.py
```

---

## Repository Structure

* [`BUILD_MANIFEST.md`](./BUILD_MANIFEST.md) — Pinned upstream commit SHAs, defconfig & `v4` `Image`/`boot.img` SHA-256 checksums, OTA lag status, and live telemetry.
* [`LICENSE`](./LICENSE) — MIT License (tools & docs) + `GPL-2.0-only` notice (Linux kernel patches).
* [`REPORT_24.04_HEROLTE.md`](./REPORT_24.04_HEROLTE.md) — Severity-ranked QA report (`CRITICAL` → `LOW`) and resolutions.
* [`TEST_24.04_CHECKLIST.md`](./TEST_24.04_CHECKLIST.md) — Detailed hardware & subsystem QA checklist (Turkish).
* [`KERNEL_AIO_AND_CI_GUIDE.md`](./KERNEL_AIO_AND_CI_GUIDE.md) — Technical deep-dive into Linux `3.18.140` FunctionFS AIO, `ARM64 PAN` `set_fs(USER_DS)`, and GCC `4.9` CI.
* [`patches/`](./patches/) — Upstreamed kernel patches (`0002`, `0003`) and adaptation overlay templates (`70-exynos8890.rules`, `hciattach_manager_udev.py`).
* [`tools/`](./tools/) — `repack_boot.py`, `adb_aio_stress_test.py`, and `adb_aio_race_test.py`.
* [`upstream-issues/`](./upstream-issues/) — Detailed bug reports (`01`–`06`) and exported adaptation patch `0001`.
* [`translations-tr/`](./translations-tr/) — Historical snapshot of Turkish `.po` packages (Weblate is the source of truth).
* [`.github/workflows/`](./.github/workflows/) — Automated repository QA (`verify-repo.yml`) and reproducible Halium 11 GCC `4.9` kernel compile verification (`build-herolte-kernel-aio.yml`).
