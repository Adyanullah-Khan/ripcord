"""Makes the liquid glass cursor's maps from the arrow in cursor.py, and can draw it over any picture (for the README).
lens.png: how far each point bends what is behind it (red = across, green = down) and where the glass is (blue). shine.png: the light on its rim."""
import re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from cursor import OUT
N, RIM = 288, 34  # map size; how wide the bent edge is, in map pixels


def outline(path, k):
    v = [float(x) for x in re.findall(r"-?[\d.]+", path)]; p, pts = np.array(v[:2]), []
    for i in range(2, len(v) - 3, 4):
        q, e = np.array(v[i:i + 2]), np.array(v[i + 2:i + 4])
        pts += [(1 - t) ** 2 * p + 2 * t * (1 - t) * q + t * t * e for t in np.linspace(0, 1, 90, endpoint=False)]; p = e
    return np.array(pts) * k


def blur(a, r):
    k = np.exp(-np.arange(-3 * r, 3 * r + 1) ** 2 / (2 * r * r)); k /= k.sum()
    for ax in (0, 1): a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 3 * r, "edge"), k, "valid"), ax, a)
    return a


def maps():
    big = Image.new("L", (N * 4, N * 4)); ImageDraw.Draw(big).polygon([tuple(p * 4) for p in outline(OUT, N / 480)], fill=255)
    big = big.filter(ImageFilter.GaussianBlur(9)).point(lambda a: 255 if a > 108 else 0).filter(ImageFilter.GaussianBlur(2))  # rounds the points a little
    mask = np.asarray(big.resize((N, N), Image.LANCZOS), float) / 255
    inside = mask > .5; edge = inside & ~(np.roll(inside, 1, 0) & np.roll(inside, -1, 0) & np.roll(inside, 1, 1) & np.roll(inside, -1, 1))
    ey, ex = np.nonzero(edge); yy, xx = np.mgrid[0:N, 0:N]
    d = np.full((N, N), 1e9)
    for a, b in zip(ex, ey): d = np.minimum(d, (xx - a) ** 2 + (yy - b) ** 2)
    d = np.sqrt(d) * np.where(inside, 1, -1)
    t = np.clip(d / RIM, 0, 1); h = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))  # a rounded bead of glass, flat in the middle
    soft = blur(h, 5)
    gy, gx = np.gradient(soft); n = np.hypot(gx, gy) + 1e-6; nx, ny = gx / n, gy / n
    bend = np.where(inside, (1 - t) ** 1.5, 0)
    lens = np.stack([128 + 127 * nx * bend, 128 + 127 * ny * bend, 255 * mask], -1)
    lit = -(nx * .64 + ny * .77)  # light from the upper left; the far rim catches it again, as glass does
    face = np.exp(-((d - 5) / 3.4) ** 2) * inside; line = np.exp(-((d - 1.2) / 1.6) ** 2) * (d > -2)
    white = np.clip(face * (np.clip(-lit, 0, 1) ** 1.5 * .75 + np.clip(lit, 0, 1) ** 1.5 * 1.1 + .12) + (1 - t) ** 3 * .16 * inside, 0, 1)
    warm = np.clip(line * .75, 0, 1)
    a = np.clip(white + warm * (1 - white), 0, 1); k = (white / np.maximum(a, 1e-6))[..., None]
    shine = np.concatenate([255 * k + np.array([236, 98, 28]) * (1 - k), 255 * a[..., None]], -1)
    return Image.fromarray(lens.clip(0, 255).astype("uint8")), Image.fromarray(shine.clip(0, 255).astype("uint8"))


def draw(im, tip, size, glow=1, colour=(255, 122, 40), folder="../ripcord/"):
    """The same sums as hands.ps1, on a picture: glow, bent background, tint, then shine. tip is where the point goes."""
    im = im.convert("RGB"); size = int(size); x0, y0 = int(tip[0] - size * 70 / 480), int(tip[1] - size * 62 / 480)
    back = np.asarray(im.crop((x0 - size, y0 - size, x0 + size * 2, y0 + size * 2)), float)
    halo = Image.open(folder + "glow.png").getchannel("A").resize((size, size), Image.LANCZOS).point(lambda v: int(v * glow))
    im.paste(Image.new("RGB", (size, size), colour), (x0, y0), halo)
    L = np.asarray(Image.open(folder + "lens.png").resize((size, size), Image.LANCZOS), float)
    dx, dy, m = (L[..., 0] - 128) / 127, (L[..., 1] - 128) / 127, L[..., 2:] / 255
    yy, xx = np.mgrid[0:size, 0:size]; out = np.zeros((size, size, 3))
    for c, f in enumerate((.085, .095, .105)):  # each colour bends a little differently
        px, py = xx + size + dx * size * f, yy + size + dy * size * f; ix, iy = px.astype(int), py.astype(int); fx, fy = px - ix, py - iy; b = back[..., c]
        out[..., c] = (b[iy, ix] * (1 - fx) + b[iy, ix + 1] * fx) * (1 - fy) + (b[iy + 1, ix] * (1 - fx) + b[iy + 1, ix + 1] * fx) * fy
    e = np.hypot(dx, dy)[..., None]; k = .20 + .34 * e
    out = out * (1 - k) + np.array([255, 138, 60]) * k
    im.paste(Image.fromarray(out.clip(0, 255).astype("uint8")), (x0, y0), Image.fromarray((m[..., 0] * 255).astype("uint8")))
    s = Image.open(folder + "shine.png").resize((size, size), Image.LANCZOS); im.paste(s, (x0, y0), s)
    return im


if __name__ == "__main__":
    a, b = maps(); a.save("../ripcord/lens.png"); b.save("../ripcord/shine.png")
