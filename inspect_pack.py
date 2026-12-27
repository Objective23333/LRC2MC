# -*- coding: utf-8 -*-
"""打印生成包里的关键文件，供人工核对。"""
import os
import zipfile

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_test_tmp", "out")
BP = os.path.join(BASE, "TestPack_BP.mcpack")
RP = os.path.join(BASE, "TestPack_RP.mcpack")


def dump(path, names):
    with zipfile.ZipFile(path) as z:
        for n in names:
            print("=" * 60)
            print("### %s :: %s" % (os.path.basename(path), n))
            print("=" * 60)
            data = z.read(n)
            try:
                print(data.decode("utf-8"))
            except UnicodeDecodeError:
                print("<binary %d bytes>" % len(data))
            print()


dump(BP, ["items/lyrics_play.json", "items/lyrics_stop.json",
          "functions/tick.json", "functions/lyrics/tick.mcfunction",
          "functions/lyrics/sec_1.mcfunction",
          "functions/lyrics/sec_11.mcfunction",
          "functions/lyrics/play.mcfunction",
          "functions/lyrics/stop.mcfunction"])

dump(RP, ["sounds/sounds.json", "sounds/sound_definitions.json",
          "textures/item_texture.json"])
