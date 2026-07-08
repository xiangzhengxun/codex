from __future__ import annotations

import ctypes
import threading
import time
from ctypes import wintypes
from pathlib import Path
from typing import Callable

from .actions import Action, replay, save_actions
from .windows import activate_window, find_window, get_client_rect_screen, get_foreground_window, get_window_title, restore_window, wake_display

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
KEYS = {"w": 0x57, "a": 0x41, "s": 0x53, "d": 0x44}
VK_F10, VK_F12, VK_LBUTTON, VK_RBUTTON = 0x79, 0x7B, 0x01, 0x02
KEYEVENTF_KEYUP = 0x0002
MOUSE_FLAGS = {"left": (0x0002, 0x0004), "right": (0x0008, 0x0010)}
WH_KEYBOARD_LL = 13
WM_KEYDOWN, WM_KEYUP = 0x0100, 0x0101
WM_SYSKEYDOWN, WM_SYSKEYUP = 0x0104, 0x0105
PM_REMOVE = 0x0001
EventLogger = Callable[[str], None]


def _emit(logger: EventLogger | None, message: str) -> None:
    if logger:
        logger(message)


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


HOOKPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
user32.SetWindowsHookExW.argtypes = (ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD)
user32.SetWindowsHookExW.restype = wintypes.HHOOK
user32.CallNextHookEx.argtypes = (wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
user32.CallNextHookEx.restype = ctypes.c_ssize_t
kernel32.GetModuleHandleW.argtypes = (wintypes.LPCWSTR,)
kernel32.GetModuleHandleW.restype = wintypes.HMODULE


def install_keyboard_hook(callback: HOOKPROC):
    """安装低级键盘钩子；某些 Python 构建要求空模块句柄。"""
    ctypes.set_last_error(0)
    module = kernel32.GetModuleHandleW(None)
    hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, callback, module, 0)
    if not hook:
        ctypes.set_last_error(0)
        hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, callback, None, 0)
    if not hook:
        code = ctypes.get_last_error()
        detail = ctypes.FormatError(code).strip() if code else "Windows 未返回错误码"
        raise OSError(code, f"无法安装键盘录制钩子：{detail}")
    return hook


def key_is_down(vk: int) -> bool:
    return bool(user32.GetAsyncKeyState(vk) & 0x8000)


def prepare_game_window(window_title: str, logger: EventLogger | None = None) -> int:
    """查找并可靠切换到游戏窗口；失败时绝不继续发送输入。"""
    _emit(logger, f"正在查找标题包含“{window_title}”的窗口。")
    hwnd = find_window(window_title)
    if not hwnd:
        raise RuntimeError(f"找不到标题包含“{window_title}”的王者荣耀窗口")
    for _ in range(3):
        _emit(logger, "正在激活王者荣耀窗口。")
        activate_window(hwnd)
        time.sleep(.5)
        if get_foreground_window() == hwnd:
            _emit(logger, f"王者荣耀窗口已置于前台：{get_window_title(hwnd) or window_title}")
            return hwnd
    actual = get_window_title(hwnd) or window_title
    raise RuntimeError(f"已找到“{actual}”，但无法切换到前台；不会执行任何动作")


