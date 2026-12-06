# [24.04] Libertine `20.04 -> 24.04` upgrade breakage (`/etc/resolv.conf` dangling symlink) and missing host locale (`tr_TR.utf8`) inside container

* **Target Project:** `libertine` (`ChrootContainer.py`, `bubblewrap`)
* **Device / OS:** Samsung Galaxy S7 (`herolte`), Ubuntu Touch `24.04-1.x/arm64/android9plus/daily` build `1021`
* **Packages:** `bubblewrap` `0.9.0-1ubuntu0.3`, `libertine` (`ChrootContainer.py:211`)

## Issue A — Existing `focal` containers fail to launch after `20.04 -> 24.04` upgrade

### Observed Symptom
Launching any command inside an existing `focal` Libertine container immediately fails:
```text
bwrap: Can't create file at /etc/resolv.conf: No such file or directory
```

### Root Cause
1. In Ubuntu Touch `24.04`, `ChrootContainer.py:211` passes `--ro-bind /etc/resolv.conf /etc/resolv.conf` to `bubblewrap`.
2. In containers created on `20.04`, `<rootfs>/etc/resolv.conf` is a symlink to `../run/systemd/resolve/stub-resolv.conf` (`lrwxrwxrwx -> ../run/systemd/resolve/stub-resolv.conf`).
3. Because `bwrap` mounts `--tmpfs /run`, that symlink target does not exist inside the sandbox, so `bwrap` aborts when trying to bind-mount `/etc/resolv.conf`.

### Verified Workaround & Proposed Fix
* **Workaround verified on device:** Removing the dangling symlink and creating a regular empty file inside the container rootfs restores launch and DNS immediately:
  ```sh
  rm -f /home/phablet/.cache/libertine-container/focal/rootfs/etc/resolv.conf
  touch /home/phablet/.cache/libertine-container/focal/rootfs/etc/resolv.conf
  ```
  Verified post-fix with `libertine-launch -i focal`:
  * `/usr/bin/code --no-sandbox --version` -> `1.149.0` (`arm64`, `RC=0`)
  * `/usr/bin/getent hosts ubuntu.com` -> `2620:2d:4000:1::27 ubuntu.com` (`RC=0`)
* **Upstream fix suggestion:** Before launching `bwrap`, `ChrootContainer.py` should check `<rootfs>/etc/resolv.conf` and replace symlinks (or broken targets) with a regular empty mountpoint file cleanly.

---

## Issue B — Missing host locale (`tr_TR.utf8`) inside Libertine container triggers `locale.Error`

### Observed Symptom
When the Ubuntu Touch `24.04` host uses Turkish (`LANG=tr_TR.UTF-8`), running `locale -a` inside the `focal` Libertine container shows only:
```text
locale: Cannot set LC_CTYPE to default locale: No such file or directory
locale: Cannot set LC_MESSAGES to default locale: No such file or directory
locale: Cannot set LC_COLLATE to default locale: No such file or directory
C
C.UTF-8
POSIX
en_*.utf8
```
Running locale-strict Python apps such as `/usr/local/bin/kitty-ut --version` fails `locale.setlocale(locale.LC_ALL, '')`:
```text
  File "/usr/lib/python3.8/locale.py", line 608, in setlocale
    return _setlocale(category, locale)
locale.Error: unsupported locale setting
Failed to read login shell via getpwuid() for current user, falling back to /bin/sh
```

### Proposed Fix
Either ensure Libertine generates the host's configured UTF-8 locale inside existing/new containers, or fall back `LC_ALL`/`LANG` to `C.UTF-8` in `libertine-launch` when the requested host locale is absent inside the container.
