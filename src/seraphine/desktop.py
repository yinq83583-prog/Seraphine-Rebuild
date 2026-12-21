"""Independent Seraphine analysis desktop with local live scoreboard. No bundled original assets."""
from __future__ import annotations
import argparse
import json
import queue
import threading
from pathlib import Path
from .offline_runtime import analyze_roster, export_json, import_analysis, read_json
from .live_client import normalize_snapshot
from .live_panel import LivePanel
from .history_panel import HistoryPanel
from .static_catalog_panel import StaticCatalogPanel
from .strategy_panel import StrategyPanel
from .r17_dashboard import R17Dashboard
from .recovered.team_synergy import analyze_team_synergy, phase_curve

def main(argv=None):
    parser = argparse.ArgumentParser(description="Seraphine 对局分析工作台")
    parser.add_argument("--import-result", type=Path)
    parser.add_argument("--roster", type=Path)
    parser.add_argument("--r17", type=Path)
    parser.add_argument("--export", type=Path)
    parser.add_argument("--live-fixture", type=Path, help="解析明确标注的本地测试数据（无网络）")
    parser.add_argument("--gui-smoke", action="store_true", help="启动界面并自动退出的构建测试")
    args = parser.parse_args(argv)
    if args.gui_smoke:
        if args.import_result or args.roster or args.r17 or args.live_fixture or not args.export:
            parser.error("--gui-smoke 需要独立使用并指定 --export")
        launch(smoke_output=args.export)
        return 0
    if args.live_fixture:
        if args.import_result or args.roster or args.r17 or not args.export:
            parser.error("--live-fixture 需要独立使用并指定 --export")
        fixture = read_json(args.live_fixture)
        doc = normalize_snapshot(fixture["players"], fixture["stats"], fixture["active_name"])
        doc["source"] = "synthetic/offline fixture (not live)"
        export_json(doc, args.export)
        return 0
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

