# -*- coding: utf-8 -*-
"""自检：用示例 LRC + 假 OGG 走一遍生成流程，校验 zip 结构与 JSON 合法性。"""
import json
import os
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import generators
import lrc_parser

SAMPLE_LRC = """\
[ti:晴天]
[ar:周杰伦]
[al:叶惠美]
[by:测试]
[offset:0]
[00:00.00]故事的小黄花
[00:05.50]从出生那年就飘着
[00:11.20]童年的荡秋千
[00:16.80]随记忆一直晃到现在
[00:22.40]rui sou sou xi dou xi la
[00:28.00]sou la xi xi xi xi la xi la sou
"""


def main():
    # 写临时 LRC（放在工作区内，避免系统临时目录的沙箱限制）
    tmp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_test_tmp")
    os.makedirs(tmp, exist_ok=True)
    lrc_path = os.path.join(tmp, "test.lrc")
    with open(lrc_path, "w", encoding="utf-8") as f:
        f.write(SAMPLE_LRC)

    # 假 OGG（生成器只负责复制，不校验内容）
    ogg_path = os.path.join(tmp, "song.ogg")
    with open(ogg_path, "wb") as f:
        f.write(b"OggS" + b"\x00" * 100)

    text = lrc_parser.load_lrc(lrc_path)
    meta, lines = lrc_parser.parse_lrc(text)
    print("元数据:", meta)
    print("歌词行数:", len(lines))
    for t, l in lines[:3]:
        print("  %.2fs  %s" % (t, l))

    out = os.path.join(tmp, "out")
    bp, rp = generators.generate("晴天", "周杰伦", lines, 30.0, ogg_path,
                                 "TestPack", "tester", out)
    print("\n行为包:", bp)
    print("资源包:", rp)

    # 校验 zip 与 JSON
    for path, expect in [(bp, ["manifest.json", "items/lyrics_play.json",
                               "items/lyrics_stop.json",
                               "entities/lyrics_hud.json",
                               "functions/tick.json",
                               "functions/lyrics/tick.mcfunction",
                               "functions/lyrics/play.mcfunction"]),
                         (rp, ["manifest.json", "sounds/sound_definitions.json",
                               "sounds/sounds.json",
                               "sounds/music/song.ogg", "textures/item_texture.json",
                               "textures/items/lyrics_play.png",
                               "textures/items/lyrics_stop.png"])]:
        assert os.path.isfile(path), "缺少文件 " + path
        with zipfile.ZipFile(path) as z:
            names = set(z.namelist())
            for e in expect:
                assert e in names, "zip 缺少条目: %s (in %s)" % (e, path)
            # 所有 .json / .mcfunction 可解析或非空
            for n in z.namelist():
                if n.endswith(".json"):
                    json.loads(z.read(n).decode("utf-8"))
            print("\n[%s] zip 条目数=%d，JSON 全部合法" % (os.path.basename(path), len(names)))

    # 交叉校验：行为包 dependencies 引用资源包 header uuid
    with zipfile.ZipFile(bp) as z:
        bp_manifest = json.loads(z.read("manifest.json").decode("utf-8"))
    with zipfile.ZipFile(rp) as z:
        rp_manifest = json.loads(z.read("manifest.json").decode("utf-8"))
    assert bp_manifest["dependencies"][0]["uuid"] == rp_manifest["header"]["uuid"]
    print("\n依赖 UUID 匹配 ✓")

    # 校验：不再包含已弃用的 schedule function / on_use；双物品 + hasitem 触发
    with zipfile.ZipFile(bp) as z:
        play = z.read("functions/lyrics/play.mcfunction").decode("utf-8")
        item_play = z.read("items/lyrics_play.json").decode("utf-8")
        item_stop = z.read("items/lyrics_stop.json").decode("utf-8")
        tick = z.read("functions/lyrics/tick.mcfunction").decode("utf-8")
        sec1 = z.read("functions/lyrics/sec_1.mcfunction").decode("utf-8")
    assert "schedule function " not in play, "play 仍含旧 schedule function 语法"
    assert "schedule delay add " in play, "play 缺少 schedule delay add"
    for item in (item_play, item_stop):
        assert "on_use" not in item and "run_command" not in item, "物品仍含已弃用的 on_use/run_command"
    assert "hasitem" in tick, "tick 缺少 hasitem 检测"
    assert "actionbar" in sec1 and "§" in sec1, "sec 函数缺少合并 actionbar/彩色歌词"
    assert "\\n" in sec1, "sec 函数缺少换行符"
    assert "instant_health" in sec1 and "damage" not in sec1, "sec 函数应使用治疗而非伤害"
    print("schedule 语法 / 双物品 / hasitem 触发 / 合并 actionbar + 换行 + §彩色 + 治疗式进度条 校验通过 ✓")

    # 打印 play.mcfunction 前几行，人工核对
    print("\n---- play.mcfunction 前 8 行 ----")
    print("\n".join(play.splitlines()[:8]))
    print("\n全部自检通过 ✓")


if __name__ == "__main__":
    main()
