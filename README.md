# LRC2MC —— LRC 歌词 → Minecraft 基岩版音乐包生成器

<div align="center">

**把 LRC 歌词 + OGG 歌曲，一键生成 Minecraft 基岩版可用的「音乐播放器」数据包**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue.svg)](https://www.python.org/)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey.svg)
![Minecraft](https://img.shields.io/badge/Minecraft-Bedrock-green.svg)

</div>

把一个 **LRC 歌词文件** + 一个 **OGG 歌曲文件**，一键生成两个 **`.mcpack`**：

- **行为包**（`xxx_BP.mcpack`）：负责在游戏内控制歌词显示、进度条、时间与播放触发。
- **资源包**（`xxx_RP.mcpack`）：负责把 OGG 歌曲注册成可播放的音乐，并提供物品贴图。

游戏内效果：屏幕顶部一条 **Boss 进度条**（显示“♪ 歌名 — 作者”），屏幕中央**滚动歌词**，屏幕底部**已播/总时长**。

## ✨ 特性

- 🎵 自动解析 LRC 歌词（元数据、时间戳、offset、多时间戳、增强型 LRC）
- 🎨 歌词**每句随机彩色加粗**，与时间、进度条合并显示在物品栏上方
- 🎮 双物品触发：`♪ 开始播放` / `■ 停止播放`，切到主手即触发
- 📊 填充式 Boss 进度条（治疗驱动，**全程无受伤音效**）
- 📦 一键生成 `.mcpack`，可打包成独立 Windows EXE

---

## 一、准备工作

| 文件     | 要求                                                                           |
| ------ | ---------------------------------------------------------------------------- |
| LRC 歌词 | 标准 LRC 格式（`[00:12.34]歌词`），支持 `[ti:]`/`[ar:]` 元数据、多时间戳、`[offset:]` 偏移、增强型 LRC |
| OGG 歌曲 | **必须是 OGG Vorbis** 编码（基岩版不支持 mp3、也不支持 OGG Opus）                              |

> 如何确认/转换 OGG Vorbis：可用 Audacity（导出→Ogg Vorbis）或 FFmpeg：  
> `ffmpeg -i 歌曲.mp3 -c:a libvorbis -q:a 5 歌曲.ogg`

---

## 二、使用程序

### 方式 A：直接运行打包好的 EXE

双击 `LRC2MC.exe`，无需安装 Python。

### 方式 B：源码运行

```bash
pip install -r requirements.txt   # 仅开发/打包需要 pyinstaller；运行本程序不需要任何第三方库
python main.py
```

### 操作步骤

1. 点击“浏览…”选择 **LRC 歌词文件** 和 **OGG 歌曲文件**。
2. 程序会自动从 LRC 读取**歌名/作者**、从 OGG 读取**时长**，可手动修改。
3. 填写**包名称**、**包作者**，选择**输出目录**。
4. 点击 **“生成两个 .mcpack”**，得到 `xxx_BP.mcpack` 和 `xxx_RP.mcpack`。

---

## 三、游戏内使用（基岩版）

1. 把两个 `.mcpack` 文件都双击导入（或拖入 Minecraft 窗口）。
2. 创建/进入世界 → 世界设置 → **资源包** 里启用 `xxx [资源包]`，**行为包** 里启用 `xxx [行为包]`。
   - 两个都要启用；本包使用稳定版自定义物品 + 指令，一般**无需**实验性玩法，如物品异常再尝试开启。
3. 进入世界后，在聊天框输入两个指令，各拿一个物品：
   ```
   /give @s lyrics:play
   /give @s lyrics:stop
   ```
   拿到 **“♪ 开始播放”** 和 **“■ 停止播放”** 两个物品。
4. **把“♪ 开始播放”物品切到主手（手持一下即可）** → 自动开始播放，之后可以收起来，歌曲会继续播。
5. **把“■ 停止播放”物品切到主手** → 停止播放。

> 备用手动指令：
>
> - `/function lyrics/play` 开始播放
> - `/function lyrics/stop` 停止播放



---

## 四、原理与说明（重要）

由于基岩版与 Java 版指令差异，本项目采用以下可靠实现：

| 需求           | 实现方式                                                                                                  | 备注                                                                    |
| ------------ | ----------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| 歌曲播放         | 资源包 `sound_definitions.json` 注册 `lyrics.song`（`category: music` + `stream: true`），行为包 `/playsound` 播放 | OGG 需为 Vorbis                                                         |
| 进度条          | 自定义隐形实体 `lyrics:hud` 携带 `minecraft:boss` 组件 + 血量，每秒用 `/effect instant_health` 治疗 +4 血实现**填充式**进度条 | **基岩版没有 `/bossbar` 和 `/attribute` 命令**；用治疗而非 `/damage` 扣血，**全程无受伤音效、也不影响音乐播放** |
| 歌词/时间/进度    | 三合一显示在 **actionbar**（物品栏上方）：第一行 `♪ 歌词`，第二行 `▶ 时间 [████░░] 百分比`，歌词**每句随机彩色加粗** | 用 `/titleraw actionbar` 每秒刷新，`\n` 换行                                             |
| 播放触发         | 开始物品 `lyrics:play` + 停止物品 `lyrics:stop`，`tick.json` 每 tick 用 `hasitem` 检测主手，切到开始物品即播放、切到停止物品即停止 | 替代已弃用的 `minecraft:on_use` 事件（1.20.50+ 已移除），无需持续手持                          |
| 精确到 tick 的调度 | `/schedule delay add` 为每秒进度各生成一个函数，`/schedule delay clear` 清除                                        | 由程序自动生成数百个小函数                                                         |

**兼容版本**：`min_engine_version` 设为 `[1, 20, 10]`，可运行于 ≥1.20.10 的基岩版（含最新的 26.x 游戏更新版）。

---

## 五、源码结构

```
lrc2mc/
├── main.py            # Tkinter 图形界面（入口）
├── generators.py      # 行为包/资源包生成与打包
├── lrc_parser.py      # LRC 歌词解析
├── ogg_info.py        # OGG 校验 + 时长解析
├── png.py             # 纯 Python 生成 PNG 图标
├── test_generate.py   # 生成自检脚本
├── inspect_pack.py    # 打印生成包内容（调试用）
├── requirements.txt   # 打包依赖（pyinstaller）
└── build.bat          # 一键打包 EXE
```

---

## 六、打包成 EXE

```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name LRC2MC main.py
# 产物：dist/LRC2MC.exe
```

或在 Windows 双击 `build.bat`。

---

## 七、常见问题

- **切到开始/停止物品没反应**：确认行为包/资源包都已应用，物品已拿在主手；可先用 `/function lyrics/play` 与 `/function lyrics/stop` 验证函数是否正常。
- **没有声音**：确认 OGG 是 Vorbis（程序会警告），且游戏内“音乐”音量未关。
- **进度条不显示**：进度条是屏幕顶部的 boss 条；确认实体被正常召唤（行为包已启用）。
- **歌词乱码**：程序已兼容 UTF-8/GBK 读取；如仍乱码，请把 LRC 另存为 UTF-8。

---

## LRC文件获取推荐
- **LRC歌词文件获取**可去开源仓库下载电脑版EXE程序--->(https://github.com/jitwxs/163MusicLyrics/)


