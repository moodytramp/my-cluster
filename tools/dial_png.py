"""Packs a picture for shared/pictures.js."""
import base64, zlib

def png(im):
    """The packed rows of a PNG of im (RGB or RGBA), as shared/pictures.js unpacks them."""
    best = None
    rows = im.tobytes(); ch = len(im.getbands()); n = im.width * ch; was = bytes(n); out = bytearray()
    for y in range(im.height):
        r = rows[y * n:(y + 1) * n]
        left = bytes(ch) + r[:-ch]; ul = bytes(ch) + was[:-ch]
        sub = bytes((a - b) & 255 for a, b in zip(r, left)); up = bytes((a - b) & 255 for a, b in zip(r, was))
        pae = bytearray()
        for x, a, b, c in zip(r, left, was, ul):
            p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
            pae.append((x - (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255)
        cost = lambda d: sum(v if v < 128 else 256 - v for v in d)
        f, d = min(((1, sub), (2, up), (4, bytes(pae))), key=lambda t: cost(t[1]))
        out.append(f); out += d; was = r
    return dict(w=im.width, h=im.height, ch=ch, z=base64.b64encode(zlib.compress(bytes(out), 9)).decode())
