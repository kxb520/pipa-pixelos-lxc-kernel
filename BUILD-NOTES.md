# pipa PixelOS 16.2: LXC + KernelSU Next

Target ROM: `PixelOS_pipa-16.2-20260317-1955.zip`.

The running kernel identifies source commit
`bb13adcbeb4a93cedfaf25cce9089c56acdfedab` from
[beet-stuffs/kernel_xiaomi_sm8250](https://github.com/beet-stuffs/kernel_xiaomi_sm8250).
The workflow pins that commit and Android Clang `r563880c`, matching the original
kernel's compiler family. It generates the base config from `kona-perf_defconfig`
plus the debugfs, sm8250-common, and pipa fragments before enabling container features.

KernelSU Next uses the non-GKI `legacy` source, pinned to
`e5f5ec998de88b9fc43c62cff8f7ae12d3f4800a`, with its syscall-table hook for
arm64 kernels >= 4.17. The official manager APK is downloaded and SHA-256 checked.
This is an experimental build, not a claim of successful root or LXC operation.

## Reading the configuration

The original kernel deliberately embeds `stock_defconfig` in `/proc/config.gz`.
That file is **not** the actual build config. The upstream behavior is preserved.
Use the artifact's `lxc.config` and `config.diff` to inspect build options.
The workflow rejects missing required container or KernelSU options before compilation.

## Boot images

pipa uses boot header v3; this ROM has `boot` and `vendor_boot`, without a separate
`init_boot` image. Do not use another device's init_boot image.

`repack_boot.py` accepts only the exact original boot image hash, replaces its
uncompressed arm64 kernel, and verifies that the ramdisk and the rest of the header
are unchanged. It produces a boot payload without reusing an invalid old AVB footer.
A new AVB hash footer must be generated separately using the original partition
size and properties. The original boot uses AVB algorithm `NONE`.

No workflow flashes a device, disables global SELinux enforcement, or changes
bootloader locking. Kernel boot, vendor-module compatibility, KernelSU operation,
and actual LXC startup still require device testing. Keep the original boot image
for rollback before any testing.

## Outputs

Actions artifacts include Image, Image.gz, actual and embedded configs, config diff,
module symbols and modules, device trees, compiler/source provenance, checksums,
the official KernelSU Next manager APK, and the build log.
