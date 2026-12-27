# -*- coding: utf-8 -*-
"""纯 Python 生成 PNG 图标（不依赖 Pillow），用于包图标与物品贴图。"""
import os
import struct
import zlib


def _chunk(typ, data):
    return (struct.pack(">I", len(data)) + typ + data
            + struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF))


def write_png(path, size, pixels):
    """pixels: 每行一个 list，元素为 (r, g, b, a)。"""
    raw = b"".join(
        b"\x00" + b"".join(struct.pack("BBBB", *px) for px in row)
        for row in pixels
    )
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(raw, 9))
    png += _chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)


def _blank(size, color):
    return [[color for _ in range(size)] for _ in range(size)]


def _gradient(size, top, bottom):
    rows = []
    for y in range(size):
        t = y / (size - 1) if size > 1 else 0
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        rows.append([c + (255,)] * size)
    return rows


def _draw_note(px, size, head_cy, head_cx, head_r, stem_w, stem_h, flag, color):
    """画一个简单的八分音符。"""
    def setp(x, y):
        if 0 <= x < size and 0 <= y < size:
            px[y][x] = color

    for dy in range(-head_r, head_r + 1):
        for dx in range(-head_r, head_r + 1):
            if dx * dx + dy * dy <= head_r * head_r:
                setp(head_cx + dx, head_cy + dy)

    sx = head_cx + head_r
    for y in range(head_cy - stem_h, head_cy + 1):
        for w in range(stem_w):
            setp(sx + w, y)

    fx = sx + stem_w
    fy = head_cy - stem_h
    for i in range(flag):
        for j in range(flag - i):
            setp(fx + j, fy + i)


def make_item_icon(path, size=16):
    """16x16 透明底金色音符（物品贴图）。"""
    px = _blank(size, (0, 0, 0, 0))
    _draw_note(px, size,
               head_cy=int(size * 0.72), head_cx=int(size * 0.28),
               head_r=max(1, size // 6), stem_w=max(1, size // 8),
               stem_h=int(size * 0.5), flag=max(1, size // 5),
               color=(255, 200, 60, 255))
    write_png(path, size, px)


def make_stop_icon(path, size=16):
    """16x16 透明底红色方块（停止按钮）。"""
    px = _blank(size, (0, 0, 0, 0))
    color = (225, 65, 65, 255)
    m = size // 4
    for y in range(m, size - m):
        for x in range(m, size - m):
            px[y][x] = color
    write_png(path, size, px)


def make_pack_icon(path, size=128):
    """128x128 渐变底白色音符（包图标）。"""
    px = _gradient(size, (30, 40, 90), (70, 40, 120))
    _draw_note(px, size,
               head_cy=int(size * 0.74), head_cx=int(size * 0.30),
               head_r=int(size * 0.13), stem_w=int(size * 0.06),
               stem_h=int(size * 0.46), flag=int(size * 0.18),
               color=(255, 255, 255, 255))
    write_png(path, size, px)
