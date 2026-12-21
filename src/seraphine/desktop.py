"""Independent, offline Seraphine analysis desktop. No bundled original assets."""
from __future__ import annotations
import argparse
import json
import queue
import threading
from pathlib import Path
from .offline_runtime import analyze_roster, export_json, import_analysis, read_json

def main(argv=None):
    parser = argparse.ArgumentParser(description="Seraphine 离线分析工作台")
    parser.add_argument("--import-result", type=Path)
    parser.add_argument("--roster", type=Path)
    parser.add_argument("--r17", type=Path)
    parser.add_argument("--export", type=Path)
    args = parser.parse_args(argv)
    if args.import_result or args.roster:
        if bool(args.import_result) == bool(args.roster) or (args.roster and not args.r17):
            parser.error("请选择一种输入；--roster 需要 --r17。")
        doc = import_analysis(read_json(args.import_result)) if args.import_result else analyze_roster(read_json(args.roster), args.r17)
        if args.export:
            export_json(doc, args.export)
        else:
            print(json.dumps(doc, ensure_ascii=False, allow_nan=False))
        return 0
    launch()
    return 0

def launch():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    root = tk.Tk()
    root.title("Seraphine · 离线分析工作台 R51")
    root.geometry("1180x720")
    root.minsize(940, 570)
    bg, panel, fg, muted, accent = "#101926", "#1c2a3b", "#e8f0fa", "#a5b6ca", "#79cad8"
    root.configure(bg=bg)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TFrame", background=bg)
    style.configure("TLabel", background=bg, foreground=fg, font=("Microsoft YaHei UI", 10))
    style.configure("Title.TLabel", font=("Microsoft YaHei UI", 19, "bold"))
    style.configure("Muted.TLabel", foreground=muted)
    style.configure("TButton", padding=(12,8))
    style.configure("Treeview", background=panel, fieldbackground=panel, foreground=fg,
                    rowheight=35, borderwidth=0, font=("Microsoft YaHei UI", 10))
    style.configure("Treeview.Heading", background="#25394f", foreground=fg, relief="flat",
                    font=("Microsoft YaHei UI", 10, "bold"))
    style.map("Treeview", background=[("selected", "#365c70")], foreground=[("selected", "#ffffff")])
    shell = ttk.Frame(root, padding=22)
    shell.pack(fill="both", expand=True)
    ttk.Label(shell, text="对局分析", style="Title.TLabel").pack(anchor="w")
    ttk.Label(shell, text="离线工作台  ·  原始分析结果与玩家数据", style="Muted.TLabel").pack(anchor="w", pady=(3,18))
    toolbar = ttk.Frame(shell)
    toolbar.pack(fill="x")
    state = {"doc": None, "busy": False}
    events = queue.Queue()
    status = tk.StringVar(value="未导入数据。请选择分析结果，或使用 R17 原始引擎分析本地对局。")
    source = tk.StringVar(value="数据来源：无")
    note = tk.StringVar(value="实时连接、当前版本推荐及原版教练建议尚未启用。")
    trees = {}
    columns = ("name","champion","position","rank","tier","kda","score","win_rate","confidence")
    headings = ("玩家","英雄","位置","段位","分档","KDA","综合分","胜率（原值）","置信度")
    widths = (140,100,70,85,80,65,80,100,80)
    def cell(value):
        if value is None or value == "":
            return "—"
        return str(value)
    def render(doc):
        state["doc"] = doc
        source.set("数据来源：" + doc["origin"])
        for side, tree in trees.items():
            tree.delete(*tree.get_children())
            for p in doc["teams"][side]:
                tree.insert("", "end", values=[cell(p.get(c)) for c in columns])
        lane.delete(*lane.get_children())
        for row in doc["presentation"]["full"].get("lanes", []):
            lane.insert("", "end", values=[cell(row.get("positionName", row.get("position"))),
                                           cell(row.get("allyName")),cell(row.get("enemyName")),
                                           cell(row.get("verdict")),cell(row.get("diff"))])
        note.set(doc["availability"]["note"])
        status.set("已加载双方 10 名玩家。缺失数据用 — 标记。")
        export_button.configure(state="normal")
    def run_async(job):
        if state["busy"]:
            return
        state["busy"] = True
        for button in (import_button, analyze_button, export_button):
            button.configure(state="disabled")
        status.set("正在读取并验证数据…")
        def run():
            try:
                events.put((True,job()))
            except Exception as exc:
                events.put((False, f"{type(exc).__name__}: {exc}"))
        threading.Thread(target=run, daemon=True).start()
    def poll():
        try:
            ok, value = events.get_nowait()
        except queue.Empty:
            pass
        else:
            state["busy"] = False
            import_button.configure(state="normal")
            analyze_button.configure(state="normal")
            export_button.configure(state="normal" if state["doc"] else "disabled")
            if ok:
                render(value)
            else:
                status.set("加载失败；保留上次成功结果。")
                messagebox.showerror("无法加载", value)
        root.after(120,poll)
    def select_result():
        path = filedialog.askopenfilename(title="选择分析结果 JSON",filetypes=[("JSON","*.json")])
        if path:
            run_async(lambda: import_analysis(read_json(Path(path))))
    def select_roster():
        path = filedialog.askopenfilename(title="选择双方对局 JSON",filetypes=[("JSON","*.json")])
        if not path:
            return
        archive = filedialog.askopenfilename(title="选择已验证的 R17 原始 ZIP",filetypes=[("ZIP","*.zip")])
        if archive and messagebox.askyesno("运行原始分析模块","仅执行经 R50 SHA-256 核验的 R17 分析模块。\n不运行整个原程序，也不连接游戏客户端。继续？"):
            run_async(lambda: analyze_roster(read_json(Path(path)),Path(archive)))
    def save():
        if not state["doc"]:
            return
        path = filedialog.asksaveasfilename(title="导出新结果（不覆盖现有文件）",defaultextension=".json",initialfile="Seraphine_match.json",filetypes=[("JSON","*.json")])
        if path:
            try:
                export_json(state["doc"],Path(path))
                status.set("已导出分析结果。")
            except Exception as exc:
                messagebox.showerror("无法导出", str(exc))
    import_button = ttk.Button(toolbar,text="导入分析结果",command=select_result)
    analyze_button = ttk.Button(toolbar,text="计算本地对局",command=select_roster)
    export_button = ttk.Button(toolbar,text="导出 JSON",command=save,state="disabled")
    import_button.pack(side="left")
    analyze_button.pack(side="left",padx=8)
    export_button.pack(side="right")
    ttk.Label(shell,textvariable=source,style="Muted.TLabel").pack(anchor="w",pady=(15,4))
    tab = ttk.Notebook(shell)
    tab.pack(fill="both",expand=True,pady=(4,10))
    for side,title in (("ally","我方队伍"),("enemy","对方队伍")):
        frame=ttk.Frame(tab,padding=8)
        tab.add(frame,text=title)
        tree=ttk.Treeview(frame,columns=columns,show="headings",height=7)
        for c,h,w in zip(columns,headings,widths):
            tree.heading(c,text=h)
            tree.column(c,width=w,minwidth=50,stretch=True,anchor="w")
        tree.pack(fill="both",expand=True)
        trees[side]=tree
    lanes_frame=ttk.Frame(tab,padding=8)
    tab.add(lanes_frame,text="分路结果")
    lane=ttk.Treeview(lanes_frame,columns=("position","ally","enemy","verdict","diff"),show="headings")
    for c,h in zip(("position","ally","enemy","verdict","diff"),("分路","我方","对方","判断","分差")):
        lane.heading(c,text=h)
        lane.column(c,width=150)
    lane.pack(fill="both",expand=True)
    ttk.Label(shell,textvariable=note,style="Muted.TLabel",wraplength=870).pack(anchor="w")
    ttk.Label(shell,textvariable=status,wraplength=870).pack(anchor="w",pady=(7,0))
    root.after(120,poll)
    root.mainloop()

if __name__ == "__main__":
    raise SystemExit(main())
