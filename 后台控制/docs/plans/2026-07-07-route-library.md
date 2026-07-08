# 路线库 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 每次录制生成一个用户命名的独立路线文件，并允许选择、重命名、删除和绑定到定时任务。

**Architecture:** 新增路线库模块统一处理安全文件名、枚举、重命名与删除。录制先写临时文件，回到 Tk 主线程后弹窗命名并正式保存。任务状态增加路线文件字段，确保重启后仍调用创建任务时选中的路线。

**Tech Stack:** Python 3.10、Tkinter、pathlib、unittest

---

### Task 1: 路线库文件操作

**Files:**
- Create: `farm_watering/routes.py`
- Create: `tests/test_routes.py`

1. 测试名称清理、路线枚举、冲突检测和重命名。
2. 实现路线目录内的安全操作，禁止路径穿越。
3. 运行 `python -m unittest tests.test_routes -v`。

### Task 2: 任务绑定路线

**Files:**
- Modify: `farm_watering/schedule.py`
- Modify: `tests/test_schedule.py`

1. 为任务增加可选 `route_file` 并测试旧状态兼容。
2. 创建任务时保存当前路线，定时执行优先使用绑定路线。

### Task 3: 路线库界面

**Files:**
- Modify: `farm_watering/app.py`

1. 将单一路线区域替换为路线下拉框。
2. 录制完成后弹窗命名，文件冲突时要求换名。
3. 增加刷新、重命名和删除按钮。
4. 首次启动时复制旧 `data/route.json` 为“旧路线”。

### Task 4: 验证与文档

**Files:**
- Modify: `README.md`

1. 运行全部单元测试和编译检查。
2. 更新路线保存、选择、重命名和删除说明。
