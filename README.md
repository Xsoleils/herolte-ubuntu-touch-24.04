# Samsung Galaxy S7 (`SM-G930F` / `herolte`) — Ubuntu Touch `24.04-1.x` QA Audit & Contributions

This repository collects the real-hardware QA audit, adaptation fixes, ready-to-file upstream bug drafts, and Turkish (`tr`) Weblate translation files produced on a **Samsung Galaxy S7 Exynos (`herolte`)** upgraded to **Ubuntu Touch `24.04-1.x` (`Ubuntu 24.04.5 LTS`, build `1021`, Linux `3.18.140-ge697e3acd8b2`)**.

## Contents

* [TEST_24.04_CHECKLIST.md](./TEST_24.04_CHECKLIST.md) — Hardware & subsystem QA checklist (Turkish). *(SIM card was not inserted during testing; cellular calls/SMS/LTE data remain marked untested.)*
* [REPORT_24.04_HEROLTE.md](./REPORT_24.04_HEROLTE.md) — Severity-ranked engineering QA report and telemetry summary (`CRITICAL` → `LOW`).
* [`patches/`](./patches/overlay_template/system/) — Fixed `herolte` adaptation files verified on `24.04-1.x` build `1021`:
  * [`70-exynos8890.rules`](./patches/overlay_template/system/usr/lib/udev/rules.d/70-exynos8890.rules) — Fixes `14` `systemd-udevd` unknown Android user/group errors (`udevadm verify`: `Success: 1, Fail: 0`).
  * [`hciattach_manager_udev.py`](./patches/overlay_template/system/usr/libexec/lxc-android-config/device-hacks.d/hciattach_manager_udev.py) — Fixes Python `3.12.3` `SyntaxWarning: invalid escape sequence '\['`.
* [`upstream-issues/`](./upstream-issues/) — Exported `git format-patch` and 4 ready-to-file UBports GitLab issue / MR drafts:
  * [Patch file](./upstream-issues/0001-Fix-Ubuntu-24.04-udev-Android-IDs-and-Python-3.12-Sy.patch)
  * [01 — USB ADB `offline` (`UsbFfs EINVAL` on 3.18 kernel)](./upstream-issues/01-ubports-adbd-usbffs-einval-3.18.md)
  * [02 — `camera.ubports` `4.2.1` `SIGSEGV`, `camera-app.qml:73`, and `fimc_is` `-22` errors](./upstream-issues/02-camera-app-segv-and-qml-orientation.md)
  * [03 — Libertine `20.04 → 24.04` `/etc/resolv.conf` breakage & missing `tr_TR.utf8` locale](./upstream-issues/03-libertine-2404-resolv-conf-and-locale.md)
  * [04 — `samsung-exynos8890` MR description & `lxc-android-config` `lxc.seccomp` spam (`242x`)](./upstream-issues/04-herolte-2404-mr-and-lxc-seccomp.md)
* [`translations-tr/`](./translations-tr/) — Verified Turkish (`.po`) Weblate packages (`0` errors on `msgfmt --check --statistics`, `100%` coverage vs `de.mo` gaps):
  * [README_WEBLATE_TR.md](./translations-tr/README_WEBLATE_TR.md)
  * [`lomiri-system-settings-tr.po`](./translations-tr/lomiri-system-settings-tr.po) (`48` entries)
  * [`lomiri-tr.po`](./translations-tr/lomiri-tr.po) (`46` entries)
  * [`lomiri-indicator-network-tr.po`](./translations-tr/lomiri-indicator-network-tr.po) (`113` entries)
  * [`lomiri-settings-components-tr.po`](./translations-tr/lomiri-settings-components-tr.po) (`96` entries)
