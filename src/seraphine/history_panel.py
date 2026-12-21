"""Compact offline post-match review tab; no network access or background polling."""
import queue
import threading
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
from .offline_runtime import read_json
from .history_review import review_match

class HistoryPanel:
    def __init__(self, parent):
        self.frame=ttk.Frame(parent,padding=12)
        self.events=queue.Queue()
        self.busy=False
        self.closed=False
        self.after_id=None
        self.anchor_path=None
        self.history_path=None
        self.status=__import__("tkinter").StringVar(value="导入本局 Match-V5 JSON 和历史 Match-V5 JSON，按 PUUID、版本和队列进行赛后复盘。")
        bar=ttk.Frame(self.frame); bar.pack(fill="x",pady=(0,8))
        self.import_button=ttk.Button(bar,text="导入本局比赛",command=self.choose_anchor)
        self.history_button=ttk.Button(bar,text="导入历史比赛",command=self.choose_history)
        self.run_button=ttk.Button(bar,text="开始复盘",command=self.run,state="disabled")
        self.import_button.pack(side="left",padx=(0,6))
        self.history_button.pack(side="left",padx=(0,6))
        self.run_button.pack(side="left")
        self.meta=__import__("tkinter").StringVar(value="版本 —   队列 —   可用历史比赛 —")
        self.detail=__import__("tkinter").StringVar(value="选择一名玩家，查看同分路历史对局和常用装备样本。")
        ttk.Label(self.frame,textvariable=self.meta,style="Muted.TLabel").pack(anchor="w",pady=(0,6))
        cols=("side","name","champion","position","kda","history_kda","win_rate","cs_min","samples","kda_rank","win_rank","cs_rank")
        labels=("阵营","玩家 Riot ID","本局英雄","位置","本局 KDA","历史平均 KDA","历史胜率","历史补刀/分钟","样本场数","KDA排名","胜率排名","补刀排名")
        widths=(62,150,100,70,75,95,80,100,75,75,75,75)
        self.tree=ttk.Treeview(self.frame,columns=cols,show="headings",height=12)
        for c,label,width in zip(cols,labels,widths):
            self.tree.heading(c,text=label)
            self.tree.column(c,width=width,minwidth=55,anchor="w" if c in ("name","champion","position","side") else "center")
        ys=ttk.Scrollbar(self.frame,orient="vertical",command=self.tree.yview)
        xs=ttk.Scrollbar(self.frame,orient="horizontal",command=self.tree.xview)
        self.tree.configure(yscrollcommand=ys.set,xscrollcommand=xs.set)
        self.tree.pack(side="top",fill="both",expand=True)
        xs.pack(fill="x")
        ys.place(relx=1.0,rely=0.16,relheight=0.72,anchor="ne")
        self.tree.bind("<<TreeviewSelect>>",self.show_player_detail)
        ttk.Label(self.frame,textvariable=self.detail,style="Muted.TLabel",wraplength=850,justify="left").pack(anchor="w",pady=(6,0))
        ttk.Label(self.frame,textvariable=self.status,style="Muted.TLabel",wraplength=850).pack(anchor="w",pady=(8,0))
        ttk.Label(self.frame,text="只统计与本局 major.minor 版本及 queueId 相同的历史比赛；精确 PUUID 匹配，不按昵称猜测。样本不足会如实显示，不生成虚构胜率或克制结论。",style="Muted.TLabel",wraplength=850).pack(anchor="w",pady=(4,0))
        self.after_id=self.frame.after(120,self.poll)

    def choose_anchor(self):
        path=filedialog.askopenfilename(title="选择本局 Riot Match-V5 JSON",filetypes=[("JSON","*.json")])
        if path:
            self.anchor_path=Path(path)
            self.status.set("本局数据："+self.anchor_path.name)
            self._buttons()

    def choose_history(self):
        path=filedialog.askopenfilename(title="选择历史 Match-V5 JSON（单场、数组或 matches 数组）",filetypes=[("JSON","*.json")])
        if path:
            self.history_path=Path(path)
            self.status.set("历史数据："+self.history_path.name)
            self._buttons()

    def _buttons(self):
        self.run_button.configure(state="normal" if self.anchor_path and self.history_path and not self.busy else "disabled")

    def run(self):
        if self.busy or not self.anchor_path or not self.history_path:
            return
        self.busy=True
        self._buttons()
        self.status.set("正在离线读取、校验并匹配 PUUID…")
        anchor_path,history_path=self.anchor_path,self.history_path
        def worker():
            try:
                result=review_match(read_json(anchor_path),read_json(history_path))
                self.events.put((True,result))
            except Exception as exc:
                self.events.put((False,f"{type(exc).__name__}: {exc}"))
        threading.Thread(target=worker,daemon=True).start()

    @staticmethod
    def cell(value):
        return "—" if value is None or value=="" else str(value)

    def poll(self):
        if self.closed:
            return
        try:
            ok,value=self.events.get_nowait()
        except queue.Empty:
            pass
        else:
            self.busy=False
            self._buttons()
            if not ok:
                self.status.set("复盘失败；未替换现有结果。")
                messagebox.showerror("无法完成复盘",value)
            else:
                self.render(value)
        self.after_id=self.frame.after(120,self.poll)

    def render(self,result):
        self.tree.delete(*self.tree.get_children())
        self.players_by_id={p["puuid"]:p for p in result["players"]}
        self.detail.set("选择一名玩家，查看同分路历史对局和常用装备样本。")
        players=result["players"]
        def sort_key(p):
            kda=p["current"]["kda"]
            return (p["team_id"] if p["team_id"] is not None else 999,
                    -(kda if kda is not None else -1),
                    p["current"]["deaths"] if p["current"]["deaths"] is not None else 999)
        for p in sorted(players,key=sort_key):
            side={100:"蓝方",200:"红方"}.get(p["team_id"],"—")
            name=(p["riot_id"] or p["puuid"][:12]) + (("#"+p["tag_line"]) if p["tag_line"] else "")
            h=p["history"]
            ranks=h.get("relative_ranks",{})
            def rank_text(metric):
                value=ranks.get(metric)
                return f'{value["rank"]}/{value["out_of"]}' if value else "—"
            values=(side,name,p["champion"],p["position"],self.cell(p["current"]["kda"]),
                    self.cell(h["kda_average"]),self.cell(h["win_rate"]) if h["win_rate"] is None else f'{h["win_rate"]:.1f}%',
                    self.cell(h["cs_per_min_average"]),h["sample_count"],
                    rank_text("kda_average"),rank_text("win_rate"),rank_text("cs_per_min_average"))
            self.tree.insert("","end",iid=p["puuid"],values=values)
        a=result["anchor"]
        self.meta.set(f"版本 {a['game_version']}   队列 {a['queue_id']}   同版本/队列历史比赛 {result['eligible_history_match_count']}")
        self.status.set(f"复盘完成：{len(players)} 名玩家；每名玩家仅统计精确 PUUID 匹配到的历史场次。")

    def show_player_detail(self,event=None):
        selected=self.tree.selection()
        if not selected:
            return
        player=self.players_by_id.get(selected[0])
        if not player:
            return
        history=player["history"]
        matchups=history.get("same_lane_matchups",[])
        items=history.get("same_champion_item_samples",[])
        parts=[]
        for m in matchups[:4]:
            if m["win_rate"] is None:
                parts.append(f'{m["enemy_champion"]}：{m["games"]} 场（胜负数据缺失）')
            else:
                reliability="样本可参考" if m["reliability"]=="usable" else "样本不足，仅供观察"
                parts.append(f'{m["enemy_champion"]}：{m["win_rate"]:.1f}%（{m["games"]} 场，{reliability}）')
        matchup_text="；".join(parts) or "暂无可验证的同分路对手样本"
        item_text="、".join(f'ID {i["item_id"]}（{i["appearances"]} 次）' for i in items[:5]) or "暂无同英雄装备样本"
        profile=history.get("performance_profile",{})
        strengths="、".join(profile.get("strengths",[])) or "暂无可确认优势"
        weaknesses="、".join(profile.get("weaknesses",[])) or "暂无可确认弱项"
        plans="；".join(profile.get("response_plan",[])) or "继续积累同版本样本"
        confidence="样本达到分析门槛" if profile.get("confidence")=="sample_based" else "样本不足"
        trend=history.get("recent_trend",{})
        if trend.get("confidence")=="comparative":
            before=trend["previous_five"]; recent=trend["recent_five"]; delta=trend["change"]
            trend_text=(f'最近5场 KDA {self.cell(recent.get("kda"))}（变化 {self.cell(delta.get("kda"))}），'
                        f'胜率 {self.cell(recent.get("win_rate"))}%（变化 {self.cell(delta.get("win_rate"))} 个百分点），'
                        f'补刀/分钟 {self.cell(recent.get("cs_per_min"))}（变化 {self.cell(delta.get("cs_per_min"))}）。')
        else:
            trend_text=trend.get("notice","近期趋势样本不足。")
        self.detail.set(
            f'【个人表现】{confidence}（{history.get("sample_count",0)} 场）\n'
            f'优势：{strengths}\n弱项：{weaknesses}\n应对建议：{plans}\n'
            f'【近期状态】{trend_text}\n'
            f'【历史分路】{matchup_text}\n'
            f'【同英雄装备样本】{item_text}。装备 ID 仅为历史记录，不是当前版本出装推荐。'
        )
    def close(self):
        self.closed=True
        if self.after_id is not None:
            self.frame.after_cancel(self.after_id)
