# FreeBSD 三仓库自动化变更日志工具 - 产品需求文档

## Overview
- **Summary**: 构建一个自动化工具，用于拉取并分析 FreeBSD 三个核心仓库（freebsd-src、freebsd-doc、freebsd-ports）过去 24 小时内的提交，生成精炼、高价值的变更摘要，便于工程团队快速浏览。
- **Purpose**: 解决工程团队每日需要花费大量时间浏览大量提交才能找出有价值变更的痛点，通过智能分类和过滤，提供高信噪比的每日摘要。
- **Target Users**: FreeBSD 工程团队、系统维护人员、开源贡献者

## Goals
- 自动拉取并更新三个 FreeBSD 仓库的最新代码
- 智能识别并过滤琐碎/常规变更
- 将有意义的变更按主题分类（重要合并、稳定性与可靠性、安全与依赖、待跟进事项）
- 输出易于扫读的 Markdown 格式每日报告
- 将报告保存为 `年-月-日.md` 文件

## Non-Goals (Out of Scope)
- 不提供 Web UI 或交互式界面
- 不提供邮件通知或推送功能
- 不进行代码质量或性能分析
- 不支持自定义仓库配置（固定三个 FreeBSD 仓库）
- 不提供历史数据回溯或趋势分析

## Background & Context
- 当前工作目录已存在基础实现 `generate_changelog.py`，具备仓库拉取、基础分类和 Markdown 输出能力
- 现有实现的模式匹配规则较简单，分类精度和摘要质量有待提升
- 输出格式和内容组织与用户需求存在差距
- 需要在现有基础上进行优化和完善

## Functional Requirements
- **FR-1**: 自动拉取/更新三个指定仓库（freebsd-src、freebsd-doc、freebsd-ports）的最新代码
- **FR-2**: 分析过去 24 小时（东八区时区）内的所有提交
- **FR-3**: 智能过滤琐碎/常规变更（拼写修正、空白字符调整、端口版本号回退等）
- **FR-4**: 将有意义变更按四个主题分类：重要合并、稳定性与可靠性、安全与依赖、待跟进事项
- **FR-5**: 将相关变更归纳为连贯的主题组，而非逐条罗列
- **FR-6**: 生成总计 4-8 条关键变更摘要
- **FR-7**: 生成「需要关注」部分，列出 1-3 个有风险或需后续行动的事项
- **FR-8**: 输出 Markdown 格式报告，注明覆盖的日期范围
- **FR-9**: 将报告保存为 `年-月-日.md` 文件
- **FR-10**: 如该时段内无有意义的变更，输出："过去 24 小时内无重大变更记录。"

## Non-Functional Requirements
- **NFR-1**: 执行效率：完整运行（含仓库拉取）应在 10 分钟内完成
- **NFR-2**: 准确性：分类准确率应达到 80% 以上（人工抽检标准）
- **NFR-3**: 可读性：输出报告应易于扫读，使用简洁语言和清晰结构
- **NFR-4**: 可维护性：代码结构清晰，分类规则易于扩展和调整

## Constraints
- **Technical**: Python 3 实现，使用 git 命令行进行仓库操作
- **Business**: 仅分析指定的三个 FreeBSD 仓库
- **Dependencies**: 依赖 git 命令行工具，无需额外 Python 第三方库

## Assumptions
- 运行环境已安装 git 和 Python 3
- 三个仓库的默认主分支为 `main`
- 东八区（UTC+8）为报告的时区基准
- 每日运行一次，生成当日报告

## Acceptance Criteria

### AC-1: 仓库拉取与更新
- **Given**: 工具首次运行或已有本地仓库
- **When**: 执行工具
- **Then**: 三个仓库均被克隆或更新到最新状态，本地仓库存在且代码为最新
- **Verification**: `programmatic`
- **Notes**: 可通过检查 repos 目录下是否存在三个仓库目录，以及 git log 最新提交时间来验证

### AC-2: 时间范围准确性
- **Given**: 工具在任意时刻运行
- **When**: 分析提交
- **Then**: 仅包含过去 24 小时内（东八区时区）的提交
- **Verification**: `programmatic`
- **Notes**: 提交时间应与 `git log --since` 的结果一致，时区为 UTC+8

### AC-3: 琐碎变更过滤
- **Given**: 存在拼写修正、空白字符调整等琐碎提交
- **When**: 工具进行过滤
- **Then**: 琐碎变更不出现在最终报告中
- **Verification**: `human-judgment`
- **Notes**: 人工审核报告中是否包含明显琐碎的变更

### AC-4: 分类准确性
- **Given**: 包含安全补丁、Bug 修复、新功能、依赖升级等各类提交
- **When**: 工具进行分类
- **Then**: 提交被正确归入相应主题类别
- **Verification**: `human-judgment`
- **Notes**: 人工抽检至少 20 条提交的分类是否准确

### AC-5: 输出格式规范
- **Given**: 工具成功运行
- **When**: 生成报告
- **Then**: 报告格式符合要求：包含日期范围、按主题组织、结构清晰
- **Verification**: `programmatic`
- **Notes**: 检查 Markdown 文件结构和内容

### AC-6: 关键变更数量控制
- **Given**: 有足够多的有意义变更
- **When**: 生成报告
- **Then**: 关键变更总数在 4-8 条之间
- **Verification**: `programmatic`
- **Notes**: 统计报告中除「需要关注」外的变更条目数

### AC-7: 需要关注事项
- **Given**: 存在包含 TODO/FIXME、缺少测试、有发布风险的变更
- **When**: 生成报告
- **Then**: 「需要关注」部分列出 1-3 个有风险或需后续行动的事项
- **Verification**: `human-judgment`
- **Notes**: 人工审核风险识别的合理性

### AC-8: 无变更时的输出
- **Given**: 过去 24 小时内无有意义的变更
- **When**: 生成报告
- **Then**: 输出内容为："过去 24 小时内无重大变更记录。"
- **Verification**: `programmatic`
- **Notes**: 可通过人为调整时间范围来测试

### AC-9: 输出文件命名
- **Given**: 工具在特定日期运行
- **When**: 保存报告
- **Then**: 文件名格式为 `年-月-日.md`（如 `2026-07-06.md`）
- **Verification**: `programmatic`
- **Notes**: 检查生成的文件名是否符合格式

### AC-10: 相关变更归组
- **Given**: 同一主题下有多条相关提交
- **When**: 生成报告
- **Then**: 相关变更被归纳为连贯的主题组，而非逐条罗列
- **Verification**: `human-judgment`
- **Notes**: 人工审核归组的合理性

## Open Questions
- 无（需求已明确）
