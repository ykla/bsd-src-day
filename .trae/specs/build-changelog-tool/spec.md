# FreeBSD 自动化变更日志整理工具 Spec

## Why
工程团队需要每日快速了解 FreeBSD 三大仓库（freebsd-src、freebsd-doc、freebsd-ports）过去 24 小时内的关键变更，目前缺乏自动化的高价值摘要生成能力，手动跟踪耗时且易遗漏。

## What Changes
- 基于现有 `generate_changelog.py` 完善功能，使其满足完整的变更日志生成需求
- 修复现有实现中的逻辑缺陷：`write_section` 返回值未正确拼接、分组逻辑过度聚合、输出格式不符合规范
- 增强分类与过滤能力，确保输出重相关性而非完整性
- 确保输出文件路径为项目根目录下 `年-月-日.md` 格式（如 `2026-07-01.md`）
- 支持 git shallow clone 与增量 fetch，保证大仓库下的运行效率

## Impact
- Affected code: `generate_changelog.py`（主要改动文件）
- 产出物: 每日 `年-月-日.md` 变更日志文件

## ADDED Requirements

### Requirement: 变更日志生成
系统 SHALL 从 freebsd-src、freebsd-doc、freebsd-ports 三个仓库拉取过去 24 小时（东八区）的提交记录，生成精炼的高价值摘要文件。

#### Scenario: 正常生成
- **WHEN** 运行工具
- **THEN** 在项目根目录生成 `年-月-日.md` 文件，包含覆盖时间范围、按主题组织的关键变更、需要关注部分

#### Scenario: 无有意义变更
- **WHEN** 过去 24 小时内无重大变更
- **THEN** 输出文件内容为 "过去 24 小时内无重大变更记录。"

### Requirement: 四大主题分类
系统 SHALL 将有意义变更归入以下四类并按此顺序组织输出：
1. **重要合并**：引入新能力、改变系统行为或影响用户侧功能的已合并 PR
2. **稳定性与可靠性**：Bug 修复、事故相关补丁、涉及脆弱区域的变更
3. **安全与依赖**：安全补丁、依赖升级、影响风险态势的配置变更
4. **待跟进事项**：缺少测试的已合并代码、有发布风险的变更、潜在回归、遗留 TODO

### Requirement: 过滤琐碎变更
系统 SHALL 过滤以下类型的琐碎提交：纯格式修正、拼写修正、空白变更、注释微调、常规 bump revision 等，仅保留有工程意义的变更。

### Requirement: 相关变更归纳
系统 SHALL 将相关变更归纳为连贯主题，而非逐条罗列；总计 4–8 条关键变更，每条基于具体提交证据，不做推测。

### Requirement: 需要关注部分
系统 SHALL 在输出末尾包含「需要关注」部分，列出 1–3 个有风险或需后续行动的事项，如包含 TODO/FIXME 的已合并代码、缺少测试的变更等。

### Requirement: 输出格式
系统 SHALL 生成以下格式的输出：
- 注明覆盖日期范围
- 按主题组织关键变更
- 每条包含仓库名、摘要、作者
- 末尾包含「需要关注」部分
- 文件名为 `年-月-日.md`，存放在项目根目录

## MODIFIED Requirements
（无，此为新增功能）

## REMOVED Requirements
（无）
