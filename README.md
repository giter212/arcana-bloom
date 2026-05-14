# Arcana Bloom

现实向塔罗桌面应用，基于 `Python 3.11 + PySide6`。

A desktop tarot app built with `Python 3.11 + PySide6`, focused on clear, grounded readings instead of mystical filler.

## Preview

### 中文界面

![Chinese UI](docs/screenshots/chinese-ui.png)

### English UI

![English UI](docs/screenshots/english-ui.png)

## 简介

Arcana Bloom 是一个桌面塔罗应用，核心目标不是“预测结果”，而是帮助用户看清当下的状态、关系里的失衡、情绪背后的原因，以及接下来更合适的行动方向。

文案风格偏现实分析：少空话，少玄学表达，更像一个成熟的人在认真拆解问题。

## Overview

Arcana Bloom is a desktop tarot reading app designed to help users understand real situations more clearly: emotional patterns, relationship imbalance, avoidance, mixed signals, and the next practical step.

The writing style is grounded and human. It avoids mystical clichés, rigid AI phrasing, and overblown predictions.

## 使用

- 源码启动：双击 `main.pyw`
- 英文版源码启动：双击 `main_en.pyw`
- 命令行启动：`py -3.11 main.pyw`
- 重新打包单文件可执行版：运行 `build_exe.bat`

## Usage

- Launch from source: double-click `main.pyw`
- Launch the English version from source: double-click `main_en.pyw`
- Launch from terminal: `py -3.11 main.pyw`
- Rebuild the Chinese single-file executable: run `build_exe.bat`
- Rebuild the English single-file executable: run `build_exe_en.bat`

## 特性

- 22 张大阿尔卡那
- 现实向中文解读文案
- 独立英文版本界面与文案
- 单张抽牌
- 三张牌阵（过去 / 现在 / 趋势）
- 正位 / 逆位随机解读
- 统一风格的程序化牌面
- 单文件 `exe`，打包时内置牌图和图标
- 启动异常会写入 `logs/` 崩溃日志
- 面向实际问题的短文本输出，减少模板感和玄学腔

## Features

- 22 Major Arcana cards
- Grounded Chinese reading copy
- Separate English UI and reading copy
- Single-card draws
- Three-card spread (`past / present / trend`)
- Random upright / reversed readings
- Cohesive generated card visuals
- Single-file `exe` builds with bundled card images and icon
- Crash logs written to `logs/` if startup fails
- Short, practical reading output designed to sound human rather than mystical

## 资源说明

- 应用启动时优先从打包资源中读取牌图
- 开发环境下如果未打包，则从源码目录下的 `cards/` 读取
- 牌图缺失时不会自动生成，应用会直接报错

## Asset Notes

- The app first looks for bundled card images inside the packaged build
- In development mode, it falls back to the local `cards/` directory
- Missing card assets are treated as a hard error and are not regenerated automatically

## 项目结构

```text
tarot_app/
  app.py            中文版界面入口
  app_en.py         英文版界面入口
  cards.py          中文牌意文案
  cards_en.py       英文牌意文案
  reading.py        中文解读拼装逻辑
  reading_en.py     英文解读拼装逻辑
cards/              22 张牌图资源
branding/           图标资源
tools/              辅助脚本
```

## Project Structure

```text
tarot_app/
  app.py            Chinese desktop UI
  app_en.py         English desktop UI
  cards.py          Chinese card meanings
  cards_en.py       English card meanings
  reading.py        Chinese reading composition logic
  reading_en.py     English reading composition logic
cards/              image assets for the 22 cards
branding/           icon assets
tools/              helper scripts
```

## 开发说明

- 中文主入口：`main.pyw`
- 英文主入口：`main_en.pyw`
- 中文打包脚本：`build_exe.bat`
- 英文打包脚本：`build_exe_en.bat`
- 冒烟测试：`py -3.11 smoke_test.py`

## Development Notes

- Chinese entry point: `main.pyw`
- English entry point: `main_en.pyw`
- Chinese build script: `build_exe.bat`
- English build script: `build_exe_en.bat`
- Smoke test: `py -3.11 smoke_test.py`
