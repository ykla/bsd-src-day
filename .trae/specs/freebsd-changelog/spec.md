# FreeBSD 三仓库自动化变更日志 - Product Requirement Document

## Overview
- **Summary**: 基于 `freebsd-src`、`freebsd-doc`、`freebsd-ports` 三个 GitHub 仓库，每日自动拉取过去 24 小时内的提交，过滤掉琐碎改动，按主题进行归纳，并以 Markdown 文件输出一份精炼、可扫读的变更摘要，便于工程团队快速浏览。
- **Purpose**: 解决团队每日跨三个 FreeBSD 仓库手工汇总高价值变更信息时信息过载、遗漏重要补丁/安全修复等问题，提供一个可重复、可执行、面向扫读的摘要输出。
- **Target Users**: FreeBSD 相关工程团队、上游跟踪工程师、发布协调人员、安全值班人员。

## Goals
- 每日自动拉取三个仓库的最新提交，分析过去 24 小时（东八区）内的变更。
- 通过关键字/模式过滤与分类，输出高相关、高价值的变更摘要（4–8 条关键变更为佳）。
- 按「重要合并 / 稳定性与可靠性 / 安全与依赖 / 待跟进事项」四大主题组织。
- 将摘要写入 `YYYY-MM-DD.md` 文件，便于存档与归档。
- 在无有意义变更时明确告知「过去 24 小时内无重大变更记录。」

## Non-Goals (Out of Scope)
- 不替代官方 `NEWS` / `UPDATING` / Security Advisory 流程，仅做摘要辅助。
- 不做提交级别代码级审查或自动合入评估。
- 不做任何持久化数据库/索引，不保存长期历史聚合。
- 不处理 Git 以外的数据源（如 Bugzilla、Phabricator、邮件列表）。
- 不提供 Web UI，仅生成 Markdown 本地文件。

