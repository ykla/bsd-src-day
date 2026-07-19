# FreeBSD 三仓库自动化变更日志工具 - Product Requirement Document

## Overview
- **Summary**: 自动化工具，每日拉取 freebsd-src、freebsd-doc、freebsd-ports 三个 GitHub 仓库，分析过去 24 小时内的提交，生成精炼、高价值的变更摘要 Markdown 文件，便于工程团队快速浏览有意义的变更。
- **Purpose**: 解决每日人工追踪多个大型仓库变更成本高、信息过载的问题，通过智能分类和筛选，仅呈现高相关性、高价值的变更条目，节省工程师时间。
- **Target Users**: FreeBSD 工程团队、内核开发者、ports 维护者、关注 FreeBSD 生态的技术人员。

## Goals
- 自动拉取并同步三个 FreeBSD 仓库的最新代码
- 智能识别并过滤琐碎/常规变更，只保留有意义的提交
- 按「重要合并」「稳定性与可靠性」「安全与依赖」「待跟进事项」四大主题归类
- 将相关变更归纳为连贯主题，而非逐条罗列
- 输出格式易于扫读，总条目控制在 4-8 条关键变更
- 输出文件命名为 `年-月-日.md`（东八区日期）
- 时区使用东八区（UTC+8）

## Non-Goals (Out of Scope)
- 不提供 Web UI 或 API 服务，仅生成静态 Markdown 文件
- 不进行代码质量评审或性能分析
- 不追踪 issue 或 PR 讨论，仅基于 git 提交内容分析
- 不支持自定义仓库配置（固定三个 FreeBSD 仓库）
- 不提供历史回溯或多日对比功能
- 不发送邮件/消息通知

## Background & Context
- 现有基础实现位于 [generate_changelog.py](file:///workspace/generate_changelog.py)，已具备仓库拉取、基本分类和 Markdown 输出能力
- 现有实现存在的不足：
  - 条目数量未做精简，可能输出过多信息
  - 主题归纳较简单，未形成连贯叙述
  - 「需要关注」部分识别逻辑较弱
  - 输出路径和命名需对齐用户要求
  - 缺乏对变更重要性的加权评分机制
- 三个仓库特性差异较大：
  - freebsd-src：内核与基础系统，提交通常影响重大
  - freebsd-doc：文档仓库，变更重要性普遍较低
  - freebsd-ports：软件包仓库，提交量大但单条影响范围有限

## Functional Requirements
- **FR-1**: 自动克隆或更新三个指定 GitHub 仓库（freebsd-src、freebsd-doc、freebsd-ports）
- **FR-2**: 提取过去 24 小时（东八区计算）内的所有提交
- **FR-3**: 过滤琐碎变更（拼写修正、空白调整、版本号 bump 等）
- **FR-4**: 对有意义的提交进行分类：重要合并、稳定性与可靠性、安全与依赖
- **FR-5**: 识别需要关注的事项（缺少测试、有发布风险、含 TODO/FIXME、潜在回归）
- **FR-6**: 将相关提交归纳为主题组，每组用连贯语言描述
- **FR-7**: 控制输出总量：关键变更 4-8 条，需要关注 1-3 条
- **FR-8**: 生成 Markdown 文件，命名为 `YYYY-MM-DD.md`（东八区日期），保存至工作目录
- **FR-9**: 如无有意义变更，输出「过去 24 小时内无重大变更记录。」

## Non-Functional Requirements
- **NFR-1**: 性能：完整运行（含仓库更新）不超过 10 分钟
- **NFR-2**: 可靠性：仓库更新失败时应能优雅降级（使用本地已有数据）并给出提示
- **NFR-3**: 可维护性：分类规则和过滤模式集中定义，易于调整
- **NFR-4**: 可重复性：同一时段多次运行应产出一致结果
- **NFR-5**: 资源占用：磁盘占用控制在 5GB 以内（三个仓库浅克隆）

## Constraints
- **Technical**: 
  - 语言：Python 3（与现有实现一致）
  - 仅使用 git 命令行和 Python 标准库，不引入额外依赖
  - 运行环境为 Linux
- **Business**: 
  - 仅分析公开仓库，无需认证
  - 输出语言为中文
- **Dependencies**: 
  - git 命令行工具
  - Python 3.7+

## Assumptions
- 三个仓库的默认分支均为 `main`（如非则需调整）
- 使用 `git fetch --depth` 浅克隆即可满足 24 小时分析需求
- 提交信息以英文为主，模式匹配基于英文关键词
- 东八区日期即为输出文件的日期基准

## Acceptance Criteria

### AC-1: 仓库同步与提交提取
- **Given**: 工具已安装，git 可用
- **When**: 运行工具
- **Then**: 三个仓库被克隆或更新到最新状态，成功提取过去 24 小时的提交列表
- **Verification**: `programmatic`
- **Notes**: 验证 git log --since 输出的时间范围正确

### AC-2: 琐碎变更过滤
- **Given**: 存在拼写修正、空白调整、纯版本号 bump 等提交
- **When**: 工具分析这些提交
- **Then**: 这些提交被正确过滤，不出现在最终输出中
- **Verification**: `programmatic`
- **Notes**: 可通过构造测试提交验证过滤逻辑

### AC-3: 四大主题分类
- **Given**: 包含安全补丁、bug 修复、新功能、依赖升级的混合提交集
- **When**: 工具进行分类
- **Then**: 每条提交被归入正确的主题类别（安全与依赖、稳定性与可靠性、重要合并）
- **Verification**: `programmatic`
- **Notes**: 分类优先级：安全 > 稳定性 > 功能 > 依赖

### AC-4: 待跟进事项识别
- **Given**: 提交信息或 diff 中包含 TODO/FIXME、或标记了潜在风险
- **When**: 工具扫描提交
- **Then**: 这些提交被识别并列入「需要关注」部分
- **Verification**: `programmatic`
- **Notes**: 数量控制在 1-3 条

### AC-5: 输出条目数量控制
- **Given**: 当日有大量有意义的提交
- **When**: 工具生成输出
- **Then**: 关键变更总数控制在 4-8 条，需要关注 1-3 条
- **Verification**: `programmatic`

### AC-6: 主题归纳而非逐条罗列
- **Given**: 同一子系统/模块有多个相关提交
- **When**: 工具组织输出
- **Then**: 相关提交被归纳为一条主题，用连贯语言描述范围和意图
- **Verification**: `human-judgment`
- **Notes**: 评审输出是否具有可读性和叙事性

### AC-7: 输出格式与命名
- **Given**: 工具运行完成
- **When**: 查看输出结果
- **Then**: 文件名为 `YYYY-MM-DD.md`（东八区日期），内容包含日期范围、四大主题章节、需要关注章节
- **Verification**: `programmatic`

### AC-8: 空变更日处理
- **Given**: 过去 24 小时无有意义变更
- **When**: 工具生成输出
- **Then**: 文件内容为「过去 24 小时内无重大变更记录。」
- **Verification**: `programmatic`

### AC-9: 时区正确性
- **Given**: 工具运行于任意时区的服务器
- **When**: 计算时间范围和输出日期
- **Then**: 始终以东八区（UTC+8）为基准
- **Verification**: `programmatic`

## Open Questions
- [ ] 输出文件应存放于工作目录根目录还是特定子目录？（假设：根目录）
- [ ] freebsd-doc 仓库的变更是否需要降低权重？（假设：是，文档变更默认优先级较低）
- [ ] 是否需要保留原始提交列表供审计？（假设：不需要，仅输出精炼摘要）
