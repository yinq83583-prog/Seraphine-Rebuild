"""R17-inspired five-lane opening dashboard. Missing data is never fabricated."""
import tkinter as tk

BG="#f3f3f3"; WHITE="#ffffff"; INK="#202020"; MUTED="#7d8790"
LANES=[("TOP","上路"),("JUNGLE","打野"),("MIDDLE","中路"),("BOTTOM","下路"),("UTILITY","辅助")]
ALIASES={"TOP":"TOP","上路":"TOP","JUNGLE":"JUNGLE","打野":"JUNGLE","MIDDLE":"MIDDLE","MID":"MIDDLE","中路":"MIDDLE","BOTTOM":"BOTTOM","BOT":"BOTTOM","下路":"BOTTOM","UTILITY":"UTILITY","SUPPORT":"UTILITY","SUP":"UTILITY","辅助":"UTILITY"}
def lane_key(p):
    v=str(p.get("position") or p.get("positionName") or p.get("role") or "").strip()
    return ALIASES.get(v.upper(),ALIASES.get(v,""))
def fmt(v):
    if v in (None,""): return "—"
    return f"{v:.1f}" if isinstance(v,float) else str(v)
def pct(v):
    try:
        n=float(v)
        if 0<=n<=1:n*=100
        return f"{n:.0f}%"
    except (TypeError,ValueError): return "—" if v in (None,"") else str(v)

