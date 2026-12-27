# Wind Waker MP4-THP Converter, copyright (C) 2026 Divinakra
# Free software under the GNU General Public License, version 3. See the file LICENSE.
"""Writes a GameCube THP movie. frames: list of JPEG pictures, pcm: int16 array (n, 2) with the sound."""
import struct
import numpy as np

# The GameCube really plays 32028.5 samples a second, not 32000. If the sound runs out before the last picture is shown,
# the game waits for that picture forever. So every picture gets a little more sound.
RATE = 32060


def strip(j):
    """Keeps only the parts of a JPEG the game needs. The picture data has no FF00 in this format."""
    o, p = bytearray(b'\xff\xd8'), 2
    while True:
        m, n = j[p + 1], struct.unpack('>H', j[p + 2:p + 4])[0]
        if m not in (0xe0, 0xe1, 0xee, 0xfe):
            o += j[p:p + 2 + n]
        p += 2 + n
        if m == 0xda:
            break
    e = j.rfind(b'\xff\xd9')
    return bytes(o) + j[p:e].replace(b'\xff\0', b'\xff') + b'\xff\xd9'


def find_coefs(x):
    """The 8 pairs of numbers that guess the next sample best (k-means on groups of 14 samples)."""
    x = x.astype(float)
    n = len(x) // 14
    K = np.array([[0, 0], [.9, 0], [1.6, -.7], [1.9, -.92], [1.2, -.4], [1.75, -.8], [1.95, -.97], [.5, .3]])
    if n > 1:
        s = x[14:n * 14].reshape(-1, 14)
        u, v = x[13:n * 14 - 1].reshape(-1, 14), x[12:n * 14 - 2].reshape(-1, 14)
        R = np.stack([(u * u).sum(1), (u * v).sum(1), (v * v).sum(1), (s * u).sum(1), (s * v).sum(1)], 1)
        R = R[R[:, 0] >= 1e4]
        R = R[::len(R) // 100000 + 1]
        R /= (R[:, 0] + R[:, 2])[:, None]
        for _ in range(25 if len(R) else 0):
            a, b = K[:, 0], K[:, 1]
            g = (R @ np.stack([a * a, 2 * a * b, b * b, -2 * a, -2 * b])).argmin(1)
            for k in range(8):
                t = R[g == k].sum(0)
                D = t[0] * t[2] - t[1] * t[1]
                if t[0] > 0 and D > 1e-9 * (t[0] * t[2] + 1e-9):
                    p, q = (t[3] * t[2] - t[4] * t[1]) / D, (t[4] * t[0] - t[3] * t[1]) / D
                    if abs(p) < 2.2 and abs(q) < 1.2:
                        K[k] = p, q
    return np.rint(K * 2048).astype(np.int32)


def encode(job):
    """Packs the sound of many pictures at the same time. x: (pictures, samples), old: the two samples before each one."""
    x, old, C = job
    N, T = x.shape
    x = x.astype(np.int32)
    out, dec = np.zeros((N, T // 14 * 8), np.uint8), np.zeros((N, T), np.int16)
    y1, y2 = old[:, 0].astype(np.int32), old[:, 1].astype(np.int32)
    c1, c2 = C[:, 0][:, None], C[:, 1][:, None]
    n = np.arange(N)
    for b in range(T // 14):
        s = x[:, b * 14:b * 14 + 14]
        # how far the guesses are off says how big the steps have to be
        h = np.concatenate([y2[:, None], y1[:, None], s], 1)
        off = np.abs(s - (c1[:, :, None] * h[:, 1:15] + c2[:, :, None] * h[:, :14]) / 2048.).max(2)
        size = np.clip(np.ceil(np.log2(np.maximum(off, 1) / 7.5)), 0, 12).astype(np.int32)
        size = np.concatenate([np.maximum(size - 1, 0), size, np.minimum(size + 1, 12)])
        a1, a2 = np.tile(c1, (3, 1)), np.tile(c2, (3, 1))
        step = 1 << size
        A, B = np.broadcast_to(y1, size.shape), np.broadcast_to(y2, size.shape)
        e, Q, V = np.zeros(size.shape), [], []
        for i in range(14):
            p = a1 * A + a2 * B
            q = np.clip(np.rint((s[:, i] - p / 2048.) / step), -8, 7).astype(np.int32)
            v = np.clip((p + ((q * step) << 11) + 1024) >> 11, -32768, 32767)
            e += (s[:, i] - v).astype(float) ** 2
            Q.append(q)
            V.append(v)
            A, B = v, A
        g = e.argmin(0)
        Q, V = np.array(Q)[:, g, n].T & 15, np.array(V)[:, g, n].T
        out[:, b * 8] = (g % 8) << 4 | size[g, n]
        out[:, b * 8 + 1:b * 8 + 8] = Q[:, ::2] << 4 | Q[:, 1::2]
        dec[:, b * 14:b * 14 + 14] = V
        y1, y2 = V[:, 13], V[:, 12]
    return out, dec


def pack_sound(pcm, counts, pool=None):
    """The packed sound of every picture, and how well it matches in dB."""
    N, T, tot = len(counts), max(counts), sum(counts)
    x = np.zeros((tot, 2), np.int16)
    k = min(tot, len(pcm))
    x[:k] = pcm[:k]
    at = np.concatenate([[0], np.cumsum(counts)[:-1]]).astype(int)
    look = at[:, None] + np.arange(T)
    jobs, C = [], []
    for c in (0, 1):
        y = np.concatenate([[0, 0], x[:, c], np.zeros(T, np.int16)]).astype(np.int16)
        C.append(find_coefs(x[:, c]))
        for i in range(0, N, 256):
            jobs.append((y[look[i:i + 256] + 2], np.stack([y[at[i:i + 256] + 1], y[at[i:i + 256]]], 1), C[c]))
    done = (pool.map if pool else lambda f, j: list(map(f, j)))(encode, jobs)
    half, packs = len(jobs) // 2, [b''] * N
    old = [np.concatenate([j[1] for j in jobs[c * half:(c + 1) * half]]) for c in (0, 1)]
    data = [np.concatenate([d[0] for d in done[c * half:(c + 1) * half]]) for c in (0, 1)]
    noise = 0.
    head = np.array(C).astype('>i2').tobytes()
    for i, n in enumerate(counts):
        packs[i] = struct.pack('>2I', n // 14 * 8, n) + head + struct.pack('>4h', *old[0][i], *old[1][i])
        packs[i] += b''.join(data[c][i, :n // 14 * 8].tobytes() for c in (0, 1))
    for (y, _, _), (_, d), i in zip(jobs, done, list(range(0, N, 256)) * 2):
        inside = np.arange(T) < np.array(counts[i:i + 256])[:, None]
        noise += (((y.astype(float) - d) ** 2) * inside).sum()
    loud = (x.astype(float) ** 2).sum()
    return packs, 10 * np.log10(max(loud, 1e-9) / max(noise, 1e-9))


def write(path, frames, pcm, w, h, pool=None, fps=29.97):
    N, counts, tot = len(frames), [], 0
    for i in range(N):
        n = 0
        while tot + n < (i + 1) * RATE / fps:
            n += 14
        counts.append(n)
        tot += n
    packs, match = pack_sound(pcm, counts, pool)
    out = []
    for f, a in zip(frames, packs):
        v = strip(f)
        v += bytes(-len(v) % 4)
        out.append((v, a, (16 + len(v) + len(a) + 31) // 32 * 32))
    S = [o[2] for o in out]
    first = 0x60
    with open(path, 'wb') as F:
        F.write(struct.pack('>4s3If8I', b'THP\0', 0x11000, max(S), max(counts), fps, N, S[0], sum(S), 0x30, 0, first, first + sum(S) - S[-1], 2)[:0x30])
        F.write(struct.pack('>I', 2) + bytes([0, 1]) + b'\xff' * 14 + struct.pack('>3I', w, h, 0) + struct.pack('>4I', 2, 32000, tot, 1))
        assert F.tell() == first
        for i, (v, a, t) in enumerate(out):
            b = struct.pack('>4I', S[(i + 1) % N], S[i - 1], len(v), len(a)) + v + a
            F.write(b + bytes(t - len(b)))
    return dict(frames=N, biggest=max(S), match=round(float(match), 1))
