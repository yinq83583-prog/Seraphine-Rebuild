"""User-controlled Riot static catalog refresh and searchable champion/item list."""
import queue
import threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
from .static_catalog import CatalogError, fetch_catalog, load_catalog, save_catalog

class StaticCatalogPanel:
    def __init__(self,parent):
        self.frame=ttk.Frame(parent,padding=12)
        self.events=queue.Queue()
        self.busy=False
        self.closed=False
        self.after_id=None
        self.catalog_path=Path.home()/".seraphine"/"data_dragon_zh_CN.json"
        self.catalog=None
        self.status=tk.StringVar(value="尚未读取本地数据库。点击“更新 Riot 数据”可获取官方英雄与装备名称、说明和图标文件名。")
        bar=ttk.Frame(self.frame); bar.pack(fill="x",pady=(0,8))
        self.refresh_button=ttk.Button(bar,text="更新 Riot 数据",command=self.refresh)
        self.refresh_button.pack(side="left")
        self.search=tk.StringVar()
        ttk.Entry(bar,textvariable=self.search,width=32).pack(side="left",padx=8)
        ttk.Button(bar,text="搜索",command=self.render).pack(side="left")
        self.patch=tk.StringVar(value="Data Dragon 版本：—")
        ttk.Label(self.frame,textvariable=self.patch,style="Muted.TLabel").pack(anchor="w",pady=(0,6))
        cols=("type","id","name","description")
        self.tree=ttk.Treeview(self.frame,columns=cols,show="headings",height=16)
        for col,label,width in zip(cols,("类型","ID","名称","说明"),(75,100,170,600)):
            self.tree.heading(col,text=label); self.tree.column(col,width=width,minwidth=60,stretch=True)
        ys=ttk.Scrollbar(self.frame,orient="vertical",command=self.tree.yview)
        self.tree.configure(yscrollcommand=ys.set)
        self.tree.pack(side="left",fill="both",expand=True); ys.pack(side="right",fill="y")
        ttk.Label(self.frame,text="数据来源 Riot Games Data Dragon（zh_CN）。此处只提供官方静态名称、说明、价格和图标文件名，不代表胜率、克制关系或推荐出装。更新需要联网，并且由用户点击触发。",style="Muted.TLabel",wraplength=850).pack(side="bottom",anchor="w",pady=(8,0))
        self._load_local()
        self.after_id=self.frame.after(120,self.poll)

    def _load_local(self):
        try:
            self.catalog=load_catalog(self.catalog_path)
            if self.catalog:
                self.patch.set("Data Dragon 版本："+self.catalog.get("patch","—")+" · 本地缓存")
                self.render()
        except CatalogError as exc:
            self.status.set(str(exc))

    def refresh(self):
        if self.busy: return
        self.busy=True
        self.refresh_button.configure(state="disabled")
        self.status.set("正在从 Riot Data Dragon 获取版本、简体中文英雄和装备数据…")
        def worker():
            try:
                catalog=fetch_catalog()
                save_catalog(catalog,self.catalog_path)
                self.events.put((True,catalog))
            except Exception as exc:
                self.events.put((False,f"{type(exc).__name__}: {exc}"))
        threading.Thread(target=worker,daemon=True).start()

    def poll(self):
        if self.closed: return
        try: ok,value=self.events.get_nowait()
        except queue.Empty: pass
        else:
            self.busy=False
            self.refresh_button.configure(state="normal")
            if ok:
                self.catalog=value
                self.patch.set("Data Dragon 版本："+value["patch"]+" · 简体中文 · 本地已缓存")
                self.status.set(f'更新完成：{len(value["champions"])} 名英雄，{len(value["items"])} 件装备。')
                self.render()
            else:
                self.status.set("更新失败；保留上一次成功的本地数据库。")
                messagebox.showerror("Riot 数据更新失败",value)
        self.after_id=self.frame.after(120,self.poll)

    def render(self):
        self.tree.delete(*self.tree.get_children())
        if not self.catalog: return
        query=self.search.get().strip().casefold()
        rows=[]
        for key,row in self.catalog.get("champions",{}).items():
            text=" ".join(str(row.get(k,"")) for k in ("id","name","title","key"))
            if not query or query in text.casefold():
                rows.append(("英雄",key,row.get("name",""),row.get("title","")))
        for key,row in self.catalog.get("items",{}).items():
            text=" ".join(str(row.get(k,"")) for k in ("id","name","description","plaintext"))
            if not query or query in text.casefold():
                rows.append(("装备",key,row.get("name",""),row.get("plaintext") or row.get("description","")))
        rows.sort(key=lambda x:(x[0],x[2],x[1]))
        for row in rows[:1000]: self.tree.insert("","end",values=row)
        self.status.set(f"显示 {min(len(rows),1000)} / {len(rows)} 条记录。")

    def close(self):
        self.closed=True
        if self.after_id is not None:
            self.frame.after_cancel(self.after_id)
