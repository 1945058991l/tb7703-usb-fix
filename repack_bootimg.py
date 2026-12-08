"""Repack boot.img: kernel (Image.gz + appended DTB) + ramdisk + cmdline.
Android boot.img v0 header, page 2048, matching lk2nd expectations.
cmdline copied from known-good boot_diag_phosh.img (verified to boot Phosh GUI).
"""
import struct, sys

CMDLINE = (b'earlycon console=ttyMSM0,115200 '
           b'pmos_boot_uuid=a99badf5-9dbb-4260-85b1-64bf0ba22dd3 '
           b'pmos_root_uuid=bd5834af-8289-4d1d-9571-2fe912da1c61 '
           b'pmos_rootfsopts=defaults init=/usr/lib/systemd/systemd '
           b'systemd.log_target=kmsg systemd.log_level=warning loglevel=3 '
           b'lk2nd.pass-ramoops lk2nd.pass-simplefb=relocate,autorefresh,xrgb8888 '
           b'clk_ignore_unused pd_ignore_unused')

def align(x, page): return ((x + page - 1) // page) * page

def main():
    kernel_gz, dtb, ramdisk, out = sys.argv[1:5]
    page = 2048
    kbody = open(kernel_gz,'rb').read()
    dtb_body = open(dtb,'rb').read()
    kernel = kbody + dtb_body
    rd = open(ramdisk,'rb').read()
    ksz = len(kernel); rsz = len(rd)
    koff = page
    roff = koff + align(ksz, page)
    total = roff + align(rsz, page)

    buf = bytearray(total)
    struct.pack_into('<8s8I', buf, 0,
        b'ANDROID!', ksz, 0x80080000, rsz, 0x82000000, 0, 0x80f00000, 0x81e00000, page)
    buf[64:64+len(CMDLINE)] = CMDLINE
    buf[koff:koff+ksz] = kernel
    buf[roff:roff+rsz] = rd
    open(out,'wb').write(buf)
    print('wrote %s: size=%d ksz=%d(+dtb %d) rsz=%d' % (
        out, total, len(kbody), len(dtb_body), rsz))

if __name__ == '__main__':
    main()
