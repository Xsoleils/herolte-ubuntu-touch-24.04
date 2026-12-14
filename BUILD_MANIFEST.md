# Build & Provenance Manifest (`herolte` / `SM-G930F` — Ubuntu Touch `24.04-1.x`)

**Last verified:** 2026-12-14  
**Device:** Samsung Galaxy S7 Exynos (`SM-G930F` / `herolte`, Halium 11, Linux `3.18.140`)  
**Note:** `hero2lte` (S7 Edge) and `gracerlte` share `samsung-exynos8890` but have **not** been hardware-tested by this QA campaign.

---

## 1. Upstream Source Pins (Verified 2026-12-14)

| Component | Repository | Branch | Verified Commit SHA | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Kernel** | `ubports/porting/community-ports/android11/samsung-galaxy-s7/kernel-samsung-universal8890` | `halium-11.0-4.2-bt-focal` | `a9ab4ca252ee0dd74167c1db4c7f9791901062cb` | Includes FunctionFS AIO (`!2`) + `fimc-is2` `vidioc_querycap` fix (`!3`, merged `2026-12-14`) |
| **Device Tree / Adaptation** | `ubports/porting/community-ports/android11/samsung-galaxy-s7/samsung-exynos8890` | `focal` | `d3fd8b8fa4c3e0f5096eb134544d9634ed6250e3` | Includes udev/Python 3.12 (`!2`), host `lshal` (`!4`), and BT `3000000` baud (`!5`, merged `2026-12-14`) |
| **Kernel Defconfig** | `arch/arm64/configs/exynos8890-herolte_defconfig` | `halium-11.0-4.2-bt-focal` | SHA-256: `3c48ca371c92cfc21d0f6271c3f9c5917bad7c64b1f39643b836e198c09f8163` | `CONFIG_USB_G_ANDROID=y`, `CONFIG_SECURITY_APPARMOR=y`, `CONFIG_ASHMEM=y`, `CONFIG_USER_NS=y`, `CONFIG_SECCOMP=y`, `# CONFIG_MODULES is not set` |
| **Toolchain (ARM64)** | `android.googlesource.com/.../aarch64-linux-android-4.9` | `pie-gsi` | GCC `4.9` (Halium 11 standard) | Used in GitHub Actions & local WSL2 builds |
| **Toolchain (ARM32)** | `android.googlesource.com/.../arm-linux-androideabi-4.9` | `pie-gsi` | GCC `4.9` (Halium 11 standard) | Required for `CROSS_COMPILE_ARM32` |

---

## 2. Verified Live-Device Artifacts (`v4` Kernel + `24.04-1.x` Daily Rootfs)

| Artifact | Size (bytes) | SHA-256 | Notes |
| :--- | ---: | :--- | :--- |
| `Image` (`v4`: AIO + `USER_DS` + `fimc-is2`) | `35,431,408` | `bc9761c7b8e44bd42749a508f3c7d97fedfc500fc8e7d6d880ac5e5fbbd09648` | Built from `71309f85` + `0003` (`fimc-is2` fix, now merged as `a9ab4ca2`) |
| `boot-ut-2404-aio-v4-fimc-is2-fix.img` | `41,373,712` | `0c07a32c87f7e4b25741f4e2c74803b8d39f080ecccd46a05afa127ee654abc2` | Repacked with `tools/repack_boot.py` over stock Halium 11 ramdisk + `prebuilt_dt_herolte.img` + SEAndroid footer |
| Active `/dev/sda5` (`BOOT` partition, 40 MiB padded) | `41,943,040` | `ad40916208d3c302cf4ad25da917dcb48c194e51538370fec456ebffe3582036` | Read-back verified on `SM-G930F` (`3.18.140-g71309f857e27-dirty`) |

---

## 3. UBports System-Image OTA Baseline vs. Upstream Lag

- **Tested device baseline:** `24.04-1.x/arm64/android9plus/daily` build `1021` (`rootfs=2026-12-06T02:28:08Z`, `device=20261024-11791`, `boot=20230827-12038`), running verified `v4` `boot.img` on `/dev/sda5`.
- **Latest UBports daily OTA (as of `2026-12-14`):** build `1031` (`rootfs=2026-12-14T02:28:14Z`), still shipping `device=20261024-11791` and `boot=20230827-12038` because post-merge `samsung-exynos8890` `focal` CI pipelines (`#3194204185`, `#3194204258`) failed with `ci_quota_exceeded` on GitLab shared runners.
- **Verification note:** Once `samsung-exynos8890` `focal` CI builds and publishes new `boot`/`device` tarballs to `system-image.ubports.com`, a clean OTA upgrade + reboot + ADB/camera/BT re-verification will be recorded here.

---

## 4. Live Security & Kernel Subsystem Snapshot (`SM-G930F`, 2026-12-14)

- **AppArmor:** `apparmor` module loaded; **159 profiles loaded, 65 profiles in `enforce` mode** (including click apps and `lxc-start`); **0 `apparmor="DENIED"`** in current boot. Kernel features lack `policy/unconfined_restrictions/userns` (Linux `3.18` structural limit, tracked in `lxc-android-config#57`).
- **Binder & Ashmem:** `/dev/binder`, `/dev/hwbinder`, `/dev/vndbinder`, `/dev/anbox-{binder,hwbinder,vndbinder}`, and `/dev/ashmem` all present (`CONFIG_ASHMEM=y`).
- **Cgroups:** `cgroup v1` (`/sys/fs/cgroup`).
- **CPU Hotplug:** `cpu0..5` online (`interactive`); `cpu6..7` parked (`online=0`) at idle per Exynos 8890 big.LITTLE hotplug policy.
- **Cellular / RIL (`G930FXXS8ETCA`, `/ril_0`):** Live SIM verified — `pinUnlock`, `carrierInfo` (`Status: registered`, `Technology: lte`, cosmetic `Strength: 0` indicator), `dataConnection` (`rmnet1` `3/3` ICMP to `1.1.1.1`, `0%` loss, `63.7 ms` min RTT), `sms`, and `voiceCall` (`RIL cause 16` normal clearing).
- **Observed failed systemd units:** `systemd-machine-id-commit.service` and `systemd-remount-fs.service` (expected on read-only Halium rootfs); `systemd-suspend.service` (`EBUSY` only when USB cable wakelock held; hardware `mem` deep sleep verified 5/5 unplugged); user unit `mtp-server.service` (`start-limit-hit` after clean exit `0` on USB disconnect).
