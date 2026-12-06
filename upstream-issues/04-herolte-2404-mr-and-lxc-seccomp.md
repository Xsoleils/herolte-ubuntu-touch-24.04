# `herolte` (`samsung-exynos8890`) `24.04` Upstream MR Description & `lxc-android-config` Boot Error Report

---

## Part A — Merge Request Draft for `samsung-exynos8890`

* **Branch / Commit:** `noble-24.04-testing` (`4ebb51a`)
* **Patch file:** [0001-Fix-Ubuntu-24.04-udev-Android-IDs-and-Python-3.12-Sy.patch](./0001-Fix-Ubuntu-24.04-udev-Android-IDs-and-Python-3.12-Sy.patch)
* **Title:** `Fix Ubuntu 24.04 udev Android IDs and Python 3.12 SyntaxWarning`

### Description
Testing Ubuntu Touch `24.04-1.x` (Noble, build `1021`) on `herolte` (`SM-G930F`) flagged two adaptation issues during boot:

1. **`systemd-udevd` rejects Android user/group names missing on Ubuntu 24.04 in `70-exynos8890.rules` (`14` verify warnings / `11` boot `err` lines):**
   `systemd-udevd` ignores ownership/group rules for `/dev/ump`, `/dev/exynos-mem`, `/dev/media0`, `/dev/media1`, `/dev/m2m1shot_scaler0`, `/dev/m2m1shot_scaler1`, `/dev/fimg2d`, `/dev/media2`, `/dev/m2m1shot_jpeg`, and `/dev/umts_csd` because Android names `graphics`, `camera`, `mediacodec`, `cameraserver`, `media`, and `loop_radio` do not exist in host `/etc/passwd` or `/etc/group`.
   * Cross-checked against host `/etc/group` and `android_ids` in `/android/system/lib64/libc.so`:
     * `graphics` -> `android_graphics` (`1003`)
     * `camera` -> `1006`
     * `mediacodec` -> `1046`
     * `cameraserver` -> `1047`
     * `media` -> `1013` / `android_media` (`1013`)
     * `loop_radio` -> `1030`
2. **Python 3.12 `SyntaxWarning` in `hciattach_manager_udev.py:172`:**
   `re.compile("^KERNEL\[.+\]\s*...")` triggers `SyntaxWarning: invalid escape sequence '\['` on Python `3.12.3` during `8890bluetooth.service` startup. Converting the regex literal to a raw string (`r"..."`) resolves the warning cleanly.

### Verification on `herolte` (`24.04-1.x` build `1021`)
* `udevadm verify`:
  * Before patch: `14` unknown user/group errors (`Success: 0, Fail: 1`)
  * After patch: **`Success: 1, Fail: 0`** (exit code `0`)
* Python `3.12.3` strict `SyntaxWarning` compilation check on `hciattach_manager_udev.py`: **`PYTHON_COMPILE_OK_ZERO_WARNINGS`**

---

## Part B — Upstream Issue Draft for `lxc-android-config` / `lxc` (`24.04`)

* **Title:** `[24.04] Unsupported config key "lxc.seccomp" floods boot journal (242x) + /dev/binderfs error on 3.18 Halium`
* **Packages:** `lxc` `1:5.0.3-2ubuntu7.3`, `lxc-android-config` `1.1+0~20261020180443.13+ubports24.04.1~1.gbp9754c7`
* **Device / Kernel:** `herolte`, `Linux 3.18.140-ge697e3acd8b2`

### Observed Journal Errors (`journalctl -b -p err`)
Out of `270` system `err` lines in one boot, **`242` lines (`89.6%`)** are:
```text
start-android-container[2969]: lxc-start: android: ../src/lxc/confile.c: get_config_unsupported_key: 170 Invalid argument - Unsupported config key "lxc.seccomp"
lxc-start[2969]: android: confile - ../src/lxc/confile.c:get_config_unsupported_key:170 - Invalid argument - Unsupported config key "lxc.seccomp"
```
Note: `/var/lib/lxc/android/config` itself does not define `lxc.seccomp`, and `/usr/share/lxc/config/common.conf:82` uses `lxc.seccomp.profile`.

Additionally, `lxc-start[2981]` logs on 3.18 kernels lacking `binderfs`:
```text
lxc-start[2981]: android: utils - ../src/lxc/utils.c:safe_mount:1220 - No such file or directory - Failed to mount "/dev/binderfs" onto "/usr/lib/aarch64-linux-gnu/lxc/rootfs/dev/binderfs"
```
(Despite `optional` / fallback handling, it still logs at `err` priority.)
