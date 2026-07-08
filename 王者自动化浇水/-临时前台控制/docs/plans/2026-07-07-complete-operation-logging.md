# Complete Operation Logging Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Record every meaningful automation, window-focus, route, task, input, stop, and error event in both the GUI and a persistent log file.

**Architecture:** Recorder/playback functions accept an optional event callback. Worker threads send log events through the existing Tk message queue, while the UI owns display and file writes.

**Tech Stack:** Python 3, Tkinter, Win32 ctypes, unittest.

---

### Task 1: Instrument playback and recording

**Files:**
- Modify: `farm_watering/recorder.py`
- Test: `tests/test_focus_guard.py`

Add callback-based logs for window preparation, captured and replayed inputs, focus pause/resume, key release, display wake, stop, and window restoration.

### Task 2: Persist and display all application events

**Files:**
- Modify: `farm_watering/app.py`

Route worker log messages through the UI queue and append each UI log entry to `data/runtime.log`. Add missing validation, cancellation, selection, execution, and shutdown logs.

### Task 3: Verify

Run all unit tests and compile every Python source file.
