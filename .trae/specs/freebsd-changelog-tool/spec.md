# FreeBSD 三仓库变更日志整理工具 Spec

## Why
工程团队需要一个自动化工具，从三个 FreeBSD 仓库（src、doc、ports）中提取过去 24 小时内的有意义变更，生成精炼的摘要报告，提高代码审查和问题发现效率。

## What Changes
- 创建 `freebsd-changelog` 工具脚本
- 支持同时拉取和分析三个 FreeBSD 仓库
- 自动过滤低价值变更（如 trivial docs fix、formatting）
- 按主题分类组织输出
- 生成带日期的 markdown 文件

## Impact
- 新增文件：`freebsd-changelog.py` 或 shell 脚本
- 输出目录：按日期命名的文件夹（如 `2026-06-22/`）
- 输出文件：`summary.md`

## ADDED Requirements

### Requirement: 仓库同步
系统 SHALL 能够同步三个 FreeBSD 仓库（freebsd-src、freebsd-doc、freebsd-ports）

#### Scenario: 首次运行
- **WHEN** 用户执行工具
- **THEN** 克隆或更新三个仓库到本地目录

### Requirement: 变更分析
系统 SHALL 分析过去 24 小时内（UTC+8）的 git 提交

#### Scenario: 过滤规则
- **WHEN** 分析提交历史时
- **THEN** 排除以下变更：
  - 仅包含 formatting/linting 的提交
  - 仅更新 submodules 的提交
  - Merge commits 无实际 diff 的
  - 文档 trivial fix（typo corrections）

### Requirement: 变更分类
系统 SHALL 将变更分为四类：

#### Scenario: 分类输出
- **WHEN** 完成变更分析后
- **THEN** 输出包含：
  - 重要合并（Important Merges）
  - 稳定性与可靠性（Stability & Reliability）
  - 安全与依赖（Security & Dependencies）
  - 待跟进事项（Follow-up Items）

### Requirement: 输出格式
系统 SHALL 生成规范化的 markdown 文件

#### Scenario: 输出结构
- **WHEN** 生成报告时
- **THEN** 包含：
  - 日期范围标注
  - 4-8 条关键变更
  - 「需要关注」部分（1-3 条）
  - 如无重大变更，输出指定文案

## MODIFIED Requirements
无

## REMOVED Requirements
无
