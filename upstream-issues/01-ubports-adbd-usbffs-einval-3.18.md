# [24.04 Regression] USB ADB permanently `offline` on legacy Linux 3.18 Halium kernels (`UsbFfs: failed to submit read: Invalid argument`)

* **Target Projects:** UBports `adbd` / `kernel-samsung-universal8890`
* **Device:** Samsung Galaxy S7 Exynos (`SM-G930F` / `herolte`)
* **OS Image:** Ubuntu Touch `24.04-1.x/arm64/android9plus/daily` — build `1021` (`Ubuntu 24.04.5 LTS`, `2026-12-06`)
* **Kernel:** `Linux 3.18.140-ge697e3acd8b2` (`halium-11.0-4.2-bt-focal`, boot `20230827-12038`, device `20261024-11791`)
* **Package:** `adbd` `1:14.0.0+r45-0ubports1+0~20250723174015.5+ubports~dev~1.gbp05a118`

## Summary

After upgrading `herolte` from Ubuntu Touch `20.04` (Focal) to `24.04-1.x` (Noble, build `1021`), USB ADB enumerates on the host (`VID_04E8&PID_6860`, `/dev/usb-ffs/adb` mounted, `mini_usbmoded` sets `mtp_adb`), but stays permanently **`offline`** even with Developer Mode enabled and the screen unlocked. On `20.04`, ADB worked reliably with the exact same `boot.img` (`20230827-12038`), USB cable, and host machine.

## Steps to Reproduce

1. Boot `herolte` on Ubuntu Touch `24.04-1.x` build `1021` with Developer Mode enabled.
2. Connect the phone over USB to a host PC (`mini_usbmoded.py` enables `mtp_adb` and starts `adbd.service`).
3. Run `adb devices` on the host -> device reports `offline`.

## Observed Logs (`journalctl -b -u adbd.service`)

```text
adbd[3687]: 12-06 19:29:00.228  3687  3687 I adbd    : main.cpp:291 adbd started
adbd[3687]: 12-06 19:29:00.228  3687  3695 I adbd    : usb_ffs.cpp:276 opening control endpoint /dev/usb-ffs/adb/ep0
adbd[3687]: 12-06 19:29:00.262  3687  3695 I adbd    : usb.cpp:154 UsbFfsConnection constructed
adbd[3687]: 12-06 19:29:00.264  3687  3706 I adbd    : usb.cpp:261 UsbFfs-monitor thread spawned
adbd[3687]: 12-06 19:29:00.264  3687  3706 I adbd    : usb.cpp:300 USB event: FUNCTIONFS_BIND
adbd[3687]: 12-06 19:36:09.597  3687  3706 I adbd    : usb.cpp:300 USB event: FUNCTIONFS_ENABLE
adbd[3687]: 12-06 19:36:09.599  3687  9943 I adbd    : usb.cpp:407 UsbFfs-worker thread spawned
adbd[3687]: 12-06 19:36:09.599  3687  9943 I adbd    : transport.cpp:1248 UsbFfs: connection terminated: failed to submit read: Invalid argument
adbd[3687]: 12-06 19:36:09.599  3687  3687 I adbd    : adb.cpp:173 UsbFfs: already offline
adbd[3687]: 12-06 19:36:09.599  3687  3687 I adbd    : transport.cpp:931 destroying transport UsbFfs
adbd[3687]: 12-06 19:36:09.600  3687  3687 I adbd    : usb.cpp:169 UsbFfsConnection being destroyed
```

## Root Cause Analysis

1. Verified `/proc/config.gz` on the running device and `arch/arm64/configs/exynos8890-herolte_defconfig` (`halium-11.0-4.2-bt-focal`):
   * `CONFIG_AIO=y`
   * `CONFIG_USB_G_ANDROID=y`
   * `# CONFIG_USB_CONFIGFS is not set`
   * `# CONFIG_USB_FUNCTIONFS is not set`
2. Verified `drivers/usb/gadget/function/f_fs.c` (`59326` bytes) in `kernel-samsung-universal8890` (`halium-11.0-4.2-bt-focal`). Its `ffs_epfile_operations` struct only provides synchronous `.read` / `.write` (`ffs_epfile_io()`), without `.aio_read`/`.aio_write` or `.read_iter`/`.write_iter`:
   ```c
   static const struct file_operations ffs_epfile_operations = {
   	.llseek =	no_llseek,

   	.open =		ffs_epfile_open,
   	.write =	ffs_epfile_write,
   	.read =		ffs_epfile_read,
   	.release =	ffs_epfile_release,
   	.unlocked_ioctl =	ffs_epfile_ioctl,
   };
   ```
3. In Ubuntu Touch `24.04`, `adbd` (`1:14.0.0+r45`) only constructs `UsbFfsConnection` (async Linux AIO `io_submit` against `/dev/usb-ffs/adb/ep*`) and no longer falls back to synchronous FunctionFS reads/writes (`sys.usb.ffs.aio_compat`), so `io_submit` immediately fails with `-EINVAL` (`Invalid argument`) upon `FUNCTIONFS_ENABLE`.

## Proposed Solutions

1. **Kernel-side (`kernel-samsung-universal8890`):** Backport FunctionFS AIO (`ffs_epfile_aio_read` / `ffs_epfile_aio_write` / `kiocb`) from newer Linux/Android common kernels into `drivers/usb/gadget/function/f_fs.c`. Since `CONFIG_AIO=y` is already enabled in `exynos8890-herolte_defconfig`, no config subsystem backport is needed.
2. **Platform-side (`adbd` on `24.04` — helps all legacy Halium `< 4.4` kernels):** Restore a synchronous FunctionFS read/write fallback when `io_submit` fails with `EINVAL` or when `sys.usb.ffs.aio_compat=1` is set.
