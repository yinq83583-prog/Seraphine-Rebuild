"""R17-inspired five-lane opening dashboard. Missing data is never fabricated."""
import tkinter as tk

BG="#f3f3f3"; WHITE="#ffffff"; INK="#202020"; MUTED="#7d8790"
LANES=[("TOP","上路"),("JUNGLE","打野"),("MIDDLE","中路"),("BOTTOM","下路"),("UTILITY","辅助")]
ALIASES={"中单":"MIDDLE","上单":"TOP","ADC":"BOTTOM","TOP":"TOP","上路":"TOP","JUNGLE":"JUNGLE","打野":"JUNGLE","MIDDLE":"MIDDLE","MID":"MIDDLE","中路":"MIDDLE","BOTTOM":"BOTTOM","BOT":"BOTTOM","下路":"BOTTOM","UTILITY":"UTILITY","SUPPORT":"UTILITY","SUP":"UTILITY","辅助":"UTILITY"}
def lane_key(p):
    v=str(p.get("lane") or p.get("position") or p.get("positionName") or p.get("role") or "").strip()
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

from .recovered.draft_strategy import build_draft_strategy_payload

def verdict_label(value):
    v=str(value or "").lower()
    if "不足" in v: return "待定"
    if any(t in v for t in ("对方数据占优","劣势","落后","disadvantage","lose","敌方优势")): return "劣势"
    if any(t in v for t in ("我方数据占优","优势","领先","advantage","win")): return "优势"
    return "均势" if any(t in v for t in ("接近","均势","even")) else "待定"

def number(v):
    try: return float(v)
    except (TypeError,ValueError): return -1

