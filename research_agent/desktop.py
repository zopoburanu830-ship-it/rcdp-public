"""科研文献助手。图形界面调用已验证的命令行入口，保留每轮检索记录。"""

from datetime import datetime
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk
import webbrowser

from .__main__ import TARGET
from .report import new_run
from .search import web_link

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "research_agent" / "runs"
VOLUMES = ("132", "235", "267", "306")
INK, MUTED, ACCENT = "#142e3b", "#526775", "#006e62"
PAPER, BG, LIGHT = "#ffffff", "#f1f5f7", "#def1ed"
FONT = "Microsoft YaHei UI"


def command(topic, offline, out):
    """始终以参数列表启动程序，不把用户输入拼接成 shell 命令。"""
    exe = Path(sys.executable)
    if exe.name.lower() == "pythonw.exe":
        exe = exe.with_name("python.exe")
    args = [str(exe), "-B", "-X", "utf8", "-m", "research_agent", "--local", "--out", str(out)]
    args.extend(["--demo"] if topic == TARGET else ["--topic=" + topic])
    if offline:
        args.extend(["--source", "pmlr", "--volumes", *VOLUMES])
    return args


def process_text(data):
    plan = data["plan"]
    lines = ["检索主题", data["topic"], "", "模型建议的英文检索词"]
    lines.extend("•  " + q for q in plan["model_suggestions"])
    for r in data["rounds"]:
        lines += ["", f"第 {r['round']} 轮    ·    累计筛出 {r['relevant']} 篇"]
        for a in r["actions"]:
            lines.append(f"•  {a['query']}  （{len(a['results'])} 条）")
            lines.append("    " + a.get("error", a["reason"]))
        if r["gaps"]:
            lines.append("未覆盖的关键词组：" + "、".join(r["gaps"]))
        lines.append("决定：" + r["decision"])
    lines += data.get("errors", [])
    lines += ["", "词组命中仅供筛选，研究结论请以论文原文为准。"]
    return "\n".join(lines)


def button(parent, label, callback, primary=False):
    return tk.Button(parent, text=label, command=callback, font=(FONT, 10, "bold"),
                     bg=ACCENT if primary else LIGHT, fg=PAPER if primary else ACCENT,
                     activebackground="#b6e1d9", activeforeground=INK, padx=15, pady=7,
                     relief="flat", bd=0, cursor="hand2")


def text_box(parent, size=10):
    box = tk.Text(parent, wrap="word", height=1, width=1, font=(FONT, size), bg=PAPER,
                  fg=INK, relief="flat", padx=16, pady=12, spacing2=3, spacing3=5)
    bar = ttk.Scrollbar(parent, command=box.yview)
    bar.pack(side="right", fill="y")
    box.configure(yscrollcommand=bar.set)
    box.pack(fill="both", expand=True)
    box.tag_configure("title", font=(FONT, 13, "bold"), spacing3=9)
    box.tag_configure("label", foreground=ACCENT, font=(FONT, 10, "bold"), spacing1=6)
    box.tag_configure("meta", foreground=MUTED, font=(FONT, 9), spacing3=9)
    box.configure(state="disabled")
    return box