## Background & Context
- 现有一个 [generate_changelog.py](file:///workspace/generate_changelog.py) 脚本，实现了三个仓库的 `git clone/fetch`、提交抓取、分类（security/stability/feature/dependency）与摘要输出。
- 本 PRD 在现有脚本的基础上明确需求边界、验收标准与改进点，使其可以作为定时任务可靠运行。
- 时区采用东八区（UTC+8），日期范围在输出头部显式标注。

## Functional Requirements
- **FR-1 仓库同步**: 工具可按需对三个仓库执行浅克隆 (`--depth 200`) 或增量 `fetch`，指向默认的 `main`/`master` 主干；如本地已有仓库，则只增量更新。
- **FR-2 时间窗口筛选**: 基于 `git log --since` 筛选出「过去 24 小时内」的提交，窗口起止时间以当前运行时刻（东八区）计算，并在输出头部以 `YYYY-MM-DD HH:MM` 格式展示。
- **FR-3 提交内容提取**: 对每条提交抽取 sha1、作者、提交时间、首行 subject、完整 body、影响文件列表。
- **FR-4 琐碎过滤**: 通过 `TRIVIAL_PATTER` 与关键字（拼写/缩进/空白/pkg-plist/bump port revision 等）剔除常规维护性提交。
- **FR-5 分类与相关性判断**: 对每条提交进行分类（security / stability / feature / dependency / todo / other），并基于分类与影响文件数/文件类型判断是否为「有意义」变更。
- **FR-6 主题归纳与合并**: 相关/同源的提交（同仓库、同关键词 >= 2）合并展示，总关键条数控制在 4–8 条，单主题不超过 5 条。
- **FR-7 Markdown 输出结构**:
    1. 标题：`# FreeBSD 变更日志 - YYYY-MM-DD`
    2. **覆盖时间范围**：`since ~ now (东八区)`
    3. `## 重要合并`（feature）
    4. `## 稳定性与可靠性`（stability）
    5. `## 安全与依赖`（security + dependency）
    6. `## 其他值得关注的变更`（other，若仍有剩余）
    7. `## 需要关注`（todo / 潜在风险 / 缺少测试 / 发布风险 / 遗留 TODO，1–3 条）
- **FR-8 无变更输出**: 若过滤后无有意义提交，文件内容仅为 `过去 24 小时内无重大变更记录。\n`。
- **FR-9 文件命名与路径**: 输出文件名为 `YYYY-MM-DD.md`（东八区当日），写入 `output/` 目录。
- **FR-10 进度日志**: 运行过程中在标准输出打印关键步骤与统计（每仓库提交数、分类计数、最终有效提交数、输出文件路径）。

## Non-Functional Requirements
- **NFR-1 可重复性**: 在相同时间窗口对相同仓库状态运行，应产出一致的摘要（允许 git 远端变动造成的合理差异）。
- **NFR-2 健壮性**: `git` 命令失败时不应导致整个脚本崩溃，至少应打印错误并跳过该仓库继续处理其它仓库。
- **NFR-3 性能**: 在三个浅克隆（深度 200）的仓库上，单次分析应在数秒内完成（不含首次克隆网络耗时）。
- **NFR-4 可读/可扫**: 输出以 Markdown 格式，层级清晰，不使用复杂排版；每条陈述以 `- **[仓库名]** 摘要 — *作者*` 形式。
- **NFR-5 本地化语言**: 输出文本与日志标题采用简体中文（如「重要合并」「稳定性与可靠性」「需要关注」）。

## Constraints
- **Technical**: Python 3 标准库 (`subprocess`, `re`, `datetime`, `pathlib`, `collections`)；不引入第三方依赖。通过 `git` CLI 访问。
- **Business**: 无需鉴权访问公开仓库；不推送任何内容到 GitHub。
- **Dependencies**: 系统需安装 `git`；需要 HTTPS 访问 `github.com`。

## Assumptions
- 运行环境可访问外网并能执行 `git clone`/`git fetch`。
- 三个 FreeBSD 仓库的主干分支名为 `main` 或 `master`（脚本当前默认使用 `main`，若不存在需兜底到 `master`）。
- 脚本可在每天固定时间被调度工具调用（如 cron），无需自身内置调度。
- 提交分类依赖关键字模式匹配，准确率以「可用」为目标，允许少量漏判/错判，由人工二次审阅弥补。

## Acceptance Criteria

### AC-1: 三个仓库可同步/抓取
- **Given**: 本地 `repos/` 目录为空或部分存在
- **When**: 执行工具
- **Then**: 三个仓库均被克隆或增量 fetch，最终指向最新主干；单个仓库失败时其他仓库仍可处理
- **Verification**: `programmatic`

### AC-2: 时间窗口与时区正确
- **Given**: 当前时刻为东八区 `T`
- **When**: 工具分析提交
- **Then**: 仅包含 `T-24h` 至 `T` 期间的提交；输出头部显示此范围并标注「东八区」
- **Verification**: `programmatic`

### AC-3: 提交过滤与分类正确
- **Given**: 存在安全补丁、崩溃修复、新功能、依赖升级等多类提交
- **When**: 工具遍历并分类
- **Then**: 每条提交落入正确类别之一；典型的「fix typo/remove whitespace/bump port revision」被视为 trivial 并剔除
- **Verification**: `programmatic`（对一组构造用例断言分类结果） + `human-judgment`（抽样阅读实际摘要）

### AC-4: 摘要结构与条目数量
- **Given**: 过滤后存在有意义变更
- **When**: 生成 Markdown 文件
- **Then**: 文件包含标题、时间范围、四大主题（按实际情况），以及「需要关注」部分；关键变更总条数介于 4–8（若素材不足允许更少），每条有仓库标识与作者
- **Verification**: `human-judgment`

### AC-5: 无变更时的空输出
- **Given**: 窗口内无符合条件的提交或全部被过滤
- **When**: 生成 Markdown 文件
- **Then**: 文件仅包含文本「过去 24 小时内无重大变更记录。」
- **Verification**: `programmatic`

### AC-6: 文件命名与写入
- **Given**: 工具成功完成分析
- **When**: 写出结果
- **Then**: 在 `output/YYYY-MM-DD.md`（东八区当日）路径写入 UTF-8 编码 Markdown 文件，文件可被正常阅读
- **Verification**: `programmatic`

### AC-7: 进度日志与统计信息
- **Given**: 工具运行
- **When**: 浏览 stdout
- **Then**: 打印「每仓库提交数、分类统计、有效提交数、输出文件路径」关键信息
- **Verification**: `programmatic`

### AC-8: 相关变更加以合并
- **Given**: 同仓库存在多条主题相近（>= 2 个共同关键词）的提交
- **When**: 输出摘要
- **Then**: 这些提交被归并展示，不逐条罗列；若超过 3 条则提示「及其他 N 项相关变更」
- **Verification**: `human-judgment`

### AC-9: 「需要关注」段落的产生
- **Given**: 提交消息或 body 中存在 `TODO/FIXME/XXX/HACK/WORKAROUND` 等标记，或有明显未完成/占位说明
- **When**: 输出摘要
- **Then**: 在「需要关注」部分列出 1–3 条，并给出简短跟进建议
- **Verification**: `human-judgment`

### AC-10: 不引入第三方依赖
- **Given**: 仅使用 Python 3 标准库
- **When**: 在干净环境执行
- **Then**: 可直接运行，无 `pip install` 需求
- **Verification**: `programmatic`

## Open Questions
- [ ] 若仓库主干不是 `main` 而是 `master`（或在不同仓库使用不同默认分支），是否需要在脚本中加入分支探测/自动兜底？
- [ ] 对 `freebsd-ports` 中大量 `bump PORTREVISION`/`update pkg-plist` 提交，当前已有过滤；是否需要根据目录（例如 `security/`）额外提升优先级？
- [ ] 是否需要在输出中附上每条变更的 GitHub commit 链接以便快速跳转？当前仅给出仓库名与作者，未附链接。
- [ ] 当提交数量非常大时（如大规模 import），是否要对单个提交的文件列表做长度限制，避免输出膨胀？
