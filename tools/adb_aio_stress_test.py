#!/usr/bin/env python3
"""Stress-test USB ADB reliability and FunctionFS AIO stability on Ubuntu Touch."""

import argparse
import hashlib
import os
import subprocess
import tempfile


def run_adb(adb_bin: str, serial: str | None, args: list[str]) -> str:
    """Run an adb command and return stripped stdout, raising on non-zero exit."""
    cmd = [adb_bin]
    if serial:
        cmd.extend(["-s", serial])
    cmd.extend(args)
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(cmd)}\n{res.stderr}")
    return res.stdout.strip()


def pick_online_device(adb_bin: str, preferred_serial: str | None) -> str:
    """Return an online adb serial in 'device' state or raise RuntimeError."""
    out = run_adb(adb_bin, None, ["devices"])
    online: list[str] = []
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            online.append(parts[0])
    if preferred_serial:
        if preferred_serial not in online:
            raise RuntimeError(f"Device {preferred_serial!r} is not in 'device' state:\n{out}")
        return preferred_serial
    if not online:
        raise RuntimeError(f"No online adb device found:\n{out}")
    return online[0]


def sha256_file(path: str) -> str:
    """Return lowercase hexadecimal SHA-256 digest of a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", default="adb", help="Path to adb binary (default: adb)")
    parser.add_argument("--serial", default=None, help="Target device serial")
    parser.add_argument("--size-mb", type=float, default=1.0, help="Push/pull test payload size in MiB")
    args = parser.parse_args()

    run_adb(args.adb, None, ["start-server"])
    serial = pick_online_device(args.adb, args.serial)
    print(f"ADB_DEVICE={serial}")

    boot_before = run_adb(args.adb, serial, ["shell", "uptime -s"])
    print(f"BOOT_BEFORE={boot_before}")

    checks = [
        ("uname -a", "uname -a"),
        ("os-release", "grep PRETTY_NAME /etc/os-release"),
        ("id", "id"),
        ("systemctl --failed", "systemctl --failed --no-pager"),
        ("adbd journal", "journalctl -b -u adbd.service --no-pager | tail -n 10"),
    ]
    for label, shell_cmd in checks:
        out = run_adb(args.adb, serial, ["shell", shell_cmd])
        print(f"=== {label} ===\n{out}")

    payload_bytes = max(1, int(args.size_mb * 1024 * 1024))
    with tempfile.TemporaryDirectory() as tmp:
        src_path = os.path.join(tmp, "aio_stress_in.bin")
        dst_path = os.path.join(tmp, "aio_stress_out.bin")
        with open(src_path, "wb") as f:
            f.write(os.urandom(payload_bytes))
        sha_in = sha256_file(src_path)

        run_adb(args.adb, serial, ["push", src_path, "/tmp/aio_stress.bin"])
        run_adb(args.adb, serial, ["pull", "/tmp/aio_stress.bin", dst_path])
        run_adb(args.adb, serial, ["shell", "rm -f /tmp/aio_stress.bin"])

        sha_out = sha256_file(dst_path)
        print(f"SHA256_IN={sha_in}")
        print(f"SHA256_OUT={sha_out}")
        if sha_in != sha_out:
            raise RuntimeError("Push/pull SHA-256 mismatch!")
        print("ROUNDTRIP_MATCH=True")

    boot_after = run_adb(args.adb, serial, ["shell", "uptime -s"])
    print(f"BOOT_AFTER={boot_after}")
    if boot_before != boot_after:
        raise RuntimeError(f"Device rebooted during test: {boot_before} -> {boot_after}")

    print("ALL_ADB_STRESS_TESTS_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