class R17Dashboard:
    def __init__(self,parent,on_import,on_analyze,on_detail,on_page):
        self.frame=tk.Frame(parent,bg=BG); self.doc=None
        self.on_import=on_import; self.on_analyze=on_analyze; self.on_detail=on_detail; self.on_page=on_page
        self.frame.grid_rowconfigure(0,weight=1); self.frame.grid_columnconfigure(1,weight=1)
        rail=tk.Frame(self.frame,bg="#090909",width=52); rail.grid(row=0,column=0,sticky="ns"); rail.grid_propagate(False)
        tk.Label(rail,text="✦",bg="#090909",fg="#8c75ff",font=("Segoe UI Symbol",19)).pack(pady=(16,24))
        for glyph,label,idx in [("⌂","总览",0),("♙","实时战绩",4),("⌕","赛后复盘",5),("⚔","阵容策略",7)]:
            tk.Button(rail,text=glyph,command=lambda i=idx:self.on_page(i),bg="#090909",fg="#ccc",activebackground="#252525",relief="flat",bd=0,font=("Segoe UI Symbol",16),width=3).pack(pady=7)
        body=tk.Frame(self.frame,bg=BG); body.grid(row=0,column=1,sticky="nsew",padx=(0,10),pady=10)
        body.grid_rowconfigure(0,weight=1); body.grid_columnconfigure(1,weight=1)
        left=tk.Frame(body,bg=WHITE,width=240,highlightbackground="#ddd",highlightthickness=1); left.grid(row=0,column=0,sticky="ns",padx=(0,8)); left.grid_propagate(False)
        tk.Label(left,text="玩家列表 · KDA 排序",bg=WHITE,fg=INK,font=("Microsoft YaHei UI",11,"bold")).pack(anchor="w",padx=12,pady=10)
        self.players=tk.Frame(left,bg=WHITE); self.players.pack(fill="both",expand=True,padx=8)
        self.side=tk.StringVar(value="ally")
        toggle=tk.Frame(left,bg=WHITE); toggle.pack(fill="x",padx=8,pady=8)
        for val,label in [("ally","Ally"),("enemy","Enemy")]:
            tk.Radiobutton(toggle,text=label,variable=self.side,value=val,command=self.render_players,indicatoron=0,bg=WHITE,selectcolor="#00a3ad",fg=INK,relief="flat",padx=16,pady=6).pack(side="left",expand=True,fill="x",padx=2)
        content=tk.Frame(body,bg=BG); content.grid(row=0,column=1,sticky="nsew"); content.grid_columnconfigure(0,weight=1); content.grid_rowconfigure(1,weight=1)
        head=tk.Frame(content,bg=WHITE,highlightbackground="#ddd",highlightthickness=1); head.grid(row=0,column=0,sticky="ew",pady=(0,8)); head.grid_columnconfigure(1,weight=1)
        labelbox=tk.Frame(head,bg=WHITE); labelbox.grid(row=0,column=0,padx=14,pady=10)
        tk.Label(labelbox,text="对局分析",bg=WHITE,fg=INK,font=("Microsoft YaHei UI",11,"bold")).pack(anchor="w")
        self.win=tk.Label(labelbox,text="我方分路优势 —",bg=WHITE,fg=INK); self.win.pack(anchor="w",pady=(3,0))
        mid=tk.Frame(head,bg=WHITE); mid.grid(row=0,column=1,sticky="ew",padx=8,pady=10)
        self.bar=tk.Canvas(mid,height=12,bg="#c94f4b",highlightthickness=0); self.bar.pack(fill="x",pady=(4,8))
        self.chips=tk.Frame(mid,bg=WHITE); self.chips.pack(fill="x")
        right=tk.Frame(head,bg=WHITE); right.grid(row=0,column=2,padx=12,pady=10)
        self.conf=tk.Label(right,text="置信度 —",bg=WHITE,fg=MUTED); self.conf.pack(side="left",padx=(0,8))
        tk.Button(right,text="详情",command=self.on_detail,bg="#f2f2f2",fg=INK,relief="flat",padx=12,pady=5).pack(side="left")
        grid=tk.Frame(content,bg=WHITE,highlightbackground="#ddd",highlightthickness=1); grid.grid(row=1,column=0,sticky="nsew")
        for i in range(5): grid.grid_columnconfigure(i,weight=1,uniform="lane")
        self.lane_frames=[]
        for i,(_,name) in enumerate(LANES):
            col=tk.Frame(grid,bg=WHITE,highlightbackground="#e1e1e1",highlightthickness=1); col.grid(row=0,column=i,sticky="nsew")
            tk.Label(col,text=name,bg="#f1f1f1",fg=INK,font=("Microsoft YaHei UI",11,"bold"),pady=12).pack(fill="x")
            inner=tk.Frame(col,bg=WHITE); inner.pack(fill="both",expand=True,padx=5,pady=7); self.lane_frames.append(inner)
        footer=tk.Frame(body,bg=BG); footer.grid(row=1,column=1,sticky="ew",pady=(8,0))
        self.source=tk.Label(footer,text="等待载入分析数据",bg=BG,fg=MUTED,anchor="w"); self.source.pack(side="left",fill="x",expand=True)
        tk.Button(footer,text="导入结果",command=self.on_import,bg="#00a3ad",fg=WHITE,relief="flat",padx=12,pady=6).pack(side="right",padx=(5,0))
        tk.Button(footer,text="计算本地对局",command=self.on_analyze,bg=WHITE,fg=INK,relief="flat",padx=12,pady=6).pack(side="right")

    def set_document(self,doc):
        self.doc=doc; self.side.set("ally"); self.render_summary(); self.render_players(); self.render_lanes()
        self.source.configure(text=f"数据来源：{doc.get('origin','未知')}  ·  R17 原版布局 / R68 分析")

    def render_summary(self):
        for w in self.chips.winfo_children():w.destroy()
        lanes=self.doc.get("presentation",{}).get("full",{}).get("lanes",[])
        by={lane_key(x):x for x in lanes if isinstance(x,dict)}
        win=sum(any(t in str(x.get("verdict","")).lower() for t in ("优势","领先","advantage","win")) for x in lanes)
        total=len(lanes); self.win.configure(text=f"我方分路优势 {win}/{total}" if total else "我方分路优势 —")
        def draw():
            w=max(self.bar.winfo_width(),260); self.bar.delete("all"); self.bar.create_rectangle(0,0,w,12,fill="#c94f4b",outline="")
            if total:self.bar.create_rectangle(0,0,w*win/total,12,fill="#3976b5",outline="")
        self.bar.after(80,draw)
        for key,name in LANES:
            verdict=str(by.get(key,{}).get("verdict") or "数据不足")
            pos=any(t in verdict.lower() for t in ("优势","领先","advantage","win"))
            neg=any(t in verdict.lower() for t in ("劣势","落后","disadvantage","lose"))
            bg="#e3f2e7" if pos else "#f7e5e5" if neg else "#edf0f3"; fg="#287d43" if pos else "#b23d3d" if neg else "#66717c"
            tk.Label(self.chips,text=f"{name} {verdict}",bg=bg,fg=fg,font=("Microsoft YaHei UI",9),padx=7,pady=4).pack(side="left",padx=(0,4))
        self.conf.configure(text="样本置信度以详情为准")

    def render_players(self):
        for w in self.players.winfo_children():w.destroy()
        if not self.doc:return
        ps=list(self.doc.get("teams",{}).get(self.side.get(),[]))
        ps.sort(key=lambda p:(-(float(p.get("kda") or 0)),-(float(p.get("score") or 0))))
        for i,p in enumerate(ps[:5]):
            card=tk.Frame(self.players,bg="#f1f1f1",highlightbackground="#ddd",highlightthickness=1); card.pack(fill="x",pady=3)
            name=p.get("name") or p.get("summonerName") or f"玩家 {i+1}"
            champ=p.get("champion") or p.get("championName") or "英雄未知"
            tk.Label(card,text=str(name),bg="#f1f1f1",fg=INK,font=("Microsoft YaHei UI",10,"bold")).pack(anchor="e",padx=8,pady=(6,0))
            tk.Label(card,text=f"{champ}   KDA {fmt(p.get('kda'))}",bg="#f1f1f1",fg="#555",font=("Microsoft YaHei UI",9)).pack(anchor="e",padx=8)
            tk.Label(card,text=f"{p.get('rank') or '段位未知'}   {p.get('tier') or '—'}",bg="#f1f1f1",fg="#555",font=("Microsoft YaHei UI",9)).pack(anchor="e",padx=8,pady=(0,6))

    def render_lanes(self):
        for f in self.lane_frames:
            for w in f.winfo_children():w.destroy()
        lanes=self.doc.get("presentation",{}).get("full",{}).get("lanes",[])
        by={lane_key(x):x for x in lanes if isinstance(x,dict)}
        teams=self.doc.get("teams",{})
        ally={lane_key(x):x for x in teams.get("ally",[]) if isinstance(x,dict)}
        enemy={lane_key(x):x for x in teams.get("enemy",[]) if isinstance(x,dict)}
        plans=self.doc.get("lane_plans",[])
        planmap={str(x.get("lane","")).upper():x for x in plans if isinstance(x,dict)}
        for i,(key,name) in enumerate(LANES):
            frame=self.lane_frames[i]; row=by.get(key,{})
            for side,person,border,bg in [("我方",ally.get(key,{}),"#48b85b","#e1f1df"),("敌方",enemy.get(key,{}),"#e65c59","#f7dfdf")]:
                card=tk.Frame(frame,bg=bg,highlightbackground=border,highlightthickness=1); card.pack(fill="x",pady=4)
                champ=person.get("champion") or person.get("championName") or "英雄未知"
                pname=person.get("name") or person.get("summonerName") or "玩家数据不足"
                tk.Label(card,text=f"{side} · {champ}",bg=bg,fg=INK,font=("Microsoft YaHei UI",9,"bold"),anchor="w").pack(fill="x",padx=5,pady=(5,0))
                tk.Label(card,text=pname,bg=bg,fg="#555",font=("Microsoft YaHei UI",8),anchor="w").pack(fill="x",padx=5)
                tk.Label(card,text=f"KDA {fmt(person.get('kda'))}  胜率 {pct(person.get('win_rate'))}",bg=bg,fg=INK,font=("Microsoft YaHei UI",8),anchor="w").pack(fill="x",padx=5)
                tk.Label(card,text=f"样本 {fmt(person.get('games'))} 场",bg=bg,fg=MUTED,font=("Microsoft YaHei UI",8),anchor="w").pack(fill="x",padx=5,pady=(0,4))
            tk.Label(frame,text="判断："+str(row.get("verdict") or "数据不足"),bg=WHITE,fg=INK,font=("Microsoft YaHei UI",9,"bold"),wraplength=145,justify="left").pack(fill="x",pady=(6,2))
            if row.get("diff") not in (None,""):tk.Label(frame,text="分差 "+fmt(row["diff"]),bg=WHITE,fg=MUTED,font=("Microsoft YaHei UI",8)).pack(anchor="w")
