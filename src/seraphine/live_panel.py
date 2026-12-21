"""Tkinter live scoreboard panel. All Tk work stays on the GUI thread."""
from pathlib import Path
from .live_client import LiveClient, LivePoller


class LivePanel:
    def __init__(self, parent):
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox

        self.frame = ttk.Frame(parent, padding=12)
        self.poller = LivePoller()
        self._closed = False
        self._enabled = False
        self._certificate = None
        self._after = None
        self._messagebox = messagebox
        self._filedialog = filedialog

        self.connection = tk.StringVar(value="未连接 · 仅在明确点击连接后访问本机")
        self.info = tk.StringVar(value="对局时间 —   地图 —   模式 —")
        self.cert_label = tk.StringVar(value="默认：系统证书验证")
        self.compat = tk.BooleanVar(value=False)

        actions = ttk.Frame(self.frame)
        actions.pack(fill="x", pady=(0, 8))
        self.start_button = ttk.Button(actions, text="连接本机", command=self.start)
        self.stop_button = ttk.Button(actions, text="停止刷新", command=self.stop, state="disabled")
        self.cert_button = ttk.Button(actions, text="选择 Riot 根证书", command=self.choose_certificate)
        self.compat_button = ttk.Checkbutton(actions, text="本机自签证书兼容模式", variable=self.compat)
        for btn in (self.start_button, self.stop_button, self.cert_button, self.compat_button):
            btn.pack(side="left", padx=(0, 6))
        ttk.Label(self.frame, textvariable=self.cert_label, style="Muted.TLabel").pack(anchor="w")
        ttk.Label(self.frame, textvariable=self.connection, wraplength=840).pack(anchor="w", pady=(8, 5))
        ttk.Label(self.frame, textvariable=self.info).pack(anchor="w", pady=(0, 8))

        table = ttk.Frame(self.frame)
        table.pack(fill="both", expand=True)
        columns = ("side","team","name","champion","position","level","kills","deaths","assists","creep_score","ward_score")
        headings = ("阵营","队伍","玩家","英雄","位置","等级","击杀","死亡","助攻","补刀","视野分")
        widths = (70,70,175,100,75,55,55,55,55,65,70)
        self.columns = columns
        self.tree = ttk.Treeview(table, columns=columns, show="headings", height=10)
        for key, heading, width in zip(columns, headings, widths):
            self.tree.heading(key, text=heading)
            self.tree.column(key, width=width, minwidth=45, anchor="w" if key in ("name","champion","position","side","team") else "center")
        yscroll = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        xscroll = ttk.Scrollbar(table, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
        self.tree.grid(row=0,column=0,sticky="nsew")
        yscroll.grid(row=0,column=1,sticky="ns")
        xscroll.grid(row=1,column=0,sticky="ew")
        table.columnconfigure(0, weight=1)
        table.rowconfigure(0, weight=1)
        self.tree.tag_configure("active", background="#365c70", foreground="#ffffff")
        ttk.Label(self.frame, text="本局实时战绩与离线历史分析分开显示；缺失项为 —。未启用实时策略、装备推荐或历史段位。",
                  style="Muted.TLabel", wraplength=840).pack(anchor="w", pady=(8,0))
        self._after = self.frame.after(150, self._tick)

    def choose_certificate(self):
        path = self._filedialog.askopenfilename(title="选择从 Riot 官方文档取得的根证书",
                                               filetypes=[("PEM/CRT","*.pem *.crt"),("所有文件","*.*")])
        if path:
            self._certificate = Path(path)
            self.compat.set(False)
            self.cert_label.set("证书：" + self._certificate.name)

    def start(self):
        if self._enabled:
            return
        if self.poller.running():
            self.connection.set("正在结束上一次连接，请稍后重试")
            return
        compatibility = self.compat.get()
        if compatibility:
            if not self._messagebox.askyesno("本机证书兼容模式",
                    "此模式不验证本机服务的证书身份，只允许 127.0.0.1:2999 的固定只读接口；"
                    "不会发送账号、密码或 API 密钥。若本机存在伪造服务，数据可能不可信。\n"
                    "是否继续？"):
                return
        try:
            client = LiveClient(cafile=None if compatibility else self._certificate,
                                allow_unverified_loopback=compatibility)
            if not self.poller.start(client):
                return
        except (OSError, ValueError) as exc:
            self._messagebox.showerror("无法连接", str(exc))
            return
        self._enabled = True
        self._set_buttons()
        self._clear()
        self.connection.set("正在访问本机比赛接口…")
        if compatibility:
            self.cert_label.set("当前连接：本机兼容模式（证书身份未验证）")
        elif self._certificate:
            self.cert_label.set("当前连接：验证证书 " + self._certificate.name)
        else:
            self.cert_label.set("当前连接：系统证书验证")

    def _set_buttons(self):
        self.start_button.configure(state="disabled" if self._enabled else "normal")
        self.stop_button.configure(state="normal" if self._enabled else "disabled")
        for button in (self.cert_button, self.compat_button):
            button.configure(state="disabled" if self._enabled else "normal")

    def _clear(self):
        self.tree.delete(*self.tree.get_children())
        self.info.set("对局时间 —   地图 —   模式 —")

    @staticmethod
    def _cell(value):
        return "—" if value is None or value == "" else str(value)

    def _render(self, snapshot):
        seconds = int(snapshot["game_time"])
        self.info.set(f"对局时间 {seconds//60:02d}:{seconds%60:02d}   "
                      f"地图 {self._cell(snapshot['map_name'])}   模式 {self._cell(snapshot['game_mode'])}")
        position = self.tree.yview()
        selected = self.tree.selection()
        selected_values = [tuple(self.tree.item(i, "values")[:3]) for i in selected]
        self.tree.delete(*self.tree.get_children())
        for row in snapshot["players"]:
            side = row["side"]
            if side is None:
                side = row["team"]
            elif side == "其他队伍" and row["team"] in ("ORDER","CHAOS") and snapshot["active_team"] in ("ORDER","CHAOS"):
                side = "对方"
            values = [self._cell(side if key == "side" else row.get(key)) for key in self.columns]
            item = self.tree.insert("", "end", values=values, tags=("active",) if row["is_active_player"] else ())
            if tuple(values[:3]) in selected_values:
                self.tree.selection_add(item)
        if position:
            self.tree.yview_moveto(position[0])
        ts = snapshot["observed_at"][11:19]
        self.connection.set(f"已连接 · {len(snapshot['players'])} 名玩家 · 更新时间 {ts} UTC · 自动刷新")

    def _tick(self):
        if self._closed:
            return
        update = self.poller.take_latest() if self._enabled else None
        if update:
            state, value = update
            if state == "connected":
                self._render(value)
            elif state == "waiting":
                self._clear()  # never imply stale data is live
                self.connection.set(f"等待本机比赛 · {value['message']} · {value['retry_seconds']:.0f} 秒后重试")
        self._after = self.frame.after(150, self._tick)

    def stop(self):
        self.poller.stop()
        self._enabled = False
        self._clear()
        self._set_buttons()
        self.connection.set("已停止连接 · 实时数据已清空")

    def close(self):
        self._closed = True
        self.poller.stop()
        if self._after is not None:
            self.frame.after_cancel(self._after)