class R17Dashboard:
    def __init__(self,parent,on_import,on_analyze,on_detail,on_page):
        self.frame=f=tk.Frame(parent,bg=BG)
        self.on_page=on_page
        self.on_detail=on_detail
        self.side=tk.StringVar(value="ally")
        self.data={}
        self.teams={}
        self.history=False
        f.columnconfigure(1,weight=1)
        f.rowconfigure(1,weight=1)
        left=tk.Frame(f,bg=WHITE,width=238,highlightbackground="#ddd",highlightthickness=1)
        left.grid(row=0,column=0,rowspan=2,sticky="ns",padx=(0,8))
        left.grid_propagate(False)
        left.columnconfigure(0,weight=1)
        self.players=[]
        for i in range(5):
            left.rowconfigure(i,weight=1,uniform="player")
            c=tk.Canvas(left,width=1,height=1,bg="#eee",highlightbackground="#ddd",highlightthickness=1)
            c.grid(row=i,column=0,sticky="nsew",padx=8,pady=4)
            self.players.append(c)
        self.toggle=tk.Frame(left,bg=WHITE)
        self.toggle.grid(row=5,column=0,sticky="ew",padx=8,pady=10)
        self.buttons=[]
        for val,label in (("ally","Ally"),("enemy","Enemy")):
            b=tk.Radiobutton(self.toggle,text=label,variable=self.side,value=val,command=self.draw,indicatoron=False,
                selectcolor="#00a3ad",bg=WHITE,relief="flat",pady=5)
            b.pack(side="left",fill="x",expand=True)
            self.buttons.append(b)
        head=tk.Frame(f,bg=WHITE,highlightbackground="#ddd",highlightthickness=1)
        head.grid(row=0,column=1,sticky="ew",pady=(0,8))
        head.columnconfigure(1,weight=1)
        self.title=tk.Label(head,bg=WHITE,fg=INK,font=("Microsoft YaHei UI",10,"bold"))
        self.title.grid(row=0,column=0,padx=10,pady=7)
        self.bar=tk.Canvas(head,width=1,height=9,highlightthickness=0,bg="#ddd")
        self.bar.grid(row=0,column=1,sticky="ew")
        self.conf=tk.Label(head,bg=WHITE,fg=MUTED)
        self.conf.grid(row=0,column=2,padx=8)
        tk.Button(head,text="详情",command=self.detail,relief="flat",padx=10).grid(row=0,column=3,padx=8)
        self.tiers=tk.Label(head,bg=WHITE,fg="#375e80")
        self.tiers.grid(row=1,column=0,sticky="w",padx=8,pady=(0,6))
        chips=tk.Frame(head,bg=WHITE)
        chips.grid(row=1,column=1,columnspan=3,sticky="e",padx=6,pady=(0,6))
        self.chips=[]
        self.cols=[]
        grid=tk.Frame(f,bg=WHITE)
        grid.grid(row=1,column=1,sticky="nsew")
        grid.rowconfigure(0,weight=1)
        for i,(key,label) in enumerate(LANES):
            chip=tk.Label(chips,padx=6,pady=2,font=("Microsoft YaHei UI",9))
            chip.pack(side="left",padx=3)
            chip.bind("<Button-1>",lambda e,k=key:self.detail(k))
            self.chips.append(chip)
            grid.columnconfigure(i,weight=1,uniform="lane")
            c=tk.Canvas(grid,width=1,height=1,highlightbackground="#ddd",highlightthickness=1,cursor="hand2")
            c.grid(row=0,column=i,sticky="nsew")
            self.cols.append(c)
        foot=tk.Frame(f,bg=BG)
        foot.grid(row=2,column=0,columnspan=2,sticky="ew",pady=(5,0))
        for label,fn in (("导入结果",on_import),("计算本地对局",on_analyze),("导入历史",lambda:on_page(5))):
            tk.Button(foot,text=label,command=fn,relief="flat",bg=WHITE,padx=8).pack(side="right",padx=2)
        self.source=tk.Label(foot,bg=BG,fg=MUTED,anchor="w",text="导入历史比赛查看十场战绩，或从阵容策略连接游戏选人。")
        self.source.pack(fill="x",expand=True)
        self.cols[-1].bind("<Configure>",lambda e:self.draw())
        self.draw()

    def detail(self,key=None):
        if self.history:
            p=self.by.get(key or "TOP",{})
            self.select_history(p.get("puuid"))
        elif self.data.get("origin")=="阵容策略": self.on_page(7)
        elif self.data: self.on_detail()
        else: self.on_page(5)

    def set_document(self,doc):
        self.data=doc
        self.history=doc.get("is_review",False)
        self.teams=doc["teams"]
        self.side.set("ally")
        self.rows={lane_key(r):r for r in doc["presentation"]["full"].get("lanes",[]) if isinstance(r,dict)}
        self.source.configure(text=doc["origin"]+"  ·  点击分路查看详情    "+doc.get("timing",""))
        self.draw()
        if self.history or doc["origin"]=="阵容策略":
            self.notify(doc["origin"]+"已同步到总览与迷你窗。")
        self.sync_overlay()

    def sync_overlay(self):
        labels=dict(LANES)
        rows=[dict(r,lane=labels.get(k,k or "未知")) for k,r in self.rows.items()]
        self.send_overlay(self.title.cget("text")+"  "+self.tiers.cget("text"),
                          {"lane_matchups":rows,"lane_plans":self.data.get("plans",[]),
                           "power_timing":self.data.get("power_timing",{})},
                          self.data["origin"]+" · "+("蓝方视角，非实时" if self.history else "以导入或选人信息为准"))

    def strategy(self,payload):
        self.set_document({"origin":"阵容策略","teams":{"ally":payload.get("lane_players") or payload.get("team",[]),"enemy":payload.get("opponents",[])},
            "presentation":{"full":{"lanes":payload.get("lane_matchups",[])}},"plans":payload.get("lane_plans",[]),
            "power_timing":payload.get("power_timing",{}),"timing":payload.get("power_timing",{}).get("summary","")})

    def review(self,result):
        teams={"ally":[],"enemy":[]}
        for p in result["players"]:
            h=p["history"]
            teams["ally" if p["team_id"]==100 else "enemy"].append(dict(p,name=p["riot_id"] or p["champion"],
                kda=h["kda_average"],games=h["sample_count"],win_rate=h["win_rate"],cs=h["cs_per_min_average"],
                series=h["recent_trend"].get("recent_series",[])))
        payload=build_draft_strategy_payload(teams["ally"],teams["enemy"])
        self.set_document({"origin":"历史复盘","is_review":True,"teams":teams,"presentation":{"full":{"lanes":payload["lane_matchups"]}},
            "plans":payload["lane_plans"],"timing":"蓝方视角 · "+str(result["anchor"]["patch"])})

    def draw(self):
        side=self.side.get()
        ps=[p for p in self.teams.get(side,[]) if isinstance(p,dict)]
        self.by={lane_key(p):p for p in ps}
        other={lane_key(p):p for p in self.teams.get("enemy" if side=="ally" else "ally",[]) if isinstance(p,dict)}
        ps.sort(key=lambda p:number(p.get("kda")),reverse=True)
        for i,b in enumerate(self.buttons):
            b.configure(text=(("蓝方","红方") if self.history else ("Ally","Enemy"))[i],fg=WHITE if (side=="ally")==(i==0) else INK)
        for i,c in enumerate(self.players):
            c.delete("all")
            w,h=c.winfo_width(),c.winfo_height()
            p=ps[i] if i<len(ps) else {}
            k=lane_key(p) or LANES[i][0]
            c.bind("<Button-1>",lambda e,key=k:self.detail(key))
            y=h/2
            c.create_oval(10,y-27,64,y+27,outline="#ccc",width=5)
            c.create_arc(10,y-27,64,y+27,start=210,extent=54,style="arc",outline="#00a3ad",width=5)
            c.create_text(37,y,text=str(p.get("champion") or dict(LANES).get(k,"—"))[:3],fill="#456")
            for j,(txt,color) in enumerate([(p.get("name") or "等待数据",INK),("KDA "+fmt(p.get("kda")),"#a64d00"),
                    (fmt(p.get("tier"))+"  "+fmt(p.get("score")),"#396487"),(p.get("rank") or ("样本 "+fmt(p.get("games"))+" 场"),"#555")]):
                c.create_text((w+65)/2,y+(j-1.5)*min(20,h/4.5),text=str(txt)[:15],fill=color,font=("Microsoft YaHei UI",9,"bold" if j==0 else "normal"))
        rows=getattr(self,"rows",{})
        a=self.data.get("analysis",{})
        rate=a.get("allyWinRate",a.get("winProbability"))
        self.title.configure(text="对局分析    "+("蓝方" if self.history else "我方")+"胜率  "+pct(rate))
        self.conf.configure(text="置信度 "+fmt(a.get("confidence")))
        self.bar.delete("all")
        if 0<=number(rate)<=100:
            value=number(rate)
            width=self.bar.winfo_width()
            self.bar.create_rectangle(0,0,width,10,fill="#cb4944",outline="")
            self.bar.create_rectangle(0,0,width*(value if value<=1 else value/100),10,fill="#3775ab",outline="")
        self.tiers.configure(text="   ".join(t+" "+":".join(str(sum(t in str(p.get("tier")) for p in self.teams.get(s,[]) if isinstance(p,dict))) for s in ("ally","enemy")) for t in ("上等马","中等马","下等马")) if any(p.get("tier") for p in ps) else "分路判断以"+("蓝方" if self.history else "我方")+"为准")
        for i,(key,name) in enumerate(LANES):
            row=rows.get(key,{})
            v=verdict_label(row.get("verdict"))
            bg,fg={"优势":("#e2f2e7","#278547"),"劣势":("#fae8e7","#b94444")}.get(v,("#edf0f3","#66717c"))
            self.chips[i].configure(text=name[0]+" "+v,bg=bg,fg=fg)
            c=self.cols[i]
            c.delete("all")
            c.configure(bg="#f3f3f3" if i%2 else WHITE)
            c.bind("<Button-1>",lambda e,k=key:self.detail(k))
            w,h=c.winfo_width(),c.winfo_height()
            p=self.by.get(key,{})
            q=other.get(key,{})
            c.create_text(w/2,22,text=str(p.get("name") or name)[:12],font=("Microsoft YaHei UI",10,"bold"))
            series=p.get("series") or []
            if series:
                step=(h-48)/10
                for j,m in enumerate(reversed(series[-10:])):
                    top=45+j*step
                    win=m.get("win")
                    fill,line=("#deefd9","#65bd56") if win is True else ("#f7dbd8","#e56a64") if win is False else ("#eee","#bbb")
                    c.create_rectangle(8,top,w-8,top+step-5,fill=fill,outline=line)
                    c.create_text(26,top+step/2-2,text="胜" if win is True else "负" if win is False else "—",fill=INK)
                    c.create_text(45,top+step/2-2,anchor="w",text="KDA "+fmt(m.get("kda"))+"\n补刀/分 "+fmt(m.get("cs_per_min")),font=("Microsoft YaHei UI",9))
            else:
                for j,r in enumerate((p,q)):
                    y=48+j*108
                    c.create_rectangle(6,y,w-6,y+99,fill=("#eef5fa","#faf1f0")[j],outline="#ddd")
                    wr=r.get("win_rate",r.get("winRate"))
                    rate_text=fmt(wr)+"%" if self.history and wr is not None else pct(wr)
                    lines=[("本方" if not j else "对位")+" · "+str(r.get("champion") or r.get("name") or name)[:8],
                           "KDA "+fmt(r.get("kda"))+"  胜率 "+rate_text,"补刀/分 "+fmt(r.get("cs",r.get("cs_per_min"))),"样本 "+fmt(r.get("games"))+" 场"]
                    c.create_text(12,y+50,text="\n".join(lines),anchor="w",font=("Microsoft YaHei UI",9))
                plans=self.data.get("plans",[])
                idx=list(rows).index(key) if key in rows else -1
                plan=plans[idx] if 0<=idx<len(plans) else {}
                c.create_text(w/2,280,text=row.get("verdict","暂无分路数据"),fill=fg)
                c.create_text(12,308,anchor="nw",width=max(5,w-24),text="\n".join(plan.get("actions",[])[:2]+plan.get("avoid",[])[:1]) or "导入同版本历史比赛后可查看最近十场。",fill=MUTED)
