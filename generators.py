# -*- coding: utf-8 -*-
"""生成 Minecraft 基岩版行为包与资源包（.mcpack）。

产物结构（.mcpack 本质是 zip，manifest.json 位于压缩包根目录）：
- 行为包：manifest.json / items / entities / functions
- 资源包：manifest.json / sounds / textures / pack_icon.png

针对最新基岩版（26.x 游戏更新版）的实现要点：
- 播放触发：物品 on_use 事件已弃用，改用 tick.json + hasitem 检测（拿起即触发）
- 定时调度：/schedule delay add / /schedule delay clear
- 进度条：boss 实体（minecraft:boss 组件）血量消耗；用 sounds.json 静音其受伤音效
- 歌词 + 时间 + 进度统一显示在 actionbar（物品栏上方），歌词随机彩色
"""
import json
import os
import random
import re
import shutil
import uuid
import zipfile

import png


# --------------------------------------------------------------------------
# 常量
# --------------------------------------------------------------------------

_HASITEM_PLAY = "hasitem={item=lyrics:play,location=slot.weapon.mainhand}"
_HASITEM_STOP = "hasitem={item=lyrics:stop,location=slot.weapon.mainhand}"

_LYRIC_COLORS = [
    "§l§c", "§l§e", "§l§a", "§l§b", "§l§d", "§l§6",
    "§l§9", "§l§5", "§l§3", "§l§2", "§l§f",
]

_PROGRESS_WIDTH = 10


# --------------------------------------------------------------------------
# 小工具
# --------------------------------------------------------------------------

def _fmt_time(sec):
    sec = max(0, int(round(sec)))
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return "%d:%02d:%02d" % (h, m, s) if h else "%d:%02d" % (m, s)


def _write_text(root, rel, content):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    return p


