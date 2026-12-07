#!/usr/bin/env python3
"""Repack an Exynos 8890 / Halium 11 Android boot.img with a newly built ARM64 Image.

Preserves the original Android boot header fields, page size, device tree blob,
ramdisk, and Samsung SEANDROIDENFORCE trailer while recomputing the custom
mkbootimg_modified SHA-1 digest.
"""

import argparse
import hashlib
import os
import struct
import tempfile

MAX_BOOT_PART_SIZE = 41943040


def align(n: int, page_size: int) -> int:
    """Round byte length up to the nearest page_size boundary."""
    return ((n + page_size - 1) // page_size) * page_size


def pad_to_page(blob: bytes, page_size: int) -> bytes:
    """Zero-pad blob to a multiple of page_size."""
    rem = len(blob) % page_size
    if rem == 0:
        return blob
    return blob + b"\x00" * (page_size - rem)


def compute_boot_sha1(kernel: bytes, ramdisk: bytes, second: bytes, dt: bytes) -> bytes:
    """Compute the mkbootimg_modified SHA-1 digest used in Android boot headers."""
    h = hashlib.sha1()
    for part in (kernel, ramdisk, second):
        h.update(part)
        h.update(struct.pack("<I", len(part)))
    if dt:
        h.update(dt)
        h.update(struct.pack("<I", len(dt)))
    return h.digest()


def repack(orig_boot_path: str, new_kernel_path: str, out_boot_path: str) -> tuple[int, str]:
    """Repack orig_boot_path using new_kernel_path and write out_boot_path."""
    with open(orig_boot_path, "rb") as f:
        d = f.read()

    (
        magic,
        ksize,
        kaddr,
        rsize,
        raddr,
        ssize,
        saddr,
        taddr,
        psize,
        dt_size,
        osv,
    ) = struct.unpack("<8sIIIIIIIIII", d[:48])

    if magic != b"ANDROID!":
        raise ValueError(f"Invalid Android boot magic: {magic!r}")
    if psize not in (2048, 4096):
        raise ValueError(f"Unexpected page size: {psize}")

    name_16 = d[48:64]
    cmdline_512 = d[64:576]
    tail_hdr = d[608:psize]

    k_off = psize
    r_off = k_off + align(ksize, psize)
    s_off = r_off + align(rsize, psize)
    dt_off = s_off + align(ssize, psize)

    ramdisk = d[r_off : r_off + rsize]
    second = d[s_off : s_off + ssize]
    dt = d[dt_off : dt_off + dt_size]

    with open(new_kernel_path, "rb") as f:
        new_k = f.read()

    if len(new_k) < 0x100000 or new_k[56:60] != b"ARMd":
        raise ValueError(
            f"Invalid ARM64 Linux kernel Image: len={len(new_k)}, magic={new_k[56:60]!r}"
        )

    sha1_digest = compute_boot_sha1(new_k, ramdisk, second, dt)
    new_id = sha1_digest + (b"\x00" * 12)
    assert len(new_id) == 32

    hdr = (
        struct.pack(
            "<8sIIIIIIIIII",
            magic,
            len(new_k),
            kaddr,
            len(ramdisk),
            raddr,
            len(second),
            saddr,
            taddr,
            psize,
            len(dt),
            osv,
        )
        + name_16
        + cmdline_512
        + new_id
        + tail_hdr
    )
    assert len(hdr) == psize

    out = bytearray()
    out += hdr
    out += pad_to_page(new_k, psize)
    out += pad_to_page(ramdisk, psize)
    if second:
        out += pad_to_page(second, psize)
    if dt:
        out += pad_to_page(dt, psize)
    out += b"SEANDROIDENFORCE"

    if len(out) > MAX_BOOT_PART_SIZE:
        raise ValueError(
            f"Repacked boot image exceeds partition size: {len(out)} > {MAX_BOOT_PART_SIZE}"
        )

    os.makedirs(os.path.dirname(os.path.abspath(out_boot_path)), exist_ok=True)
    with open(out_boot_path, "wb") as f:
        f.write(out)

    sha1_hex = sha1_digest.hex()
    print(
        f"REPACK_OK out={out_boot_path} size={len(out)} "
        f"ksize={len(new_k)} rsize={len(ramdisk)} dt_size={len(dt)} sha1={sha1_hex}"
    )
    return len(out), sha1_hex


def make_synthetic_kernel(size: int, fill_byte: bytes) -> bytes:
    """Construct a minimal synthetic ARM64 Image blob with valid ARMd magic at +56."""
    assert size >= 0x100000
    buf = bytearray(fill_byte * size)
    buf[56:60] = b"ARMd"
    return bytes(buf)


def self_test() -> None:
    """Verify repack header math, SHA-1 digest, and SEANDROIDENFORCE trailer."""
    psize = 2048
    orig_k = make_synthetic_kernel(0x100200, b"\xaa")
    new_k = make_synthetic_kernel(0x100400, b"\x55")
    ramdisk = b"INITRD_TEST" * 200
    second = b""
    dt = b"QCDT_TEST" * 100

    orig_sha = compute_boot_sha1(orig_k, ramdisk, second, dt) + (b"\x00" * 12)
    hdr = (
        struct.pack(
            "<8sIIIIIIIIII",
            b"ANDROID!",
            len(orig_k),
            0x10008000,
            len(ramdisk),
            0x11000000,
            0,
            0x10F00000,
            0x10000100,
            psize,
            len(dt),
            (11 << 14),
        )
        + b"\x00" * 16
        + b"androidboot.hardware=samsungexynos8890".ljust(512, b"\x00")
        + orig_sha
        + b"\x00" * (psize - 608)
    )
    orig_boot = (
        hdr
        + pad_to_page(orig_k, psize)
        + pad_to_page(ramdisk, psize)
        + pad_to_page(dt, psize)
        + b"SEANDROIDENFORCE"
    )

    with tempfile.TemporaryDirectory() as tmp:
        p_orig = os.path.join(tmp, "orig.img")
        p_kern = os.path.join(tmp, "Image")
        p_out = os.path.join(tmp, "out.img")
        with open(p_orig, "wb") as f:
            f.write(orig_boot)
        with open(p_kern, "wb") as f:
            f.write(new_k)

        _, sha1_hex = repack(p_orig, p_kern, p_out)
        with open(p_out, "rb") as f:
            rep = f.read()

        magic, ksize, _, rsize, _, ssize, _, _, out_psize, dt_size, _ = struct.unpack(
            "<8sIIIIIIIIII", rep[:48]
        )
        assert magic == b"ANDROID!"
        assert ksize == len(new_k)
        assert rsize == len(ramdisk)
        assert ssize == 0
        assert out_psize == psize
        assert dt_size == len(dt)
        expected_id = compute_boot_sha1(new_k, ramdisk, second, dt) + (b"\x00" * 12)
        assert rep[576:608] == expected_id
        assert expected_id[:20].hex() == sha1_hex
        assert rep.endswith(b"SEANDROIDENFORCE")

        r_off = psize + align(ksize, psize)
        dt_off = r_off + align(rsize, psize)
        assert rep[psize : psize + ksize] == new_k
        assert rep[r_off : r_off + rsize] == ramdisk
        assert rep[dt_off : dt_off + dt_size] == dt

    print("SELF_TEST_OK")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", help="Run synthetic boot repack self-test")
    parser.add_argument("orig_boot", nargs="?", help="Existing clean boot.img")
    parser.add_argument("new_image", nargs="?", help="Compiled ARM64 kernel Image")
    parser.add_argument("out_boot", nargs="?", help="Destination repacked boot.img")
    args = parser.parse_args()

    if args.self_test:
        self_test()
        return 0

    if not (args.orig_boot and args.new_image and args.out_boot):
        parser.error("Provide orig_boot new_image out_boot, or pass --self-test")

    repack(args.orig_boot, args.new_image, args.out_boot)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
