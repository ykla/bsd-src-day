# FreeBSD 三仓库自动化变更日志工具 - 产品需求文档

## Overview
- **Summary**: 构建一个自动化工具，用于拉取并分析 FreeBSD 三个核心仓库（freebsd-src、freebsd-doc、freebsd-ports）过去 24 小时内的提交记录，筛选有意义的变更并生成精炼、高价值的摘要报告，便于工程团队快速浏览每日重要变化。
- **Purpose**: 解决工程团队每日需要手动浏览大量分散的仓库提交以获取关键信息的痛点，自动过滤琐碎变更、按主题归类，并标注需跟进的风险事项，显著提升信息获取效率。
- **Target Users**: FreeBSD 内核/系统开发者、ports 维护者、文档团队、技术管理人员、关注 FreeBSD 生态的工程师。

## Goals
- 自动拉取三个 FreeBSD 官方仓库的最新代码（git clone/fetch）
- 基于东八区时区，分析过去 24 小时内的所有提交
- 智能过滤无意义的琐碎变更（拼写修正、空白符、格式调整等）
- 按四大主题分类：重要合并、稳定性与可靠性、安全与依赖、待跟进事项
- 将相关变更归纳为连贯主题（而非逐条罗列），总计输出 4–8 条关键变更
- 提供「需要关注」部分，列出 1–3 个有风险或需后续行动的事项
- 按日期命名输出 Markdown 文件（YYYY-MM-DD.md）
- 若当日无重大变更，输出指定文案："过去 24 小时内无重大变更记录。"

## Non-Goals (Out of Scope)
- 不支持自定义仓库列表（固定为三个 FreeBSD 仓库）
- 不提供 Web 界面或 API 服务（纯命令行工具）
- 不进行代码级别的语义分析或 AI 摘要生成（基于模式匹配）
- 不支持历史数据回溯分析（仅分析最近 24 小时）
- 不发送邮件或推送通知
- 不存储提交历史数据库（无状态，每次重新拉取分析）
- 不处理 PR/MR 级别数据（仅基于 git 提交）

