# Upstream Bug Report Draft — `morph-browser` (Exynos 8890 PCIe AppArmor `SEGV`)

**Target repository:** `https://gitlab.com/ubports/development/core/morph-browser/-/issues/new`
**Title:** `AppArmor profile denies nested SoC PCIe sysfs paths (Exynos 8890), causing libpci exit(1) and QtWebEngine SIGSEGV on startup`

---

### Environment
- **Device:** Samsung Galaxy S7 (`herolte`, SM-G930F, Exynos 8890)
- **OS:** Ubuntu Touch `24.04-1.x` (`Ubuntu 24.04.5 LTS`, Linux `3.18.140`)
- **Packages:** `morph-browser 1.1.2+0~20250827203209.178+ubports~dev~1.gbp0c5df2`, `qml-module-qtwebengine 5.15.19+dfsg-1ubports1`

### Symptom
Launching `morph-browser` consistently fails on startup with:
```
pcilib: Cannot open /sys/bus/pci/devices/0000:ff:00.0/vendor: Permission denied
lomiri-app-launch--application-legacy--morph-browser--.service: Main process exited, code=killed, status=11/SEGV
```

### Root Cause (confirmed via core dump + ARM64 disassembly)
1. On Exynos 8890 (`herolte`), the Wi-Fi PCIe controller is nested under the SoC platform bus rather than directly under `/sys/devices/pci*`:
   - `/sys/bus/pci/devices/0000:ff:00.0 -> /sys/devices/15660000.pcie0/pci0000:ff/0000:ff:00.0`
   - `/sys/bus/pci/devices/0000:00:00.0 -> /sys/devices/15660000.pcie0/pci0000:ff/0000:ff:00.0/0000:00:00.0`
2. `/etc/apparmor.d/usr.bin.morph-browser` only includes `/sys/devices/pci[0-9]*/**/uevent r,` and omits `/sys/bus/pci/devices/ r,` and nested `/sys/devices/**/pci[0-9]*/**/{vendor,device,class,irq,resource,...} r,`.
3. During startup, a QtWebEngine background thread (`libQt5WebEngineCore.so.5.15.19` -> `libpci.so.3.10.0!pci_fill_info` -> `pci_lookup_name`) opens `vendor`, receives AppArmor `EACCES`, and `libpci`'s default error handler calls `libc.so.6!exit(1)`.
4. `exit(1)` invokes global destructors (`__cxa_finalize`) while thread `#0` is still constructing `QQuickWebEngineProfile` -> `QAccessible::installActivationObserver` (`libQt5Gui.so.5.15.13+0xebf98`), which observes torn-down static state and intentionally traps (`mov x0, #0; ldr x0, [x0]` -> `SIGSEGV`, `si_addr=0x0`).

### Verified Fix
Adding read-only sysfs rules to `/etc/apparmor.d/usr.bin.morph-browser`:
```apparmor
  /sys/bus/pci/devices/ r,
  /sys/devices/**/pci[0-9]*/**/{vendor,device,class,irq,resource,subsystem_vendor,subsystem_device,uevent} r,
```
Verified live on `herolte` via `apparmor_parser -r -W`: `morph-browser` stays `active` with `0` `SIGSEGV` crashes and loads pages normally.
