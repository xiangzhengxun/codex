# 王者农场自动浇水 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 构建一个 Windows 桌面工具，按四种作物时间表恢复王者荣耀游戏窗口并回放用户录制的完整浇水流程，且不依赖腾讯手游助手持续运行。

**Architecture:** 纯逻辑层负责生成时间表、持久化任务和判断到期节点；输入层用 Win32 API 录制及回放窗口相对坐标和 W/A/S/D；Windows 适配层用 `ctypes` 查找、恢复和激活模拟器窗口；Tkinter 提供控制面板。真实输入均通过接口隔离，单元测试使用假时钟和假执行器。

**Tech Stack:** Python 3.10、Tkinter、ctypes、unittest

---

### Task 1: 时间表与任务状态

**Files:**
- Create: `farm_watering/schedule.py`
- Create: `tests/test_schedule.py`

1. 先写四种周期节点、到期判断和序列化测试。
2. 运行 `python -m unittest tests.test_schedule -v`，确认测试失败。
3. 实现不可变时间表和可持久化任务模型。
4. 重跑测试，预期全部通过。

### Task 2: 动作录制格式与回放

**Files:**
- Create: `farm_watering/actions.py`
- Create: `tests/test_actions.py`

1. 测试窗口相对坐标归一化、动作 JSON 往返和按时间顺序回放。
2. 实现动作数据结构、存储及可注入执行器。
3. 运行 `python -m unittest tests.test_actions -v`。

### Task 3: Windows 控制与录制器

**Files:**
- Create: `farm_watering/windows.py`
- Create: `farm_watering/recorder.py`

1. 用 Win32 API 按标题查找、恢复、前置窗口，并保存原前台窗口。
2. 使用 Win32 异步按键状态监听鼠标和键盘，过滤控制热键，只记录 W/A/S/D 与点击。
3. 回放结束后释放按键并恢复原窗口。

### Task 4: 调度器与界面

**Files:**
- Create: `farm_watering/app.py`
- Create: `main.py`
- Create: `requirements.txt`

1. 实现任务文件的原子保存、10 分钟迟到宽限和单次执行锁。
2. 创建周期选择、倒计时、录制、测试、暂停、取消、立即执行按钮。
3. 加入 F12 紧急停止、日志和关闭前保存。

### Task 5: 验证与文档

**Files:**
- Create: `README.md`

1. 运行 `python -m unittest discover -v`。
2. 运行 `python -m compileall farm_watering main.py`。
3. 运行无真实输入的调度干跑测试。
4. 写明安装、录制、启动、休眠限制和故障排查。
