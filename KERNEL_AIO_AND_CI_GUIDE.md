# `herolte` Linux `3.18.140` FunctionFS AIO Backport & `boot.img` CI Build Guide

## 1. Why USB ADB Fails on `24.04` (`adbd#8`)

1. On Ubuntu Touch `24.04`, `adbd` (`1:14.0.0+r45`) uses async Linux AIO (`io_submit` / `UsbFfsConnection`) against `/dev/usb-ffs/adb/ep*` and no longer includes the legacy synchronous `aio_compat` fallback.
2. In `kernel-samsung-universal8890` (`halium-11.0-4.2-bt-focal`), `fs/aio.c` (`aio_run_iocb`, line 1434) checks:
   ```c
   if (!rw_op && !iter_op)
       return -EINVAL;
   ```
3. `drivers/usb/gadget/function/f_fs.c` (`ffs_epfile_operations`, line 956) only defines synchronous `.read = ffs_epfile_read` and `.write = ffs_epfile_write`, with neither `.aio_read`/`.aio_write` nor `.read_iter`/`.write_iter`. Consequently, every ADB read submission immediately returns `-EINVAL`.

---

## 2. How [0002-kernel-f_fs-backport-aio-support.patch](./patches/kernel/0002-kernel-f_fs-backport-aio-support.patch) Fixes It

Even though `exynos8890-herolte_defconfig` already enables `CONFIG_AIO=y` and `include/linux/fs.h` already supports `read_iter` / `write_iter` / `new_sync_read` / `new_sync_write`, `f_fs.c` lacked async request handling:

* Adds `<linux/aio.h>`, `<linux/uio.h>`, `<linux/mmu_context.h>`, and `<linux/workqueue.h>`.
* Allocates an ordered completion workqueue `ffs->io_completion_wq` in `ffs_data_new()`, flushes it after `functionfs_closed_callback()` in `ffs_data_closed()`, and destroys it in `ffs_data_put()`.
* Adds `struct ffs_io_data` (carrying `kiocb`, duplicated `iov_iter` vector memory `to_free`, bounce buffer `buf`, `mm`, `work`, `ep`, `req`, `ffs`) so both sync (`new_sync_read`/`new_sync_write`) and async (`io_submit`) paths share `ffs_epfile_io()`.
* Allocates per-request `usb_request` handles for async I/O (`-EIOCBQUEUED`), registers `ffs_aio_cancel` (`usb_ep_dequeue` under `ffs->eps_lock`) before acquiring `eps_lock`, completes user-space buffer copies inside `ffs_user_copy_worker` via `use_mm()` / `copy_to_iter()` / `unuse_mm()`, and calls `aio_complete(kiocb, ret, 0)` before freeing `io_data` to eliminate cancellation use-after-free races.

---

## 3. How `samsung-exynos8890` CI Builds `boot.img`

From `.gitlab-ci.yml`, `build.sh`, `deviceinfo_herolte`, and `halium-generic-adaptation-build-tools` (`halium-11`):

* **Container:** `ubuntu:20.04` with `python2` symlinked to `/usr/bin/python` (`build-essential`, `bc`, `bison`, `flex`, `libssl-dev`, `cpio`, `android-tools-mkbootimg`, `kmod`, etc.).
* **Toolchain (`deviceinfo_kernel_clang_compile="false"`):**
  * `ARCH=arm64`
  * `CROSS_COMPILE=aarch64-linux-android-` (`prebuilts/gcc/linux-x86/aarch64/aarch64-linux-android-4.9`, branch `pie-gsi`)
  * `CROSS_COMPILE_ARM32=arm-linux-androideabi-` (`prebuilts/gcc/linux-x86/arm/arm-linux-androideabi-4.9`, branch `pie-gsi`)
* **Kernel Build Target:** `deviceinfo_kernel_defconfig="exynos8890-herolte_defconfig"`, outputting `Image` (`deviceinfo_kernel_disable_modules="true"`).
* **Packaging `boot.img` (`halium-11` `make-bootimage.sh`):**
  * Combines compiled kernel `Image` + `prebuilt_dt_herolte.img` + `halium-boot-ramdisk.img` (`initrd.img-touch-arm64`) using `mkbootimg_modified/mkbootimg` (`pagesize=2048`, `base=0x10000000`, `os_version=11`, `tailtype=SEAndroid`).

### Building a Full Test `boot.img` Using `./build.sh -b`

To produce a complete flashable `boot.img` once the kernel patch is applied:

```bash
git clone https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/samsung-exynos8890.git -b focal
cd samsung-exynos8890
mkdir -p workdir/downloads
git clone https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/kernel-samsung-universal8890.git -b halium-11.0-4.2-bt-focal --depth 1 workdir/downloads/kernel-samsung-universal8890
git -C workdir/downloads/kernel-samsung-universal8890 apply /path/to/0002-kernel-f_fs-backport-aio-support.patch
./prepare_overlays.sh herolte
./build.sh -b workdir -o out
```

> [!CAUTION]
> Always keep a clean TWRP/Heimdall backup of your working `BOOT` partition before flashing any experimental `boot.img`!
