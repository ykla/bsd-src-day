# FreeBSD 三个仓库自动化变更日志整理工具 - The Implementation Plan (Decomposed and Prioritized Task List)

## [ ] Task 1: 命令行入口与运行时配置
- **Priority**: P0
- **Depends On**: None
- **Description**:
  - 在 [generate_changelog.py](file:///workspace/generate_changelog.py) 中引入 `argparse`，支持 `--date`、`--hours`、`--output-dir`、`--repos-dir`、`--branch`、`--depth` 等参数。
  - 构造统一的 `Config` 对象（命名元组或数据类）传递给各阶段函数，避免在函数间通过全局变量传递路径与分支。
  - 默认参数与当前脚本行为保持兼容（`--hours 24`、`--branch main`、`--depth 200`）。
- **Acceptance Criteria Addressed**: AC-2, AC-8
- **Test Requirements**:
  - `programmatic` TR-1.1: `python3 generate_changelog.py --date 2026-05-15 --hours 48 --output-dir /tmp/out --repos-dir /tmp/repos` 能够解析参数并传递到内部函数，生成文件路径 `/tmp/out/2026-05-15.md`。
  - `programmatic` TR-1.2: 不传任何参数时，`Config` 对象使用默认值 24 小时、当前日期、`output/`、`repos/`、`main`、200。
- **Notes**: 保留东八区时区逻辑；`--date` 的解析必须以「东八区当日 00:00」为 since 锚点。

## [ ] Task 2: 仓库初始化与更新的健壮化
- **Priority**: P0
- **Depends On**: Task 1
- **Description**:
  - 将 `init_repos()` 重构为 `ensure_repo_updated(config, repo)`，单仓库粒度调用。
  - 任何单仓库的 `git clone` / `git fetch` / `git reset` 失败：
    - 将错误信息写入 stderr（包含退出码与 stderr 文本）；
    - 用一个 `failures` 列表累积失败仓库名；
    - 其它仓库继续执行。
  - 主流程在最终阶段若 `failures` 非空，返回非零退出码。
- **Acceptance Criteria Addressed**: AC-1, AC-9
- **Test Requirements**:
  - `programmatic` TR-2.1: 人为将某个仓库名改为不存在的 URL 后运行，脚本不得崩溃；stderr 中能看到该仓库失败；其它两个仓库仍被分析；脚本以非零退出码结束。
  - `programmatic` TR-2.2: 正常联网下首次运行（清理 `repos/`）能创建三个目录，后续运行能成功 `fetch`。
- **Notes**: 运行日志保留至 stdout，便于 cron 场景直接重定向。

## [ ] Task 3: 时间窗口与 `git log` 参数修正
- **Priority**: P0
- **Depends On**: Task 1
- **Description**:
  - `since_date = anchor - timedelta(hours=N)`；其中 `anchor` 在默认模式下为东八区当前时间，在 `--date` 模式下为东八区当日 00:00。
  - 传入 `git log --since` 的字符串必须包含 `+0800` 偏移，格式为 `%Y-%m-%dT%H:%M:%S%z`。
  - 输出文件名以 `anchor` 的 `YYYY-MM-DD`（东八区）为准。
- **Acceptance Criteria Addressed**: AC-2, AC-8
- **Test Requirements**:
  - `programmatic` TR-3.1: 运行脚本并检查最终 Markdown 顶部时间范围是否包含 `(东八区)` 字样与 `+0800` 偏移的时间字符串。
  - `programmatic` TR-3.2: 使用 `--date 2026-05-15` 时，文件名必须为 `2026-05-15.md`，`git log --since` 实际参数解析为 `2026-05-14T00:00:00+0800`。
- **Notes**: 需注意 `datetime` 在 Python 下 `%z` 对非感知对象无效；所有时间必须带 `timezone(timedelta(hours=8))`。

## [ ] Task 4: 分类与过滤模式的规范化
- **Priority**: P0
- **Depends On**: Task 1
- **Description**:
  - 统一「先过滤琐碎、再分类」为「先分类（拿到安全等强信号），再对低优先级的 other 类做琐碎判断」，以避免包含 `CVE` 但消息以 `fix typo ...` 开头的提交被误删。
  - 将 `TRIVIAL_PATTERNS` 与 ports 专用琐碎关键词抽象为常量列表并集中管理。
  - `classify_commit()` 按优先级 `security > stability > feature > dependency > todo > other`，命中即返回，不再继续。
- **Acceptance Criteria Addressed**: AC-3, AC-4
- **Test Requirements**:
  - `programmatic` TR-4.1: 构造一条提交消息为 "fix typo in comment - CVE-2026-9999 advisory"；分类结果必须是 `security`；**不**被 `is_trivial()` 过滤。
  - `programmatic` TR-4.2: 提交消息 "bump port revision after openssl update" 在 ports 仓库被 `is_trivial()` 过滤，但一条 "security: openssl CVE-..." 提交则归类为 `security`。
- **Notes**: 此任务是对当前实现的潜在 bug 修正，现有逻辑是先过滤后分类，会损失强信号。

## [ ] Task 5: 主题聚合与摘要生成增强
- **Priority**: P1
- **Depends On**: Task 4
- **Description**:
  - `group_related()` 的关键词抽取由简单 `\w{4,}` 改为排除常见停用词（the / and / for / with / from / into / update / bump / fix / add / remove / new / ...），并将最少共有词阈值提升到 2 个。
  - 在摘要中加入短 commit hash（前 7 位），以满足可审计要求（NFR-5 / spec 中的 open question）。
  - 限制每组最多展示 3 条主条目，其它以「…及其他 N 项相关变更」形式汇总。
- **Acceptance Criteria Addressed**: AC-5, AC-10
- **Test Requirements**:
  - `programmatic` TR-5.1: 对同一仓库构造 5 条共享「zstd / compress」关键词的提交，最终输出以单条主题块形式出现，并有「…及其他 2 项相关变更」提示。
  - `programmatic` TR-5.2: 每条摘要文本中包含形如 `[freebsd-src@abc1234]` 的仓库+短 hash 标记。

## [ ] Task 6: Markdown 渲染器与空仓分支
- **Priority**: P0
- **Depends On**: Task 5
- **Description**:
  - 将现有散落的字符串拼接逻辑抽离为 `render_markdown(config, now, since, significant_commits)` 独立函数。
  - 模板结构严格为：标题 → 覆盖时间范围 → 主题小节（`重要合并 / 稳定性与可靠性 / 安全与依赖`，以及可选的「其他值得关注的变更」）→ `需要关注`。
  - 限制主题小节总数 ≤ 4，每小节条目数 ≤ 5，以满足「总计 4–8 条」目标。
  - 空仓场景（`not significant_commits`）仅输出一行文本。
- **Acceptance Criteria Addressed**: AC-6, AC-7, AC-10
- **Test Requirements**:
  - `programmatic` TR-6.1: 当 `significant_commits` 为空时，输出文件内容精确为「过去 24 小时内无重大变更记录。\n」。
  - `programmatic` TR-6.2: 当存在提交时，使用正则断言文件包含 `# FreeBSD 变更日志 - `、`**覆盖时间范围**`、`## 重要合并` 或 `## 稳定性与可靠性` 或 `## 安全与依赖`、`## 需要关注` 这几个结构标记。
  - `human-judgement` TR-6.3: 人工审阅一份真实日期的输出文件——总条目数 ≤ 8，每条不超过两行，语言精炼。
- **Notes**: 对「需要关注」小节的来源：取分类为 `todo` 的前 3 条，再加上分类为 `security` 或 `stability` 且影响文件数 > 10 的风险条目。

## [ ] Task 7: 主流程整合与退出码
- **Priority**: P0
- **Depends On**: Task 2, Task 3, Task 6
- **Description**:
  - 将 `main()` 重写为清晰的阶段式流程：解析参数 → 准备仓库 → 采集提交 → 过滤 + 分类 → 聚合 → 渲染 → 写文件。
  - 失败仓库列表不为空 → `sys.exit(2)`；全部成功 → `sys.exit(0)`；参数错误 → `sys.exit(3)`。
  - 在 stdout 打印每个阶段的摘要（各仓库提交数、过滤后有效数、分类统计）。
- **Acceptance Criteria Addressed**: AC-9
- **Test Requirements**:
  - `programmatic` TR-7.1: 全部成功运行时，退出码为 `0`。
  - `programmatic` TR-7.2: 一个仓库失败时，退出码为 `2`，stderr 中出现 `FAIL: <repo-name>`。

## [ ] Task 8: 最小化代码风格清理与日志
- **Priority**: P2
- **Depends On**: Task 7
- **Description**:
  - 将顶部仓库列表、正则常量、输出模板字串集中在模块常量区；给主要函数添加 docstring。
  - `run_cmd()` 增加可选 `timeout` 参数，避免网络 hang 死整进程。
- **Acceptance Criteria Addressed**: NFR-1, NFR-2
- **Test Requirements**:
  - `programmatic` TR-8.1: `flake8 --select=E,W --max-line-length=140 generate_changelog.py` 无报错（如有必要可忽略风格检查，但代码应可读）。
  - `programmatic` TR-8.2: 人为阻塞网络，`run_cmd()` 在 `timeout=300s` 内可被 `subprocess.TimeoutExpired` 捕获并进入失败仓库流程。
- **Notes**: 不做过度的风格重构，仅整理常量与 docstring。
