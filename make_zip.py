# Wind Waker MP4-THP Converter, copyright (C) 2026 Divinakra
# Free software under the GNU General Public License, version 3. See the file LICENSE.
"""Makes the zip for sharing. The README.txt in it is made from README.md."""
import os
import textwrap
import zipfile
W = os.path.dirname(os.path.abspath(__file__))
T = 'Wind-Waker-MP4-THP-Converter'


def plain(s):
    out = []
    for x in s.splitlines():
        if x.startswith('#'):
            out += ([''] if len(out) > 1 else []) + [x.strip('#* ')]
        else:
            out += textwrap.wrap(x[2:] if x.startswith('- ') else x, 97) or ['']
            if x.startswith('- '):
                out.append('')
    text = '\n'.join(out)
    while '\n\n\n\n' in text:
        text = text.replace('\n\n\n\n', '\n\n\n')
    return text.strip().replace('\n', '\r\n') + '\r\n'


with zipfile.ZipFile(os.path.join(W, T + '.zip'), 'w') as z:
    for f in ('Movie converter (Mac).command', 'Movie converter (Windows).bat', 'README.txt', 'LICENSE', 'program files/mp4_to_thp.py', 'program files/thpmake.py'):
        if f == 'README.txt':
            b = plain(open(os.path.join(W, 'README.md'), encoding='utf-8').read()).encode('utf-8')
        else:
            b = open(os.path.join(W, f), 'rb').read()
        i = zipfile.ZipInfo(T + '/' + f, (2026, 12, 27, 12, 0, 0))
        i.compress_type, i.external_attr, i.create_system = zipfile.ZIP_DEFLATED, (0o100755 if f.endswith('.command') else 0o100644) << 16, 3
        z.writestr(i, b)
    print(z.namelist())
