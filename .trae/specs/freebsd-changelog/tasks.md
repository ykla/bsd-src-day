# FreeBSD 三仓库变更日志工具 - The Implementation Plan (Decomposed and Prioritized Task List)

## [x] Task 0: 保留 / 确认现有 `generate_changelog.py` 基础实现
- **Priority**: P0
- **Depends On**: None
- **Description**:
  - 工作区已存在 `generate_changelog.py`，包含：REPOS 声明、`init_repos`（clone / fetch + reset）、`get_commits_since`（`git log --since` 采集）、`get_commit_body / get_commit_files`、`is_trivial`（噪音过滤）、`classify_commit`（按 `security/stability/feature/dependency` 分类，同时识别 `TODO/FIXME/XXX/HACK/WORKAROUND`）、`is_significant`（相关性判定）、`group_related`（关键词聚合）、`generate_summary`（摘要截断 + 顶层目录提示）、`generate_changelog`（装配 markdown、写 `output/YYYY-MM-DD.md`）、`main`（两段式流程）。
  - 本轮不另起新文件，以该文件为实现载体。
- **Acceptance Criteria Addressed**: [AC-1, AC-2, AC-3, AC-9]
- **Test Requirements**:
  - `programmatic` TR-0.1: `python3 -c "import ast; ast.parse(open('generate_changelog.py').read())"` 成功解析，无语法错误。
  - `programmatic` TR-0.2: 文件中至少包含函数 `init_repos / get_commits_since / classify_commit / is_trivial / is_significant / group_related / generate_changelog / main`。
- **Notes**: 这是前置确认步骤，并非实现步骤，默认已完成。

## [ ] Task 1: 加固 git 交互与错误处理
- **Priority**: P0
- **Depends On**: Task 0
- **Description**:
  - 确保 `run_cmd` 在非零返回码时仍返回 `(rc, stdout, stderr)`，不抛出未捕获异常。
  - 在 `init_repos` 中，对 `clone / fetch / reset` 的失败分别打印提示，但不中止其他仓库的准备。
  - `get_commits_since / get_commit_body / get_commit_files` 在底层命令失败时，返回空列表或空字符串，并在 stdout 打印警告。
  - `split("|", 3)` 需只在恰好获得 4 个字段时解析，否则跳过该提交（避免 author / subject 本身包含 `|` 的边界情况）。
- **Acceptance Criteria Addressed**: [AC-1, AC-11]
- **Test Requirements**:
  - `programmatic` TR-1.1: 在不存在 git 权限 / 远端不可达的伪造目录下，调用 `init_repos` 不得因 `CalledProcessError` 退出进程（可通过设置 `REPOS` 其中一项为本地坏路径进行小范围单元模拟）。
  - `programmatic` TR-1.2: 构造含 `|` 的 subject 字符串（手工拼一行），`get_commits_since` 解析不得报 `IndexError`。
- **Notes**: 本任务只加固，不改功能行为。

## [ ] Task 2: 东八区时区一致化与时间窗口实现
- **Priority**: P0
- **Depends On**: Task 0
- **Description**:
  - 固定使用 `datetime.timezone(datetime.timedelta(hours=8))`，不以 `time.localtime / datetime.now().astimezone()` 等默认时区为准。
  - `since_date = now - timedelta(hours=24)`，并以 `%Y-%m-%dT%H:%M:%S%z` 格式传给 `git log --since`。
  - 输出 markdown 顶部显示「覆盖时间范围：YYYY-MM-DD HH:MM 至 YYYY-MM-DD HH:MM (东八区)」。
  - 输出文件名为 `YYYY-MM-DD.md`，基于同一份 `now`（东八区），避免跨日文件名漂移。
- **Acceptance Criteria Addressed**: [AC-2, AC-3]
- **Test Requirements**:
  - `programmatic` TR-2.1: 在脚本中打印 `since_date / now` 的 `isoformat()`，断言两者时区偏移均为 `+08:00`。
  - `programmatic` TR-2.2: 以固定时间（mock `now`）执行时，文件名与 markdown 顶部时间范围与预期完全一致。
- **Notes**: 可通过在 `generate_changelog()` 开头打印关键时间变量进行自检。

## [ ] Task 3: 琐碎提交过滤规则完善
- **Priority**: P1
- **Depends On**: Task 0
- **Description**:
  - 保留 `TRIVIAL_PATTERNS`：`fix/correct/cleanup/style/whitespace/spelling/typo + 对应名词`，以及 `remove trailing whitespace / fix indent / minor fix|tweak|adjustment|cleanup`。
  - 保留 `ports` 特有关键字：`bump port revision / regen pkg-plist / mark broken / mark deprecated / chase rename`。
  - 规则中均使用 `re.I` 做大小写无关匹配；`lower_msg` 二次校验。
- **Acceptance Criteria Addressed**: [AC-4]
- **Test Requirements**:
  - `programmatic` TR-3.1: 构造一批 fixtures（主题字符串）调用 `is_trivial`，断言：`Fix typo in comment` / `Remove trailing whitespace` / `Bump PORTREVISION` / `Regen pkg-plist` / `Minor tweak` 均返回 True；而 `Add new driver for X` / `Fix use-after-free in Y` 返回 False。

