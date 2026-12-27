# -*- coding: utf-8 -*-
"""OGG 文件校验与时长解析（Ogg Vorbis）。

基岩版仅支持 OGG Vorbis；OGG Opus（同样是 .ogg 后缀）无法播放，
这里通过识别头检测编码并给出警告。
"""
import struct


def read_ogg_info(path):
    """返回 dict：
    {
        'ok': bool,          # 是否为 Vorbis（可播放）
        'codec': str|None,   # 'vorbis' / 'opus' / None
        'duration': float|None,  # 秒
        'sample_rate': int,
        'reason': str|None,  # 无法播放时的原因
    }
    """
    with open(path, "rb") as f:
        data = f.read()

    if len(data) < 4 or data[:4] != b"OggS":
        return {"ok": False, "codec": None, "duration": None,
                "sample_rate": 0, "reason": "不是有效的 OGG 文件"}

    head = data[:8192]
    codec = None
    sample_rate = 0
    vorbis_idx = head.find(b"\x01vorbis")
    if vorbis_idx != -1:
        codec = "vorbis"
        off = vorbis_idx + 12  # 跳过 \x01 + "vorbis"(6) + version(4) + channels(1)
        if off + 4 <= len(data):
            sample_rate = struct.unpack("<I", data[off:off + 4])[0]
    elif head.find(b"OpusHead") != -1:
        codec = "opus"

    # 遍历所有 Ogg 页，取最后一个有效 granule position（最终采样数）
    last_granule = 0
    pos = 0
    n = len(data)
    while pos + 27 <= n and data[pos:pos + 4] == b"OggS":
        granule = struct.unpack("<q", data[pos + 6:pos + 14])[0]
        if granule >= 0:
            last_granule = granule
        numseg = data[pos + 26]
        seg_end = pos + 27 + numseg
        if seg_end > n:
            break
        body = sum(data[pos + 27:seg_end])
        pos = seg_end + body

    duration = None
    if codec == "vorbis" and sample_rate > 0:
        duration = last_granule / sample_rate

    if codec == "vorbis":
        reason = None
    elif codec == "opus":
        reason = "检测到 OGG Opus 编码，基岩版无法播放，请转换为 OGG Vorbis"
    elif codec is None:
        reason = "无法识别 OGG 编码（既不是 Vorbis 也不是 Opus）"

    return {"ok": codec == "vorbis", "codec": codec, "duration": duration,
            "sample_rate": sample_rate, "reason": reason}
