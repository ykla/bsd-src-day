# FreeBSD 三仓库自动化变更日志工具 - Product Requirement Document

## Overview
- **Summary**: 构建一个自动化工具，拉取 freebsd-src、freebsd-doc、freebsd-ports 三个 GitHub 仓库的最新提交，分析过去 24 小时（东八区）内的有意义变更，生成精炼、高价值的摘要报告，便于工程团队快速浏览。
- **Purpose**: 解决工程团队每日需要手动追踪多个 FreeBSD 仓库变更、信息过载的问题，提供相关性强、结构清晰的变更摘要。
- **Target Users**: FreeBSD 工程团队、系统维护工程师、开源贡献者。

## Goals
- 自动拉取并同步三个 FreeBSD 仓库的最新代码
- 智能过滤琐碎/常规变更，仅保留有意义的条目
- 按主题分类组织变更（重要合并、稳定性、安全与依赖、待跟进）
- 生成易于扫读的 Markdown 格式日报
- 输出到以日期命名的 Markdown 文件中

## Non-Goals (Out of Scope)
- 不提供 Web UI 或 API 服务
- 不做邮件推送或通知功能
- 不做跨仓库的代码级依赖分析
- 不做历史趋势统计或可视化
- 不提供交互式的变更浏览功能

## Background & Context
- 现有基础脚本 `generate_changelog.py` 已实现仓库克隆、提交拉取、基础分类等功能
- 现有脚本在分类准确性、变更相关性判断、输出质量方面有待提升
- 三个仓库特点各异：src 是核心系统代码，doc 是文档，ports 是软件包集合

## Functional Requirements
- **FR-1**: 自动克隆/更新三个仓库（freebsd-src、freebsd-doc、freebsd-ports）
- **FR-2**: 拉取过去 24 小时（东八区时区）内的所有提交
- **FR-3**: 智能过滤琐碎变更（拼写修复、空白符调整、端口版本号 bumps 等）
- **FR-4**: 按主题分类变更：重要合并、稳定性与可靠性、安全与依赖、待跟进事项
- **FR-5**: 相关变更归纳为主题组，而非逐条罗列
- **FR-6**: 生成 Markdown 格式的日报文件，命名为 `YYYY-MM-DD.md`
- **FR-7**: 无重大变更时输出固定提示文本
- **FR-8**: 每条变更附有仓库来源和提交引用信息

## Non-Functional Requirements
- **NFR-1**: 单次运行时间不超过 10 分钟（含仓库拉取）
- **NFR-2**: 输出的关键变更总数控制在 4-8 条
- **NFR-3**: 「需要关注」部分控制在 1-3 个条目
- **NFR-4**: 代码结构清晰，便于后续维护和扩展分类规则
- **NFR-5**: 基于提交/PR 的具体证据，不做主观推测

## Constraints
- **Technical**: Python 3 实现，仅使用标准库和 git 命令行
- **Business**: 面向 FreeBSD 社区，遵循开源代码规范
- **Dependencies**: 依赖系统 git 命令，依赖 GitHub 仓库可访问性

## Assumptions
- 三个仓库的默认分支均为 `main`
- 网络可正常访问 GitHub
- 系统已安装 Python 3 和 git
- 东八区（UTC+8）为默认时区
- 「有意义的变更」可通过提交信息关键词和文件模式进行合理判断

## Acceptance Criteria

### AC-1: 仓库拉取与更新
- **Given**: 工具首次运行或仓库已存在
- **When**: 执行工具脚本
- **Then**: 三个仓库均被克隆或更新到最新状态，本地副本存在于 repos 目录下
- **Verification**: `programmatic`
- **Notes**: 首次运行执行 clone，后续运行执行 fetch + reset

### AC-2: 时间范围正确（东八区）
- **Given**: 工具在任意时刻运行
- **When**: 计算时间范围
- **Then**: 「过去 24 小时」以东八区（UTC+8）为基准计算，输出文件中明确标注时间范围
- **Verification**: `programmatic`

### AC-3: 琐碎变更过滤
- **Given**: 包含大量提交的时间窗口
- **When**: 工具分析提交
- **Then**: 拼写修复、空白符调整、纯版本号 bump、pkg-plist 更新等琐碎变更被过滤掉
- **Verification**: `programmatic`
- **Notes**: 通过提交信息关键词和文件路径模式判断

### AC-4: 重要合并分类准确
- **Given**: 引入新功能、新驱动、新能力的提交
- **When**: 工具分类提交
- **Then**: 这些提交被归入「重要合并」类别，说明意图和范围
- **Verification**: `programmatic`

### AC-5: 稳定性与可靠性分类
- **Given**: Bug 修复、崩溃修复、panic 修复、回归修复等提交
- **When**: 工具分类提交
- **Then**: 这些提交被归入「稳定性与可靠性」类别
- **Verification**: `programmatic`

### AC-6: 安全与依赖分类
- **Given**: 安全补丁、CVE 修复、依赖升级、关键库更新的提交
- **When**: 工具分类提交
- **Then**: 这些提交被归入「安全与依赖」类别
- **Verification**: `programmatic`

### AC-7: 待跟进事项识别
- **Given**: 包含 TODO/FIXME、缺少测试、有潜在回归风险的提交
- **When**: 工具分析提交
- **Then**: 这些提交被识别并放入「需要关注」部分，数量 1-3 个
- **Verification**: `programmatic`

### AC-8: 相关变更主题分组
- **Given**: 同一仓库内多个主题相关的提交
- **When**: 工具生成输出
- **Then**: 相关提交被归纳为主题组，而非逐条罗列
- **Verification**: `human-judgment`
- **Notes**: 通过关键词重叠和文件路径相似性判断

### AC-9: 输出文件格式正确
- **Given**: 工具成功运行
- **When**: 生成输出文件
- **Then**: 文件命名为 `YYYY-MM-DD.md`，包含日期范围标注、四个主题分类、需要关注部分
- **Verification**: `programmatic`

### AC-10: 无变更时的输出
- **Given**: 过去 24 小时内无有意义的变更
- **When**: 工具生成输出
- **Then**: 输出文件内容为「过去 24 小时内无重大变更记录。」
- **Verification**: `programmatic`

### AC-11: 输出条目数量控制
- **Given**: 有大量有意义变更的时间窗口
- **When**: 工具生成摘要
- **Then**: 关键变更总计 4-8 条，需要关注 1-3 条，保持精炼
- **Verification**: `programmatic`

### AC-12: 每条变更有证据支持
- **Given**: 生成的变更日志
- **When**: 审阅每条变更
- **Then**: 每条陈述基于提交的具体信息（提交信息、修改文件等），不做无依据推测
- **Verification**: `human-judgment`

## Open Questions
- [ ] 输出文件应放在项目根目录还是 output/ 子目录下？
- [ ] 是否需要保留完整的提交 hash 引用以便追溯？
- [ ] 对于 ports 仓库的大量版本升级，如何判断哪些是「有意义」的？