def _write_json(root, rel, obj):
    _write_text(root, rel, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def _zip_pack(folder, out_path):
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for base, _dirs, files in os.walk(folder):
            for fn in files:
                full = os.path.join(base, fn)
                rel = os.path.relpath(full, folder).replace(os.sep, "/")
                z.write(full, rel)
    return out_path


def _safe_ascii_filename(s):
    s = re.sub(r"[^A-Za-z0-9_-]+", "_", s or "").strip("_")
    return s or "music"


def _actionbar_rawtext(lyric, color_code, elapsed_sec, total_sec, filled):
    """构造两行 actionbar rawtext：第一行彩色歌词，第二行时间+进度条。"""
    bar = "█" * filled + "░" * (_PROGRESS_WIDTH - filled)
    pct = int(round(elapsed_sec / total_sec * 100)) if total_sec else 0
    parts = [{"text": "♪ "}]
    if lyric:
        parts.append({"text": color_code + lyric})
    parts.append({"text": "\n§r§l"})
    parts.append({"text": "▶ %s/%s   [%s] %d%%"
                  % (_fmt_time(elapsed_sec), _fmt_time(total_sec), bar, pct)})
    return json.dumps({"rawtext": parts}, ensure_ascii=False, separators=(",", ":"))


# --------------------------------------------------------------------------
# 行为包
# --------------------------------------------------------------------------

def build_behavior_pack(root, title, artist, lines, total_seconds, pack_name,
                        author, bp_uuid, bp_module_uuid, rp_uuid):
    boss_name = "♪ %s — %s" % (title, artist)
    hp = 4 * total_seconds  # 用瞬间治疗每秒+4血，血量上限=4×总秒数（填充式进度条，无受伤音效）

    manifest = {
        "format_version": 2,
        "header": {
            "name": "%s [行为包]" % pack_name,
            "description": "音乐播放器行为包 · %s — %s" % (title, artist),
            "uuid": bp_uuid,
            "version": [1, 0, 0],
            "min_engine_version": [1, 20, 10],
        },
        "modules": [
            {"type": "data", "uuid": bp_module_uuid, "version": [1, 0, 0]}
        ],
        "dependencies": [
            {"uuid": rp_uuid, "version": [1, 0, 0]}
        ],
        "metadata": {
            "authors": [author],
            "generated_with": {"lrc2mc": ["1.0.0"]},
        },
    }
    _write_json(root, "manifest.json", manifest)

    # 开始播放物品
    _write_json(root, "items/lyrics_play.json", {
        "format_version": "1.20.10",
        "minecraft:item": {
            "description": {"identifier": "lyrics:play"},
            "components": {
                "minecraft:icon": {"texture": "lyrics_play"},
                "minecraft:display_name": {"value": "♪ 开始播放"},
                "minecraft:max_stack_size": 1,
                "minecraft:hand_equipped": True,
            },
        },
    })

    # 停止播放物品
    _write_json(root, "items/lyrics_stop.json", {
        "format_version": "1.20.10",
        "minecraft:item": {
            "description": {"identifier": "lyrics:stop"},
            "components": {
                "minecraft:icon": {"texture": "lyrics_stop"},
                "minecraft:display_name": {"value": "■ 停止播放"},
                "minecraft:max_stack_size": 1,
                "minecraft:hand_equipped": True,
            },
        },
    })

    # Boss 进度条实体（隐形）
    entity = {
        "format_version": "1.16.0",
        "minecraft:entity": {
            "description": {
                "identifier": "lyrics:hud",
                "is_spawnable": False,
                "is_summonable": True,
            },
            "components": {
                "minecraft:boss": {
                    "hud_range": 100000,
                    "name": boss_name,
                    "should_darken_sky": False,
                },
                "minecraft:health": {"value": hp, "max": hp},
                "minecraft:collision_box": {"width": 0.0, "height": 0.0},
                "minecraft:pushable": {"is_pushable": False,
                                       "is_pushable_by_piston": False},
                "minecraft:fire_immune": True,
                "minecraft:is_hidden_when_invisible": True,
                "minecraft:type_family": {"family": ["lyrics", "inanimate"]},
            },
            "component_groups": {},
            "events": {},
        },
    }
    _write_json(root, "entities/lyrics_hud.json", entity)

    _write_functions(root, lines, total_seconds)
    return root


def _write_functions(root, lines, total_seconds):
    f = os.path.join(root, "functions", "lyrics")
    os.makedirs(f, exist_ok=True)

    def put(name, content):
        with open(os.path.join(f, name), "w", encoding="utf-8", newline="\n") as fp:
            fp.write(content)

    # tick.json：每 tick 检测是否拿起开始/停止物品
    _write_json(root, "functions/tick.json", {"values": ["lyrics/tick"]})

    # 拿起开始物品 → 播放；拿起停止物品 → 停止（boss 实体是否存在 = 播放状态）
    put("tick.mcfunction",
        "execute if entity @a[%s] unless entity @e[type=lyrics:hud] run function lyrics/play\n"
        "execute if entity @a[%s] if entity @e[type=lyrics:hud] run function lyrics/stop\n"
        % (_HASITEM_PLAY, _HASITEM_STOP))

    # 给每句歌词分配随机颜色
    line_data = []  # (t, text, color)
    for t, lyric in lines:
        lyric = lyric.strip()
        if not lyric:
            continue
        line_data.append((t, lyric, random.choice(_LYRIC_COLORS)))

    # 每秒：进度条 -1、actionbar 显示「歌词 + 时间 + 进度」
    sec_paths = []
    li = 0
    cur = None
    for s in range(1, total_seconds + 1):
        while li < len(line_data) and line_data[li][0] <= s:
            cur = (line_data[li][1], line_data[li][2])
            li += 1
        filled = int(round(s / total_seconds * _PROGRESS_WIDTH)) if total_seconds else 0
        rawtext = _actionbar_rawtext(
            cur[0] if cur else "", cur[1] if cur else "", s, total_seconds, filled)
        path = "lyrics/sec_%d" % s
        put("sec_%d.mcfunction" % s,
            "effect @e[type=lyrics:hud] instant_health 1 0 true\n"
            "titleraw @a actionbar %s\n" % rawtext)
        sec_paths.append((s * 20, path))

    # 播放（世界上下文，无 @s）
    schedule_secs = "".join("schedule delay add %s %d\n" % (p, t)
                            for t, p in sec_paths)
    end_tick = total_seconds * 20 + 10
    damage_amount = 4 * total_seconds - 1  # 召唤后立刻压到 1 血，再靠每秒治疗填充
    put("play.mcfunction",
        "function lyrics/clear_schedules\n"
        "stopsound @a lyrics.song\n"
        "title @a clear\n"
        "kill @e[type=lyrics:hud]\n"
        "execute at @a[%s,c=1] run summon lyrics:hud\n"
        "effect @e[type=lyrics:hud] invisibility 1000000 0 true\n"
        "damage @e[type=lyrics:hud] %d\n"
        "stopsound @a\n"
        "playsound lyrics.song @a\n"
        % (_HASITEM_PLAY, damage_amount)
        + schedule_secs
        + "schedule delay add lyrics/end %d\n" % end_tick)

    # 停止
    put("stop.mcfunction",
        "function lyrics/clear_schedules\n"
        "stopsound @a lyrics.song\n"
        "title @a clear\n"
        "kill @e[type=lyrics:hud]\n"
        "stopsound @a\n")

    # 自然结束
    put("end.mcfunction",
        "stopsound @a lyrics.song\n"
        "title @a clear\n"
        "kill @e[type=lyrics:hud]\n"
        "stopsound @a\n")

    # 清除所有已调度函数
    all_paths = [p for _, p in sec_paths] + ["lyrics/end"]
    put("clear_schedules.mcfunction",
        "".join("schedule delay clear %s\n" % p for p in all_paths))


# --------------------------------------------------------------------------
# 资源包
# --------------------------------------------------------------------------

def build_resource_pack(root, title, artist, ogg_path, pack_name, author,
                        rp_uuid, rp_module_uuid):
    manifest = {
        "format_version": 2,
        "header": {
            "name": "%s [资源包]" % pack_name,
            "description": "音乐播放器资源包 · %s — %s" % (title, artist),
            "uuid": rp_uuid,
            "version": [1, 0, 0],
            "min_engine_version": [1, 20, 10],
        },
        "modules": [
            {"type": "resources", "uuid": rp_module_uuid, "version": [1, 0, 0]}
        ],
        "metadata": {"authors": [author]},
    }
    _write_json(root, "manifest.json", manifest)

    sound_defs = {
        "format_version": "1.14.0",
        "sound_definitions": {
            "lyrics.song": {
                "category": "music",
                "sounds": [{"name": "sounds/music/song", "stream": True}],
            }
        },
    }
    _write_json(root, "sounds/sound_definitions.json", sound_defs)

    # 静音 boss 实体的受伤/死亡音效
    _write_json(root, "sounds/sounds.json", {
        "entity_sounds": {
            "entities": {
                "lyrics:hud": {
                    "events": {
                        "hurt": {"sound": "lyrics.song", "volume": 0.0},
                        "death": {"sound": "lyrics.song", "volume": 0.0},
                    }
                }
            }
        }
    })

    dst = os.path.join(root, "sounds", "music", "song.ogg")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(ogg_path, dst)

    item_tex = {
        "resource_pack_name": "lyrics",
        "texture_name": "atlas.items",
        "texture_data": {
            "lyrics_play": {"textures": "textures/items/lyrics_play"},
            "lyrics_stop": {"textures": "textures/items/lyrics_stop"},
        },
    }
    _write_json(root, "textures/item_texture.json", item_tex)
    png.make_item_icon(os.path.join(root, "textures", "items", "lyrics_play.png"))
    png.make_stop_icon(os.path.join(root, "textures", "items", "lyrics_stop.png"))
    png.make_pack_icon(os.path.join(root, "pack_icon.png"))
    return root


# --------------------------------------------------------------------------
# 入口
# --------------------------------------------------------------------------

def generate(song_title, artist, lines, duration_seconds, ogg_path,
             pack_name, author, output_dir):
    """生成两个 .mcpack，返回 (行为包路径, 资源包路径)。"""
    if duration_seconds and duration_seconds > 0:
        total_seconds = max(1, int(round(duration_seconds)))
    else:
        last_t = lines[-1][0] if lines else 0
        total_seconds = max(1, int(round(last_t)) + 5)

    usable = [(t, l) for t, l in lines if t <= total_seconds + 1.0]

    bp_uuid = str(uuid.uuid4())
    bp_module_uuid = str(uuid.uuid4())
    rp_uuid = str(uuid.uuid4())
    rp_module_uuid = str(uuid.uuid4())

    os.makedirs(output_dir, exist_ok=True)
    work = os.path.join(output_dir, ".lrc2mc_work_" + uuid.uuid4().hex)
    try:
        bp_root = os.path.join(work, "bp")
        rp_root = os.path.join(work, "rp")
        os.makedirs(bp_root)
        os.makedirs(rp_root)

        build_behavior_pack(bp_root, song_title, artist, usable, total_seconds,
                            pack_name, author, bp_uuid, bp_module_uuid, rp_uuid)
        build_resource_pack(rp_root, song_title, artist, ogg_path, pack_name,
                            author, rp_uuid, rp_module_uuid)

        safe = _safe_ascii_filename(pack_name)
        bp_out = os.path.join(output_dir, safe + "_BP.mcpack")
        rp_out = os.path.join(output_dir, safe + "_RP.mcpack")
        _zip_pack(bp_root, bp_out)
        _zip_pack(rp_root, rp_out)
        return bp_out, rp_out
    finally:
        shutil.rmtree(work, ignore_errors=True)
