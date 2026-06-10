# FreeBSD 三仓库自动化变更日志工具 - 实施计划

## [ ] Task 1: 增强仓库同步的健壮性（容错 + 默认分支探测）
- **Priority**: P0
- **Depends On**: None
- **Description**: 
  - 修改 `init_repos`：在 `git reset --hard origin/main` 失败时尝试 `origin/master` 作为回退。
  - 对每个 `run_cmd` 调用添加 `try/except` 保护；单个仓库 fetch 失败时打印 `WARN` 并继续使用本地现有数据，不抛异常。
  - 对 `--depth 200` 的 fetch 如命中范围不足，可退化为不限深度的 fetch。
- **Acceptance Criteria Addressed**: AC-1, AC-10
- **Test Requirements**:
  - `programmatic` TR-1.1: 在无网络环境下运行脚本，三个仓库尚未 clone 时能打印警告且不抛未处理异常；已 clone 的仓库在 fetch 失败时继续处理。
  - `programmatic` TR-1.2: 将一个仓库本地配置为非 main 分支，脚本应能 fallback 到 origin/master 并成功 reset。
- **Notes**: 保持现有 `REPOS_DIR` 目录结构不变。

## [ ] Task 2: 修复提交解析与时间窗口（东八区 strftime）
- **Priority**: P0
- **Depends On**: None
- **Description**: 
  - `datetime` 显式使用 `Asia/Shanghai` 等效 tzinfo（`timezone(timedelta(hours=8))`）。
  - `git log --since` 的时间字符串使用严格 ISO8601 带偏移格式，避免 git 在不同 locale 下的解析差异。
  - `get_commits_since` 对 `|` 分隔符的边界情况做保护（subject 含 `|` 时用 `split("|", 3)` 已 OK；保留现状但要加空行跳过）。
- **Acceptance Criteria Addressed**: AC-2, AC-9
- **Test Requirements**:
  - `programmatic` TR-2.1: 在脚本中打印 `since_date` 时，输出形如 `2026-06-09T10:00:00+08:00`。
  - `programmatic` TR-2.2: 对一个包含 `|` 的异常 subject 的假提交，解析不抛异常。

## [ ] Task 3: 修订分类优先级与关键词覆盖
- **Priority**: P0
- **Depends On**: Task 2
- **Description**: 
  - 明确 `CATEGORY_ORDER` 命中即止：security → stability → feature → dependency；`todo` 只在未命中以上任何类别时使用。
  - 扩充关键词：`panic`、`use-after-free`、`double-free`、`out-of-bounds`、`MFC`（合并到稳定分支）、`vendor import`、`bump PORTVERSION`、`deprecate port` 等 FreeBSD 特有信号。
  - `classify_commit` 中把 `CVE-YYYY-NNNN` 优先标记为 security。
- **Acceptance Criteria Addressed**: AC-4, AC-5
- **Test Requirements**:
  - `programmatic` TR-3.1: 构造一条 body 含 `CVE-2024-9999` 的提交，分类结果 == `security`。
  - `programmatic` TR-3.2: 构造一条 body 同时含 `TODO` 和 `CVE-...` 的提交，分类结果应为 `security` 而非 `todo`。
  - `programmatic` TR-3.3: 构造一条 subject 为 `MFC after: 1 week: Fix ...` 的提交，至少能被 stability 命中。

## [ ] Task 4: 严格过滤 trivial 与判定"有意义"
- **Priority**: P1
- **Depends On**: Task 3
- **Description**: 
  - 扩展 `TRIVIAL_PATTERNS`：排除 `Remove trailing whitespace`、`Regen`、纯翻译/doc 的单字修正（对 freebsd-doc 仓库放宽—允许文档结构调整）。
  - `is_significant` 增加：在 src 仓库命中 `sys/`、`lib/libc/`、`stand/`、`bin/` 等高风险目录即视为有意义。
  - ports 仓库中版本升级（带 `PORTVERSION` 或 `update to`）视为 dependency 类，不视为 trivial；单纯 `bump port revision`（仅 PORTREVISION 递增）仍视为 trivial。
