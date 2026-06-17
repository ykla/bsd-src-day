# FreeBSD 三仓库自动化变更日志 - The Implementation Plan (Decomposed and Prioritized Task List)

说明：当前仓库中已存在 [generate_changelog.py](file:///workspace/generate_changelog.py) 原型脚本。以下任务聚焦于把该原型升级到符合 PRD 要求的稳定可执行版本。任务之间按依赖顺序执行，前序任务成功后方进入后续任务。

## [ ] Task 1: 仓库同步容错与分支探测
- **Priority**: P0
- **Depends On**: None
- **Description**:
  - 对 `init_repos()` 做容错包装：单个仓库 `git clone/fetch/reset` 失败不得崩溃整个脚本；打印警告并继续处理其他仓库。
  - 识别远端默认分支（如 `origin/main` vs `origin/master`），避免硬编码 `main` 导致 `freebsd-doc`/`freebsd-ports` 上可能为 `master` 的场景失败。可选：使用 `git remote show origin` 或 `git symbolic-ref refs/remotes/origin/HEAD` 探测。
  - 保持浅克隆 (`--depth 200`) 行为，但若 `fetch` 所需范围超出 `depth`，自动加深（例如先 `fetch --unshallow` 或加大 `depth`）。
- **Acceptance Criteria Addressed**: AC-1, AC-10
- **Test Requirements**:
  - `programmatic` TR-1.1: 在空 `repos/` 环境执行一次，可完成三个仓库的浅克隆（或在网络失败时打印警告而非抛出异常）。
  - `programmatic` TR-1.2: 伪造一个不存在的仓库地址替换其中一个仓库配置，脚本仍可完成其余两个仓库的分析流程并正常输出文件。
  - `human-judgement` TR-1.3: 审阅 `init_repos()` 中的错误处理分支，确认：不吞掉异常信息；警告信息包含仓库名与 `stderr` 摘要。
- **Notes**: 注意 `git` 在不同发行版上输出可能略有差异；`symbolic-ref` 命令失败时需 fallback 到 `main`/`master` 尝试。

## [ ] Task 2: 时间窗口与时区处理固化（东八区）
- **Priority**: P0
- **Depends On**: Task 1
- **Description**:
  - 在 `generate_changelog()` 中，使用 `datetime.timezone(datetime.timedelta(hours=8))` 作为唯一时区，并以 `%Y-%m-%dT%H:%M:%S+08:00` 格式传入 `git log --since`。
  - 从 `git log` 取到的每条提交时间需规范化到东八区用于日志打印（可选），但筛选依赖 `git` 本身的 `--since` 行为。
  - 输出文件日期、标题中的日期均采用东八区当日，避免跨天产生的日期偏差。
- **Acceptance Criteria Addressed**: AC-2, AC-6
- **Test Requirements**:
  - `programmatic` TR-2.1: 运行脚本后，检查输出文件中「覆盖时间范围」字样必须出现，且包含「(东八区)」。
  - `programmatic` TR-2.2: 输出文件名为本地东八区日期 `YYYY-MM-DD.md`。
  - `human-judgement` TR-2.3: 对比一次系统本地为非东八区环境下的输出，确认文件名/范围仍然是东八区时间。

## [ ] Task 3: 提交过滤、分类与相关性的健壮性
- **Priority**: P0
- **Depends On**: Task 2
- **Description**:
  - 在现有 `TRIVIAL_PATTERNS`/`SECURITY_PATTERNS`/`STABILITY_PATTERNS`/`FEATURE_PATTERNS`/`DEPENDENCY_PATTERNS`/`TODO_PATTERNS` 基础上，增加若干明显但易漏的模式（例如 `CVE-ID` 的更宽松匹配、`panic`、`oops`、`use-after-free` 等）。
  - 将 category 判定逻辑抽取为更清晰的 `classify_commit`，并确保当一条提交同时命中多个类别时，按 `CATEGORY_ORDER` 优先级返回最优先类别（security > stability > feature > dependency）。
  - `is_significant` 中对「源码/构建文件/影响文件数 > 5」的判定保留，但增加一个负向规则：若提交仅包含 `.po`/`.pot` 翻译或 `CHANGES` 自动更新，且未命中关键类别，则降为 trivial。
  - `group_related` 中加入简单词频/去停用词（数字、`the` 等）以避免随机词匹配造成的错误归并。
- **Acceptance Criteria Addressed**: AC-3, AC-8
- **Test Requirements**:
  - `programmatic` TR-3.1: 写一段单元测试（或构造输入）验证如下 case：
    - 含 `CVE-2024-1234` 的提交 → `security`
    - 含 `Fix panic in ...` 的提交 → `stability`
    - 含 `Add new driver for ...` → `feature`
    - 含 `bump port revision`、`fix typo` → `trivial`（被剔除）
  - `human-judgement` TR-3.2: 人工审查一次真实运行输出中的归并，确保不会把不相关的提交误合并到同一主题。

## [ ] Task 4: Markdown 输出结构与空输出修正
- **Priority**: P0
- **Depends On**: Task 3
- **Description**:
  - 修正现有脚本中 `write_section` 闭包与 `nonlocal content` 用法，确保「重要合并/稳定性与可靠性/安全与依赖」三个主主题均可稳定输出。
  - 将「其他值得关注的变更」与「需要关注」作为补充段落，仅在有素材时出现。
  - 保证关键变更总条数处于 4–8 的目标区间：若素材过多，先按分类优先级截断；若素材不足，亦如实展示并允许低于 4。
  - 空输出时只写入一行「过去 24 小时内无重大变更记录。\n」，避免残留标题或范围信息。
  - 每条变更建议补充 commit 短 SHA（前 7 位）或链接占位（若后续决定引入链接则易于扩展），但至少保留作者与仓库。
- **Acceptance Criteria Addressed**: AC-4, AC-5, AC-8, AC-9
- **Test Requirements**:
  - `programmatic` TR-4.1: 伪造空输入场景（例如 `since_date` 设为未来时刻），断言生成文件仅等于给定空输出字符串。
  - `human-judgement` TR-4.2: 检查一次真实输出的 Markdown 结构：包含标题、覆盖时间范围、至少 1 个主题段落、可选的「需要关注」，整体层级清晰、可扫读。
  - `human-judgement` TR-4.3: 统计关键变更总条数是否处于 4–8 区间（如素材不足允许例外）。

## [ ] Task 5: 日志与进度信息完善
- **Priority**: P1
- **Depends On**: Task 4
- **Description**:
  - 在 stdout 打印三类统计：每仓库原始提交数、分类计数（security/stability/feature/dependency/other/todo）、过滤后有效提交数、最终输出文件路径。
  - 当某仓库在窗口内无提交时，打印「仓库 X: 0 条提交」以明确运行状态。
- **Acceptance Criteria Addressed**: AC-7
- **Test Requirements**:
  - `programmatic` TR-5.1: 运行脚本后 stdout 中必须包含 `freebsd-src`、`freebsd-doc`、`freebsd-ports` 各自的提交计数行。
  - `programmatic` TR-5.2: stdout 必须出现最终输出文件的绝对/相对路径。

## [ ] Task 6: 无第三方依赖声明与最小兼容校验
- **Priority**: P1
- **Depends On**: Task 5
- **Description**:
  - 在脚本顶部添加简短的 `Requirements: Python 3, git` 注释说明，并确保无 `import` 第三方包（仅使用标准库）。
  - 加入一个最小的环境自检（在 `main()` 开头）：调用 `git --version` 失败时给出清晰错误提示并退出。
- **Acceptance Criteria Addressed**: AC-10
- **Test Requirements**:
  - `programmatic` TR-6.1: 在未安装 `git` 的环境（或 mock `git` 为不可用）运行脚本，应打印可读错误并以非零退出码结束。
  - `programmatic` TR-6.2: `grep` 脚本中无 `pip`/`requirements`/第三方 import。

## [ ] Task 7: 实际端到端冒烟测试（真实三个仓库）
- **Priority**: P0
- **Depends On**: Task 1–Task 6
- **Description**:
  - 在一个有 HTTPS 访问权限的环境执行一次完整的 `generate_changelog.py`，验证 `output/YYYY-MM-DD.md` 生成，并文件内容结构符合 PRD 要求。
  - 检查输出文件是否被写入且可在普通 Markdown 查看器中渲染。
- **Acceptance Criteria Addressed**: AC-1, AC-2, AC-4, AC-6, AC-7
- **Test Requirements**:
  - `programmatic` TR-7.1: `ls output/` 下当日日期 `.md` 文件存在且大小 > 0。
  - `human-judgement` TR-7.2: 阅读该 Markdown，判断内容的可读性与主题归类是否合理。
  - `human-judgement` TR-7.3: 判断「需要关注」段落是否给出有意义的跟进提示（若存在相关提交）。
