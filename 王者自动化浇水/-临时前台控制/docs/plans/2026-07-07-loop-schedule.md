# 循环种植时间表 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 显示任务内全部浇水时间，并支持在1至24小时内循环种植、收获和浇水。

**Architecture:** 任务模型根据作物最短成熟时间展开循环，以集合去重相邻周期的结束/开始边界。界面用可滚动列表展示全部绝对时间、完成状态和总次数；调度器继续按事件索引持久化进度。

**Tech Stack:** Python 3.10、Tkinter、unittest

---

### Task 1: 循环事件生成
- Modify: `farm_watering/schedule.py`
- Modify: `tests/test_schedule.py`
- 测试边界去重、24小时上限、旧任务兼容。

### Task 2: 循环控制与完整列表
- Modify: `farm_watering/app.py`
- 增加循环开关、1–24小时输入和全部时间滚动列表。
- 创建任务及重启恢复时显示完整计划。

### Task 3: 验证和文档
- Modify: `README.md`
- 运行全部测试和源码编译。
