# -*- coding: utf-8 -*-
"""
转码器 - 千禧网络怪谈复刻版（抖音@jadespart/陈小英家的牛）
真实复刻《千禧网络怪谈第十三期》中的 UTF-8 ↔ GBK（简体中文 GB2312/GBK）乱码转码器：
- 中文 -> 乱码：将文本按 UTF-8 编码后的字节流，强行用 GBK 解码（例如「彻底黑了」↔「褰诲簳榛戜簡」）。
- 乱码 -> 中文：将乱码按 GBK 编回字节流，再用 UTF-8 还原；自动识别输入方向，无需手动切换。
- 结合 GB2312 一级常用字库（3755 字）判断编码方向，并对奇数汉字截断导致的「」给出候选提示。
"""

import re
import tkinter as tk

WINDOW_TITLE = "转码器 - 千禧网络怪谈复刻版（抖音@jadespart/陈小英家的牛）"


def _build_gb2312_level1():
    chars = []
    for high in range(0xB0, 0xD8):
        for low in range(0xA1, 0xFF):
            if high == 0xD7 and low >= 0xFA:
                continue
            chars.append(bytes([high, low]).decode("gb2312"))
    return chars


LEVEL1_LIST = _build_gb2312_level1()
LEVEL1_SET = set(LEVEL1_LIST)

# 2字节 UTF-8 前缀 -> 一级常用字候选表（用于奇数汉字产生  时的残缺字提示）
PREFIX2_MAP = {}
for _ch in LEVEL1_LIST:
    _b = _ch.encode("utf-8")
    PREFIX2_MAP.setdefault(_b[:2], []).append(_ch)


def encode_utf8_as_gbk(text: str) -> str:
    """正常中文 -> 千禧古文乱码（UTF-8 字节按 GBK 解码）"""
    return text.encode("utf-8").decode("gbk", errors="replace")


def decode_gbk_as_utf8(text: str, show_candidates: bool = False) -> str:
    """千禧古文乱码 -> 正常中文（GBK 字节按 UTF-8 解码）"""
    parts = text.split("\ufffd")
    out_parts = []
    for idx, part in enumerate(parts):
        if part:
            raw = part.encode("gbk", errors="replace")
            if idx < len(parts) - 1:
                if len(raw) >= 2 and (raw[-2] & 0xF0) == 0xE0 and (raw[-1] & 0xC0) == 0x80:
                    head = raw[:-2].decode("utf-8", errors="replace")
                    if show_candidates:
                        cands = PREFIX2_MAP.get(raw[-2:], [])
                        hint = f"[{''.join(cands[:6])}…]" if cands else "\ufffd"
                        out_parts.append(head + hint)
                    else:
                        out_parts.append(head + "\ufffd")
                    continue
            out_parts.append(raw.decode("utf-8", errors="replace"))
        elif idx < len(parts) - 1:
            out_parts.append("\ufffd")
    return "".join(out_parts)


def _common_hanzi_score(text: str) -> int:
    return sum(1 for ch in text if ch in LEVEL1_SET)


def _looks_like_garbled(segment: str) -> bool:
    has_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in segment)
    if not has_cjk:
        return False
    try:
        decoded = decode_gbk_as_utf8(segment, show_candidates=False)
    except Exception:
        return False
    orig_score = _common_hanzi_score(segment)
    dec_score = _common_hanzi_score(decoded)
    orig_fffd = segment.count("\ufffd")
    dec_fffd = decoded.count("\ufffd")
    if dec_score > orig_score and dec_fffd <= orig_fffd + 1:
        return True
    if orig_fffd > 0 and dec_score >= max(1, orig_score):
        return True
    return False


def auto_transform_line(line: str, mode: str = "auto", show_candidates: bool = False):
    if not line.strip():
        return line, ""

    # 保留 QQ 聊天头（如 `阿凯 14:01:20`）
    if re.match(r"^.+?\s+\d{1,2}:\d{2}:\d{2}\s*$", line):
        return line, ""

    if mode == "encode":
        return encode_utf8_as_gbk(line), "中文 → 乱码 (UTF-8→GBK)"
    if mode == "decode":
        return decode_gbk_as_utf8(line, show_candidates=show_candidates), "乱码 → 中文 (GBK→UTF-8)"

    if _looks_like_garbled(line):
        return decode_gbk_as_utf8(line, show_candidates=show_candidates), "自动解码 (GBK→UTF-8)"
    return encode_utf8_as_gbk(line), "自动编码 (UTF-8→GBK)"


def transform_text(text: str, mode: str = "auto", show_candidates: bool = False):
    lines = text.split("\n")
    out_lines = []
    last_dir = ""
    for line in lines:
        res, direction = auto_transform_line(line, mode=mode, show_candidates=show_candidates)
        out_lines.append(res)
        if direction:
            last_dir = direction
    return "\n".join(out_lines), last_dir


class ZhuanMaQiApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(WINDOW_TITLE)
        self.root.geometry("580x470")
        self.root.minsize(460, 350)
        self.root.configure(bg="#ECE9D8")

        self.mode_var = tk.StringVar(value="auto")
        self.cand_var = tk.BooleanVar(value=False)

        self._build_ui()

    def _build_ui(self):
        bg = "#ECE9D8"
        font_ui = ("SimSun", 10)
        font_text = ("SimSun", 11)

        status_frame = tk.Frame(self.root, bg=bg, bd=1, relief=tk.SUNKEN)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        self.status_left = tk.Label(
            status_frame,
            text="编码：UTF-8 ↔ GBK  字库：3755 字",
            bg=bg,
            fg="#333333",
            font=("SimSun", 9),
            anchor="w",
            padx=6,
            pady=2,
        )
        self.status_left.pack(side=tk.LEFT)

        self.status_right = tk.Label(
            status_frame,
            text="就绪（自动识别方向）",
            bg=bg,
            fg="#555555",
            font=("SimSun", 9),
            anchor="e",
            padx=6,
            pady=2,
        )
        self.status_right.pack(side=tk.RIGHT)

        main = tk.Frame(self.root, bg=bg, padx=10, pady=8)
        main.pack(fill=tk.BOTH, expand=True)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1, uniform="box")
        main.rowconfigure(3, weight=1, uniform="box")

        top_bar = tk.Frame(main, bg=bg)
        top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 4))
        tk.Label(top_bar, text="打字：", bg=bg, fg="#000000", font=font_ui).pack(side=tk.LEFT)

        btn_cfg = dict(
            bg="#ECE9D8",
            activebackground="#E0DCC8",
            relief=tk.RAISED,
            bd=1,
            font=("SimSun", 9),
            padx=6,
            pady=1,
            cursor="hand2",
        )
        tk.Button(top_bar, text="清空", command=self.clear_all, **btn_cfg).pack(side=tk.RIGHT, padx=(4, 0))
        tk.Button(top_bar, text="互换", command=self.swap_text, **btn_cfg).pack(side=tk.RIGHT, padx=(4, 0))
        tk.Button(top_bar, text="复制结果", command=self.copy_output, **btn_cfg).pack(side=tk.RIGHT, padx=(4, 0))

        mode_frame = tk.Frame(top_bar, bg=bg)
        mode_frame.pack(side=tk.RIGHT, padx=(0, 8))
        for label, val in [("自动", "auto"), ("转乱码", "encode"), ("解乱码", "decode")]:
            tk.Radiobutton(
                mode_frame,
                text=label,
                variable=self.mode_var,
                value=val,
                bg=bg,
                activebackground=bg,
                font=("SimSun", 9),
                command=self.on_input_change,
            ).pack(side=tk.LEFT)

        in_frame = tk.Frame(main, bg="#7F9DB9", bd=1)
        in_frame.grid(row=1, column=0, sticky="nsew")
        in_scroll = tk.Scrollbar(in_frame, orient=tk.VERTICAL)
        in_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.input_text = tk.Text(
            in_frame,
            height=8,
            wrap=tk.WORD,
            font=font_text,
            bg="#FFFFFF",
            fg="#000000",
            relief=tk.FLAT,
            bd=2,
            yscrollcommand=in_scroll.set,
            undo=True,
        )
        self.input_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        in_scroll.config(command=self.input_text.yview)

        mid_bar = tk.Frame(main, bg=bg)
        mid_bar.grid(row=2, column=0, sticky="ew", pady=(8, 3))
        tk.Label(mid_bar, text="结果：", bg=bg, fg="#000000", font=font_ui).pack(side=tk.LEFT)
        tk.Checkbutton(
            mid_bar,
            text="残缺字()显示字库候选",
            variable=self.cand_var,
            bg=bg,
            activebackground=bg,
            font=("SimSun", 9),
            command=self.on_input_change,
        ).pack(side=tk.RIGHT)

        out_frame = tk.Frame(main, bg="#7F9DB9", bd=1)
        out_frame.grid(row=3, column=0, sticky="nsew")
        out_scroll = tk.Scrollbar(out_frame, orient=tk.VERTICAL)
        out_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.output_text = tk.Text(
            out_frame,
            height=8,
            wrap=tk.WORD,
            font=font_text,
            bg="#FFFFFF",
            fg="#000000",
            relief=tk.FLAT,
            bd=2,
            state=tk.DISABLED,
            yscrollcommand=out_scroll.set,
        )
        self.output_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        out_scroll.config(command=self.output_text.yview)

        self.input_text.bind("<KeyRelease>", self.on_input_change)
        self.input_text.bind("<<Modified>>", self._on_modified)
        self.input_text.bind("<<Paste>>", lambda e: self.root.after(10, self.on_input_change))
        self.input_text.bind("<<Cut>>", lambda e: self.root.after(10, self.on_input_change))

    def _on_modified(self, _event=None):
        if self.input_text.edit_modified():
            self.input_text.edit_modified(False)
            self.on_input_change()

    def on_input_change(self, _event=None):
        src = self.input_text.get("1.0", "end-1c")
        if not src:
            self.output_text.config(state=tk.NORMAL)
            self.output_text.delete("1.0", tk.END)
            self.output_text.config(state=tk.DISABLED)
            self.status_right.config(text="就绪（自动识别方向）")
            return
        res, direction = transform_text(
            src,
            mode=self.mode_var.get(),
            show_candidates=self.cand_var.get(),
        )
        self.output_text.config(state=tk.NORMAL)
        self.output_text.delete("1.0", tk.END)
        self.output_text.insert("1.0", res)
        self.output_text.config(state=tk.DISABLED)
        self.status_right.config(text=direction or "已转换")

    def copy_output(self):
        res = self.output_text.get("1.0", "end-1c")
        if not res:
            self.status_right.config(text="结果为空")
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(res)
        self.root.update()
        self.status_right.config(text="已复制到剪贴板")

    def swap_text(self):
        res = self.output_text.get("1.0", "end-1c")
        self.input_text.delete("1.0", tk.END)
        self.input_text.insert("1.0", res)
        self.on_input_change()

    def clear_all(self):
        self.input_text.delete("1.0", tk.END)
        self.on_input_change()


def main():
    root = tk.Tk()
    ZhuanMaQiApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