def launch(smoke_output=None):
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    root = tk.Tk()
    root.title("Seraphine · 对局分析工作台 R68")
    root.geometry("1440x900")
    root.minsize(1120, 700)
    bg, panel, fg, muted, accent = "#f3f3f3", "#ffffff", "#202020", "#7d8790", "#00a3ad"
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
    style.configure("Treeview.Heading", background="#eeeeee", foreground=fg, relief="flat",
                    font=("Microsoft YaHei UI", 10, "bold"))
    style.map("Treeview", background=[("selected", "#dceaf4")], foreground=[("selected", "#202020")])
    rail=tk.Frame(root,bg="#090909",width=60)
    rail.pack(side="left",fill="y")
    shell = ttk.Frame(root, padding=10)
    shell.pack(fill="both", expand=True)
    opening_info = tk.StringVar(value="开局分析摘要：导入阵容数据后，这里同步显示分路结论、阵容协同与发力阶段。")
    live_panel_ref = {"panel": None}
    def update_opening_info(payload):
        dashboard.strategy(payload)
        lanes = payload.get("lane_matchups", [])
        lane_text = "；".join(f"{x.get('lane', '分路')} {x.get('ally', '我方')} vs {x.get('enemy', '对手')}：{x.get('verdict', '数据不足')}" for x in lanes[:5]) or "分路数据不足"
        team = payload.get("team", [])
        synergy = analyze_team_synergy(team)
        curve = phase_curve(team)
        plans = payload.get("lane_plans", [])
        plan_text = "；".join(
            f"{lanes[i].get('lane','分路')}：{plans[i].get('posture','数据不足')}"
            for i in range(min(5, len(lanes), len(plans)))
        )
        opening_info.set(f"开局分析摘要：{lane_text}。分路打法：{plan_text or '样本不足，先稳健运营'}。阵容协同覆盖 {synergy['coverage_percent']}%；发力峰值：{curve['peak_phase']}。详细证据和应对方案见“阵容策略分析”。")

    toolbar = ttk.Frame(shell)

    state = {"doc": None, "busy": False}
    events = queue.Queue()
    status = tk.StringVar(value="未导入数据。请选择分析结果，或使用 R17 原始引擎分析本地对局。")
    source = tk.StringVar(value="数据来源：无")
    note = tk.StringVar(value="离线分析：当前版本推荐及原版教练建议尚未启用。")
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
        dashboard.set_document(doc)
        tab.select(0)
        for side, tree in trees.items():
            tree.delete(*tree.get_children())
            for p in doc["teams"][side]:
                tree.insert("", "end", values=[cell(p.get(c)) for c in columns])
        lane.delete(*lane.get_children())
        for row in doc["presentation"]["full"].get("lanes", []):
            lane.insert("", "end", values=[cell(row.get("positionName", row.get("position"))),
                                           cell(row.get("allyName")),cell(row.get("enemyName")),
                                           cell(row.get("verdict")),cell(row.get("diff"))])
        note.set("离线分析：" + doc["availability"]["note"])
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
    style.layout("Side.TNotebook.Tab", [])
    tab = ttk.Notebook(shell,style="Side.TNotebook")
    tab.pack(fill="both",expand=True,pady=(4,10))
    dashboard = R17Dashboard(tab, on_import=select_result, on_analyze=select_roster,
                             on_detail=lambda: tab.select(lanes_frame),
                             on_page=lambda idx: tab.select(idx) if idx < len(tab.tabs()) else None)
    tab.add(dashboard.frame, text="对局总览")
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
    tab.add(lanes_frame,text="离线分路结果")
    lane=ttk.Treeview(lanes_frame,columns=("position","ally","enemy","verdict","diff"),show="headings")
    for c,h in zip(("position","ally","enemy","verdict","diff"),("分路","我方","对方","判断","分差")):
        lane.heading(c,text=h)
        lane.column(c,width=150)
    lane.pack(fill="both",expand=True)
    live = LivePanel(tab)
    live_panel_ref["panel"] = live
    tab.add(live.frame, text="实时战绩")
    history = HistoryPanel(tab)
    tab.add(history.frame, text="赛后复盘")
    catalog = StaticCatalogPanel(tab)
    tab.add(catalog.frame, text="英雄与装备库")
    strategy = StrategyPanel(tab, on_analysis=update_opening_info)
    tab.add(strategy.frame, text="阵容策略分析")
    def select_history(uid):
        tab.select(history.frame)
        if uid and history.tree.exists(uid):
            history.tree.selection_set(uid)
            history.tree.see(uid)
            root.after_idle(history.show_player_detail)
    dashboard.select_history=select_history
    history.on_result=dashboard.review
    dashboard.send_overlay=live.set_opening
    dashboard.notify=status.set
    tk.Button(rail,text="迷你窗",command=live.toggle_overlay,bg="#090909",fg="#eee",relief="flat").pack(side="bottom",pady=5)
    tk.Label(rail,text="S",font=("Segoe UI",19,"bold"),fg="#a28afa",bg="#090909").pack(pady=12)
    nav=[]
    for index,title in enumerate(("总览","我方","敌方","分路","实时","复盘","图鉴","策略")):
        b=tk.Button(rail,text=title,command=lambda i=index:tab.select(i),font=("Microsoft YaHei UI",10),
            bg="#090909",fg="#ddd",activebackground="#333",activeforeground="white",relief="flat",bd=0,padx=13,pady=12)
        b.pack(fill="x")
        nav.append(b)
    tk.Button(rail,text="导出",command=save,bg="#090909",fg="#ddd",relief="flat").pack(side="bottom",pady=15)
    def changed(event=None):
        selected=tab.index("current")
        for i,b in enumerate(nav):
            b.configure(bg="#123e41" if selected==i else "#090909",fg="#51d4dc" if selected==i else "#ddd")
        if selected in (1,2,3):
            toolbar.pack(before=tab,fill="x")
        else:
            toolbar.pack_forget()
    tab.bind("<<NotebookTabChanged>>",changed)
    changed()
    ttk.Label(shell,textvariable=status,style="Muted.TLabel",wraplength=980).pack(anchor="w")
    root.after(120,poll)
    def close():
        live.close()
        history.close()
        catalog.close()
        strategy.close()
        root.destroy()
    root.protocol("WM_DELETE_WINDOW", close)
    if smoke_output is not None:
        def complete_smoke():
            root.update_idletasks()
            assert dashboard.cols[0].winfo_width()>85
            for i in range(8):
                tab.select(i)
                root.update_idletasks()
                assert tab.index("current")==i
            tab.select(0)
            demo=[{"position":pos,"team_id":side,"riot_id":pos,"puuid":str(side)+pos,"champion":"Test",
                    "history":{"kda_average":2,"sample_count":10,"win_rate":50,"cs_per_min_average":6,
                               "recent_trend":{"recent_series":[{"kda":i,"win":i%2==0,"cs_per_min":6} for i in range(10)]}}}
                  for side in (100,200) for pos in ("TOP","JUNGLE","MIDDLE","BOTTOM","UTILITY")]
            dashboard.review({"anchor":{"patch":"test"},"players":demo})
            live.toggle_overlay()
            root.update_idletasks()
            assert live._overlay.winfo_exists() and "蓝方" in live._heading.get()
            assert all(len(c.find_all())>=31 for c in dashboard.cols)
            live.toggle_overlay()
            dashboard.buttons[1].invoke()
            dashboard.buttons[0].invoke()
            root.update_idletasks()
            export_json({"gui_smoke": True, "tabs": len(tab.tabs()),
                         "live_connected": False, "window": root.title()}, smoke_output)
            close()
        root.after(700, complete_smoke)
    root.mainloop()

if __name__ == "__main__":
    raise SystemExit(main())
