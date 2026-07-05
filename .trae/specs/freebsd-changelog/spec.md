# FreeBSD 三仓库自动化变更日志工具 - 产品需求文档

## Overview
- **Summary**: 构建一个自动化变更日志整理工具，针对 FreeBSD 的三个核心仓库（freebsd-src、freebsd-doc、freebsd-ports），每天自动拉取过去 24 小时的提交，经过智能筛选和主题归类后，生成一份精炼、高价值的 Markdown 格式摘要报告，便于工程团队快速浏览当日重要变更。
- **Purpose**: 解决工程团队每日需要手动追踪多个大型仓库变更、信息过载的问题。通过自动化筛选和归类，将最有价值的变更以结构化方式呈现，节省信息获取时间，确保重要变更（尤其是安全、稳定性相关）不被遗漏。
- **Target Users**: FreeBSD 工程团队、内核/系统开发者、 ports 维护者、技术负责人

## Goals
- 自动拉取 freebsd-src、freebsd-doc、freebsd-ports 三个仓库的最新代码
- 智能筛选过去 24 小时内的"有意义"变更，剔除琐碎/常规提交
- 将变更按主题归类：重要合并、稳定性与可靠性、安全与依赖、待跟进事项
- 生成易于扫读的 Markdown 报告，按日期命名存储
- 支持东八区时区的日期计算
- 总关键变更条目控制在 4-8 条，需要关注事项 1-3 条

## Non-Goals (Out of Scope)
- 不提供 Web UI 或 API 服务，仅生成本地 Markdown 文件
- 不做代码质量评估或自动化审查
- 不集成 GitHub API（仅使用 git 命令行）
- 不做历史趋势分析或长期统计
- 不发送通知或推送（邮件、Slack 等）
- 不支持自定义仓库配置（固定三个 FreeBSD 仓库）

## Background & Context
- FreeBSD 项目有三个核心仓库，每日提交量较大，人工追踪成本高
- 现有基础脚本 `generate_changelog.py` 已实现基本框架，但在分类准确性、主题归纳、待跟进事项识别等方面有待完善
- 输出格式需进一步优化以符合"精炼、高价值、易扫读"的要求
- 技术约束：使用 Python + git 命令行，无外部 API 依赖

## Functional Requirements
- **FR-1**: 仓库管理——自动克隆（首次）或拉取更新三个 FreeBSD 仓库到本地
- **FR-2**: 时间窗口计算——以东八区（UTC+8）为基准，计算过去 24 小时的时间范围
- **FR-3**: 提交获取——从三个仓库中提取指定时间窗口内的所有提交信息（hash、作者、日期、标题、正文、修改文件列表）
- **FR-4**: 琐碎提交过滤——识别并过滤掉无实质意义的变更（拼写修复、空白字符、格式调整、版本号 bump 等）
- **FR-5**: 智能分类——将有效提交按类别分类：重要合并（新功能/新能力）、稳定性与可靠性（Bug 修复/脆弱区域）、安全与依赖（安全补丁/依赖升级）、待跟进事项
- **FR-6**: 相关性归纳——将相关联的提交归为同一主题组，而非逐条罗列
- **FR-7**: 报告生成——生成结构化的 Markdown 变更日志，包含日期范围、主题分区、需要关注部分
- **FR-8**: 文件输出——将报告写入 `YYYY-MM-DD.md` 文件
- **FR-9**: 空结果处理——如无有意义变更，输出"过去 24 小时内无重大变更记录。"

## Non-Functional Requirements
- **NFR-1**: 性能——完整运行（含 git 拉取）应在 5 分钟内完成
- **NFR-2**: 可靠性——git 操作失败时应有错误处理，不影响整体流程
- **NFR-3**: 可维护性——代码结构清晰，分类规则可扩展
- **NFR-4**: 输出质量——关键变更总数控制在 4-8 条，需要关注 1-3 条
- **NFR-5**: 准确性——每条陈述都基于提交或 PR 的具体证据，不做推测

## Constraints
- **Technical**: Python 3.7+，仅使用标准库 + git 命令行，不依赖 GitHub API 或第三方 Python 包
- **Business**: 仅针对 FreeBSD 三个指定仓库，时区固定为东八区
- **Dependencies**: 系统需安装 git，网络可访问 GitHub

