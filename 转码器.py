# -*- coding: utf-8 -*-
"""
转码器 - 复刻《千禧网络怪谈第十三期》同款实时双向汉字转码工具
基于 GB2312 一级汉字库（3755字）+ 扩展码表（4096字）实现无切换对称映射。
与配套网页版采用完全一致的码表与密钥算法，桌面端与网页端输出完全互通。
"""

import tkinter as tk
from tkinter import simpledialog

DEFAULT_KEY = "runkang2000"


def _build_pools():
    level1 = []
    for high in range(0xB0, 0xD8):
        for low in range(0xA1, 0xFF):
            if high == 0xD7 and low >= 0xFA:
                continue
            level1.append(bytes([high, low]).decode("gb2312"))

    level2_extra = []
    seen = set(level1)
    for high in range(0xD8, 0xF8):
        for low in range(0xA1, 0xFF):
            if len(level2_extra) >= 341:
                break
            ch = bytes([high, low]).decode("gb2312")
            if ch not in seen:
                level2_extra.append(ch)
                seen.add(ch)
        if len(level2_extra) >= 341:
            break

    plain_pool = level1 + level2_extra

    cipher_pool = []
    for cp in range(0x9FA5, 0x4DFF, -1):
        ch = chr(cp)
        if ch not in seen:
            cipher_pool.append(ch)
            seen.add(ch)
            if len(cipher_pool) == 4096:
                break

    return plain_pool, cipher_pool


PLAIN_POOL, CIPHER_POOL = _build_pools()


def _fnv1a_32(text: str) -> int:
    h = 0x811C9DC5
    for b in text.encode("utf-8"):
        h ^= b
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h


def _mulberry32(seed: int):
    state = seed & 0xFFFFFFFF
    while True:
        state = (state + 0x6D2B79F5) & 0xFFFFFFFF
        t = state
        t = ((t ^ (t >> 15)) * (t | 1)) & 0xFFFFFFFF
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & 0xFFFFFFFF)) & 0xFFFFFFFF
        t = (t ^ (t >> 14)) & 0xFFFFFFFF
        yield t


def build_mapping(key: str):
    n = len(PLAIN_POOL)
    idx = list(range(n))
    rng = _mulberry32(_fnv1a_32(key or DEFAULT_KEY))
    for i in range(n - 1, 0, -1):
        j = next(rng) % (i + 1)
        idx[i], idx[j] = idx[j], idx[i]

    mapping = {}
    for i in range(n):
        p = PLAIN_POOL[i]
        c = CIPHER_POOL[idx[i]]
        mapping[p] = c
        mapping[c] = p
    return mapping


class ZhuanMaQiApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("转码器 - 千禧网络怪谈复刻版（抖音@jadespart/陈小英家的牛）")
        self.root.geometry("580x460")
        self.root.minsize(420, 340)
        self.root.configure(bg="#ECE9D8")

        self.current_key = DEFAULT_KEY
        self.mapping = build_mapping(self.current_key)

        self._build_ui()

    def _build_ui(self):
        bg = "#ECE9D8"
        font_ui = ("SimSun", 10)
        font_text = ("SimSun", 11)

        # 先固定底部状态栏，防止被文本框挤出窗口
        status_frame = tk.Frame(self.root, bg=bg, bd=1, relief=tk.SUNKEN)
        status_frame.pack(side=tk.BOTTOM, fill=tk.X)
        self.status_left = tk.Label(
            status_frame,
            text="码表：4096  字库：3755 字",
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
            text="就绪",
            bg=bg,
            fg="#555555",
            font=("SimSun", 9),
            anchor="e",
            padx=6,
            pady=2,
        )
        self.status_right.pack(side=tk.RIGHT)

        # 主区域用 grid 严格均分上下两个文本框
        main = tk.Frame(self.root, bg=bg, padx=10, pady=8)
        main.pack(fill=tk.BOTH, expand=True)
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1, uniform="box")
        main.rowconfigure(3, weight=1, uniform="box")

        # 上部：打字区标题与按钮
        top_bar = tk.Frame(main, bg=bg)
        top_bar.grid(row=0, column=0, sticky="ew", pady=(0, 3))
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
        tk.Button(top_bar, text="密钥", command=self.change_key, **btn_cfg).pack(side=tk.RIGHT)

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

        # 下部：结果区
        tk.Label(main, text="结果：", bg=bg, fg="#000000", font=font_ui, anchor="w").grid(
            row=2, column=0, sticky="ew", pady=(8, 3)
        )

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

        # 绑定实时输入事件（兼容中文输入法与粘贴）
        self.input_text.bind("<KeyRelease>", self.on_input_change)
        self.input_text.bind("<<Modified>>", self._on_modified)
        self.input_text.bind("<<Paste>>", lambda e: self.root.after(10, self.on_input_change))
        self.input_text.bind("<<Cut>>", lambda e: self.root.after(10, self.on_input_change))

    def _on_modified(self, _event=None):
        if self.input_text.edit_modified():
            self.input_text.edit_modified(False)
            self.on_input_change()

    def transform(self, text: str):
        mapped = 0
        out = []
        for ch in text:
            rep = self.mapping.get(ch)
            if rep is not None:
                out.append(rep)
                mapped += 1
            else:
                out.append(ch)
        return "".join(out), mapped

    def on_input_change(self, _event=None):
        src = self.input_text.get("1.0", "end-1c")
        res, mapped = self.transform(src)
        self.output_text.config(state=tk.NORMAL)
        self.output_text.delete("1.0", tk.END)
        self.output_text.insert("1.0", res)
        self.output_text.config(state=tk.DISABLED)
        if src:
            self.status_right.config(text=f"已转码 {mapped} 字")
        else:
            self.status_right.config(text="就绪")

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

    def change_key(self):
        new_key = simpledialog.askstring(
            "码表密钥",
            "请输入双方约定的密钥（留空恢复默认密钥 runkang2000）：",
            initialvalue=self.current_key,
            parent=self.root,
        )
        if new_key is None:
            return
        self.current_key = new_key.strip() or DEFAULT_KEY
        self.mapping = build_mapping(self.current_key)
        self.on_input_change()
        self.status_right.config(text="密钥已更新")


def main():
    root = tk.Tk()
    ZhuanMaQiApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