- **Acceptance Criteria Addressed**: AC-3, AC-5
- **Test Requirements**:
  - `programmatic` TR-4.1: subject 为 `Fix typo` 且无其他关键词 → trivial。
  - `programmatic` TR-4.2: subject 为 `update foo to 1.2.3`（ports）→ 归类为 dependency 且视为有意义。

## [ ] Task 5: 修复 Markdown 生成逻辑（sections + 条目数限制）
- **Priority**: P0
- **Depends On**: Task 4
- **Description**: 
  - 修复当前 `write_section` 中 `max_items_per_section` 未被使用的问题：每节最多展示 8 条（组或单项），超出在末尾加 `_...以及 N 条未展示的相关变更_` 提示。
  - 修复 `sections_written` 上限：最多 4 个主题节（重要合并 / 稳定性与可靠性 / 安全与依赖 / 其他值得关注）。
  - "需要关注"独立渲染，不计入 `sections_written`；最多 3 条 todo 条目。
  - 当 `significant` 列表非空但最终任何主题条目为 0 时，仍保留"其他值得关注的变更"以保证最小可读内容。
- **Acceptance Criteria Addressed**: AC-6, AC-7
- **Test Requirements**:
  - `programmatic` TR-5.1: 伪造 20 条 feature 提交，最终输出该节 ≤ 8 条且末尾有"未展示"提示。
  - `programmatic` TR-5.2: 伪造同时包含 feature/stability/security/dependency/other 五类，最终二级主题节数 ≤ 4。
  - `programmatic` TR-5.3: 伪造 5 条 todo 提交，"需要关注"小节仅显示 3 条。
  - `human-judgement` TR-5.4: 审阅最终 Markdown 是否结构清晰、可扫读且不超过 200 行。（Rubric：存在至少 1 个二级标题 + 每个小节使用 `-` 列表 + 整体行号 < 200）

## [ ] Task 6: 空输出与文件命名
- **Priority**: P0
- **Depends On**: Task 5
- **Description**: 
  - 空输出文案统一为 `"过去 24 小时内无重大变更记录。\n"`；禁止写入多余空节。
  - 输出文件使用 `BASE_DIR / "output" / f"{now.strftime('%Y-%m-%d')}.md"`；`output/` 目录若不存在则创建。
- **Acceptance Criteria Addressed**: AC-8, AC-9
- **Test Requirements**:
  - `programmatic` TR-6.1: 当 `significant == []` 时，写出文件内容仅为上述一行 + 换行。
  - `programmatic` TR-6.2: 输出文件存在且文件名形如 `YYYY-MM-DD.md`，`cat` 第一行或整文件为上述一行。

## [ ] Task 7: 日志输出与脚本主流程清理
- **Priority**: P2
- **Depends On**: Task 1
- **Description**: 
  - 主流程保持两阶段（`[1/2] 准备仓库` / `[2/2] 分析提交并生成报告`）并打印各仓库总提交数、过滤后有效提交数、分类统计。
  - 结束时打印输出文件绝对路径，便于 CI 拾取。
- **Acceptance Criteria Addressed**: AC-10
- **Test Requirements**:
  - `programmatic` TR-7.1: 运行后 stdout 最后一行包含输出文件的绝对路径。

## [ ] Task 8: 端到端试运行与真实数据冒烟
- **Priority**: P0
- **Depends On**: Task 1-7
- **Description**: 
  - 真机运行一次 `python3 generate_changelog.py`，完成三仓库同步与报告生成。
  - 检查 `output/YYYY-MM-DD.md` 存在且内容不空（如当日确实无有效变更则仅含提示行）。
- **Acceptance Criteria Addressed**: AC-1 ~ AC-10
- **Test Requirements**:
  - `programmatic` TR-8.1: 脚本能跑完且 exit code == 0。
  - `programmatic` TR-8.2: `output/2026-06-10.md` 存在（以东八区当日为基准）。
  - `human-judgement` TR-8.3: 人审该 Markdown 内容是否满足可扫读 + 主题清晰 + 条目 ≤ 8 的要求。