## Assumptions
- 三个仓库的默认主分支为 `main`（如实际为 `master` 需调整）
- 24 小时窗口内的提交数量在 git --depth=200 的范围内（如超出需动态调整）
- 提交信息均为英文，分类模式基于英文关键词
- 工具每日运行一次，生成当日的变更日志

## Acceptance Criteria

### AC-1: 仓库拉取与更新
- **Given**: 三个 FreeBSD 仓库尚未克隆或已有旧版本
- **When**: 运行工具
- **Then**: 三个仓库均被克隆或更新到最新状态，本地有完整的仓库副本
- **Verification**: `programmatic`
- **Notes**: 首次运行克隆，后续运行 fetch + reset

### AC-2: 时间窗口准确性
- **Given**: 工具在东八区任意时间运行
- **When**: 计算时间范围
- **Then**: 起始时间为当前时间减去 24 小时，均以东八区时区计算，输出中注明时间范围
- **Verification**: `programmatic`

### AC-3: 提交获取完整性
- **Given**: 仓库中有过去 24 小时的提交
- **When**: 工具提取提交
- **Then**: 能获取所有三个仓库在时间窗口内的全部提交，包括 hash、作者、日期、标题、正文、文件列表
- **Verification**: `programmatic`

### AC-4: 琐碎提交过滤
- **Given**: 存在拼写修复、空白字符调整、纯格式修改等提交
- **When**: 工具进行过滤
- **Then**: 这些提交不进入最终报告
- **Verification**: `programmatic`

### AC-5: 重要合并识别
- **Given**: 存在引入新能力、新功能、新驱动、系统行为变化的提交
- **When**: 工具进行分类
- **Then**: 这些提交被归类到"重要合并"部分，简要说明意图和范围
- **Verification**: `programmatic`

### AC-6: 稳定性与可靠性识别
- **Given**: 存在 Bug 修复、panic/crash 修复、race condition 修复、涉及历史脆弱区域的提交
- **When**: 工具进行分类
- **Then**: 这些提交被归类到"稳定性与可靠性"部分
- **Verification**: `programmatic`

### AC-7: 安全与依赖识别
- **Given**: 存在 CVE 修复、安全补丁、依赖升级、重要配置变更的提交
- **When**: 工具进行分类
- **Then**: 这些提交被归类到"安全与依赖"部分
- **Verification**: `programmatic`

### AC-8: 待跟进事项识别
- **Given**: 存在包含 TODO/FIXME、缺少测试、有潜在回归风险的提交
- **When**: 工具进行分析
- **Then**: 这些提交被列入"需要关注"部分，标注原因
- **Verification**: `programmatic`

### AC-9: 相关变更归纳
- **Given**: 存在多个主题相关的提交
- **When**: 工具生成报告
- **Then**: 相关提交被归为一组，以主题形式呈现，而非逐条罗列
- **Verification**: `human-judgment`
- **Notes**: 归纳应基于关键词相似度和文件路径关联性

### AC-10: 输出格式规范
- **Given**: 工具运行完成
- **When**: 生成 Markdown 文件
- **Then**: 文件包含：日期范围标题、按主题组织的 4-8 条关键变更、需要关注部分（1-3 条）、结构清晰易扫读
- **Verification**: `human-judgment`

### AC-11: 空结果处理
- **Given**: 过去 24 小时无有意义变更
- **When**: 工具生成报告
- **Then**: 输出内容为"过去 24 小时内无重大变更记录。"
- **Verification**: `programmatic`

### AC-12: 文件输出
- **Given**: 工具运行成功
- **When**: 生成报告后
- **Then**: 在输出目录生成 `YYYY-MM-DD.md` 文件，编码为 UTF-8
- **Verification**: `programmatic`

## Open Questions
- [ ] 输出文件存放的具体目录？（现有代码使用 `output/` 目录，是否需要调整到项目根目录？）
- [ ] 三个仓库的主分支名是否均为 `main`？（freebsd-src 可能使用 `main`，但需确认）
- [ ] 是否需要支持指定日期运行，而非总是"过去 24 小时"？
- [ ] 报告语言为中文还是英文？（用户输入为中文，提交信息为英文）
