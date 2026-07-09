# FreeBSD 自动化变更日志工具 - 产品需求文档

## Overview
- **Summary**: 一个自动化工具，用于从三个 FreeBSD 仓库（freebsd-src、freebsd-doc、freebsd-ports）拉取过去 24 小时的提交，并生成精炼、高价值的变更摘要。
- **Purpose**: 帮助工程团队快速了解每日关键变更，聚焦于重要合并、稳定性修复、安全补丁和待跟进事项。
- **Target Users**: FreeBSD 工程团队成员、贡献者和维护者。

## Goals
- 自动拉取并分析三个 FreeBSD 仓库的最新提交
- 按主题分类整理变更（重要合并、稳定性与可靠性、安全与依赖、待跟进事项）
- 过滤琐碎变更，输出高价值摘要（总计 4-8 条）
- 生成包含日期范围的 markdown 格式输出文件

## Non-Goals (Out of Scope)
- 不生成完整的逐行变更记录
- 不处理超过 24 小时的历史数据
- 不支持自定义仓库列表或时间范围配置
- 不提供 GUI 界面或 web 服务

## Background & Context
- 现有脚本 `generate_changelog.py` 已实现基本功能
- 需要确保脚本能够正确拉取仓库、分类提交、过滤琐碎变更并生成符合要求的输出格式

## Functional Requirements
- **FR-1**: 支持从三个指定仓库（freebsd-src、freebsd-doc、freebsd-ports）拉取提交
- **FR-2**: 只分析过去 24 小时内的提交（东八区时区）
- **FR-3**: 按主题分类：重要合并、稳定性与可靠性、安全与依赖、待跟进事项
- **FR-4**: 过滤琐碎变更（如 typo、whitespace、style 等）
- **FR-5**: 将相关变更归纳为连贯主题，而非逐条罗列
- **FR-6**: 输出格式为 markdown 文件，文件名格式为 `YYYY-MM-DD.md`
- **FR-7**: 包含日期范围标注和「需要关注」部分（1-3 项）
- **FR-8**: 无重大变更时输出特定提示信息

## Non-Functional Requirements
- **NFR-1**: 执行时间不超过 5 分钟（三个仓库的 git 操作）
- **NFR-2**: 输出文件使用 UTF-8 编码
- **NFR-3**: 支持增量更新仓库（已有仓库时执行 fetch 而非重新 clone）

## Constraints
- **Technical**: Python 3.x，使用标准库（subprocess、datetime、re、pathlib、collections）
- **Dependencies**: git 命令行工具必须可用
- **Network**: 需要网络连接以拉取远程仓库

## Assumptions
- git 命令行工具已安装且可访问
- 网络连接可用以访问 GitHub 仓库
- 用户对三个仓库有只读访问权限

## Acceptance Criteria

### AC-1: 仓库初始化与更新
- **Given**: 脚本首次运行且本地无仓库副本
- **When**: 执行脚本
- **Then**: 自动 clone 三个仓库到 `repos/` 目录
- **Verification**: `programmatic`

### AC-2: 增量更新
- **Given**: 本地已有仓库副本
- **When**: 再次执行脚本
- **Then**: 执行 git fetch 更新仓库，而非重新 clone
- **Verification**: `programmatic`

### AC-3: 时间范围过滤
- **Given**: 当前时间为 T（东八区）
- **When**: 执行脚本
- **Then**: 只分析 T-24h 到 T 之间的提交
- **Verification**: `programmatic`

### AC-4: 变更分类
- **Given**: 存在包含 security/crash/bug/feature 等关键词的提交
- **When**: 执行脚本分析
- **Then**: 提交被正确分类到对应主题（安全、稳定性、功能、依赖）
- **Verification**: `programmatic`

### AC-5: 琐碎变更过滤
- **Given**: 存在 typo、whitespace、style 等琐碎提交
- **When**: 执行脚本分析
- **Then**: 这些提交被过滤，不包含在最终输出中
- **Verification**: `programmatic`

### AC-6: 相关变更分组
- **Given**: 存在多个主题相关的提交
- **When**: 执行脚本分析
- **Then**: 相关提交被归纳为连贯主题展示
- **Verification**: `human-judgment`

### AC-7: 输出格式
- **Given**: 存在有意义的变更
- **When**: 执行脚本生成报告
- **Then**: 输出文件包含日期范围、4-8 条关键变更、「需要关注」部分（1-3 项）
- **Verification**: `programmatic`

### AC-8: 无变更处理
- **Given**: 过去 24 小时内无重大变更
- **When**: 执行脚本分析
- **Then**: 输出文件内容为「过去 24 小时内无重大变更记录。」
- **Verification**: `programmatic`

### AC-9: 文件名格式
- **Given**: 执行日期为 2026-07-09
- **When**: 执行脚本生成报告
- **Then**: 输出文件路径为 `output/2026-07-09.md`
- **Verification**: `programmatic`

## Open Questions
- [ ] 是否需要支持自定义输出目录？
- [ ] 是否需要支持邮件通知或其他分发方式？
