# `herolte` Linux `3.18.140` FunctionFS AIO Backport & `boot.img` CI Build Guide

## 1. Why USB ADB Fails on `24.04` (`adbd#8`)

1. On Ubuntu Touch `24.04`, `adbd` (`1:14.0.0+r45`) uses async Linux AIO (`io_submit` / `UsbFfsConnection`) against `/dev/usb-ffs/adb/ep*` and no longer includes the legacy synchronous `aio_compat` fallback.
2. In legacy `kernel-samsung-universal8890` (`halium-11.0-4.2-bt-focal`), `fs/aio.c` (`aio_run_iocb`, line 1434) checks:
   ```c
   if (!rw_op && !iter_op)
       return -EINVAL;
   ```
3. `drivers/usb/gadget/function/f_fs.c` (`ffs_epfile_operations`) originally only defined synchronous `.read = ffs_epfile_read` and `.write = ffs_epfile_write`, with neither `.aio_read`/`.aio_write` nor `.read_iter`/`.write_iter`. Consequently, every ADB read submission immediately returned `-EINVAL`.

---

## 2. How [0002-kernel-f_fs-backport-aio-support.patch](./patches/kernel/0002-kernel-f_fs-backport-aio-support.patch) Fixes It (Merged Upstream in [`!1`](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/kernel-samsung-universal8890/-/merge_requests/1))

Even though `exynos8890-herolte_defconfig` already enables `CONFIG_AIO=y` and `include/linux/fs.h` already supports `read_iter` / `write_iter` / `new_sync_read` / `new_sync_write`, `f_fs.c` lacked async request handling:

* Adds `<linux/aio.h>`, `<linux/uio.h>`, `<linux/mmu_context.h>`, and `<linux/workqueue.h>`.
* Allocates an ordered completion workqueue `ffs->io_completion_wq` in `ffs_data_new()`, flushes it after `functionfs_closed_callback()` in `ffs_data_closed()`, and destroys it in `ffs_data_put()`.
* Adds `struct ffs_io_data` (carrying `kiocb`, duplicated `iov_iter` vector memory `to_free`, bounce buffer `buf`, `mm`, `work`, `ep`, `req`, `ffs`) so both sync (`new_sync_read`/`new_sync_write`) and async (`io_submit`) paths share `ffs_epfile_io()`.
* Allocates per-request `usb_request` handles for async I/O (`-EIOCBQUEUED`), registers `ffs_aio_cancel` (`usb_ep_dequeue` under `ffs->eps_lock`) before acquiring `eps_lock`, copies read data in `ffs_user_copy_worker`, and calls `aio_complete(kiocb, ret, 0)` before freeing `io_data` to eliminate cancellation use-after-free races.

### Critical `ARM64 PAN` (`CONFIG_ARM64_PAN=y`) Discovery During Live Testing

Initial live hardware testing (`boot-ut-2404-aio.img`) fixed `-EINVAL` (`adb devices` transitioned from `offline` to `device`), but triggered an immediate kernel panic in `ffs_user_copy_worker` when an `adb shell` session wrote back to userspace. Capturing `/proc/last_kmsg` in UBports Recovery revealed:

```text
Workqueue: ffs_io_completion ffs_user_copy_worker
PC: copy_to_iter -> do_page_fault -> die("Accessing user space memory with fs=KERNEL_DS")
```

Because Exynos 8890 enables `CONFIG_ARM64_PAN=y` (`CONFIG_ARM64_UAO=y`), kernel worker threads run with `addr_limit == KERNEL_DS`. Calling `use_mm(io_data->mm)` alone does **not** switch `addr_limit`, causing any user-page fault in `arch/arm64/mm/fault.c` to panic immediately. Wrapping `copy_to_iter()` with `mm_segment_t oldfs = get_fs(); ... set_fs(USER_DS); ... set_fs(oldfs);` eliminates the panic completely.

---

## 3. Live Hardware Verification (`SM-G930F` / `herolte`)