def record_route(window_title: str, output: Path, stop_event: threading.Event,
                 logger: EventLogger | None = None) -> list[Action]:
    hwnd = prepare_game_window(window_title, logger)
    time.sleep(.5)
    rect = get_client_rect_screen(hwnd)
    actions: list[Action] = []
    started = time.monotonic()
    previous_mouse = {vk: key_is_down(vk) for vk in (VK_LBUTTON, VK_RBUTTON)}
    key_names = {vk: name for name, vk in KEYS.items()}
    held: set[str] = set()

    def elapsed() -> float:
        return round(time.monotonic() - started, 4)

    def keyboard_callback(code, message, data):
        if code >= 0:
            vk = ctypes.cast(data, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents.vkCode
            if vk == VK_F10 and message in (WM_KEYDOWN, WM_SYSKEYDOWN):
                _emit(logger, "检测到 F10，结束路线录制。")
                stop_event.set()
                return 1
            name = key_names.get(vk)
            if name and message in (WM_KEYDOWN, WM_SYSKEYDOWN) and name not in held:
                held.add(name); actions.append(Action(elapsed(), "key_down", key=name))
                _emit(logger, f"录制动作：按下 {name.upper()}。")
            elif name and message in (WM_KEYUP, WM_SYSKEYUP) and name in held:
                held.remove(name); actions.append(Action(elapsed(), "key_up", key=name))
                _emit(logger, f"录制动作：松开 {name.upper()}。")
        return user32.CallNextHookEx(None, code, message, data)

    callback = HOOKPROC(keyboard_callback)
    hook = install_keyboard_hook(callback)
    message = wintypes.MSG()
    try:
        while not stop_event.is_set():
            while user32.PeekMessageW(ctypes.byref(message), None, 0, 0, PM_REMOVE):
                user32.TranslateMessage(ctypes.byref(message)); user32.DispatchMessageW(ctypes.byref(message))
            for vk, button in ((VK_LBUTTON, "left"), (VK_RBUTTON, "right")):
                current = key_is_down(vk)
                if current and not previous_mouse[vk]:
                    point = POINT(); user32.GetCursorPos(ctypes.byref(point))
                    if rect.left <= point.x <= rect.right and rect.top <= point.y <= rect.bottom:
                        actions.append(Action(elapsed(), "click", x=(point.x - rect.left) / rect.width,
                                              y=(point.y - rect.top) / rect.height, button=button))
                        _emit(logger, f"录制动作：{button}键点击 ({point.x}, {point.y})。")
                previous_mouse[vk] = current
            time.sleep(.005)
    finally:
        user32.UnhookWindowsHookEx(hook)
    for name in list(held):
        actions.append(Action(elapsed(), "key_up", key=name))
    actions.sort(key=lambda item: item.at)
    if not actions:
        raise RuntimeError("没有录到动作")
    if not any(action.kind.startswith("key_") for action in actions):
        raise RuntimeError("未捕获到 W/A/S/D。若王者荣耀窗口以管理员身份运行，请也以管理员身份运行本工具后重录")
    save_actions(output, actions)
    _emit(logger, f"录制数据已写入临时文件：{output.name}。")
    return actions


class WindowsInputSink:
    def __init__(self, hwnd: int, logger: EventLogger | None = None):
        self.hwnd = hwnd
        self.held: set[str] = set()
        self.logger = logger

    def wait_for_foreground(self, stop_event: threading.Event) -> None:
        if not user32.IsWindow(self.hwnd):
            raise RuntimeError("王者荣耀窗口已经关闭，回放已中止")
        if get_foreground_window() == self.hwnd:
            return

        # 切走时释放方向键，避免 W/A/S/D 在用户当前窗口产生持续输入。
        suspended = set(self.held)
        for key in suspended:
            user32.keybd_event(KEYS[key], 0, KEYEVENTF_KEYUP, 0)
        self.held.difference_update(suspended)
        title = get_window_title(get_foreground_window()) or "未知窗口"
        _emit(self.logger, f"检测到切换窗口（当前：{title}），路线已暂停并释放方向键。")

        while get_foreground_window() != self.hwnd:
            if not user32.IsWindow(self.hwnd):
                raise RuntimeError("王者荣耀窗口已经关闭，回放已中止")
            if stop_event.wait(.05):
                raise PlaybackStopped()

        # 用户手动切回游戏后，恢复尚未结束的移动按键。
        for key in suspended:
            user32.keybd_event(KEYS[key], 0, 0, 0)
            self.held.add(key)
        _emit(self.logger, "已切回王者荣耀窗口，路线继续执行。")

    def perform(self, action: Action, stop_event: threading.Event | None = None) -> None:
        self.wait_for_foreground(stop_event or threading.Event())
        if action.kind == "key_down" and action.key in KEYS:
            user32.keybd_event(KEYS[action.key], 0, 0, 0); self.held.add(action.key)
            _emit(self.logger, f"执行动作：按下 {action.key.upper()}。")
        elif action.kind == "key_up" and action.key in KEYS:
            user32.keybd_event(KEYS[action.key], 0, KEYEVENTF_KEYUP, 0); self.held.discard(action.key)
            _emit(self.logger, f"执行动作：松开 {action.key.upper()}。")
        elif action.kind == "click" and action.x is not None and action.y is not None:
            rect = get_client_rect_screen(self.hwnd)
            user32.SetCursorPos(rect.left + int(action.x * rect.width), rect.top + int(action.y * rect.height))
            down, up = MOUSE_FLAGS[action.button or "left"]
            user32.mouse_event(down, 0, 0, 0, 0); user32.mouse_event(up, 0, 0, 0, 0)
            _emit(self.logger, f"执行动作：{action.button or 'left'}键点击 ({action.x:.4f}, {action.y:.4f})。")

    def release_all(self) -> None:
        released = sorted(self.held)
        for key in list(self.held):
            user32.keybd_event(KEYS[key], 0, KEYEVENTF_KEYUP, 0)
        self.held.clear()
        if released:
            _emit(self.logger, f"安全释放方向键：{', '.join(key.upper() for key in released)}。")


class PlaybackStopped(Exception):
    pass


def guarded_wait(duration: float, stop_event: threading.Event, maintain_focus) -> None:
    """只在游戏处于前台时推进动作时间轴。"""
    remaining = max(0, duration)
    while remaining > 0:
        maintain_focus()
        started = time.monotonic()
        if stop_event.wait(min(.05, remaining)):
            return
        remaining -= time.monotonic() - started


def play_route(window_title: str, actions: list[Action], stop_event: threading.Event,
               logger: EventLogger | None = None) -> bool:
    _emit(logger, "正在点亮显示器。")
    wake_display()
    _emit(logger, "显示器点亮请求已发送，等待 2 秒。")
    if stop_event.wait(2):
        _emit(logger, "等待期间收到停止请求，未执行路线。")
        return False
    previous = get_foreground_window()
    previous_title = get_window_title(previous) or "未知窗口"
    _emit(logger, f"已记住原前台窗口：{previous_title}")
    hwnd = prepare_game_window(window_title, logger)
    time.sleep(.5)
    sink = WindowsInputSink(hwnd, logger)
    _emit(logger, f"开始回放路线，共 {len(actions)} 个动作。")
    try:
        class FocusAwareSink:
            def perform(self, action):
                sink.perform(action, stop_event)

            def release_all(self):
                sink.release_all()

        return replay(actions, FocusAwareSink(), stop_event.is_set,
                      sleep=lambda duration: guarded_wait(
                          duration, stop_event, lambda: sink.wait_for_foreground(stop_event)))
    except PlaybackStopped:
        _emit(logger, "回放在暂停期间收到紧急停止请求。")
        return False
    finally:
        time.sleep(.3)
        restore_window(previous)
        _emit(logger, f"路线结束，已恢复原前台窗口：{previous_title}")


def watch_emergency_stop(callback, shutdown: threading.Event) -> None:
    was_down = False
    while not shutdown.is_set():
        current = key_is_down(VK_F12)
        if current and not was_down:
            callback()
        was_down = current
        time.sleep(.03)
