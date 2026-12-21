"""Evidence-only team strategy panel. Reads explicit local JSON; never invents matchup data."""
import json
import queue
import threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from .recovered.strategy_analysis import build_strategy_payload
from .recovered.draft_strategy import build_draft_strategy_payload
from .recovered.team_synergy import analyze_team_synergy, phase_curve
from .league_client import LeagueClient, LCUError
from .static_catalog import load_catalog

class StrategyPanel:
    def __init__(self,parent,on_analysis=None):
        self.frame=ttk.Frame(parent,padding=12)
        self.events=queue.Queue()
        self.closed=False
        self.busy=False
        self.after_id=None
        self.payload=None
        self.on_analysis=on_analysis
        self.watch_path=None
        self.watch_mtime=None
        self.watch_after_id=None
        self.lcu_client=None
        self.lcu_busy=False
        self.lcu_after_id=None
        self.lcu_events=queue.Queue()
        self.lcu_connected=False
        self.catalog_path=Path.home()/'.seraphine'/'data_dragon_zh_CN.json'
        self._last_draft_signature=None
        self.status=tk.StringVar(value="导入包含 lane_pairs、team、patch 的分析 JSON。缺失数据会显示“数据不足”，不会根据英雄名字猜测克制或出装。")
        bar=ttk.Frame(self.frame); bar.pack(fill="x",pady=(0,8))
        self.load_button=ttk.Button(bar,text="导入阵容分析数据",command=self.choose)
        self.load_button.pack(side="left")
        self.watch_button=ttk.Button(bar,text="监听阵容文件",command=self.toggle_watch)
        self.watch_button.pack(side="left",padx=8)
        self.lcu_button=ttk.Button(bar,text="连接游戏选人",command=self.toggle_lcu)
        self.lcu_button.pack(side="left",padx=8)
        self.export_button=ttk.Button(bar,text="导出分析",command=self.export,state="disabled")
        self.export_button.pack(side="left",padx=8)
        self.lcu_status=tk.StringVar(value="游戏选人：未连接")
        ttk.Label(self.frame,textvariable=self.lcu_status,style="Muted.TLabel").pack(anchor="w",pady=(0,6))
        self.patch=tk.StringVar(value="数据版本：未指定")
        ttk.Label(self.frame,textvariable=self.patch,style="Muted.TLabel").pack(anchor="w",pady=(0,6))
        self.text=tk.Text(self.frame,wrap="word",height=24,relief="flat",borderwidth=0,
                          background="#1c2a3b",foreground="#e8f0fa",
                          insertbackground="#ffffff",font=("Microsoft YaHei UI",10),
                          padx=12,pady=10)
        self.text.pack(fill="both",expand=True)
        self.text.insert("end","等待导入有来源的数据。\n\n输入格式：\n{\n  \"lane_pairs\": [[ally_stats, enemy_stats]],\n  \"team\": [player_with_powerTiming_and_teamfightTags],\n  \"patch\": \"与装备数据库一致的版本\"\n}\n")
        self.text.configure(state="disabled")
        ttk.Label(self.frame,text="分析规则：双方历史样本至少 5 场才给出倾向判断；阵容强势期、团战标签必须由数据明确提供；装备推荐仅接受版本、来源、更新时间均匹配的受信数据集。",style="Muted.TLabel",wraplength=850).pack(anchor="w",pady=(8,0))
        self.after_id=self.frame.after(120,self.poll)

    def choose(self):
        path=filedialog.askopenfilename(title="选择阵容策略 JSON",filetypes=[("JSON","*.json")])
        if path:
            self._load_path(Path(path))

    def toggle_watch(self):
        if self.watch_path is not None:
            self.watch_path=None
            self.watch_mtime=None
            if self.watch_after_id is not None:
                self.frame.after_cancel(self.watch_after_id)
                self.watch_after_id=None
            self.watch_button.configure(text="监听阵容文件")
            self.status.set("已停止监听阵容文件。")
            return
        path=filedialog.askopenfilename(title="选择持续更新的阵容 JSON 文件",filetypes=[("JSON","*.json")])
        if not path:return
        self.watch_path=Path(path)
        try:self.watch_mtime=self.watch_path.stat().st_mtime_ns
        except OSError:self.watch_mtime=None
        self.watch_button.configure(text="停止监听")
        self.status.set("正在监听："+self.watch_path.name+"（检测到文件更新后自动重新分析）")
        self._load_path(self.watch_path)
        self._watch_tick()

    def _watch_tick(self):
        if self.closed or self.watch_path is None:return
        try:
            current=self.watch_path.stat().st_mtime_ns
            if self.watch_mtime is not None and current!=self.watch_mtime:
                self.watch_mtime=current
                self.status.set("检测到阵容文件更新，正在重新分析…")
                self._load_path(self.watch_path)
            elif self.watch_mtime is None:
                self.watch_mtime=current
        except OSError:
            self.status.set("监听文件暂时不可访问；恢复后将继续检测。")
        self.watch_after_id=self.frame.after(700,self._watch_tick)

    def _load_path(self,path):
        if self.busy:return
        self.busy=True
        self.load_button.configure(state="disabled")
        self.status.set("正在校验输入数据…")
        def worker():
            try:
                doc=json.loads(path.read_text(encoding="utf-8-sig"))
                if not isinstance(doc,dict): raise ValueError("顶层必须是 JSON 对象。")
                lane_pairs=doc.get("lane_pairs",[])
                team=doc.get("team",[])
                if not isinstance(lane_pairs,list) or not isinstance(team,list):
                    raise ValueError("lane_pairs 和 team 必须是数组。")
                if isinstance(doc.get("ally_roster"),list) and isinstance(doc.get("enemy_roster"),list):
                    result=build_draft_strategy_payload(
                        doc["ally_roster"],doc["enemy_roster"],
                        item_dataset=doc.get("item_dataset"),patch=doc.get("patch"),
                        enemy_threat_tags=doc.get("enemy_threat_tags",[]))
                    analysis_team=doc["ally_roster"]
                else:
                    result=build_strategy_payload(
                        lane_pairs=[(x[0],x[1]) for x in lane_pairs if isinstance(x,list) and len(x)==2],
                        team=team,
                        live_item_dataset=doc.get("item_dataset"),
                        expected_patch=doc.get("patch"),
                        enemy_threat_tags=doc.get("enemy_threat_tags",[]))
                    analysis_team=team
                result["opponents"]=doc.get("enemy_roster",[]) if "ally_roster" in doc else [x[1] for x in lane_pairs if isinstance(x,list) and len(x)==2]
                if "ally_roster" not in doc:
                    pairs=[x for x in lane_pairs if isinstance(x,list) and len(x)==2]
                    for row,pair in zip(result["lane_matchups"],pairs):
                        row["lane"]=pair[0].get("position") or pair[0].get("role") or "未知"
                    result["lane_players"]=[x[0] for x in pairs]
                result["team"]=analysis_team
                self.events.put((True,(doc,result)))
            except Exception as exc:self.events.put((False,f"{type(exc).__name__}: {exc}"))
        threading.Thread(target=worker,daemon=True).start()

    def toggle_lcu(self):
        if self.lcu_connected:
            self.lcu_connected=False
            self.lcu_button.configure(text="连接游戏选人")
            self.lcu_status.set("游戏选人：已断开")
            if self.lcu_after_id is not None:
                self.frame.after_cancel(self.lcu_after_id)
                self.lcu_after_id=None
            return
        self.lcu_client=LeagueClient()
        self.lcu_connected=True
        self.lcu_button.configure(text="断开游戏选人")
        self.lcu_status.set("正在连接本机 League Client…")
        self._lcu_tick()

    def _lcu_tick(self):
        if self.closed or not self.lcu_connected:return
        if self.lcu_busy:
            self.lcu_after_id=self.frame.after(1800,self._lcu_tick)
            return
        self.lcu_busy=True
        def worker():
            try:
                data=self.lcu_client.champion_select()
                self.lcu_events.put((True,data))
            except Exception as exc:
                self.lcu_events.put((False,str(exc)))
        threading.Thread(target=worker,daemon=True).start()
        self.lcu_after_id=self.frame.after(1800,self._lcu_tick)

    def _render_lcu(self,data):
        phase=data.get("phase","Unknown")
        if not data.get("active"):
            self.lcu_status.set("游戏阶段："+str(phase)+" · 当前不在英雄选择")
            return
        try:
            catalog=load_catalog(self.catalog_path) or {}
            by_key={str(row.get("key")):row.get("name") for row in catalog.get("champions",{}).values()}
        except Exception:by_key={}
        def describe(team,label):
            lines=[]
            for p in team:
                cid=str(p.get("championId") or 0)
                champ=by_key.get(cid) if cid!="0" else None
                if cid!="0":
                    champ=champ or f"Champion ID {cid}"
                else:
                    intent=str(p.get("championPickIntent") or 0)
                    intended=by_key.get(intent) if intent!="0" else None
                    champ=("意向："+intended) if intended else "尚未选择"
                pos=p.get("position") or "分路未分配"
                local="（你）" if p.get("isLocalPlayer") else ""
                lines.append(f"{pos} · {champ} · {local}")
            return label+"："+"；".join(lines)
        self.lcu_status.set("游戏选人：已连接 · "+describe(data.get("ally_roster",[]),"我方")+" | "+describe(data.get("enemy_roster",[]),"对方"))
        ally=[]; enemy=[]
        for source,target in ((data.get("ally_roster",[]),ally),(data.get("enemy_roster",[]),enemy)):
            for player in source:
                cid=str(player.get("championId") or 0)
                if cid=="0": continue
                target.append({**player,"name":by_key.get(cid) or f"Champion ID {cid}"})
        signature=(tuple((p.get("position"),p.get("championId")) for p in ally),
                   tuple((p.get("position"),p.get("championId")) for p in enemy))
        if signature!=self._last_draft_signature and (ally or enemy):
            self._last_draft_signature=signature
            try:
                result=build_draft_strategy_payload(ally,enemy)
                result["team"]=ally
                result["opponents"]=enemy
                self.payload=result
                self.text.configure(state="normal")
                self.text.delete("1.0","end")
                self.text.insert("end",self.format_result(result))
                self.text.configure(state="disabled")
                self.export_button.configure(state="normal")
                self.status.set("检测到选人变化，已自动更新阵容结构分析。缺少历史样本的对线结论保持“数据不足”。")
                if self.on_analysis:self.on_analysis(result)
            except Exception as exc:
                self.status.set("已读取选人，但阵容分析暂不可用："+str(exc))

    def poll(self):
        if self.closed:return
        try:
            lcu_ok,lcu_value=self.lcu_events.get_nowait()
            self.lcu_busy=False
            if lcu_ok:self._render_lcu(lcu_value)
            else:self.lcu_status.set("游戏选人：未连接 · "+str(lcu_value))
        except queue.Empty:pass
        try:ok,value=self.events.get_nowait()
        except queue.Empty:pass
        else:
            self.busy=False
            self.load_button.configure(state="normal")
            if ok:
                doc,self.payload=value
                self.patch.set("数据版本："+str(doc.get("patch") or "未指定"))
                self.text.configure(state="normal")
                self.text.delete("1.0","end")
                self.text.insert("end",self.format_result(self.payload))
                self.text.configure(state="disabled")
                self.export_button.configure(state="normal")
                self.status.set("分析完成。每项判断均保留样本数和数据状态。")
                if self.on_analysis:
                    try:self.on_analysis(self.payload)
                    except Exception:pass
            else:
                self.status.set("分析失败，未替换现有结果。")
                messagebox.showerror("阵容分析失败",value)
        self.after_id=self.frame.after(120,self.poll)

    @staticmethod
    def format_result(result):
        lines=["【阵容完整性】",result.get("notice","仅分析已提供的数据。"),"", "【分路对比】"]
        for row,plan in zip(result["lane_matchups"],result["lane_plans"]):
            lines.append(f'{row["ally"]} vs {row["enemy"]}：{row["verdict"]}（样本 {row["sample"]["ally"]}/{row["sample"]["enemy"]}，置信度 {row["confidence"]}）')
            lines.extend("  · "+x for x in plan["actions"])
            lines.extend("  注意："+x for x in plan["avoid"])
        timing=result["power_timing"]
        lines += ["","【阵容发力时间】",timing["summary"]]
        lines += [f'  {k}：{v}' for k,v in timing["scores"].items()]
        teamfight=result["teamfight"]
        lines += ["","【团战风格】",teamfight["summary"]]
        synergy=analyze_team_synergy(result.get("team",[]))
        lines += ["","【阵容协同】",synergy["notice"],"数据覆盖："+str(synergy["coverage_percent"])+"%"]
        lines += ["优势："+x for x in synergy["strengths"]]
        lines += ["风险："+x for x in synergy["risks"]]
        curve=phase_curve(result.get("team",[]))
        lines += ["","【阵容发力曲线】","峰值："+curve["peak_phase"]]
        lines += [f'  {phase}：{curve["scores"].get(phase,0)}（覆盖 {curve["coverage"].get(phase,0)} 人）' for phase in curve["phases"]]
        lines += ["","【装备建议】",result["item_recommendations"]["status"]["message"]]
        for item in result["item_recommendations"]["items"]:
            lines.append(f'  {item["item_name"]}：{item["reason"]}')
        if not result["lane_matchups"]:
            lines += ["","没有提供分路对比样本，暂不生成对线优劣结论。"]
        team=result.get("team",[])
        if team:
            lines += ["","【逐人优劣势与应对】"]
            for player in team:
                if not isinstance(player,dict): continue
                name=player.get("name") or player.get("champion") or "未知玩家"
                lane=player.get("position") or player.get("role") or "未知分路"
                lines.append(f"{lane} · {name}")
                strengths=player.get("strengths") or player.get("advantages") or []
                weaknesses=player.get("weaknesses") or player.get("disadvantages") or []
                response=player.get("responsePlan") or player.get("response_plan") or player.get("counterPlan")
                items=player.get("recommendedItems") or player.get("items") or player.get("build")
                if isinstance(strengths,str): strengths=[strengths]
                if isinstance(weaknesses,str): weaknesses=[weaknesses]
                lines.append("  优势："+("；".join(map(str,strengths)) if strengths else "数据不足"))
                lines.append("  劣势："+("；".join(map(str,weaknesses)) if weaknesses else "数据不足"))
                if response: lines.append("  应对："+(str(response) if isinstance(response,str) else json.dumps(response,ensure_ascii=False)))
                if items: lines.append("  装备："+(str(items) if isinstance(items,str) else json.dumps(items,ensure_ascii=False)))
        return "\n".join(lines)

    def export(self):
        if not self.payload:return
        path=filedialog.asksaveasfilename(title="导出策略分析",defaultextension=".json",filetypes=[("JSON","*.json")])
        if path:
            try:Path(path).write_text(json.dumps(self.payload,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
            except OSError as exc:messagebox.showerror("导出失败",str(exc))
            else:self.status.set("已导出策略分析。")

    def close(self):
        self.closed=True
        if self.after_id is not None:self.frame.after_cancel(self.after_id)
        if self.watch_after_id is not None:self.frame.after_cancel(self.watch_after_id)
        self.lcu_connected=False
        if self.lcu_after_id is not None:self.frame.after_cancel(self.lcu_after_id)
