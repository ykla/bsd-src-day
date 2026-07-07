# FreeBSD 自动化变更日志工具 Spec

## Why
工程团队需要一个自动化工具，每日从三个 FreeBSD 官方仓库中提取过去 24 小时的有意义变更，生成精炼摘要，便于快速浏览关键改动，而非逐条翻阅提交记录。

## What Changes
- 基于现有 `generate_changelog.py` 进行完善，确保其符合全部需求
- 输出文件直接写入工作区根目录 `年-月-日.md`（如 `2026-05-16.md`）
- 确保四个主题分区：重要合并、稳定性与可靠性、安全与依赖、待跟进事项
- 每个主题归纳为 4–8 条关键变更，重相关性而非完整性
- "需要关注"部分列出 1–3 个有风险或需后续行动的事项
- 无有意义变更时输出："过去 24 小时内无重大变更记录。"
- 使用东八区时区
- 仓库使用 git clone/fetch 拉取，使用 shallow clone 控制体积

## Impact
- Affected code: `generate_changelog.py`、`output/` 目录结构
- 输出路径变更：从 `output/YYYY-MM-DD.md` 改为根目录 `YYYY-MM-DD.md`

## ADDED Requirements

### Requirement: 仓库拉取
系统 SHALL 使用 git 从以下三个仓库拉取最新代码：
- `https://github.com/freebsd/freebsd-src`
- `https://github.com/freebsd/freebsd-doc`
- `https://github.com/freebsd/freebsd-ports`

#### Scenario: 首次运行
- **WHEN** 仓库目录不存在
- **THEN** 执行 `git clone --depth 200` 进行浅克隆

#### Scenario: 后续运行
- **WHEN** 仓库目录已存在
- **THEN** 执行 `git fetch` + `git reset --hard origin/main` 更新

### Requirement: 时间范围
系统 SHALL 使用东八区（UTC+8）计算过去 24 小时的时间范围，并在报告中注明。

### Requirement: 变更分类与过滤
系统 SHALL 将非琐碎提交分类为以下类别（按优先级排列）：
1. **安全与依赖**：安全补丁、CVE、依赖升级、风险配置变更
2. **稳定性与可靠性**：Bug 修复、崩溃修复、事故补丁、脆弱区域变更
3. **重要合并**：新能力、系统行为变更、用户侧功能影响
4. **待跟进事项**：包含 TODO/FIXME 的已合并代码、有发布风险的变更

#### Scenario: 琐碎提交过滤
- **WHEN** 提交消息仅涉及拼写、空白、样式等
- **THEN** 该提交 SHALL 被过滤掉，不出现在报告中

### Requirement: 报告输出格式
系统 SHALL 生成 Markdown 格式的变更日志，包含：
1. 覆盖日期范围
2. 按主题组织的关键变更（总计 4–8 条为宜）
3. 「需要关注」部分，列出 1–3 个有风险或需后续行动的事项
4. 无有意义变更时输出："过去 24 小时内无重大变更记录。"

#### Scenario: 有意义的变更
- **WHEN** 过去 24 小时内存在有意义的变更
- **THEN** 按主题分区输出，每条基于提交具体证据，不做推测

#### Scenario: 无有意义的变更
- **WHEN** 过滤后无有效提交
- **THEN** 输出单行："过去 24 小时内无重大变更记录。"

### Requirement: 输出文件路径
系统 SHALL 将变更日志写入工作区根目录下的 `YYYY-MM-DD.md` 文件。

#### Scenario: 文件命名
- **WHEN** 当前东八区日期为 2026-05-16
- **THEN** 输出文件名为 `2026-05-16.md`

## MODIFIED Requirements
_无_

## REMOVED Requirements
_无_
