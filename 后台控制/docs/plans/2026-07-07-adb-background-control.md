# ADB 后台控制 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 在不抢占 Windows 前台且锁屏后仍可运行的前提下，通过 ADB 执行保存的浇水路线。

**Architecture:** 保留现有路线库和定时器，新增 ADB 客户端。录制文件中的相对点击转换为 Android 屏幕坐标，W/A/S/D 按下区间转换为虚拟摇杆 swipe；执行层不调用任何 Windows 前台键鼠 API。

**Tech Stack:** Python 3.10、Android platform-tools、Tkinter、unittest

---

### Task 1: ADB 执行核心
- Create: `farm_watering/adb.py`
- Create: `tests/test_adb.py`
- 测试点击坐标换算、方向换算、按键持续时间和命令生成。

### Task 2: 后台控制界面
- Modify: `farm_watering/app.py`
- 增加 ADB 地址、摇杆中心、半径和连接测试。
- 测试及定时执行改走 ADB；录制仍仅用于创建路线。

### Task 3: 文档与验证
- Modify: `README.md`
- 运行全部测试和编译检查，说明 ADB 必须连接且锁屏不能使电脑休眠。
