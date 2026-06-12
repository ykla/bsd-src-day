# FreeBSD 三仓库 24 小时自动化变更日志 - Implementation Plan

## [ ] Task 1: 规范化脚本结构与外部入口
- **Priority**: P0
- **Depends On**: None
- **Description**:
  - 清理 `/workspace/generate_changelog.py`，使其成为一个可直接运行的单文件脚本（纯 stdlib）。
  - 顶部加入 `#!/usr/bin/env python3` 并确保模块分区清晰（常量 / 工具函数 / 核心流程 / main）。
  - 确保全局常量 `REPOS` 包含三个仓库 URL 与短名，并定义工作目录、repos 目录、输出目录。
- **Acceptance Criteria Addressed**: AC-10, NFR-1
- **Test Requirements**:
  - `programmatic` TR-1.1: 在无虚拟环境的条件下执行 `python3 /workspace/generate_changelog.py --help` 或直接运行，不抛 `ImportError`。
  - `programmatic` TR-1.2: `REPOS` 列表长度为 3，且 `name` 字段依次为 `freebsd-src / freebsd-doc / freebsd-ports`。
- **Notes**: 不引入任何第三方依赖；保持脚本可单文件交付。

## [ ] Task 2: 实现浅克隆与增量更新
- **Priority**: P0
- **Depends On**: Task 1
- **Description**:
  - 在 `init_repos()` 中按三仓顺序处理：若 `repos/<name>` 不存在，则 `git clone --depth=200 <url>`；否则 `git fetch --depth=200` 并 `git reset --hard origin/main`。
  - 对失败场景添加 `try/except`，打印警告并继续处理下一个仓库。
  - 主分支回退逻辑：若 `origin/main` 不存在则尝试 `origin/master`。
- **Acceptance Criteria Addressed**: AC-2, NFR-2, NFR-4
- **Test Requirements**:
  - `programmatic` TR-2.1: 运行脚本后，`/workspace/repos/freebsd-src`、`/workspace/repos/freebsd-doc`、`/workspace/repos/freebsd-ports` 均存在且内部包含 `.git`。
  - `programmatic` TR-2.2: 脚本日志中至少打印三行含「Cloning/Updating」或中文对应字样的动作。

## [ ] Task 3: 东八区时间窗口与提交获取
- **Priority**: P0
- **Depends On**: Task 1
- **Description**:
  - 在 `generate_changelog()` 顶部显式构建 `tz = timezone(timedelta(hours=8))`，`now = datetime.now(tz)`，`since_date = now - timedelta(hours=24)`。
  - 使用 `git log --since=<ISO with +0800> --pretty=format:%H|%an|%ad|%s --date=iso-strict` 按仓库拉取 commit 列表。
  - 为每条 commit 额外拉取完整 body（`git log -1 --format=%B`）与影响文件（`git diff-tree --no-commit-id --name-only -r`）。
- **Acceptance Criteria Addressed**: AC-1, AC-3
- **Test Requirements**:
  - `programmatic` TR-3.1: `since_date` 与 `now` 时区均为 UTC+8；差值为 24h。
  - `programmatic` TR-3.2: 对每个 commit 对象，存在 `hash / author / date / message / body / files` 字段。

## [ ] Task 4: 过滤器与分类器实现
- **Priority**: P0
- **Depends On**: Task 3
- **Description**:
  - 维护 `TRIVIAL_PATTERNS`、`SECURITY_PATTERNS`、`STABILITY_PATTERNS`、`FEATURE_PATTERNS`、`DEPENDENCY_PATTERNS`、`TODO_PATTERNS` 六组正则。
  - `is_trivial(commit, repo)` 先过滤明显琐碎项；`classify_commit()` 按 security → stability → feature → dependency → todo 的优先级返回类别；无法归入则返回 `other`。
  - `is_significant()` 依据分类与文件扩展名/数量判断是否进入摘要。
