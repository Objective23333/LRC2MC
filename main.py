# -*- coding: utf-8 -*-
"""LRC 歌词 → Minecraft 基岩版音乐包生成器（图形界面）。"""
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import generators
import lrc_parser
import ogg_info


class App:
    def __init__(self, root):
        self.root = root
        root.title("LRC 歌词 → 基岩版音乐包生成器")
        root.geometry("680x640")
        root.minsize(620, 580)
        self._build()

    # ------------------------------------------------------------------
    def _build(self):
        pad = {"padx": 8, "pady": 4}
        f = ttk.Frame(self.root, padding=12)
        f.pack(fill="both", expand=True)

        def row(label, var, browse=None, suffix=None):
            r = ttk.Frame(f)
            r.pack(fill="x", **pad)
            ttk.Label(r, text=label, width=13).pack(side="left")
            ttk.Entry(r, textvariable=var).pack(side="left", fill="x", expand=True)
            if browse:
                ttk.Button(r, text="浏览…", command=browse).pack(side="left", padx=(6, 0))
            if suffix:
                ttk.Label(r, text=suffix).pack(side="left", padx=(6, 0))

        self.lrc_var = tk.StringVar()
        row("LRC 歌词文件：", self.lrc_var, self.pick_lrc)

        self.ogg_var = tk.StringVar()
        row("OGG 歌曲文件：", self.ogg_var, self.pick_ogg)

        self.title_var = tk.StringVar()
        row("歌曲名：", self.title_var)

        self.artist_var = tk.StringVar()
        row("作者：", self.artist_var)

        self.dur_var = tk.StringVar()
        row("歌曲时长(秒)：", self.dur_var, suffix="(从 OGG 自动读取，可修改)")

        self.pack_var = tk.StringVar(value="MusicPlayer")
        row("包名称：", self.pack_var)

        self.author_var = tk.StringVar(value="lrc2mc")
        row("包作者：", self.author_var)

        self.out_var = tk.StringVar(value=self._default_output())
        row("输出目录：", self.out_var, self.pick_out)

        self.gen_btn = ttk.Button(f, text="生成两个 .mcpack", command=self.generate)
        self.gen_btn.pack(fill="x", pady=12)

        self.log = tk.Text(f, height=12, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True)

        self.log_msg("选择 LRC 歌词和 OGG 歌曲后点击“生成”。")

    # ------------------------------------------------------------------
    def _default_output(self):
        d = os.path.join(os.path.expanduser("~"), "Desktop")
        return d if os.path.isdir(d) else os.path.expanduser("~")

    def log_msg(self, msg):
        self.log.config(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.log.config(state="disabled")

    def pick_lrc(self):
        p = filedialog.askopenfilename(
            title="选择 LRC 歌词文件",
            filetypes=[("LRC 歌词", "*.lrc"), ("所有文件", "*.*")])
        if not p:
            return
        self.lrc_var.set(p)
        try:
            meta, lines = lrc_parser.parse_lrc(lrc_parser.load_lrc(p))
            if meta.get("ti"):
                self.title_var.set(meta["ti"])
            if meta.get("ar"):
                self.artist_var.set(meta["ar"])
            if not self.pack_var.get().strip() or self.pack_var.get() == "MusicPlayer":
                self.pack_var.set(meta.get("ti") or "MusicPlayer")
            self.log_msg("已解析 LRC：%d 行歌词，元数据标签：%s"
                         % (len(lines), ", ".join(meta.keys()) or "无"))
        except Exception as e:
            self.log_msg("LRC 解析失败：%s" % e)

    def pick_ogg(self):
        p = filedialog.askopenfilename(
            title="选择 OGG 歌曲文件",
            filetypes=[("OGG 音频", "*.ogg"), ("所有文件", "*.*")])
        if not p:
            return
        self.ogg_var.set(p)
        info = ogg_info.read_ogg_info(p)
        if info.get("duration"):
            self.dur_var.set("%.2f" % info["duration"])
            self.log_msg("已读取 OGG 时长：%.2f 秒" % info["duration"])
        if not info["ok"]:
            self.log_msg("警告：%s" % (info.get("reason") or "OGG 无法识别"))

    def pick_out(self):
        d = filedialog.askdirectory(title="选择输出目录")
        if d:
            self.out_var.set(d)

    def generate(self):
        lrc_path = self.lrc_var.get().strip()
        ogg_path = self.ogg_var.get().strip()
        if not lrc_path or not os.path.isfile(lrc_path):
            messagebox.showerror("错误", "请选择有效的 LRC 歌词文件。")
            return
        if not ogg_path or not os.path.isfile(ogg_path):
            messagebox.showerror("错误", "请选择有效的 OGG 歌曲文件。")
            return

        title = self.title_var.get().strip() or "未知歌曲"
        artist = self.artist_var.get().strip() or "未知作者"
        pack_name = self.pack_var.get().strip() or "MusicPlayer"
        author = self.author_var.get().strip() or "lrc2mc"
        out_dir = self.out_var.get().strip()
        if not out_dir:
            messagebox.showerror("错误", "请选择输出目录。")
            return

        try:
            dur = float(self.dur_var.get().strip()) if self.dur_var.get().strip() else 0.0
        except ValueError:
            dur = 0.0

        try:
            text = lrc_parser.load_lrc(lrc_path)
            _meta, lines = lrc_parser.parse_lrc(text)
        except Exception as e:
            messagebox.showerror("错误", "LRC 解析失败：%s" % e)
            return
        if not lines:
            messagebox.showerror("错误", "LRC 中未找到任何带时间戳的歌词行。")
            return

        info = ogg_info.read_ogg_info(ogg_path)
        if info.get("duration") and not dur:
            dur = info["duration"]
        if not info["ok"]:
            if not messagebox.askyesno(
                    "警告",
                    "OGG 可能不是 Vorbis 编码（%s）。\n基岩版可能无法播放，是否仍继续？"
                    % (info.get("reason") or "未知"), parent=self.root):
                return

        try:
            self.gen_btn.config(state="disabled")
            self.log_msg("开始生成…（歌词 %d 行，时长 %d 秒）"
                         % (len(lines), int(round(dur)) if dur else 0))
            self.root.update_idletasks()
            bp, rp = generators.generate(title, artist, lines, dur, ogg_path,
                                         pack_name, author, out_dir)
            self.log_msg("已生成行为包：%s" % bp)
            self.log_msg("已生成资源包：%s" % rp)
            messagebox.showinfo(
                "完成",
                "生成成功！\n\n行为包：%s\n资源包：%s\n\n"
                "把两个 .mcpack 都导入游戏并应用到世界即可。\n"
                "游戏内先用 /give @s lyrics:player 拿到触发物品。" % (bp, rp))
        except Exception as e:
            messagebox.showerror("错误", "生成失败：%s" % e)
        finally:
            self.gen_btn.config(state="normal")


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
