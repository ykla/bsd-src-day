# FreeBSD 三仓库每日变更日志工具 - 实施计划（任务分解与优先级）

## [x] Task 1: 对齐脚本行为与 PRD 要求（现有代码已完成）
- **Priority**: P0
- **Depends On**: None
- **Description**:
  - 确认 `generate_changelog.py` 已实现：三仓库拉取、东八区 24 小时窗口、主题分类、过滤琐碎变更、按主题归纳、`YYYY-MM-DD.md` 输出。
  - 关键实现位置：
    - 仓库初始化与更新：[init_repos](file:///workspace/generate_changelog.py#L67-L78)
    - 获取指定时间范围提交：[get_commits_since](file:///workspace/generate_changelog.py#L80-L102)
    - 分类与过滤：[classify_commit](file:///workspace/generate_changelog.py#L139-L166), [is_trivial](file:///workspace/generate_changelog.py#L117-L136), [is_significant](file:///workspace/generate_changelog.py#L169-L189)
    - 归纳与输出：[group_related](file:///workspace/generate_changelog.py#L214-L240), [generate_changelog](file:///workspace/generate_changelog.py#L243-L340)
- **Acceptance Criteria Addressed**: AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8
- **Test Requirements**:
  - `programmatic` TR-1.1: `python3 generate_changelog.py` 可成功执行，无异常退出。
  - `programmatic` TR-1.2: `/workspace/repos/` 下存在 `freebsd-src`、`freebsd-doc`、`freebsd-ports` 三个目录。
  - `programmatic` TR-1.3: `/workspace/output/YYYY-MM-DD.md` 存在且非空。
  - `programmatic` TR-1.4: 文件内字符串 "东八区" 出现。
  - `human-judgment` TR-1.5: 通读输出，主题组织合理，无明显琐碎条目混进。
- **Notes**: 若网络不可达 GitHub，任务视为受阻；需提示并手动干预。

## [ ] Task 2: 运行脚本生成当日输出
- **Priority**: P0
- **Depends On**: Task 1
- **Description**:
  - 在当前工作目录运行脚本，拉取三个仓库并分析过去 24 小时（东八区）变更。
  - 预期产物：`/workspace/output/2026-06-16.md`。
- **Acceptance Criteria Addressed**: AC-1, AC-2, AC-3, AC-6, AC-7
- **Test Requirements**:
  - `programmatic` TR-2.1: 脚本退出码 0，控制台打印「=== 完成 ===」。
  - `programmatic` TR-2.2: `/workspace/output/2026-06-16.md` 文件存在。
  - `programmatic` TR-2.3: 文件首行/开头含「覆盖时间范围：... (东八区)」或在无变更时为固定语句。
  - `human-judgment` TR-2.4: 文件整体结构与「重要合并 / 稳定性与可靠性 / 安全与依赖 / 需要关注」四分区模式一致（或在无变更时使用固定句）。
- **Notes**: 网络访问受限则本任务需人工重试。

## [ ] Task 3: 人工核查输出质量（相关性、可读性、证据性）
- **Priority**: P1
- **Depends On**: Task 2
- **Description**:
  - 检查输出 md 是否：1) 未混入拼写/缩进/风格类 trivial；2) 每条含 repo/作者证据；3) 「需要关注」项 <= 3。
- **Acceptance Criteria Addressed**: AC-4, AC-5, AC-6, AC-8
- **Test Requirements**:
  - `human-judgment` TR-3.1: 通读输出，判断 4–8 条主题条目且无噪音。
  - `human-judgment` TR-3.2: 每条陈述可追溯到具体仓库与作者，未见推测性语言。
  - `human-judgment` TR-3.3: 「需要关注」段落存在且数量合理。