- **Acceptance Criteria Addressed**: AC-4, AC-5, FR-5
- **Test Requirements**:
  - `programmatic` TR-4.1: message 为 `Fix typo in comment.` 的 commit `is_trivial` 返回 True。
  - `programmatic` TR-4.2: message 含 `Fix CVE-2026-0001 in ...` 的 commit，`classify_commit` 返回 `security`。
  - `programmatic` TR-4.3: 若仅修改 `README.md` 且未命中 feature 关键字，`is_significant` 返回 False。

## [ ] Task 5: 主题归纳与摘要生成
- **Priority**: P1
- **Depends On**: Task 4
- **Description**:
  - `group_related()` 对同一仓库下 message 关键词（长度≥4 的单词）重合≥2 的 commits 归组。
  - `generate_summary()` 生成单行摘要：`[repo] 简述 (顶层目录组) — 作者`；超过 120 字符截断。
  - 限制每个板块最多 5 条，总主题 4–8 条。
- **Acceptance Criteria Addressed**: AC-6, NFR-5
- **Test Requirements**:
  - `programmatic` TR-5.1: 对两条同仓库且 message 有 2 个以上共同长单词的 commit，`group_related` 将其归为同一组。
  - `programmatic` TR-5.2: 生成条目中出现 `[freebsd-src]`、`[freebsd-doc]` 或 `[freebsd-ports]` 前缀。

## [ ] Task 6: Markdown 文档生成与板块组织
- **Priority**: P0
- **Depends On**: Task 5
- **Description**:
  - 标题：`# FreeBSD 变更日志 - YYYY-MM-DD`。
  - 范围：`**覆盖时间范围**：since 至 now (东八区)`。
  - 板块顺序：重要合并（feature）→ 稳定性与可靠性（stability）→ 安全与依赖（security + dependency）→ 其他；最后追加「## 需要关注」（todo 或其它高风险条目）。
  - 若 `significant` 为空，输出单行文本「过去 24 小时内无重大变更记录。」。
  - 将最终内容写入 `/workspace/output/YYYY-MM-DD.md`（UTF-8）。
- **Acceptance Criteria Addressed**: AC-6, AC-7, AC-8, AC-9
- **Test Requirements**:
  - `programmatic` TR-6.1: 输出文件存在 `/workspace/output/YYYY-MM-DD.md`；`file` 或编码检测为 UTF-8。
  - `programmatic` TR-6.2: 文件包含标题、覆盖时间范围、至少一个主题板块与一个需要关注板块（或空输出单行文本）。
  - `programmatic` TR-6.3: 在空输入场景下，文件内容为严格一行中文。
  - `human-judgement` TR-6.4: 人工审阅 Markdown 层级与列表语法正确，可被常规渲染器正常显示。

## [ ] Task 7: 日志与可观测性
- **Priority**: P2
- **Depends On**: Task 2, Task 3, Task 6
- **Description**:
  - 脚本在关键节点打印「[1/2] 准备仓库...」「[2/2] 分析提交并生成报告...」以及三仓计数与过滤后有效提交数。
- **Acceptance Criteria Addressed**: NFR-3
- **Test Requirements**:
  - `programmatic` TR-7.1: stdout 输出至少包含一行 `=== FreeBSD 变更日志生成器 ===` 与一行最终输出路径提示。

## [ ] Task 8: 运行并生成本日 `YYYY-MM-DD.md`
- **Priority**: P0
- **Depends On**: Task 1–Task 7
- **Description**:
  - 在工作区实际运行脚本，生成当日（2026-06-12 东八区）的 Markdown 报告。
- **Acceptance Criteria Addressed**: AC-9, AC-10, AC-11
- **Test Requirements**:
  - `programmatic` TR-8.1: `/workspace/output/2026-06-12.md` 存在且非空（或为指定单行空输出文本）。
  - `human-judgement` TR-8.2: 生成的 Markdown 内容语言简洁、结构清晰、无语法错误。
