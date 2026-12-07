"""Replace only the kernel in this exact PixelOS pipa boot-v3 image.

The result is an unsigned boot payload. Add a fresh AVB hash footer separately;
the original signed footer cannot be reused after replacing the kernel.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

STOCK_SHA256 = "0faa3de4cb0cb7abbb50c45fab73e049fff854467246336accf4bddde09d8437"
PAGE = 4096


def align(size):
    return (size + PAGE - 1) // PAGE * PAGE


def sha(data):
    return hashlib.sha256(data).hexdigest()


def parse(data):
    if data[:8] != b"ANDROID!" or struct.unpack_from("<I", data, 40)[0] != 3:
        raise ValueError("Expected Android boot header v3")
    kernel_size, ramdisk_size = struct.unpack_from("<II", data, 8)
    header_size = struct.unpack_from("<I", data, 20)[0]
    if header_size != 1580:
        raise ValueError("Unexpected v3 header size")
    ramdisk_offset = PAGE + align(kernel_size)
    if ramdisk_offset + ramdisk_size > len(data):
        raise ValueError("Truncated boot payload")
    return (data[:PAGE], data[PAGE:PAGE + kernel_size],
            data[ramdisk_offset:ramdisk_offset + ramdisk_size])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock", type=Path)
    parser.add_argument("kernel", type=Path, help="Uncompressed arm64 Image")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    stock = args.stock.read_bytes()
    if sha(stock) != STOCK_SHA256:
        raise ValueError("Stock boot hash does not match this PixelOS build")
    header, old_kernel, ramdisk = parse(stock)
    kernel = args.kernel.read_bytes()
    if len(kernel) < 64 or kernel[56:60] != b"ARMd":
        raise ValueError("Expected an uncompressed arm64 Linux Image")
    updated_header = bytearray(header)
    struct.pack_into("<I", updated_header, 8, len(kernel))
    payload = (bytes(updated_header) + kernel + bytes(align(len(kernel)) - len(kernel))
               + ramdisk + bytes(align(len(ramdisk)) - len(ramdisk)))
    if len(payload) > len(stock) - 1024 * 1024:
        raise ValueError("Boot payload leaves insufficient AVB footer space")
    new_header, new_kernel, new_ramdisk = parse(payload)
    assert new_kernel == kernel and new_ramdisk == ramdisk
    assert new_header[:8] == header[:8] and new_header[12:] == header[12:]
    args.output.write_bytes(payload)
    report = {
        "stock_sha256": sha(stock), "old_kernel_sha256": sha(old_kernel),
        "new_kernel_sha256": sha(kernel), "preserved_ramdisk_sha256": sha(ramdisk),
        "boot_header_version": 3, "stock_partition_size": len(stock),
        "payload_sha256": sha(payload),
        "note": "Unsigned payload; do not reuse the original AVB footer. Not boot-tested.",
    }
    args.output.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
