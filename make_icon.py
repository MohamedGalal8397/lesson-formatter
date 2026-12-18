"""Draws formatter.ico (no extra libraries): blue rounded square with tidy text lines.
Run once: python make_icon.py"""
import os, struct, zlib

HERE = os.path.dirname(os.path.abspath(__file__))


def png(size):
    S = size
    r = S * 0.22                      # corner radius
    bg = (47, 111, 228)
    rows = []
    # lines: (y, x_end fraction) drawn right-to-left like Arabic text; first one is a title bar
    lines = [(0.27, 0.30, 0.085), (0.45, 0.22, 0.055), (0.58, 0.36, 0.055), (0.71, 0.28, 0.055)]
    for y in range(S):
        row = bytearray([0])
        for x in range(S):
            cx, cy = x + 0.5, y + 0.5
            # rounded-rect coverage
            dx = max(r - cx, 0, cx - (S - r))
            dy = max(r - cy, 0, cy - (S - r))
            d = (dx * dx + dy * dy) ** 0.5
            a = max(0.0, min(1.0, r - d + 0.5)) if (dx or dy) else 1.0
            col = bg
            fx, fy = cx / S, cy / S
            for ly, start, h in lines:
                if ly - h / 2 <= fy <= ly + h / 2 and start <= fx <= 0.80:
                    col = (255, 255, 255)
            # small accent bullet points on the right
            for ly, _, h in lines[1:]:
                if (fx - 0.86) ** 2 + (fy - ly) ** 2 <= (h * 0.6) ** 2:
                    col = (255, 214, 102)
            row += bytes(col) + bytes([int(a * 255)])
        rows.append(bytes(row))
    raw = b''.join(rows)

    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', S, S, 8, 6, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def main():
    sizes = [16, 32, 48, 256]
    images = [png(s) for s in sizes]
    head = struct.pack('<HHH', 0, 1, len(sizes))
    offset = 6 + 16 * len(sizes)
    entries, data = b'', b''
    for s, img in zip(sizes, images):
        entries += struct.pack('<BBBBHHII', s % 256, s % 256, 0, 0, 1, 32, len(img), offset + len(data))
        data += img
    with open(os.path.join(HERE, 'formatter.ico'), 'wb') as f:
        f.write(head + entries + data)


if __name__ == '__main__':
    main()
