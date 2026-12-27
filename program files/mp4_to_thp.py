# Wind Waker MP4-THP Converter, copyright (C) 2026 Divinakra
# Free software under the GNU General Public License, version 3. See the file LICENSE.
"""Turns a movie (mp4, mov, mkv, avi ...) into a THP movie for The Wind Waker.

python3 mp4_to_thp.py                               asks for everything
python3 mp4_to_thp.py MOVIE [1|2] [OUT.thp]

1  640 x 480 for a normal 4:3 picture
2  640 x 480 for a widescreen patched game, which stretches it to 16:9

There is also 3, which is 960 x 544, stored as two halves on top of each other. The movie player of the game
can't show that, so it only works in a game with a changed one, like The Spirit of Hyrule.
"""
import io
import os
import platform
import re
import shlex
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# the helpers for this Python on this computer
NEEDED = os.path.join(HERE, 'needed', '%s-%s-%s' % (sys.implementation.cache_tag, sys.platform, platform.machine().lower()))
sys.path[:0] = [HERE, NEEDED]

FPS = '30000/1001'          # the speed of the game's movies
SOUND = 32028               # the GameCube really plays this many samples a second
# width, height, most bytes for one picture, shape of the picture on the screen
KINDS = {'1': (640, 480, 51600, (4, 3)), '2': (640, 480, 51600, (16, 9)), '3': (960, 544, 56000, (16, 9))}


class Stop(Exception):
    pass


# ------------------------------------------------------------------------------- the helpers

def ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:       # it isn't there, or not for this computer
        pass
    for p in (shutil.which('ffmpeg'), '/opt/homebrew/bin/ffmpeg', '/usr/local/bin/ffmpeg'):
        if p and os.path.isfile(p):
            return p


def missing():
    names = []
    try:
        import numpy
    except ImportError:
        names.append('numpy')
    try:
        from PIL import Image
    except ImportError:
        names.append('pillow')
    if not ffmpeg():
        names.append('imageio-ffmpeg')
    return names


def get_helpers():
    names = missing()
    if not names:
        return
    print('This needs some free helpers that are not on this computer yet: %s.' % ', '.join(names))
    print('They come from pypi.org, which is where Python programs get their parts. It is less than 100 MB,')
    print('and it only happens once. They go into the folder "program files", so nothing else is changed.')
    if input('\nPress Enter to download them, or type n and press Enter to stop. ').strip():
        raise Stop('Nothing was downloaded.')
    print(flush=True)
    r = subprocess.run([sys.executable, '-m', 'pip', 'install', '--disable-pip-version-check', '--no-warn-script-location',
                        '--only-binary=:all:', '--upgrade', '--target', NEEDED] + names)
    import importlib
    importlib.invalidate_caches()
    if r.returncode or missing():
        raise Stop('That did not work. Check your internet, or get the newest Python at python.org, and try again.')
    print()


# ------------------------------------------------------------------------------- the movie

