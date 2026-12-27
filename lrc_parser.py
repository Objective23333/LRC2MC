# -*- coding: utf-8 -*-
"""LRC 歌词文件解析。

支持：
- 元数据标签：[ti:歌名] [ar:作者] [al:专辑] [by:制作] [re:] [ve:] [offset:毫秒]
- 时间戳行：[mm:ss] [mm:ss.xx] [mm:ss.xxx]，支持一行多个时间戳
- 增强型 LRC 行内时间标签 <mm:ss.xx>（会被剔除）
"""
import re

_META_KEYS = ("ti", "ar", "al", "by", "re", "ve", "au", "length", "offset")
_META_RE = re.compile(r"^\[([A-Za-z]+)\s*:\s*(.*)\]$")
_TIMESTAMP_RE = re.compile(r"\[(\d{1,3}):(\d{1,2})(?:[.:](\d{1,3}))?\]")
_INLINE_TIME_RE = re.compile(r"<\d{1,3}:\d{1,2}(?:[.:]\d{1,3})?>")


def _frac_to_seconds(frac):
    """把小数部分（.5 / .55 / .555）转成秒。"""
    if not frac:
        return 0.0
    frac = frac.strip()
    if len(frac) <= 2:
        # 1 位 = 十分之一秒，2 位 = 百分之一秒
        return int(frac) / (10 ** len(frac))
    # 3 位及以上 = 毫秒
    return int(frac[:3]) / 1000.0


def parse_lrc(text):
    """解析 LRC 文本。

    返回 (meta, lines)：
    - meta: dict，键为 ti/ar/al/by 等元数据（不含 offset）
    - lines: [(秒, 歌词文本), ...]，已按时间升序、应用 offset、过滤负值
    """
    meta = {}
    offset_ms = 0
    raw_lines = []

    for raw in text.splitlines():
        line = raw.strip("\ufeff").rstrip()
        if not line:
            continue

        m = _META_RE.match(line)
        if m:
            key = m.group(1).lower()
            val = m.group(2).strip()
            if key == "offset":
                try:
                    offset_ms = int(float(val))
                except ValueError:
                    pass
            elif key in _META_KEYS:
                meta[key] = val
            continue

        stamps = list(_TIMESTAMP_RE.finditer(line))
        if not stamps:
            continue

        lyric = line[stamps[-1].end():].strip()
        lyric = _INLINE_TIME_RE.sub("", lyric).strip()

        for st in stamps:
            mm = int(st.group(1))
            ss = int(st.group(2))
            frac = _frac_to_seconds(st.group(3))
            t = mm * 60 + ss + frac
            raw_lines.append((t, lyric))

    if offset_ms:
        off = offset_ms / 1000.0
        raw_lines = [(t + off, lyr) for t, lyr in raw_lines]

    raw_lines = [(t, lyr) for t, lyr in raw_lines if t >= 0]
    raw_lines.sort(key=lambda x: x[0])
    return meta, raw_lines


def load_lrc(path):
    """读取 LRC 文件并解码（兼容 UTF-8 / GBK / GB18030）。"""
    with open(path, "rb") as f:
        data = f.read()
    for enc in ("utf-8-sig", "utf-8", "gb18030", "gbk", "latin-1"):
        try:
            return data.decode(enc)
        except (UnicodeDecodeError, UnicodeError):
            continue
    return data.decode("utf-8", errors="replace")
