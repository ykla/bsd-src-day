# FreeBSD Changelog Consolidation Tool Spec

## Why
工程团队需要高效地了解 freebsd-src、freebsd-doc 和 freebsd-ports 三个仓库在过去 24 小时内的重要变更，无需手动逐个仓库查看。现有方法要么信息过载（所有提交），要么信息不足（仅关注高亮），需要一个平衡的工具来提炼关键变更。

## What Changes
- 开发一个自动化工具，克隆/更新三个 FreeBSD 仓库
- 分析过去 24 小时内（东八区时区）的所有提交
- 按照四个主题分类组织变更：重要合并、稳定性与可靠性、安全与依赖、需要关注
- 生成精炼的 Markdown 格式报告
- 输出到按日期命名的文件夹中（如 `2026-05-16.md`）

## Impact
- 新增能力：自动化 changelog 生成
- 辅助脚本：shell 脚本或 Python 脚本（待定）
- 输出文件：按日期组织的 Markdown 文件

## ADDED Requirements

### Requirement: 仓库同步
系统 SHALL 能够同步三个 FreeBSD 仓库（freebsd-src、freebsd-doc、freebsd-ports）

#### Scenario: 首次运行
- **WHEN** 工具首次运行
- **THEN** 克隆所有三个仓库到本地

#### Scenario: 后续运行
- **WHEN** 工具已存在仓库目录
- **THEN** 更新现有仓库而非重新克隆

### Requirement: 变更分析
系统 SHALL 能够分析过去 24 小时内（东八区时区）的提交

#### Scenario: 获取时间范围
- **WHEN** 分析提交
- **THEN** 计算准确的 24 小时时间窗口（使用 Asia/Shanghai 时区）

### Requirement: 变更分类
系统 SHALL 能够将提交分类到四个主题：

#### Scenario: 分类重要合并
- **WHEN** 发现引入新能力、改变系统行为或影响用户侧功能的合并
- **THEN** 将其归类到「重要合并」

#### Scenario: 分类稳定性与可靠性
- **WHEN** 发现 Bug 修复、事故相关补丁或涉及脆弱区域的变更
- **THEN** 将其归类到「稳定性与可靠性」

#### Scenario: 分类安全与依赖
- **WHEN** 发现安全补丁、依赖升级或配置变更
- **THEN** 将其归类到「安全与依赖」

#### Scenario: 分类需要关注
- **WHEN** 发现缺少测试、发布风险、潜在回归或 TODO
- **THEN** 将其归类到「需要关注」

### Requirement: 报告生成
系统 SHALL 能够生成 Markdown 格式的报告

#### Scenario: 正常输出
- **WHEN** 存在有意义的变更
- **THEN** 生成包含日期范围、分类内容的 Markdown 文件

#### Scenario: 无重大变更
- **WHEN** 过去 24 小时内无重大变更
- **THEN** 输出「过去 24 小时内无重大变更记录。」

### Requirement: 输出位置
系统 SHALL 将报告输出到指定目录

#### Scenario: 文件命名
- **WHEN** 生成报告
- **THEN** 创建 `年-月-日.md` 格式的文件

## MODIFIED Requirements
无

## REMOVED Requirements
无
