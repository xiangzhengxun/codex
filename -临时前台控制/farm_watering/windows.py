from __future__ import annotations

import ctypes
import os
import subprocess
import sys
from ctypes import wintypes
from dataclasses import dataclass


user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
SW_RESTORE = 9
ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002
HWND_BROADCAST = 0xFFFF
WM_SYSCOMMAND = 0x0112
SC_MONITORPOWER = 0xF170
SMTO_ABORTIFHUNG = 0x0002


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except OSError:
        return False


def restart_as_admin() -> bool:
    """通过 UAC 以管理员身份重启当前脚本。用户取消时返回 False。"""
    script = os.path.abspath(sys.argv[0])
    parameters = subprocess.list2cmdline([script, *sys.argv[1:]])
    result = ctypes.windll.shell32.ShellExecuteW(
        None, "runas", sys.executable, parameters, os.getcwd(), 1
    )
    return int(result) > 32


@dataclass(frozen=True)
class WindowRect:
    left: int
    top: int
    right: int
    bottom: int

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top


def get_foreground_window() -> int:
    return int(user32.GetForegroundWindow())


def wake_display() -> None:
    """点亮因空闲关闭的显示器；不能绕过 Win+L 登录界面。"""
    if not kernel32.SetThreadExecutionState(ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED):
        raise ctypes.WinError()
    result = ctypes.c_size_t()
    user32.SendMessageTimeoutW(
        HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER,
        ctypes.c_ssize_t(-1).value, SMTO_ABORTIFHUNG, 1000, ctypes.byref(result),
    )


def get_window_title(hwnd: int) -> str:
    length = user32.GetWindowTextLengthW(hwnd)
    if not length:
        return ""
    buffer = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buffer, length + 1)
    return buffer.value


def find_window(title_contains: str) -> int | None:
    found: list[int] = []
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def callback(hwnd, _):
        length = user32.GetWindowTextLengthW(hwnd)
        if length and user32.IsWindowVisible(hwnd):
            buffer = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buffer, length + 1)
            if title_contains.casefold() in buffer.value.casefold():
                found.append(int(hwnd))
                return False
        return True

    user32.EnumWindows(callback_type(callback), 0)
    return found[0] if found else None


def get_client_rect_screen(hwnd: int) -> WindowRect:
    rect = wintypes.RECT()
    if not user32.GetClientRect(hwnd, ctypes.byref(rect)):
        raise OSError("无法读取模拟器客户区")
    point = wintypes.POINT(rect.left, rect.top)
    if not user32.ClientToScreen(hwnd, ctypes.byref(point)):
        raise OSError("无法转换模拟器坐标")
    return WindowRect(point.x, point.y, point.x + rect.right, point.y + rect.bottom)


def activate_window(hwnd: int) -> bool:
    user32.ShowWindow(hwnd, SW_RESTORE)
    foreground = user32.GetForegroundWindow()
    current_thread = ctypes.windll.kernel32.GetCurrentThreadId()
    target_thread = user32.GetWindowThreadProcessId(hwnd, None)
    foreground_thread = user32.GetWindowThreadProcessId(foreground, None) if foreground else 0
    attached_target = bool(target_thread and target_thread != current_thread and user32.AttachThreadInput(current_thread, target_thread, True))
    attached_foreground = bool(foreground_thread and foreground_thread != current_thread and foreground_thread != target_thread and user32.AttachThreadInput(current_thread, foreground_thread, True))
    try:
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        user32.SetFocus(hwnd)
    finally:
        if attached_foreground:
            user32.AttachThreadInput(current_thread, foreground_thread, False)
        if attached_target:
            user32.AttachThreadInput(current_thread, target_thread, False)
    return int(user32.GetForegroundWindow()) == int(hwnd)


def restore_window(hwnd: int | None) -> None:
    if hwnd and user32.IsWindow(hwnd):
        activate_window(hwnd)