* **CI Compile:** [GitHub Actions Run `47690544890`](https://github.com/Xsoleils/herolte-ubuntu-touch-24.04/actions/runs/47690544890) compiled `exynos8890-herolte_defconfig`, `drivers/usb/gadget/android.o`, and `Image` (`35,431,408` bytes) with **0 errors and 0 warnings** (`6m47s`).
* **Repack & Flash:** Repacked against live `Ubuntu 24.04.5 LTS` `halium-boot` ramdisk via [`tools/repack_boot.py`](./tools/repack_boot.py) (`41,373,712` bytes, SHA-256 readback verified on `/dev/block/sda5`).
* **Stress Test (`tools/adb_aio_stress_test.py`):**
  * `adb devices` -> `ce0217122b96852c05 device` on `Linux 3.18.140-ge697e3acd8b2-dirty`
  * 5 consecutive `adb shell` commands (`uname -a`, `/etc/os-release`, `id`, `systemctl --failed` → `0 loaded units listed.`, `adbd.service` journal) passed cleanly
  * `1 MiB` random payload `adb push` (`19.9 MB/s`) + `adb pull` (`30.9 MB/s`) matched bit-for-bit (`SHA-256: 92f36f0bd081c29aadda15a112c69de2c1ced175b2a1fa7a2ce21b367c5fe659`)
  * `uptime -s` remained unchanged before and after stress tests (`SAME_BOOT=True`, **zero kernel panics**)
* **Upstream Status:** Merged into UBports [`kernel-samsung-universal8890` (`lineage-18.1`) via MR `!1`](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/kernel-samsung-universal8890/-/merge_requests/1) (commit `236c7132`); also submitted targeting **`halium-11.0-4.2-bt-focal`** (the branch used by `deviceinfo_herolte`/`hero2lte`/`gracerlte`) via [**MR `!2`**](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/kernel-samsung-universal8890/-/merge_requests/2) (`d3a14e75`).

---

## 4. Repacking & Testing Tools

Run the synthetic boot repack self-test locally:

```bash
python3 tools/repack_boot.py --self-test
```

Repack a clean `boot.img` with a newly built `Image`:

```bash
python3 tools/repack_boot.py boot-clean.img Image boot-patched.img
```

Verify USB ADB stability on a booted device:

```bash
python3 tools/adb_aio_stress_test.py --size-mb 1.0
```

---

## 5. How `samsung-exynos8890` CI Builds `boot.img`

From `.gitlab-ci.yml`, `build.sh`, `deviceinfo_herolte`, and `halium-generic-adaptation-build-tools` (`halium-11`):

* **Container:** `ubuntu:20.04` with `python2` symlinked to `/usr/bin/python` (`build-essential`, `bc`, `bison`, `flex`, `libssl-dev`, `cpio`, `android-tools-mkbootimg`, `kmod`, etc.).
* **Toolchain (`deviceinfo_kernel_clang_compile="false"`):**
  * `ARCH=arm64`
  * `CROSS_COMPILE=aarch64-linux-android-` (`prebuilts/gcc/linux-x86/aarch64/aarch64-linux-android-4.9`, branch `pie-gsi`)
  * `CROSS_COMPILE_ARM32=arm-linux-androideabi-` (`prebuilts/gcc/linux-x86/arm/arm-linux-androideabi-4.9`, branch `pie-gsi`)
* **Kernel Build Target:** `deviceinfo_kernel_defconfig="exynos8890-herolte_defconfig"`, outputting `Image` (`deviceinfo_kernel_disable_modules="true"`).
* **Packaging `boot.img` (`halium-11` `make-bootimage.sh`):**
  * Combines compiled kernel `Image` + `prebuilt_dt_herolte.img` + `halium-boot-ramdisk.img` (`initrd.img-touch-arm64`) using `mkbootimg_modified/mkbootimg` (`pagesize=2048`, `base=0x10000000`, `os_version=11`, `tailtype=SEAndroid`).
* **CI Runner & OTA Note (`2026-12-08`):**
  * [`samsung-exynos8890!3`](https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/samsung-exynos8890/-/merge_requests/3) adds `default: tags: [ubports]` to `.gitlab-ci.yml` so upstream builds run on UBports runners rather than failing with `ci_quota_exceeded`.
  * Daily OTA builds `1022` (`2026-12-07`) and `1023` (`2026-12-08`) still ship `boot=20230827-12038` / `device=20261024-11791`; keep build `1021` + flashed AIO `boot.img` until new `boot` tarballs are published.

> [!CAUTION]
> Always keep a verified backup of your working `BOOT` partition before flashing any experimental `boot.img`.