class Window:
    def __init__(self, root):
        self.root = root
        self.busy = False
        self.mail = queue.Queue()
        self.folder = self.data = None
        root.title("科研文献助手  ·  Research Agent")
        root.configure(bg=BG)
        root.geometry(f"{min(1120, root.winfo_screenwidth()-60)}x{min(800, root.winfo_screenheight()-95)}")
        root.minsize(820, 580)
        root.option_add("*Font", (FONT, 10))
        root.protocol("WM_DELETE_WINDOW", self.close)
        head = tk.Frame(root, bg=BG)
        head.pack(fill="x", padx=24, pady=(15, 10))
        tk.Label(head, text="科研文献助手", bg=BG, fg=INK, font=(FONT, 18, "bold")).pack(side="left")
        tk.Label(head, text="Research Agent    /    本地 Qwen", bg=BG, fg=MUTED).pack(side="left", padx=14)
        button(head, "历史结果", self.history).pack(side="right")
        card = tk.Frame(root, bg=PAPER, padx=18, pady=12)
        card.pack(fill="x", padx=24)
        tk.Label(card, text="输入英文论文题名或研究问题", bg=PAPER, fg=INK,
                 font=(FONT, 11, "bold")).grid(row=0, column=0, sticky="w")
        card.columnconfigure(0, weight=1)
        self.offline = tk.BooleanVar(value=False)
        off = tk.Checkbutton(card, text="仅用本地书目", variable=self.offline, bg=PAPER,
                             activebackground=PAPER, fg=MUTED, cursor="hand2")
        off.grid(row=0, column=1, sticky="e")
        self.entry = tk.Text(card, height=2, width=25, wrap="word", font=(FONT, 11),
                             fg=INK, relief="flat", bg="#f6f9fa", padx=10, pady=8,
                             highlightthickness=1, highlightbackground="#ccdade", highlightcolor=ACCENT)
        self.entry.grid(row=1, column=0, sticky="ew", pady=8, padx=(0, 14))
        self.entry.bind("<Control-Return>", lambda e: self.start() or "break")
        self.go = button(card, "开始检索", self.start, True)
        self.go.grid(row=1, column=1, sticky="nsew", pady=8)
        tools = tk.Frame(card, bg=PAPER)
        tools.grid(row=2, column=0, columnspan=2, sticky="ew")
        reset = button(tools, "填入课程论文", lambda: self.fill(TARGET))
        reset.pack(side="left")
        clear = button(tools, "清空", lambda: self.fill(""))
        clear.pack(side="left", padx=8)
        tk.Label(tools, text="默认联网检索，最多 3 轮。请勿输入隐私信息。", fg=MUTED, bg=PAPER).pack(side="left")
        self.controls = (self.go, self.entry, off, reset, clear)
        self.fill(TARGET)
        self.status = tk.Label(root, anchor="w", fg=ACCENT, bg=BG, font=(FONT, 10, "bold"))
        self.status.pack(fill="x", padx=25, pady=10)
        pane = tk.Frame(root, bg=BG)
        pane.pack(fill="both", expand=True, padx=24, pady=(0, 20))
        pane.columnconfigure(0, weight=5, uniform="pane")
        pane.columnconfigure(1, weight=6, uniform="pane")
        pane.rowconfigure(0, weight=1)
        left = tk.Frame(pane, bg=PAPER)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        right = tk.Frame(pane, bg=PAPER)
        right.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
        nav = tk.Frame(left, bg=PAPER)
        nav.pack(fill="x", padx=12, pady=(10, 0))
        tk.Label(nav, text="相关论文", font=(FONT, 12, "bold"), bg=PAPER, fg=INK).pack(side="left")
        self.open_dir = button(nav, "结果文件夹", lambda: os.startfile(self.folder))
        self.open_dir.pack(side="right")
        self.listing = text_box(left)
        self.listing.configure(cursor="hand2")
        tabs = tk.Frame(right, bg=PAPER)
        tabs.pack(fill="x", padx=12, pady=(10, 0))
        self.detail = button(tabs, "论文详情", lambda: self.select(self.index))
        self.detail.pack(side="left")
        self.steps = button(tabs, "检索过程", self.show_steps)
        self.steps.pack(side="left", padx=6)
        self.visit = button(tabs, "打开论文页", lambda: webbrowser.open(self.url), True)
        self.visit.pack(side="right")
        self.reader = text_box(right)
        self.load(None)
        # 只展示已有课程检索记录，明确区分历史结果和新运行。
        for path in sorted(RUNS.glob("*/trace.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                record = json.loads(path.read_text(encoding="utf8"))
                if record.get("topic") == TARGET and record.get("engine") == "mixed" and record["results"]:
                    self.load(path.parent, past=True)
                    break
            except (KeyError, OSError, ValueError):
                continue

    def fill(self, value):
        self.entry.delete("1.0", "end")
        self.entry.insert("1.0", value)
        self.entry.focus_set()

    def history(self):
        RUNS.mkdir(parents=True, exist_ok=True)
        os.startfile(RUNS)

    def load(self, directory, past=False):
        self.folder = directory
        self.index = 0
        self.data = json.loads((directory / "trace.json").read_text(encoding="utf8")) if directory else None
        results = self.data["results"] if directory else []
        self.open_dir.configure(state="normal" if directory else "disabled")
        self.steps.configure(state="normal" if directory else "disabled")
        self.detail.configure(state="normal" if results else "disabled")
        box = self.listing
        box.configure(state="normal")
        box.delete("1.0", "end")
        for i, p in enumerate(results):
            tag = f"paper{i}"
            box.insert("end", f"{i+1:02}    {p['title']}\n", tag)
            box.insert("end", f"         {p['year'] or '年份待核实'}    ·    {p['source']}\n", (tag, "meta"))
            box.tag_bind(tag, "<Button-1>", lambda e, n=i: self.select(n))
        if not results:
            box.insert("end", "本轮没有匹配的论文，请调整主题。" if directory else "点击「开始检索」查找相关论文。")
        box.configure(state="disabled")
        box.yview_moveto(0)
        if not directory:
            self.visit.configure(state="disabled")
            self.status.configure(text="已填入课程论文。也可以清空题名，输入自己的研究方向。")
            return
        stamp = datetime.fromisoformat(self.data["finished"]).astimezone().strftime("%m-%d %H:%M")
        label = "上次联网检索" if past else "本次检索"
        rounds = self.data["rounds"]
        self.status.configure(text=f"{label}   {stamp}     ·     {len(rounds)} 轮     ·     {len(results)} 篇     ·     "
                                   + ("部分来源异常，详见检索过程" if self.data["errors"] else rounds[-1]["decision"]))
        self.select(0) if results else self.show_steps()

    def select(self, n):
        self.listing.tag_configure(f"paper{self.index}", background=PAPER)
        self.index = n
        self.listing.tag_configure(f"paper{n}", background=LIGHT)
        paper = self.data["results"][n]
        self.url = web_link(paper["proceedings"] or paper["url"] or paper["id"])
        self.visit.configure(state="normal" if self.url else "disabled")
        box = self.reader
        box.configure(state="normal")
        box.delete("1.0", "end")
        box.insert("end", paper["title"] + "\n", "title")
        box.insert("end", (", ".join(paper["authors"]) or "作者待核实") + "\n", "meta")
        box.insert("end", f"{paper['year'] or '—'}    {paper['conference'] or paper['venue'] or paper['source']}\n")
        box.insert("end", "命中的检索词\n", "label")
        box.insert("end", "  /  ".join(paper["queries"]) + "\n")
        box.insert("end", "摘要\n", "label")
        box.insert("end", paper["abstract"] or "索引未提供摘要，请点击「打开论文页」核对原文。")
        box.configure(state="disabled")
        box.yview_moveto(0)

    def show_steps(self):
        self.visit.configure(state="disabled")
        self.reader.configure(state="normal")
        self.reader.delete("1.0", "end")
        self.reader.insert("end", process_text(self.data))
        self.reader.configure(state="disabled")
        self.reader.yview_moveto(0)

    def start(self):
        topic = " ".join(self.entry.get("1.0", "end").split())
        if self.busy:
            return
        if not topic or len(topic) > 500:
            messagebox.showinfo("检查输入", "请填写不超过 500 个字符的英文题名或研究问题。")
            return
        offline = self.offline.get()
        if offline and not all((RUNS / "cache" / f"v{v}.bib").is_file() for v in VOLUMES):
            messagebox.showinfo("缺少本地书目", "请先取消勾选，使用课程论文联网检索一次。")
            return
        self.busy = True
        for c in self.controls:
            c.configure(state="disabled")
        self.go.configure(text="检索中…")
        self.started = time.monotonic()
        out = new_run()
        threading.Thread(target=self.worker, args=(command(topic, offline, out), out), daemon=True).start()
        self.poll()

    def worker(self, args, out):
        # 在独立进程中执行命令行程序，窗口在检索期间仍能滚动和打开历史文章。
        try:
            RUNS.mkdir(parents=True, exist_ok=True)
            proc = subprocess.run(args, cwd=ROOT, stdin=subprocess.DEVNULL,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                                  capture_output=True, encoding="utf8", errors="replace",
                                  env={**os.environ, "TMP": str(RUNS), "TEMP": str(RUNS)})
            error = proc.stderr.strip() or "未取得检索结果，请检查模型、网络连接或使用本地书目。"
        except OSError:
            error = "无法启动独立 Python 环境，请检查安装位置。"
        self.mail.put((out, error))

    def poll(self):
        try:
            out, error = self.mail.get_nowait()
        except queue.Empty:
            elapsed = int(time.monotonic() - self.started)
            self.status.configure(text=f"正在规划并检索文献，已用 {elapsed} 秒。完成后自动显示结果，下方为之前的记录。")
            self.root.after(300, self.poll)
            return
        self.busy = False
        for c in self.controls:
            c.configure(state="normal")
        self.go.configure(text="开始检索")
        if (out / "survey.md").is_file():
            self.load(out)
        else:
            self.status.configure(text="本次检索未完成，下方仍为之前的记录。")
            messagebox.showwarning("本次检索未完成", error[:250])

    def close(self):
        if not self.busy or messagebox.askokcancel("关闭窗口", "当前检索将在后台完成，是否关闭窗口？"):
            self.root.destroy()


def main():
    root = tk.Tk()
    Window(root)
    root.mainloop()


if __name__ == "__main__":
    main()