## [ ] Task 4: 分类与相关性判定逻辑
- **Priority**: P0
- **Depends On**: Task 3
- **Description**:
  - `classify_commit` 按优先级遍历 `CATEGORY_ORDER = [security, stability, feature, dependency]`，对每个类别检查对应正则集合；命中首个即返回该类别。
  - 若未命中上述类别，但命中 `TODO_PATTERNS`，返回 `todo`；否则返回 `other`。
  - `is_significant`：只要分类为 `security/stability/feature` 即返回 True；否则再判断 touched files 是否匹配「源码/构建文件」正则或文件数 > 5。
  - 注意：`todo` 类提交仍需出现在「需要关注」小节，但不纳入主题小节统计——因此在主循环中分别收集 `todo_commits`。
- **Acceptance Criteria Addressed**: [AC-5, AC-6, AC-7, AC-8]
- **Test Requirements**:
  - `programmatic` TR-4.1: 构造含 `CVE-2026-0001 advisory` 文本的提交，断言 `classify_commit` 返回 `security`。
  - `programmatic` TR-4.2: 构造含 `Fix panic in X; race condition` 文本的提交，断言返回 `stability`。
  - `programmatic` TR-4.3: 构造含 `Add new syscall; implement new driver` 文本的提交，断言返回 `feature`。
  - `programmatic` TR-4.4: 构造含 `TODO: revisit after release` 文本且未命中其他分类的提交，断言返回 `todo`。

## [ ] Task 5: 主题聚合与摘要截断
- **Priority**: P1
- **Depends On**: Task 4
- **Description**:
  - `group_related` 基于「同仓库、同分类」前提，通过 `re.findall(r'\w{4,}', msg)` 求关键词交集，当交集 ≥ 2 时合并。
  - `generate_summary`：subject 超过 120 字符截断并加 `...`；前 5 个 touched file 取顶层目录名去重并排序取前 3 个，作为 ` (dir1, dir2, dir3)` 范围提示。
  - 每组在 markdown 中列出前 3 条提交，如超出则追加 `  - _...及其他 N 项相关变更_`。
- **Acceptance Criteria Addressed**: [AC-10]
- **Test Requirements**:
  - `programmatic` TR-5.1: 给定若干虚构提交对象（同仓库同分类，关键词高度重叠），调用 `group_related`，断言其被合并到同一组。
  - `programmatic` TR-5.2: 构造一个超长 subject（> 200 字符），调用 `generate_summary`，结果长度 ≤ 120 + 范围提示长度的合理上限。

## [ ] Task 6: Markdown 文档组装与写盘
- **Priority**: P0
- **Depends On**: Task 2, Task 4, Task 5
- **Description**:
  - 若 `significant` 为空，输出文件仅含一行 `过去 24 小时内无重大变更记录。`。
  - 否则，先写标题与时间范围，再按顺序写：重要合并（feature）→ 稳定性与可靠性（stability）→ 安全与依赖（security + dependency）→ 其他值得关注的变更（other），最多保留 4 个主题小节，每类保留前若干条（由 `max_items_per_section = 5` 控制，以保证总量落在 4–8 条量级）。
  - 随后写「需要关注」小节，取 `todo_commits` 前 3 条，并标注「包含 TODO/FIXME，建议后续跟进」。
  - 最终 `Path('output').mkdir(exist_ok=True)`，以 UTF-8 写入 `output/YYYY-MM-DD.md`。
- **Acceptance Criteria Addressed**: [AC-3, AC-9, AC-10]
- **Test Requirements**:
  - `programmatic` TR-6.1: 当 `significant = []` 时，输出文件内容精确等于单行 `过去 24 小时内无重大变更记录。\n`（或含末尾换行）。
  - `programmatic` TR-6.2: 构造包含各分类的 fixtures，运行后打开生成文件，断言按顺序出现 `## 重要合并 / ## 稳定性与可靠性 / ## 安全与依赖 / ## 需要关注` 等标题。
  - `human-judgment` TR-6.3: 人工评审输出文件，确认排版易扫读、单条文本长度合理、相关变更加以合并。

## [ ] Task 7: 全流程端到端冒烟运行
- **Priority**: P0
- **Depends On**: Task 1, Task 2, Task 3, Task 4, Task 5, Task 6
- **Description**:
  - 在工作区执行 `python3 generate_changelog.py`，观察：`repos/` 目录下三仓库 clone/fetch 完成；`output/YYYY-MM-DD.md` 文件生成。
  - 标准输出打印：三仓库各自提交数、过滤后有效提交数、按分类计数、完成信息。
- **Acceptance Criteria Addressed**: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-10, AC-11]
- **Test Requirements**:
  - `programmatic` TR-7.1: 脚本能完整运行至 `=== 完成 ===` 并退出码为 0；输出文件存在。
  - `human-judgment` TR-7.2: 打开输出 markdown 文件阅读，确认内容与当日真实变更情况一致，且无明显噪音混入。
- **Notes**: 该任务对网络与运行环境有依赖；若运行环境无法访问 GitHub，至少应观察到脚本的「优雅降级」行为（不崩溃）。
