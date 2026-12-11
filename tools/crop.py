#!/usr/bin/env python3
"""从截图里裁一块区域出来看细节。

用法： python tools/crop.py <截图> <输出> <左> <上> <右> <下>
"""
import os
import sys

from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')
src, out = sys.argv[1], sys.argv[2]
left, top, right, bottom = map(int, sys.argv[3:7])
image = Image.open(src)
image.crop((left, top, min(right, image.width), min(bottom, image.height))).save(out)
print('%s %sx%s -> %s' % (src, image.width, image.height, out))
