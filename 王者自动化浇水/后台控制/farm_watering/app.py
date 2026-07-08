from __future__ import annotations

import json
import os
import queue
import shutil
import tempfile
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, simpledialog, ttk

from .actions import load_actions
from .adb import AdbClient, play_adb_route
from .recorder import play_route, record_route, watch_emergency_stop
from .routes import RouteLibrary
from .schedule import SCHEDULES, WateringTask
from .windows import get_foreground_window, get_window_title


APP_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = APP_DIR / "data"
ROUTE_FILE = DATA_DIR / "route.json"
ROUTES_DIR = DATA_DIR / "routes"
RECORDING_FILE = DATA_DIR / ".recording.json"
TASK_FILE = DATA_DIR / "task.json"
CONFIG_FILE = DATA_DIR / "config.json"


def atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name, dir=path.parent, text=True)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(payload, file, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


class WateringApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("王者农场自动浇水")
        self.root.geometry("760x600")
        self.root.minsize(700, 550)
        self.routes = RouteLibrary(ROUTES_DIR)
        self._migrate_old_route()
        self.task: WateringTask | None = self._load_task()
        self.stop_event = threading.Event()
        self.shutdown_event = threading.Event()
        self.busy = False
        self.messages: queue.Queue[tuple[str, object]] = queue.Queue()
        self.expired_reported: set[int] = set()
        config = self._load_config()

        configured_title = config.get("window_title", "王者荣耀")
        if configured_title == "腾讯手游助手":
            configured_title = "王者荣耀"
        self.title_var = tk.StringVar(value=configured_title)
        configured_serial = config.get("adb_serial", "127.0.0.1:5555")
        if configured_serial == "emulator-5554":
            configured_serial = "127.0.0.1:5555"
        self.adb_serial_var = tk.StringVar(value=configured_serial)
        self.joystick_var = tk.StringVar(value=config.get("joystick", "250,820"))
        self.radius_var = tk.IntVar(value=int(config.get("joystick_radius", 120)))
        self.route_var = tk.StringVar(value=config.get("selected_route", ""))
        self.crop_var = tk.IntVar(value=1)
        self.status_var = tk.StringVar(value="就绪")
        self.next_var = tk.StringVar(value="暂无任务")
        self._build_ui()
        self._start_emergency_listener()
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self.root.after(300, self._tick)
        self._log("程序已启动。录制完整流程时按 F10 结束；任何时候按 F12 紧急停止。")

    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=14)
        outer.pack(fill="both", expand=True)

        settings = ttk.LabelFrame(outer, text="模拟器与作物", padding=10)
        settings.pack(fill="x")
        ttk.Label(settings, text="游戏窗口标题包含：").grid(row=0, column=0, sticky="w")
        ttk.Entry(settings, textvariable=self.title_var, width=28).grid(row=0, column=1, columnspan=3, sticky="ew", padx=8)
        ttk.Button(settings, text="3秒后检测当前窗口", command=self.detect_game_window).grid(row=0, column=4, sticky="e")
        ttk.Label(settings, text="作物周期：").grid(row=1, column=0, sticky="w", pady=(10, 0))
        for index, hours in enumerate(SCHEDULES):
            ttk.Radiobutton(settings, text=f"{hours} 小时", variable=self.crop_var, value=hours).grid(
                row=1, column=index + 1, sticky="w", pady=(10, 0))
        settings.columnconfigure(4, weight=1)
        ttk.Label(settings, text="ADB设备：").grid(row=2, column=0, sticky="w", pady=(10, 0))
        ttk.Entry(settings, textvariable=self.adb_serial_var, width=20).grid(row=2, column=1, sticky="ew", padx=8, pady=(10, 0))
        ttk.Label(settings, text="摇杆中心 x,y：").grid(row=2, column=2, sticky="e", pady=(10, 0))
        ttk.Entry(settings, textvariable=self.joystick_var, width=12).grid(row=2, column=3, sticky="w", padx=6, pady=(10, 0))
        ttk.Button(settings, text="测试ADB连接", command=self.test_adb).grid(row=2, column=4, sticky="e", pady=(10, 0))
        ttk.Label(settings, text="摇杆半径：").grid(row=3, column=0, sticky="w", pady=(8, 0))
        ttk.Spinbox(settings, from_=20, to=500, textvariable=self.radius_var, width=8).grid(row=3, column=1, sticky="w", padx=8, pady=(8, 0))

        route = ttk.LabelFrame(outer, text="完整操作路线", padding=10)
        route.pack(fill="x", pady=10)
        ttk.Label(route, text="当前路线：").grid(row=0, column=0, sticky="w")
        self.route_combo = ttk.Combobox(route, textvariable=self.route_var, state="readonly", width=25)
        self.route_combo.grid(row=0, column=1, sticky="ew", padx=(6, 8))
        self.route_combo.bind("<<ComboboxSelected>>", lambda _: self._on_route_selected())
        ttk.Button(route, text="开始录制（F10结束）", command=self.start_recording).grid(row=0, column=2, padx=3)
        ttk.Button(route, text="测试", command=self.test_route).grid(row=0, column=3, padx=3)
        ttk.Button(route, text="重命名", command=self.rename_route).grid(row=0, column=4, padx=3)
        ttk.Button(route, text="删除", command=self.delete_route).grid(row=0, column=5, padx=3)
        self.route_label = ttk.Label(route, text=self._route_text())
        self.route_label.grid(row=1, column=0, columnspan=6, sticky="w", pady=(8, 0))
        route.columnconfigure(1, weight=1)
        self._refresh_routes()

        task = ttk.LabelFrame(outer, text="定时任务", padding=10)
        task.pack(fill="x")
        ttk.Button(task, text="播种完成，开始计时", command=self.start_task).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(task, text="暂停/继续", command=self.toggle_pause).grid(row=0, column=1, padx=4)
        ttk.Button(task, text="立即执行", command=lambda: self.execute_route(None)).grid(row=0, column=2, padx=4)
        ttk.Button(task, text="取消任务", command=self.cancel_task).grid(row=0, column=3, padx=4)
        ttk.Button(task, text="紧急停止 F12", command=self.emergency_stop).grid(row=0, column=4, padx=4)
        ttk.Label(task, textvariable=self.next_var, font=("Microsoft YaHei UI", 11)).grid(
            row=1, column=0, columnspan=5, sticky="w", pady=(12, 0))
        ttk.Label(task, textvariable=self.status_var).grid(row=2, column=0, columnspan=5, sticky="w", pady=(6, 0))

        logs = ttk.LabelFrame(outer, text="运行日志", padding=8)
        logs.pack(fill="both", expand=True, pady=(10, 0))
        self.log_box = tk.Text(logs, height=14, state="disabled", wrap="word")
        scroll = ttk.Scrollbar(logs, orient="vertical", command=self.log_box.yview)
        self.log_box.configure(yscrollcommand=scroll.set)
        self.log_box.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def _route_text(self) -> str:
        path = self._selected_route_path()
        if not path:
            return "尚未选择路线"
        try:
            actions = load_actions(path)
            if not any(a.kind.startswith("key_") for a in actions):
                return "路线无键，必须重新录制"
            return f"已录制 {len(actions)} 个动作，时长 {actions[-1].at:.1f} 秒"
        except Exception:
            return "路线文件损坏"

    def _migrate_old_route(self) -> None:
        if ROUTE_FILE.exists() and not self.routes.path("旧路线").exists():
            shutil.copy2(ROUTE_FILE, self.routes.path("旧路线"))

    def _refresh_routes(self, select: str | None = None) -> None:
        names = self.routes.names()
        self.route_combo.configure(values=names)
        wanted = select or self.route_var.get()
        self.route_var.set(wanted if wanted in names else (names[0] if names else ""))
        self.route_label.configure(text=self._route_text())

    def _selected_route_path(self) -> Path | None:
        name = self.route_var.get().strip()
        if not name:
            return None
        path = self.routes.path(name)
        return path if path.exists() else None

    def _on_route_selected(self) -> None:
        self.route_label.configure(text=self._route_text()); self._save_config()

    def _load_config(self) -> dict:
        try:
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return {}

    def _load_task(self) -> WateringTask | None:
        try:
            return WateringTask.from_dict(json.loads(TASK_FILE.read_text(encoding="utf-8")))
        except (FileNotFoundError, json.JSONDecodeError, KeyError, ValueError):
            return None

    def _save_task(self) -> None:
        if self.task:
            atomic_json(TASK_FILE, self.task.to_dict())
        elif TASK_FILE.exists():
            TASK_FILE.unlink()

    def _save_config(self) -> None:
        atomic_json(CONFIG_FILE, {
            "window_title": self.title_var.get().strip(),
            "selected_route": self.route_var.get().strip(),
            "adb_serial": self.adb_serial_var.get().strip(),
            "joystick": self.joystick_var.get().strip(),
            "joystick_radius": self.radius_var.get(),
        })

    def _adb_client(self) -> AdbClient:
        adb = APP_DIR / "platform-tools" / "adb.exe"
        if not adb.exists():
            raise RuntimeError(f"找不到 ADB：{adb}")
        serial = self.adb_serial_var.get().strip()
        if not serial:
            raise RuntimeError("ADB 设备地址不能为空")
        return AdbClient(adb, serial)

    def _joystick(self) -> tuple[int, int]:
        try:
            x, y = (int(part.strip()) for part in self.joystick_var.get().split(",", 1))
            return x, y
        except (ValueError, TypeError):
            raise RuntimeError("摇杆中心格式必须是 x,y，例如 250,820")

    def test_adb(self) -> None:
        if self.busy:
            return
        self.busy = True; self.status_var.set("正在测试 ADB…"); self._save_config()
        def worker():
            try:
                client = self._adb_client(); client.connect(); size = client.screen_size()
                self.messages.put(("adb_ok", size))
            except Exception as exc:
                self.messages.put(("error", f"ADB连接失败：{exc}"))
            finally:
                self.messages.put(("idle", None))
        threading.Thread(target=worker, daemon=True).start()

    def _log(self, message: str) -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        self.log_box.configure(state="normal")
        self.log_box.insert("end", f"[{stamp}] {message}\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _require_route(self, path: Path | None = None) -> bool:
        path = path or self._selected_route_path()
        if not path or not path.exists():
            messagebox.showwarning("需要路线", "请先录制或选择一条完整操作路线。")
            return False
        try:
            actions = load_actions(path)
            if not any(a.kind.startswith("key_") for a in actions):
                messagebox.showwarning("路线无效", "当前路线没有 W/A/S/D 动作，请重新录制。")
                return False
        except Exception as exc:
            messagebox.showerror("路线损坏", f"无法读取路线：{exc}")
            return False
        return True

    def rename_route(self) -> None:
        old = self.route_var.get().strip()
        if not old:
            return
        new = simpledialog.askstring("重命名路线", "请输入新的路线名称：", initialvalue=old, parent=self.root)
        if not new or new.strip() == old:
            return
        try:
            target = self.routes.rename(old, new)
            if self.task and self.task.route_file == f"{old}.json":
                self.task.route_file = target.name; self._save_task()
            self._refresh_routes(target.stem); self._save_config(); self._log(f"路线已重命名为：{target.stem}")
        except (ValueError, OSError) as exc:
            messagebox.showerror("重命名失败", str(exc))

    def delete_route(self) -> None:
        name = self.route_var.get().strip()
        if not name:
            return
        if self.task and self.task.route_file == f"{name}.json":
            messagebox.showwarning("路线正在使用", "当前定时任务绑定了这条路线，请先取消任务。")
            return
        if messagebox.askyesno("删除路线", f"确定永久删除路线“{name}”吗？"):
            try:
                self.routes.delete(name); self._refresh_routes(); self._save_config(); self._log(f"已删除路线：{name}")
            except OSError as exc:
                messagebox.showerror("删除失败", str(exc))

    def _name_and_save_recording(self, total: int, keys: int, clicks: int) -> None:
        while RECORDING_FILE.exists():
            name = simpledialog.askstring("保存路线", "请输入这次录制的路线名称：", parent=self.root)
            if not name:
                RECORDING_FILE.unlink()
                self._log("用户取消命名，本次录制未保存。")
                return
            try:
                target = self.routes.create_from(RECORDING_FILE, name)
                self._refresh_routes(target.stem); self._save_config()
                self._log(f"路线“{target.stem}”已保存：共 {total} 个动作，方向键 {keys} 个，点击 {clicks} 个。")
                return
            except (ValueError, OSError) as exc:
                messagebox.showerror("保存失败", f"{exc}\n请换一个名称，或取消以放弃本次录制。")

    def detect_game_window(self) -> None:
        self.status_var.set("请在 3 秒内点击王者荣耀窗口…")
        self._log("请在 3 秒内切换到王者荣耀游戏窗口。")

        def worker():
            import time
            time.sleep(3)
            title = get_window_title(get_foreground_window())
            self.messages.put(("detected_window", title))
        threading.Thread(target=worker, daemon=True).start()

    def start_recording(self) -> None:
        if self.busy:
            return
        title = self.title_var.get().strip()
        if not title:
            messagebox.showwarning("窗口标题", "请输入王者荣耀游戏窗口标题的一部分。")
            return
        if not messagebox.askokcancel("开始录制", "确认游戏停留在登录页面。点击确定后将激活模拟器；完成全部流程并回到登录页后按 F10。"):
            return
        self._save_config(); self.stop_event.clear(); self.busy = True
        self.status_var.set("正在录制，按 F10 结束")
        self.root.withdraw()

        def worker():
            outcome: tuple[str, object]
            try:
                actions = record_route(title, RECORDING_FILE, self.stop_event)
                key_count = sum(a.kind.startswith("key_") for a in actions)
                click_count = sum(a.kind == "click" for a in actions)
                outcome = ("recorded", (len(actions), key_count, click_count))
            except Exception as exc:
                outcome = ("error", f"录制失败：{exc}")
            self.messages.put(("show_ui", None))
            self.messages.put(outcome)
            self.messages.put(("idle", None))
        threading.Thread(target=worker, daemon=True).start()

    def test_route(self) -> None:
        if self._require_route() and messagebox.askokcancel("测试路线", "测试会立即接管鼠标键盘并执行完整路线，确定继续吗？"):
            self.execute_route(None)

    def start_task(self) -> None:
        route_path = self._selected_route_path()
        if not self._require_route(route_path):
            return
        if self.task and not messagebox.askyesno("替换任务", "已有任务，确定从现在重新计时吗？"):
            return
        self.task = WateringTask(self.crop_var.get(), datetime.now(), route_file=route_path.name)
        self.expired_reported.clear(); self._save_task(); self._save_config()
        self._log(f"已创建 {self.task.crop_hours} 小时作物任务；执行第 1 次浇水。")
        self.execute_route(0)

    def toggle_pause(self) -> None:
        if not self.task:
            return
        self.task.paused = not self.task.paused; self._save_task()
        self._log("任务已暂停。" if self.task.paused else "任务已继续。")

    def cancel_task(self) -> None:
        if self.task and messagebox.askyesno("取消任务", "确定取消当前定时任务吗？"):
            self.task = None; self._save_task(); self._log("任务已取消。")

    def execute_route(self, node: int | None) -> None:
        route_path = None
        if node is not None and self.task and self.task.route_file:
            candidate = ROUTES_DIR / Path(self.task.route_file).name
            route_path = candidate if candidate.exists() else None
        route_path = route_path or self._selected_route_path()
        if self.busy or not self._require_route(route_path):
            return
        self.stop_event.clear(); self.busy = True
        title = self.title_var.get().strip()
        self.status_var.set("正在通过 ADB 后台控制王者荣耀")
        try:
            client, joystick, radius = self._adb_client(), self._joystick(), int(self.radius_var.get())
            self._save_config()
        except Exception as exc:
            self.busy = False; messagebox.showerror("ADB配置错误", str(exc)); return

        def worker():
            try:
                ok = play_adb_route(client, load_actions(route_path), joystick, radius, self.stop_event)
                self.messages.put(("played", (ok, node)))
            except Exception as exc:
                self.messages.put(("error", f"执行失败：{exc}"))
            finally:
                self.messages.put(("idle", None))
        threading.Thread(target=worker, daemon=True).start()

    def emergency_stop(self) -> None:
        self.stop_event.set()
        self._log("已请求紧急停止；正在释放方向键。")

    def _start_emergency_listener(self) -> None:
        self.hotkey_listener = threading.Thread(
            target=watch_emergency_stop,
            args=(lambda: self.messages.put(("stop", None)), self.shutdown_event), daemon=True,
        )
        self.hotkey_listener.start()

    def _tick(self) -> None:
        while True:
            try:
                kind, payload = self.messages.get_nowait()
            except queue.Empty:
                break
            if kind == "idle":
                self.busy = False; self.status_var.set("就绪")
            elif kind == "show_ui":
                self.root.deiconify(); self.root.lift(); self.root.focus_force()
            elif kind == "error":
                self._log(str(payload)); messagebox.showerror("错误", str(payload))
            elif kind == "recorded":
                total, keys, clicks = payload
                self._name_and_save_recording(total, keys, clicks)
            elif kind == "detected_window":
                title = str(payload).strip()
                if title:
                    self.title_var.set(title); self._save_config()
                    self._log(f"已选择游戏窗口：{title}"); self.status_var.set("就绪")
                else:
                    self._log("未读取到窗口标题，请重试。")
            elif kind == "adb_ok":
                width, height = payload
                self._log(f"ADB连接成功，Android 分辨率：{width}x{height}")
                messagebox.showinfo("ADB连接成功", f"设备已连接，分辨率 {width}x{height}")
            elif kind == "stop":
                self.emergency_stop()
            elif kind == "played":
                ok, node = payload
                if ok:
                    self._log("完整路线执行成功。")
                    if node is not None and self.task and node not in self.task.completed:
                        self.task.completed.append(node); self.task.completed.sort(); self._save_task()
                else:
                    self._log("路线已被紧急停止，当前节点不会标记为完成。")

        now = datetime.now()
        if self.task:
            for node in self.task.expired_nodes(now):
                if node not in self.expired_reported:
                    self.expired_reported.add(node)
                    self._log(f"第 {node + 1} 次浇水已超过 10 分钟宽限期，请人工确认后重新建任务。")
            due = self.task.due_nodes(now)
            if due and not self.busy:
                node = due[0]; self._log(f"第 {node + 1} 次浇水到点，开始执行。")
                self.execute_route(node)
            node = self.task.next_node()
            if node is None:
                self.next_var.set("本轮四次浇水已全部完成")
            else:
                due_at = self.task.due_at(node)
                seconds = max(0, int((due_at - now).total_seconds()))
                h, rem = divmod(seconds, 3600); m, s = divmod(rem, 60)
                pause = "（已暂停）" if self.task.paused else ""
                self.next_var.set(f"下次：第 {node + 1} 次，{due_at:%m-%d %H:%M:%S}，倒计时 {h:02d}:{m:02d}:{s:02d} {pause}")
        else:
            self.next_var.set("暂无任务")
        self.root.after(500, self._tick)

    def _close(self) -> None:
        self.stop_event.set(); self.shutdown_event.set(); self._save_task(); self._save_config()
        self.root.destroy()


def run() -> None:
    root = tk.Tk()
    try:
        ttk.Style(root).theme_use("vista")
    except tk.TclError:
        pass
    WateringApp(root)
    root.mainloop()
