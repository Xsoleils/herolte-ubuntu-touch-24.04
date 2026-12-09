#!/usr/bin/env python3
"""Stress-test FunctionFS AIO concurrency and mid-transfer cancellation races over USB ADB."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
import subprocess
import tempfile
import time


def run_adb(adb_bin: str, serial: str | None, args: list[str], timeout: float = 60.0) -> str:
    """Run an adb command and return stripped stdout, raising on non-zero exit."""
    cmd = [adb_bin]
    if serial:
        cmd.extend(["-s", serial])
    cmd.extend(args)
    res = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=timeout)
    if res.returncode != 0:
        raise RuntimeError(f"Command failed ({res.returncode}): {' '.join(cmd)}\n{res.stderr}")
    return res.stdout.strip()


def spawn_adb(adb_bin: str, serial: str | None, args: list[str]) -> subprocess.Popen[bytes]:
    """Start an asynchronous adb subprocess for in-flight cancellation testing."""
    cmd = [adb_bin]
    if serial:
        cmd.extend(["-s", serial])
    cmd.extend(args)
    return subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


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


def write_random_file(path: str, size_bytes: int) -> str:
    """Create a random file of exact size_bytes and return its SHA-256 digest."""
    h = hashlib.sha256()
    remaining = size_bytes
    with open(path, "wb") as f:
        while remaining > 0:
            block = os.urandom(min(remaining, 1048576))
            f.write(block)
            h.update(block)
            remaining -= len(block)
    return h.hexdigest()


def run_concurrency_phase(adb_bin: str, serial: str, verify_bytes: int, tmp_dir: str) -> None:
    """Phase A: execute parallel adb push, pull, and shell operations."""
    in_a = os.path.join(tmp_dir, "conc_a.bin")
    in_b = os.path.join(tmp_dir, "conc_b.bin")
    out_a = os.path.join(tmp_dir, "conc_a_back.bin")
    out_b = os.path.join(tmp_dir, "conc_b_back.bin")
    sha_a = write_random_file(in_a, verify_bytes)
    sha_b = write_random_file(in_b, verify_bytes)

    def worker_xfer(local_in: str, remote_path: str, local_out: str, expected_sha: str) -> None:
        run_adb(adb_bin, serial, ["push", local_in, remote_path])
        run_adb(adb_bin, serial, ["pull", remote_path, local_out])
        actual_sha = sha256_file(local_out)
        if actual_sha != expected_sha:
            raise RuntimeError(f"Concurrent SHA-256 mismatch for {remote_path}: {actual_sha} != {expected_sha}")

    def worker_shell(idx: int) -> None:
        for step in range(4):
            res = run_adb(adb_bin, serial, ["shell", f"echo race_shell_{idx}_{step}"])
            if f"race_shell_{idx}_{step}" not in res:
                raise RuntimeError(f"Unexpected shell output: {res!r}")

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [
            pool.submit(worker_xfer, in_a, "/tmp/aio_race_conc_a.bin", out_a, sha_a),
            pool.submit(worker_xfer, in_b, "/tmp/aio_race_conc_b.bin", out_b, sha_b),
            pool.submit(worker_shell, 1),
            pool.submit(worker_shell, 2),
        ]
        for fut in futures:
            fut.result()
    print("PHASE_A_CONCURRENCY=PASS")


def run_cancel_race_phase(
    adb_bin: str,
    serial: str,
    rounds: int,
    payload_bytes: int,
    tmp_dir: str,
) -> None:
    """Phase B: kill in-flight push/pull transfers and reset adbd transport."""
    seed_local = os.path.join(tmp_dir, "race_seed.bin")
    write_random_file(seed_local, payload_bytes)
    run_adb(adb_bin, serial, ["push", seed_local, "/tmp/aio_race_seed.bin"])

    for r in range(1, rounds + 1):
        push_src = os.path.join(tmp_dir, f"race_push_{r}.bin")
        pull_dst = os.path.join(tmp_dir, f"race_pull_{r}.bin")
        write_random_file(push_src, payload_bytes)

        p_push = spawn_adb(adb_bin, serial, ["push", push_src, "/tmp/aio_race_inflight.bin"])
        p_pull = spawn_adb(adb_bin, serial, ["pull", "/tmp/aio_race_seed.bin", pull_dst])

        time.sleep(0.08 + (r % 3) * 0.03)
        killed = 0
        for proc in (p_push, p_pull):
            if proc.poll() is None:
                proc.kill()
                killed += 1
            proc.wait(timeout=5)

        run_adb(adb_bin, None, ["kill-server"])
        run_adb(adb_bin, None, ["start-server"])
        run_adb(adb_bin, serial, ["wait-for-device"], timeout=30.0)
        print(f"PHASE_B_ROUND_{r}=OK (killed_inflight={killed})")


def run_post_integrity_phase(adb_bin: str, serial: str, verify_bytes: int, tmp_dir: str) -> None:
    """Phase C: clean artifacts on device and verify 3x push/pull SHA-256 roundtrips."""
    run_adb(adb_bin, serial, ["shell", "rm -f /tmp/aio_race_*.bin"])
    for idx in range(1, 4):
        src = os.path.join(tmp_dir, f"verify_{idx}.bin")
        dst = os.path.join(tmp_dir, f"verify_{idx}_back.bin")
        expected = write_random_file(src, verify_bytes)
        remote = f"/tmp/aio_race_verify_{idx}.bin"
        run_adb(adb_bin, serial, ["push", src, remote])
        run_adb(adb_bin, serial, ["pull", remote, dst])
        actual = sha256_file(dst)
        if actual != expected:
            raise RuntimeError(f"Post-race round {idx} SHA-256 mismatch: {actual} != {expected}")
        print(f"PHASE_C_VERIFY_{idx}=PASS ({expected})")
    run_adb(adb_bin, serial, ["shell", "rm -f /tmp/aio_race_*.bin"])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--adb", default="adb", help="Path to adb binary (default: adb)")
    parser.add_argument("--serial", default=None, help="Target device serial")
    parser.add_argument("--rounds", type=int, default=5, help="Cancellation race rounds (default: 5)")
    parser.add_argument("--payload-mb", type=float, default=4.0, help="In-flight payload size in MiB (default: 4.0)")
    parser.add_argument("--verify-mb", type=float, default=1.0, help="Verification payload size in MiB (default: 1.0)")
    args = parser.parse_args()

    run_adb(args.adb, None, ["start-server"])
    serial = pick_online_device(args.adb, args.serial)
    print(f"ADB_DEVICE={serial}")

    boot_before = run_adb(args.adb, serial, ["shell", "uptime -s"])
    uname = run_adb(args.adb, serial, ["shell", "uname -a"])
    print(f"BOOT_BEFORE={boot_before}")
    print(f"UNAME={uname}")

    payload_bytes = max(1, int(args.payload_mb * 1024 * 1024))
    verify_bytes = max(1, int(args.verify_mb * 1024 * 1024))

    with tempfile.TemporaryDirectory() as tmp:
        run_concurrency_phase(args.adb, serial, verify_bytes, tmp)
        run_cancel_race_phase(args.adb, serial, args.rounds, payload_bytes, tmp)
        run_post_integrity_phase(args.adb, serial, verify_bytes, tmp)

    boot_after = run_adb(args.adb, serial, ["shell", "uptime -s"])
    print(f"BOOT_AFTER={boot_after}")
    if boot_before != boot_after:
        raise RuntimeError(f"Device rebooted during cancellation test: {boot_before} -> {boot_after}")

    print("ALL_ADB_RACE_TESTS_PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
