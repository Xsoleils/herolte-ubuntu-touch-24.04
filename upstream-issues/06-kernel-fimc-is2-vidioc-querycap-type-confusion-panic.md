# Upstream Bug Report Draft — `kernel-samsung-universal8890` (`fimc-is2` `vidioc_querycap` Kernel Panic)

**Target repository:** `https://gitlab.com/ubports/porting/community-ports/android11/samsung-galaxy-s7/kernel-samsung-universal8890/-/issues/new`
**Title:** `fimc-is2: vidioc_querycap video_drvdata() type confusion causes kernel panic on /dev/video150 (exynos-fimc-is-dis)`

---

### Summary
Any userspace process calling `VIDIOC_QUERYCAP` on `/dev/video150` (`exynos-fimc-is-dis`) — reproduced live when Firefox enumerates V4L2 devices after Waydroid (`container_manager.py`) `chmod 777`s `/dev/video*` — causes an immediate kernel translation fault and reboot (`oops=panic`, `sec_debug.reset_reason=4`).

### Live `/proc/last_kmsg` Trace (`herolte`, Linux `3.18.140`, `halium-11.0-4.2-bt-focal` `71309f85`)
```
[<ffffffc0000fff64>] el1_da+0x24/0x84
[<ffffffc000777f70>] v4l_querycap+0x2c/0x50
[<ffffffc00077c018>] __video_do_ioctl+0x178/0x27c
[<ffffffc00077c430>] video_usercopy+0x314/0x5cc
[<ffffffc00077c6fc>] video_ioctl2+0x14/0x1c
[<ffffffc000776c74>] v4l2_ioctl+0x7c/0x130
[<ffffffc00022c110>] do_vfs_ioctl+0x5f8/0x6b4
[<ffffffc00022c22c>] SyS_ioctl+0x60/0x88
```
The exception stack contains little-endian ASCII `65646976 3035316f` (`video150`).

### Root Cause
`drivers/media/platform/exynos/fimc-is2/fimc-is-video.c:911` registers `struct fimc_is_video *` as each video device's drvdata:
```c
video_set_drvdata(&video->vd, video);
```
However, **five** `vidioc_querycap` callbacks erroneously cast `video_drvdata(file)` to `struct fimc_is_core *` and dereference `core->pdev->name`:
1. `drivers/media/platform/exynos/fimc-is2/fimc-is-video-dis.c:208`
2. `drivers/media/platform/exynos/fimc-is2/fimc-is-video-isp.c:254`
3. `drivers/media/platform/exynos/fimc-is2/fimc-is-video-scc.c:218`
4. `drivers/media/platform/exynos/fimc-is2/fimc-is-video-scp.c:218`
5. `drivers/media/platform/exynos/fimc-is2/fimc-is-video-vra.c:210`

### Fix
Use `struct fimc_is_video *video = video_drvdata(file)` with a NULL guard and copy `video->vd.name` into `cap->driver` and `cap->card` via `strlcpy` in all five files.

- **Patch:** [`patches/kernel/0003-media-exynos-fimc-is2-fix-vidioc_querycap-type-confusion.patch`](https://github.com/Xsoleils/herolte-ubuntu-touch-24.04/blob/main/patches/kernel/0003-media-exynos-fimc-is2-fix-vidioc_querycap-type-confusion.patch)
- **Halium 11 GCC `4.9` CI verification:** `https://github.com/Xsoleils/herolte-ubuntu-touch-24.04/actions/runs/49107877290`