## Background & Context
- 现有基础脚本 [generate_changelog.py](file:///workspace/generate_changelog.py) 已实现基本框架：仓库克隆/更新、提交拉取、关键词分类、简单的 Markdown 输出
- 当前实现存在不足：分类粒度较粗、输出结构与目标格式有差距、主题归纳逻辑简单、「需要关注」部分识别维度单一
- FreeBSD 三个仓库特点：
  - freebsd-src：内核与基础系统，提交体量大，安全/稳定性相关变更权重高
  - freebsd-ports：第三方软件包，依赖升级频繁，需区分重大版本更新与常规 bump
  - freebsd-doc：文档更新，多数为小幅修正，需识别重要文档结构变更

## Functional Requirements
- **FR-1**: 仓库管理——自动克隆（首次）或拉取更新（后续）三个指定的 FreeBSD GitHub 仓库
- **FR-2**: 时间窗口计算——基于东八区（UTC+8）计算过去 24 小时的起止时间
- **FR-3**: 提交获取——从 git log 中提取时间窗口内的所有提交，包含 hash、作者、日期、标题、正文、变更文件列表
- **FR-4**: 琐碎变更过滤——通过标题关键词匹配和文件变更特征，过滤掉拼写修正、空白符调整、格式清理、常规 ports revision bump 等无意义变更
- **FR-5**: 智能分类——将有效提交按优先级归类为：安全 > 稳定性 > 重要功能/合并 > 依赖升级 > 待跟进事项 > 其他
- **FR-6**: 主题归纳——将同一仓库内内容相关的提交聚合为主题条目，避免逐条罗列
- **FR-7**: 摘要生成——为每个主题生成简洁摘要，包含仓库标识、核心内容、影响范围（涉及的顶层目录）
- **FR-8**: 需要关注识别——识别以下风险项：包含 TODO/FIXME/HACK 的提交、缺少测试的核心代码变更、可能引入回归的大型重构、有发布风险的变更
- **FR-9**: 报告生成——按指定格式输出 Markdown 报告，包含日期范围、4 大主题区、需要关注区，总条目数控制在 4–8 条
- **FR-10**: 空结果处理——若当日无有意义变更，输出指定的空结果文案
- **FR-11**: 文件输出——将报告保存为以当前日期命名的 Markdown 文件（YYYY-MM-DD.md）

## Non-Functional Requirements
- **NFR-1 性能**: 完整运行（含仓库拉取和分析）应在 5 分钟内完成（网络正常情况下）
- **NFR-2 可靠性**: 单个仓库拉取失败不应中断整个流程，应跳过并继续处理其他仓库
- **NFR-3 可维护性**: 分类规则（关键词、模式）应集中定义，便于后续调整扩展
- **NFR-4 可读性**: 输出的 Markdown 报告结构清晰、易于扫读，每条变更不超过两行
- **NFR-5 鲁棒性**: 对 git 命令异常、网络超时、空仓库等边界情况有合理处理

## Constraints
- **技术约束**: Python 3 实现，仅使用标准库（不引入第三方依赖），通过 subprocess 调用 git 命令
- **平台约束**: 需在类 Unix 系统（Linux/macOS）上运行，依赖系统安装的 git
- **数据来源约束**: 仅基于 git 提交记录分析，不调用 GitHub API
- **时区约束**: 固定使用东八区（UTC+8）
- **输出约束**: 必须为 Markdown 格式，文件名严格遵循 YYYY-MM-DD.md

## Assumptions
- 运行环境已安装 Python 3.7+ 和 git
- GitHub 仓库可正常访问（网络可达）
- 三个仓库的默认分支均为 main（或可通过 origin/HEAD 解析）
- 「有意义的变更」可通过关键词模式和文件变更特征进行合理识别
- 24 小时内的提交数量在合理范围内（数百条级别），不会因数量过大导致性能问题

## Acceptance Criteria

### AC-1: 仓库拉取与更新
- **Given**: 工具首次运行，本地无 repos 目录
- **When**: 执行工具
- **Then**: 自动克隆三个仓库到 repos 目录下，每个仓库目录名与仓库名一致
- **Verification**: `programmatic`
- **Notes**: 验证三个目录均存在且包含 .git 子目录

### AC-2: 时间窗口正确性
- **Given**: 工具在东八区任意时间点运行
- **When**: 计算分析时间窗口
- **Then**: since 时间为当前时间减去 24 小时，时区标记为 +08:00，与系统时间一致
- **Verification**: `programmatic`
- **Notes**: 通过打印日志验证起止时间格式正确且时区为东八区

### AC-3: 琐碎变更过滤
- **Given**: 存在标题为 "Fix typo in README"、"Remove trailing whitespace"、"Bump port revision" 的提交
- **When**: 工具进行过滤处理
- **Then**: 这些提交被标记为 trivial，不出现在最终报告中
- **Verification**: `programmatic`
- **Notes**: 可通过构造测试提交或单元测试验证

### AC-4: 安全类变更识别
- **Given**: 提交消息或正文中包含 "CVE-2024-12345"、"buffer overflow"、"privilege escalation"、"security advisory" 等关键词
- **When**: 工具进行分类
- **Then**: 该提交被归类为 security，并出现在「安全与依赖」板块
- **Verification**: `programmatic`

### AC-5: 稳定性类变更识别
- **Given**: 提交消息包含 "fix panic"、"resolve deadlock"、"memory leak"、"revert" 等关键词
- **When**: 工具进行分类
- **Then**: 该提交被归类为 stability，并出现在「稳定性与可靠性」板块
- **Verification**: `programmatic`

### AC-6: 重要合并/功能识别
- **Given**: 提交引入新驱动、新功能、新系统调用，或为大型 vendor import
- **When**: 工具进行分类
- **Then**: 该提交被归类为 feature，并出现在「重要合并」板块
- **Verification**: `programmatic`

### AC-7: 需要关注事项识别
- **Given**: 提交中包含 TODO/FIXME/HACK 标记，或大型重构涉及核心模块且无测试文件变更
- **When**: 工具进行风险分析
- **Then**: 该提交出现在「需要关注」板块，并说明风险原因
- **Verification**: `programmatic`

### AC-8: 输出格式规范
- **Given**: 存在有意义的变更
- **When**: 生成最终报告
- **Then**: 报告包含：标题（含日期）、覆盖时间范围说明、按主题组织的 4–8 条关键变更、需要关注部分（1–3 条）
- **Verification**: `human-judgment`
- **Notes**: 人工检查结构完整性、条目数量合理性、语言简洁性

### AC-9: 空结果输出
- **Given**: 过去 24 小时内无有意义的变更
- **When**: 生成最终报告
- **Then**: 输出文件内容仅为 "过去 24 小时内无重大变更记录。"
- **Verification**: `programmatic`

### AC-10: 文件输出
- **Given**: 工具运行完成
- **When**: 检查输出目录
- **Then**: 存在以当前日期命名的 .md 文件（如 2026-07-04.md），文件编码为 UTF-8
- **Verification**: `programmatic`

### AC-11: 错误处理与容错
- **Given**: 某一仓库因网络问题拉取失败
- **When**: 工具运行
- **Then**: 记录错误信息，跳过该仓库，继续处理其他仓库，不因单个仓库失败而整体崩溃
- **Verification**: `programmatic`

### AC-12: 主题归纳质量
- **Given**: 同一仓库内有多条内容相关的提交（如同一功能的多次提交）
- **When**: 工具进行主题归纳
- **Then**: 相关提交被合并为一条主题，而非逐条罗列
- **Verification**: `human-judgment`
- **Notes**: 人工评估归纳的合理性，避免过度合并或漏合并

## Open Questions
- [ ] 输出目录是否固定为当前目录下（当前脚本用 output/ 目录），还是直接输出到工作目录根？—— 暂定输出到 output/ 目录，与现有实现一致
- [ ] 仓库克隆深度：当前用 --depth 200，对于活跃仓库 24 小时内是否足够？—— 暂定保留 200，若不足再调整
- [ ] 是否需要支持指定日期回溯（而不仅是过去 24 小时）？—— 暂不支持，超出 MVP 范围
- [ ] freebsd-doc 仓库的变更是否需要降低权重（多数为文档修正）？—— 暂定与其他仓库一视同仁，由分类规则自然过滤
