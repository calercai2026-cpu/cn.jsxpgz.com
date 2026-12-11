#!/usr/bin/env python3
"""Convert a folder of source images into WebP derivatives for the Chinese site.

Usage:
    python tools/optimize_images.py <SRC_DIR> <OUT_DIR> [--max 1600] [--q 80]

Produces for every image:
    <name>.webp          body size, longest side <= --max
    <name>-card.webp     cover crop (4:3) for listing pages
and prints a CSV-style report on stdout.
"""
import os
import sys

from PIL import Image

EXTS = ('.png', '.jpg', '.jpeg', '.webp')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    flags = [a for a in sys.argv[1:] if a.startswith('--')]
    if len(args) < 2:
        print(__doc__)
        return 1
    src_dir, out_dir = args[0], args[1]
    max_side = 1600
    quality = 80
    for f in flags:
        if f.startswith('--max'):
            max_side = int(f.split('=')[1]) if '=' in f else int(f[6:])
        if f.startswith('--q'):
            quality = int(f.split('=')[1]) if '=' in f else int(f[4:])

    os.makedirs(out_dir, exist_ok=True)
    total_in = total_out = 0
    count = 0
    for name in sorted(os.listdir(src_dir)):
        src = os.path.join(src_dir, name)
        if not os.path.isfile(src):
            continue
        stem, ext = os.path.splitext(name)
        if ext.lower() not in EXTS:
            continue
        try:
            with Image.open(src) as im:
                ow, oh = im.size
                if ow > max_side:
                    im = im.convert('RGB').resize(
                        (max_side, int(oh * max_side / ow)), Image.LANCZOS)
                else:
                    im = im.convert('RGB')
                body = os.path.join(out_dir, stem + '.webp')
                im.save(body, 'WEBP', quality=quality, method=5)
                # cover crop 4:3
                cw, ch = im.size
                target = 4 / 3
                if cw / ch > target:
                    nw = int(ch * target)
                    left = (cw - nw) // 2
                    im.crop((left, 0, left + nw, ch)).save(
                        os.path.join(out_dir, stem + '-card.webp'), 'WEBP',
                        quality=quality, method=5)
                else:
                    nh = int(cw / target)
                    top = (ch - nh) // 2
                    im.crop((0, top, cw, top + nh)).save(
                        os.path.join(out_dir, stem + '-card.webp'), 'WEBP',
                        quality=quality, method=5)
            inb = os.path.getsize(src)
            outb = os.path.getsize(body)
            total_in += inb
            total_out += outb
            count += 1
            print('%s | %dx%d | %dKB -> %dKB' % (
                stem, ow, oh, inb // 1024, outb // 1024))
        except Exception as exc:
            print('ERR %s: %s' % (name, exc))
    print('---')
    print('files=%d  in=%.1fMB  out=%.1fMB  ratio=%.1f%%' % (
        count, total_in / 1048576, total_out / 1048576,
        100.0 * total_out / max(total_in, 1)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
