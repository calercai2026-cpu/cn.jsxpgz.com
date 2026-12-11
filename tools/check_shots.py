import os
from PIL import Image
d = r'D:/minimax code/xinpu-cn-site/.shots'
for f in sorted(os.listdir(d)):
    if f.endswith('.png'):
        im = Image.open(os.path.join(d, f))
        print('  %-20s %dx%d' % (f, im.width, im.height))
