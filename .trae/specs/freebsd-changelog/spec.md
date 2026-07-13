# FreeBSD 自动化变更日志工具 - 产品需求文档

## Overview
- **Summary**: 一个自动化工具，用于从三个 FreeBSD GitHub 仓库（freebsd-src、freebsd-doc、freebsd-ports）拉取过去 24 小时的提交，并生成精炼、高价值的变更摘要。
- **Purpose**: 帮助工程团队快速浏览关键变更，减少信息过载，提高对重要改动的感知效率。
- **Target Users**: FreeBSD 工程团队成员、维护者、贡献者

## Goals
- 自动拉取三个指定仓库的最新提交
- 过滤琐碎变更，识别有意义的改动
- 按主题分类组织变更（重要合并、稳定性、安全依赖、待跟进）
- 生成符合指定格式的 Markdown 变更日志文件
- 使用东八区时间计算 24 小时范围

## Non-Goals (Out of Scope)
- 不包含 PR 评论或讨论内容
- 不生成完整的逐行变更记录
- 不发送通知或告警
- 不支持自定义仓库列表
- 不提供 Web UI 界面

## Background & Context
- 现有代码已实现基本功能：仓库克隆/更新、提交获取、分类过滤、摘要生成
- 需要验证现有实现是否完全符合用户要求的输出格式和内容覆盖
- 输出文件应保存为 `YYYY-MM-DD.md` 格式

## Functional Requirements
- **FR-1**: 自动初始化/更新三个 FreeBSD 仓库（freebsd-src、freebsd-doc、freebsd-ports）
- **FR-2**: 获取过去 24 小时（东八区）内的所有提交
- **FR-3**: 过滤掉琐碎或常规变更（如拼写修正、空白字符清理等）
- **FR-4**: 将变更分类为：重要合并、稳定性与可靠性、安全与依赖、待跟进事项
- **FR-5**: 将相关变更归纳为连贯主题，而非逐条罗列
- **FR-6**: 生成包含日期范围、主题分类（4-8条）、需要关注部分（1-3条）的 Markdown 输出
- **FR-7**: 如无有意义变更，输出"过去 24 小时内无重大变更记录。"

## Non-Functional Requirements
- **NFR-1**: 处理速度应在合理范围内（< 2 分钟完成分析）
- **NFR-2**: 输出格式符合用户指定的结构和语言要求
- **NFR-3**: 使用 git shallow clone 减少带宽和存储消耗

## Constraints
- **Technical**: Python 3.x, git 命令行工具
- **Dependencies**: 外部 git 命令、网络访问 GitHub
- **Timezone**: 东八区 (UTC+8)

## Assumptions
- git 命令行工具已安装且可用
- 网络可访问 GitHub
- 仓库分支为 `main`

## Acceptance Criteria

### AC-1: 仓库初始化与更新
- **Given**: 工具首次运行或仓库已有本地副本
- **When**: 执行工具
- **Then**: 自动克隆新仓库或更新现有仓库到最新状态
- **Verification**: `programmatic`

### AC-2: 时间范围计算
- **Given**: 当前时间为东八区时间
- **When**: 执行工具
- **Then**: 正确获取过去 24 小时内的提交
- **Verification**: `programmatic`

### AC-3: 琐碎变更过滤
- **Given**: 存在包含拼写修正、空白字符清理等琐碎提交
- **When**: 执行工具
- **Then**: 这些提交被过滤，不进入最终输出
- **Verification**: `human-judgment`

### AC-4: 变更分类准确性
- **Given**: 提交信息包含安全、稳定性、特性相关关键词
- **When**: 执行工具
- **Then**: 提交被正确分类到对应类别
- **Verification**: `human-judgment`

### AC-5: 输出格式符合要求
- **Given**: 有意义变更存在
- **When**: 执行工具
- **Then**: 生成的 Markdown 文件包含日期范围、4-8 条关键变更、1-3 条需要关注事项
- **Verification**: `human-judgment`

### AC-6: 无变更时的输出
- **Given**: 过去 24 小时内无有意义变更
- **When**: 执行工具
- **Then**: 输出"过去 24 小时内无重大变更记录。"
- **Verification**: `programmatic`

### AC-7: 输出文件命名
- **Given**: 工具成功执行
- **When**: 生成变更日志
- **Then**: 文件命名为 `YYYY-MM-DD.md` 并保存在 output 目录
- **Verification**: `programmatic`

## Open Questions
- [ ] 是否需要支持其他分支（如 stable/14）？
- [ ] 是否需要排除特定文件模式或目录？
- [ ] 是否需要保留完整的提交历史（目前使用 --depth 200）？