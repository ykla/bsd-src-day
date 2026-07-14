# FreeBSD 三仓库自动化变更日志工具 - Product Requirement Document

## Overview
- **Summary**: 构建一个自动化变更日志整理工具，针对 FreeBSD 三个核心仓库（freebsd-src、freebsd-doc、freebsd-ports），自动拉取过去 24 小时内的提交记录，经过智能分类和筛选后，生成一份精炼、高价值的每日变更摘要，便于工程团队快速浏览。
- **Purpose**: 解决工程团队每日需要从大量 FreeBSD 提交中筛选有价值信息的痛点，通过自动化分类和去噪，将每日数百条提交浓缩为 4–8 条关键变更主题，大幅降低信息获取成本。
- **Target Users**: FreeBSD 内核开发者、端口维护者、文档贡献者、系统工程师、技术负责人。

## Goals
- 自动从 GitHub 拉取三个 FreeBSD 仓库的最新提交
- 智能识别并过滤琐碎/常规变更（拼写修正、空格调整、版本号 bump 等）
- 按四大主题分类：重要合并、稳定性与可靠性、安全与依赖、待跟进事项
- 将相关变更归并为主题组，而非逐条罗列
- 以 Markdown 格式输出每日摘要文件（年-月-日.md）
- 使用东八区时区计算时间范围

## Non-Goals (Out of Scope)
- 不提供 Web 界面或 API 服务，仅为命令行工具
- 不进行代码层面的深度语义分析（仅基于提交消息和文件模式匹配）
- 不存储历史数据或提供趋势分析
- 不发送邮件/通知，仅生成文件
- 不对提交内容做翻译，保持原始英文提交信息
- 不支持自定义仓库配置（固定为三个 FreeBSD 仓库）

## Background & Context
- FreeBSD 项目有三个主要活跃仓库：src（内核与基础系统）、doc（文档）、ports（软件包）
- 三个仓库每日提交量较大，人工筛选费时且容易遗漏重要信息
- 现有 `generate_changelog.py` 提供了基础原型，但需要完善分类准确性和输出质量
- 工具以 Python 实现，依赖 git 命令行工具进行仓库操作

## Functional Requirements
- **FR-1**: 自动克隆或更新三个指定的 FreeBSD 仓库到本地
- **FR-2**: 获取过去 24 小时（以东八区为准）内的所有提交记录
- **FR-3**: 过滤琐碎变更（拼写、空格、缩进、minor fix、pkg-plist 等）
- **FR-4**: 按模式匹配将提交分类为：安全、稳定性、功能特性、依赖升级、含 TODO、其他
- **FR-5**: 判定提交的重要性（基于分类、变更文件类型、文件数量）
- **FR-6**: 将同一仓库中主题相关的提交归组
- **FR-7**: 生成结构清晰的 Markdown 摘要文件，包含日期范围和四个主题章节
- **FR-8**: 当无重大变更时，输出"过去 24 小时内无重大变更记录。"
- **FR-9**: 输出文件命名为 `年-月-日.md`（东八区当日日期）

## Non-Functional Requirements
- **NFR-1**: 首次运行（含克隆）应在 5 分钟内完成（取决于网络），后续增量运行应在 60 秒内完成
- **NFR-2**: 输出总条目数控制在 4–8 条主题，待跟进事项 1–3 条
- **NFR-3**: 代码不依赖外部 Python 第三方库，仅使用标准库和系统 git 命令
- **NFR-4**: 生成的 Markdown 文件易于人工扫读，结构清晰层级分明
- **NFR-5**: 工具在无网络或仓库不可达时应给出明确错误提示，不静默失败

## Constraints
- **Technical**: Python 3.7+，系统需安装 git，仅使用 Python 标准库
- **Business**: 输出必须基于实际提交证据，不做推测性描述
- **Dependencies**: git 命令行工具、GitHub 可访问性

## Assumptions
- 三个仓库的默认分支均为 `main`（如后续变更需调整）
- git fetch 使用 `--depth 200` 足以覆盖 24 小时提交量
- 提交消息以英文为主，模式匹配基于英文关键词
- 每日运行一次即可满足需求，不考虑更高频率
- 本地磁盘有足够空间存放三个仓库的浅克隆

## Acceptance Criteria

### AC-1: 仓库拉取与更新
- **Given**: 本地不存在或已存在仓库目录
- **When**: 运行工具
- **Then**: 三个仓库均被克隆或更新到最新状态，命令执行成功无报错
- **Verification**: `programmatic`
- **Notes**: 通过检查 git 命令退出码和仓库目录存在性验证

### AC-2: 时间范围准确（东八区）
- **Given**: 工具在任意时刻运行
- **When**: 计算时间范围
- **Then**: 起始时间为当前时间减去 24 小时，均以东八区（UTC+8）计算，并在输出中标注
- **Verification**: `programmatic`

### AC-3: 琐碎变更过滤
- **Given**: 包含拼写修正、空格调整、bump port revision 等提交
- **When**: 进行筛选
- **Then**: 这些琐碎变更被排除在最终摘要之外
- **Verification**: `programmatic`
- **Notes**: 可通过构造测试提交集验证过滤效果

### AC-4: 分类准确性
- **Given**: 各类典型提交（安全补丁、bug 修复、新功能、依赖升级、含 TODO）
- **When**: 执行分类
- **Then**: 每条提交被归入正确的类别，分类符合预定义模式
- **Verification**: `programmatic`
- **Notes**: 使用已知分类的提交样本进行测试

### AC-5: 相关变更归组
- **Given**: 同一仓库内多个主题相关的提交
- **When**: 生成摘要
- **Then**: 相关提交被归为同一组，避免逐条重复罗列
- **Verification**: `human-judgment`
- **Notes**: 人工评审归组结果的合理性

### AC-6: 输出格式合规
- **Given**: 工具正常运行完成
- **When**: 生成 Markdown 文件
- **Then**: 文件包含日期范围标注、按主题组织的 4–8 条关键变更、「需要关注」部分 1–3 条，整体结构清晰
- **Verification**: `human-judgment`
- **Notes**: 检查输出文件的结构、章节完整性和可读性

### AC-7: 无变更时的输出
- **Given**: 指定时间范围内无任何有意义变更
- **When**: 生成输出
- **Then**: 文件内容为"过去 24 小时内无重大变更记录。"
- **Verification**: `programmatic`

### AC-8: 文件命名与位置
- **Given**: 工具在某日运行
- **When**: 保存输出文件
- **Then**: 文件以 `年-月-日.md` 命名（东八区日期），保存在 output 目录下
- **Verification**: `programmatic`

## Open Questions
- [ ] freebsd-doc 仓库的默认分支是否为 main？（需确认，FreeBSD doc 仓库可能使用不同分支策略）
- [ ] freebsd-ports 是否使用 main 分支还是 master 分支？
- [ ] 是否需要支持增量深度自动调整（当 200 条提交不足覆盖 24 小时时）？
- [ ] 「重要合并」是否仅针对 src 仓库，还是三个仓库均适用？
