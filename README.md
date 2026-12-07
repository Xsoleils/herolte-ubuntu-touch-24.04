# Samsung Galaxy S7 (`SM-G930F` / `herolte`) — Ubuntu Touch `24.04-1.x` QA Audit, Fixes & Tools

This repository collects the real-hardware QA audit, upstreamed kernel & adaptation fixes, live-device verification tools, GitHub Actions CI checks, upstream UBports bug reports, and Turkish (`tr`) Weblate translation packages produced on a **Samsung Galaxy S7 Exynos (`herolte`)** running **Ubuntu Touch `24.04-1.x` (`Ubuntu 24.04.5 LTS`, build `1021`, Linux `3.18.140`)**.

## Upstream Contributions & Live Status

| Target | Link | Status | Summary |
| :--- | :--- | :--- | :--- |
| **`kernel-samsung-universal8890`** | [!1](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/kernel-samsung-universal8890/-/merge_requests/1) | **Merged** (`236c7132` by `@NotKit`) | Linux `3.18.140` FunctionFS AIO (`read_iter`/`write_iter`) + `ARM64 PAN` `set_fs(USER_DS)` fix resolving `CRITICAL` USB ADB `offline` (`adbd#8`) |
| **`samsung-exynos8890`** | [!2](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/samsung-exynos8890/-/merge_requests/2) | **Approved** (`@NotKit`, squash enabled) | Replace legacy Android user/group names in `70-exynos8890.rules` with named host users/groups (`system`, `video`, `android_graphics`, `android_media`, `radio`) + `hciattach_manager_udev.py` Python 3.12 `SyntaxWarning` fix |
| **`devices.ubuntu-touch.io`** | [!698](https://gitlab.com/ubports/infrastructure/devices.ubuntu-touch.io/-/merge_requests/698) | **MR Open** | Add `Ubuntu 24.04 (noble)` feature status (`noble.md`) and list `Yusuf (Soleil)` as active `herolte` maintainer (`data.md`) |
| **`adbd`** | [#8](https://gitlab.com/ubports/development/core/packaging/adbd/-/work_items/8) | **Open** ([!1 proof linked](https://gitlab.com/ubports/development/core/packaging/adbd/-/work_items/8#note_4409548630)) | USB ADB `UsbFfs EINVAL` regression on Linux `< 4.4` kernels |
| **`lomiri-camera-app`** | [!251](https://gitlab.com/ubports/development/apps/lomiri-camera-app/-/merge_requests/251) · [#226](https://gitlab.com/ubports/development/apps/lomiri-camera-app/-/work_items/226) | **MR Open** | QML fix guarding `sensorOrientationAngle` (`03c59b05`) for `FaceUp`/`FaceDown`/`Undefined` (`camera-app.qml:73`); `#226` also tracks teardown `SIGSEGV` & `fimc_is` |
| **`libertine`** | [!151](https://gitlab.com/ubports/development/core/libertine/-/merge_requests/151) · [#137](https://gitlab.com/ubports/development/core/libertine/-/work_items/137) | **MR Open (Jenkins DEB `SUCCESS`)** | `ChrootContainer` fix (`72964a4d`) handling dangling `etc/resolv.conf` symlinks before `bwrap --ro-bind`; `#137` also tracks missing `tr_TR.utf8` locale |
| **`lxc-android-config`** | [#57](https://gitlab.com/ubports/development/core/hybris-support/lxc-android-config/-/work_items/57) | **Open** | `lxc.seccomp` unsupported config key boot log spam (`242x`) |
| **Hosted Weblate (`tr`)** | [Lomiri `tr`](https://hosted.weblate.org/projects/lomiri/) | **100.0% (4/4)** | `lomiri-indicator-network` `209/209` (`0` checks), `lomiri-settings-components` `108/108` (`0` checks), `lomiri-system-settings` `757/757`, `lomiri` `218/218` |

## Repository Structure

* [REPORT_24.04_HEROLTE.md](./REPORT_24.04_HEROLTE.md) — Severity-ranked QA report (`CRITICAL` → `LOW`), environment telemetry, and `2026-12-07` post-audit resolutions.
* [TEST_24.04_CHECKLIST.md](./TEST_24.04_CHECKLIST.md) — Hardware & subsystem QA checklist (Turkish) with post-audit resolution updates. *(SIM card not inserted during testing; cellular calls/SMS/LTE remain untested.)*
* [KERNEL_AIO_AND_CI_GUIDE.md](./KERNEL_AIO_AND_CI_GUIDE.md) — Technical deep-dive into Linux `3.18.140` FunctionFS AIO, the `ARM64 PAN` `set_fs(USER_DS)` panic root cause & fix, CI build steps, and hardware verification.
* [`patches/`](./patches/) — Adaptation & kernel patches:
  * [`patches/kernel/0002-kernel-f_fs-backport-aio-support.patch`](./patches/kernel/0002-kernel-f_fs-backport-aio-support.patch) — Merged upstream into `kernel-samsung-universal8890` (`lineage-18.1`).
  * [`patches/overlay_template/system/usr/lib/udev/rules.d/70-exynos8890.rules`](./patches/overlay_template/system/usr/lib/udev/rules.d/70-exynos8890.rules) — Named host users/groups only (`0` numeric IDs).
  * [`patches/overlay_template/system/usr/libexec/lxc-android-config/device-hacks.d/hciattach_manager_udev.py`](./patches/overlay_template/system/usr/libexec/lxc-android-config/device-hacks.d/hciattach_manager_udev.py) — Python `3.12` raw regex fix.
* [`tools/`](./tools/) — Reusable verification & boot packaging utilities:
  * [`tools/repack_boot.py`](./tools/repack_boot.py) — Samsung `SEANDROIDENFORCE` + `mkbootimg_modified` SHA-1 `boot.img` repacker (includes `--self-test`).
  * [`tools/adb_aio_stress_test.py`](./tools/adb_aio_stress_test.py) — Live USB ADB multi-shell + `1 MiB` `push`/`pull` SHA-256 + panic-free uptime verifier.
* [`upstream-issues/`](./upstream-issues/) — Exported `0001` adaptation patch and detailed bug reports (`01`–`04`).
* [`translations-tr/`](./translations-tr/) — Initial Turkish `.po` packages + `weblate-100pct-followup/` fixes bringing all 4 Weblate components to `100.0%` (`0` `msgfmt` errors).
* [`.github/workflows/`](./.github/workflows/) — Automated repository QA (`verify-repo.yml`) and Halium 11 GCC `4.9` kernel compile verification (`build-herolte-kernel-aio.yml`).
