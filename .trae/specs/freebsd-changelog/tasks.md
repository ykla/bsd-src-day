# FreeBSD 三仓库自动化变更日志 - The Implementation Plan (Decomposed and Prioritized Task List)

## [ ] Task 1: 仓库同步加固（分支自动探测 + 失败回退）
- **Priority**: P0
- **Depends On**: None
- **Description**:
  - 在 `init_repos` 中，fetch 之后先探测远端默认分支（`git remote show origin` 或 `git symbolic-ref --short refs/remotes/origin/HEAD`），再 reset 到该分支；避免硬编码 `origin/main` 在分支名变动时失败。
  - 所有 `run_cmd` 调用失败时打印到 stderr 并设置非零退出码，不产生部分完成的 Markdown 输出。
  - 允许通过环境变量 `FREEBSD_CHANGELOG_REPOS_DIR` 与 `FREEBSD_CHANGELOG_OUTPUT_DIR` 覆盖默认目录。
- **Acceptance Criteria Addressed**: AC-1, AC-10
- **Test Requirements**:
  - `programmatic` TR-1.1: 在一个空目录下首次运行，脚本应成功克隆三个仓库并将 HEAD 指回远端默认分支。
  - `programmatic` TR-1.2: 当远端分支名从 `main` 改为 `master` 时，脚本不会失败。
  - `programmatic` TR-1.3: `run_cmd` 触发 CalledProcessError 时，整个脚本以非零退出码结束。
  - `human-judgement` TR-1.4: 审阅代码，异常路径均打印清晰错误信息；不使用裸 `except`。
- **Notes**: freebsd-* 三个仓库均已迁移到 `main`；本任务目标是「加固」而非「修复当前问题」。

## [ ] Task 2: 时间窗口与时区逻辑校验
- **Priority**: P0
- **Depends On**: Task 1
- **Description**:
  - 统一使用 `datetime.timezone(datetime.timedelta(hours=8))` 生成 since 时间；并在 `git log --since` 输入中使用带 `+0800` 的 ISO 字符串。
  - 输出顶部的「覆盖时间范围」以 `YYYY-MM-DD HH:MM` 东八区呈现，并额外输出为 Markdown 二级小字。
- **Acceptance Criteria Addressed**: AC-2, NFR-5
- **Test Requirements**:
  - `programmatic` TR-2.1: 输出文件首行（标题后）必须包含「覆盖时间范围」字样并包含 `(东八区)`。
  - `programmatic` TR-2.2: 使用 mock `now`（固定时间戳运行）后，since 时间为 now - 24h，两者格式正确。

## [ ] Task 3: 分类与过滤规则对齐 PRD
- **Priority**: P0
- **Depends On**: Task 1
- **Description**:
  - 检查并必要时扩展 `TRIVIAL_PATTERNS/SECURITY_PATTERNS/STABILITY_PATTERNS/FEATURE_PATTERNS/DEPENDENCY_PATTERNS/TODO_PATTERNS`，使其覆盖 PRD 中定义的场景。
  - `CATEGORY_ORDER` 保持 `security > stability > feature > dependency`；在命中多类关键词时，取最高优先级类别返回。
  - `is_significant` 中引入「源码/构建文件/变更文件数 ≥ 6」三规则；对 `freebsd-ports` 的 `Makefile` 与 `distinfo` 不自动视为 significant（避免常规 port update 污染）。
- **Acceptance Criteria Addressed**: AC-3, AC-4, AC-5
- **Test Requirements**:
  - `programmatic` TR-3.1: `classify_commit({"message": "Fix CVE-2025-9999 in OpenSSL"}, "freebsd-src")` 返回 `security`。
  - `programmatic` TR-3.2: `is_trivial({"message": "fix spelling in README"}, "freebsd-doc")` 返回 True。
  - `programmatic` TR-3.3: 一条命中关键词的提交即使仅改一个文件也被判为 significant。
  - `programmatic` TR-3.4: 变更 `sys/kern/*.c` 的无关键词提交也被判为 significant。
  - `programmatic` TR-3.5: 仅变更 `x11/someport/Makefile` + `distinfo` 且无关键词的 ports 提交不被视为 significant。

## [ ] Task 4: 输出生成器对齐主题结构 + 空窗期
- **Priority**: P0
- **Depends On**: Task 3
- **Description**:
  - 将最终条目总数控制在 4–8 条（通过每个小节 `max_items_per_section` 上限和超过时进一步按相关性剪裁实现）。
  - 空窗期严格输出单行文 `过去 24 小时内无重大变更记录。\n`。
  - 在每条摘要结尾附上 commit hash 前 8 位，便于追踪。
- **Acceptance Criteria Addressed**: AC-6, AC-7, AC-8, AC-9
- **Test Requirements**:
  - `programmatic` TR-4.1: 存在有效提交时，生成的 `.md` 中 `##` 小节至少包含「重要合并 / 稳定性与可靠性 / 安全与依赖 / 需要关注」中 3 个或以上。
  - `programmatic` TR-4.2: 当 `significant = []` 时，输出文件内容精确为 `过去 24 小时内无重大变更记录。\n`。
  - `programmatic` TR-4.3: 生成条目单行字符数 ≤ 160；否则自动在第二个空格处换行。
  - `human-judgement` TR-4.4: 审阅生成的 md，标题层级正确、结构清晰可读。

## [ ] Task 5: 引入最小化的「无依赖」单元测试
- **Priority**: P1
- **Depends On**: Task 3, Task 4
- **Description**:
  - 在 `tests/` 下新增 `test_changelog.py`，仅使用 `unittest`（标准库），为 `is_trivial / classify_commit / is_significant` 提供若干样例驱动测试（上述 TR-3.1 ~ TR-3.5）。
  - 为时间窗口提供测试（使用 `unittest.mock.patch('datetime.datetime')` 固定 now）。
  - 不引入第三方测试框架。
- **Acceptance Criteria Addressed**: AC-2, AC-3, AC-4, AC-5
- **Test Requirements**:
  - `programmatic` TR-5.1: `python3 -m unittest discover -s tests` 在无网络情况下通过。
  - `programmatic` TR-5.2: 测试用例数量 ≥ 6，覆盖 PRD 中所有 programmatic 分类项。

## [ ] Task 6: 端到端手工冒烟验证
- **Priority**: P0
- **Depends On**: Task 1, Task 2, Task 3, Task 4
- **Description**:
  - 在 `/workspace` 实际执行一次 `python3 generate_changelog.py`，验证三个仓库能被 fetch、生成文件落盘在 `output/YYYY-MM-DD.md`，并符合以下断言：
    - 文件存在且非空
    - Markdown 结构正确
    - 条目数 ≤ 8
  - 若网络不可用或窗口内无显著变更，需对应输出空窗期文案。
- **Acceptance Criteria Addressed**: AC-1, AC-6, AC-8
- **Test Requirements**:
  - `programmatic` TR-6.1: 脚本 0 退出码 与 `output/*.md` 文件存在性一致（成功则存在，失败则不存在）。
  - `programmatic` TR-6.2: 对生成文件做最小结构检查 —— 要么含 `# FreeBSD 变更日志` + 至少一个 `##` 小节；要么精确为空窗文案。
  - `human-judgement` TR-6.3: 人工扫读确认内容语义合理、没有明显误分类条目。