def look(path):
    """what is in the movie: (has sound, length in seconds)"""
    r = subprocess.run([ffmpeg(), '-hide_banner', '-nostdin', '-i', path], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    t = r.stderr.decode('utf-8', 'replace').split('\nOutput #')[0]
    if not any('Video:' in x and '(attached pic)' not in x for x in re.findall(r'\n\s*Stream #.*', t)):
        raise Stop("There's no movie in this file, so it can't be converted.")
    m = re.search(r'Duration: (\d+):(\d+):([\d.]+)', t)
    return bool(re.search(r'\n\s*Stream #.*Audio:', t)), int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0


def pictures(path, w, h, shape):
    """every picture at the game's speed. Other shapes get black bars, so nothing is stretched or cut off."""
    a, b = shape
    how = ("fps=%s,scale=w='trunc(iw*sar/2+.5)*2':h=ih,setsar=1,"
           "pad=w='max(iw,ceil(ih*%d/%d/2)*2)':h='max(ih,ceil(iw*%d/%d/2)*2)':x=(ow-iw)/2:y=(oh-ih)/2:color=black,"
           "scale=%d:%d:flags=lanczos+accurate_rnd+full_chroma_int,setsar=1") % (FPS, a, b, b, a, w, h)
    p = subprocess.Popen([ffmpeg(), '-v', 'error', '-nostdin', '-i', path, '-map', '0:V:0', '-vf', how, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         stdout=subprocess.PIPE)
    n = w * h * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n:
            break
        yield b
    if p.wait():
        raise Stop('The movie file seems to be damaged, so it could not be read to the end.')


def jpeg(job):
    """one picture in the best quality that still fits"""
    from PIL import Image
    b, w, h, halves, limit = job
    im = Image.frombytes('RGB', (w, h), b)
    if halves:
        o = Image.new('RGB', (w // 2, 2 * h))
        o.paste(im.crop((0, 0, w // 2, h)), (0, 0))
        o.paste(im.crop((w // 2, 0, w, h)), (0, h))
        im = o
    lo, hi, best = 5, 92, None
    while lo <= hi:
        q = (lo + hi) // 2
        f = io.BytesIO()
        im.save(f, 'JPEG', quality=q, subsampling=2, optimize=False)
        if f.tell() < limit:
            best = (f.getvalue(), q)
            lo = q + 1
        else:
            hi = q - 1
    return best


def sound(path):
    import numpy as np
    r = subprocess.run([ffmpeg(), '-v', 'error', '-nostdin', '-i', path, '-map', '0:a:0', '-af', 'aresample=%d:async=1:first_pts=0' % SOUND,
                        '-ac', '2', '-f', 's16le', '-'], stdout=subprocess.PIPE)
    return np.frombuffer(r.stdout[:len(r.stdout) // 4 * 4], '<i2').reshape(-1, 2)


def convert(path, kind='1', out=None):
    path = os.path.abspath(path)
    out = os.path.abspath(out) if out else os.path.splitext(path)[0] + '.thp'
    if not os.path.isfile(path):
        raise Stop("There's no file with this name: " + path)
    if os.path.exists(out):
        raise Stop('There already is a file called %s. Move or rename it first, so nothing gets lost.' % os.path.basename(out))
    import numpy as np
    import thpmake
    from multiprocessing import Pool
    w, h, limit, shape = KINDS[kind]
    halves = kind == '3'
    has, length = look(path)
    total, done, part = int(length * 30000 / 1001 + .5), [], []
    print('Converting %s. This can take a few minutes.' % os.path.basename(path), flush=True)
    with Pool(max(1, min(6, (os.cpu_count() or 2) - 2))) as pool:
        def work():
            done.extend(pool.map(jpeg, part, chunksize=4))
            part.clear()
            print('\r%d of about %d pictures' % (len(done), max(total, len(done))), end='', flush=True)
        for b in pictures(path, w, h, shape):
            part.append((b, w, h, halves, limit))
            if len(part) == 120:
                work()
        if part:
            work()
        print()
        if len(done) < 2:
            raise Stop('This movie is too short.')
        if None in done:
            raise Stop('Picture %d has too much detail to fit.' % (done.index(None) + 1))
        pcm = sound(path) if has else np.zeros((0, 2), '<i2')
        if not len(pcm):
            print("There's no sound in it, so the movie will be silent.")
            pcm = np.zeros((3200, 2), '<i2')
        half = out + '.part'
        try:
            thpmake.write(half, [d[0] for d in done], pcm, w // 2 if halves else w, 2 * h if halves else h, pool)
            os.replace(half, out)
        finally:
            if os.path.exists(half):
                os.remove(half)
    print('\nDone! %d pictures, %.1f seconds, %.1f MB.' % (len(done), len(done) * 1001 / 30000., os.path.getsize(out) / 1e6))
    if sorted(d[1] for d in done)[len(done) // 20] < 35:
        print('Some pictures have a lot of detail, so they may look a bit blocky.')
    print('Your new movie is ' + out)
    return out


# ------------------------------------------------------------------------------- questions

def clean(s):
    """A file that was dragged into the window can have quotes around it, or backslashes in front of its spaces."""
    s = s.strip()
    if os.path.isfile(s):
        return s
    if len(s) > 1 and s[0] == s[-1] and s[0] in '"\'':
        return s[1:-1]
    if os.name != 'nt':
        try:
            return ' '.join(shlex.split(s))
        except ValueError:
            pass
    return s


def ask(files):
    if not files:
        print('Drag your movie into this window and press Enter.')
        s = clean(input())
        if not s:
            raise Stop('No movie was picked.')
        files = [s]
    for f in files:
        if not os.path.isfile(f):
            raise Stop("There's no file with this name: " + f)
    print('\nWhere should it play?\n')
    print('1  In the normal game, with its 4:3 picture')
    print('2  In a widescreen patched version of the game, with a 16:9 picture\n')
    kind = ''
    while kind not in KINDS:
        kind = input('Type 1 or 2 and press Enter. ').strip()
    print()
    for f in files:
        convert(f, kind)


def main(a):
    if sys.version_info < (3, 9):
        raise Stop('This needs a newer Python. You can get it for free at python.org.')
    get_helpers()
    if len(a) > 1 and a[1] in KINDS:
        convert(a[0], a[1], a[2] if len(a) > 2 else None)
    else:
        ask(a)


if __name__ == '__main__':
    try:
        main(sys.argv[1:])
    except Stop as e:
        print('\n' + str(e))
        sys.exit(1)
    except (KeyboardInterrupt, EOFError):
        print('\nStopped.')
        sys.exit(1)
