# 息屏唤醒 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 前台路线执行前主动点亮因空闲关闭的显示器。

**Architecture:** Windows 适配层通过电源执行状态和显示器电源广播唤醒屏幕；回放层等待显示器稳定后再激活王者荣耀。`Win+L` 锁屏与系统睡眠明确不在支持范围内。

**Tech Stack:** Python 3.10、ctypes、Win32 API

---

1. 在 `windows.py` 增加 `wake_display()`。
2. 在 `play_route()` 最前调用并等待2秒。
3. 运行全部测试与源码编译检查。
