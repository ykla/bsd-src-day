# FreeBSD 三仓库自动化变更日志 - 实现计划

## 背景说明
工作区已存在原型脚本 `generate_changelog.py`，覆盖了本项目所声明的核心功能。本实现计划以「确认并固化」为主线，明确需要交付的工件与可验证的检查点，便于后续执行与验收。

---

## [x] Task 1: 固化仓库管理与增量更新逻辑
- **Priority**: P0
- **Depends On**: None
- **Description**:
  - 维护 `REPOS` 列表为 `freebsd-src`、`freebsd-doc`、`freebsd-ports` 三项，URL 与名称一致。
  - 仓库目录位于 `BASE_DIR/repos/<name>`，首次运行 `git clone --depth=200`，后续运行 `git fetch --depth=200 origin` 后 `git reset --hard origin/main`。
  - 任一仓库操作失败时，将错误写至 stderr 并继续处理其余仓库。
- **Acceptance Criteria Addressed**: AC-1, AC-2
- **Test Requirements**:
  - `programmatic` TR-1.1: 运行脚本后确认 `repos/` 下出现三个目录，且 `.git` 存在。
  - `programmatic` TR-1.2: 清理其中一个仓库目录后重新运行，脚本可自动重新克隆；同时 stderr 中不应出现未捕获异常。
- **Notes**: 默认分支名假设为 `main`；若未来上游更改分支命名，需同步更新 `origin/main`。

## [x] Task 2: 东八区 24 小时时间窗口
- **Priority**: P0
- **Depends On**: None
- **Description**:
  - 使用 `datetime.timezone(datetime.timedelta(hours=8))` 显式构造东八区时区，并以其计算 `now` 与 `since_date = now - 24h`。
  - 向 `git log --since` 传入 ISO 格式时间（含 +08:00 偏移），确保与 git 解析一致。
- **Acceptance Criteria Addressed**: AC-2, AC-8
- **Test Requirements**:
  - `programmatic` TR-2.1: 在机器时区非东八区的环境下，输出文件的时间范围与文件名仍以当日东八区日期命名。
  - `programmatic` TR-2.2: `git log --since` 传入的字符串中包含 `+08:00`（由 `%z` 格式化）。

## [x] Task 3: 提交元数据抓取
- **Priority**: P0
- **Depends On**: Task 1, Task 2
- **Description**:
  - 使用 `git log --pretty=format:%H|%an|%ad|%s --date=iso-strict` 获取列表。
  - 对每条提交额外调用 `git log -1 --format=%B` 获取 body，以及 `git diff-tree --no-commit-id --name-only -r <hash>` 获取文件列表。
- **Acceptance Criteria Addressed**: AC-3, AC-9
- **Test Requirements**:
  - `programmatic` TR-3.1: 解析后的每条提交均包含 hash、author、date、message、body、files 字段，files 为非空列表。
  - `programmatic` TR-3.2: message 字段取自首行（不含换行符）。

## [x] Task 4: 琐碎提交过滤
- **Priority**: P0
- **Depends On**: Task 3
- **Description**:
  - 以 `TRIVIAL_PATTERNS` 正则（fix typo / fix spelling / fix whitespace / remove trailing whitespace / fix indent / minor fix 等）过滤。
  - 以 `trivial_indicators` 子串列表过滤 FreeBSD 常见低价值变更（bump port revision、regen pkg-plist、mark broken/deprecated、chase rename 等）。
- **Acceptance Criteria Addressed**: AC-5
- **Test Requirements**:
  - `programmatic` TR-4.1: 提供以 "Fix typo in README"、"Remove trailing whitespace"、"bump port revision after update" 为 message 的样例时，`is_trivial()` 返回 True。
  - `programmatic` TR-4.2: 对 "Add new driver for X"、"Fix buffer overflow in Y" 等样例返回 False。

## [x] Task 5: 六类分类与优先级
- **Priority**: P0
- **Depends On**: Task 4
- **Description**:
  - 以 `CATEGORY_ORDER = ["security", "stability", "feature", "dependency"]` 为优先级；命中 security 的提交即使命中其他模式仍归入 security。
  - 若均未命中，再命中 TODO/FIXME/XXX/HACK/WORKAROUND/incomplete 则归为 `todo`，否则 `other`。
- **Acceptance Criteria Addressed**: AC-4, AC-6
- **Test Requirements**:
  - `programmatic` TR-5.1: 对 message 含 "Fix CVE-2025-12345: buffer overflow in parser" 的样例，`classify_commit()` 返回 `security`。
  - `programmatic` TR-5.2: 对 message 含 "Fix crash in NFS client (TODO: add regression test)" 的样例，`classify_commit()` 返回 `stability`（因 stability 优先级高于 todo）。

## [x] Task 6: 相关性评估
- **Priority**: P0
- **Depends On**: Task 5
- **Description**:
  - 任一满足以下条件即视为有意义：命中 security/stability/feature；改动文件包含 `.c/.h/.py/.sh/.pl/.asm/.s/Makefile/CMakeLists.txt/meson.build/Cargo.toml/configure/config.*`；改动文件数 > 5。
- **Acceptance Criteria Addressed**: AC-3, AC-9
- **Test Requirements**:
  - `programmatic` TR-6.1: 一条仅修改 `sys/kern/subr_autoconf.c` 的提交被视为重要。
  - `programmatic` TR-6.2: 一条仅修改 `README` 且不含关键关键词的提交被视为无关。

## [x] Task 7: 主题聚合与摘要生成
- **Priority**: P1
- **Depends On**: Task 6
- **Description**:
  - `group_related()`：同仓库、共享 ≥2 个 ≥4 字母的关键词单词的提交归入一组，展示最多 3 条摘要并在超出时提示「及其他 N 项相关变更」。
  - `generate_summary()`：对 message 做 120 字截断，并附加前 3 个顶层目录作为范围提示。
- **Acceptance Criteria Addressed**: AC-3, AC-9
- **Test Requirements**:
  - `programmatic` TR-7.1: 输出中每个主题条目的项目 tag、摘要与作者字段格式稳定（`**[repo]** summary — *author*`）。
  - `human-judgment` TR-7.2: 人工检查一份真实报告，确认相关提交被分组而非逐条列出，摘要长度适中、范围提示清晰。

## [x] Task 8: Markdown 输出结构与空输出处理
- **Priority**: P0
- **Depends On**: Task 7
- **Description**:
  - 有意义时：文件以 `# FreeBSD 变更日志 - YYYY-MM-DD` 开头，紧接时间范围（东八区），依次输出「重要合并 / 稳定性与可靠性 / 安全与依赖 / 其他」最多四个小节（每节最多展示 5 条聚合条目），最后若存在 `todo` 类则追加「需要关注」小节（≤3 条）。
  - 空输出时文件内容为：`过去 24 小时内无重大变更记录。`。
- **Acceptance Criteria Addressed**: AC-3, AC-6, AC-7, AC-9
- **Test Requirements**:
  - `programmatic` TR-8.1: 当构造一组包含 security/stability/feature 各 1 条、todo 1 条的样例时，输出文件包含所有四个主题小节与「需要关注」小节，总关键变更条目在 4–8 区间，需要关注 ≤3。
  - `programmatic` TR-8.2: 当过滤后列表为空时，输出文件去除标题与结构，仅保留单行固定文本。

## [x] Task 9: 健壮性与可重复性加固
- **Priority**: P1
- **Depends On**: Task 1–Task 8
- **Description**:
  - 对 `run_cmd()` 的异常做捕获并返回非零码、stdout、stderr，避免脚本因单个 git 调用失败而终止。
  - 输出目录 `output/` 在写入前自动创建，避免首次运行失败。
  - 文件名严格使用 `YYYY-MM-DD.md`（东八区日期），不附加随机前缀或时间戳。
- **Acceptance Criteria Addressed**: AC-1, NFR-1, NFR-2
- **Test Requirements**:
  - `programmatic` TR-9.1: 在一个缺少 git 的环境下运行脚本，以 `ModuleNotFoundError` 以外的可理解错误提示或非零返回码退出；无未捕获异常。
  - `programmatic` TR-9.2: 连续两次运行，输出文件内容一致（基于相同 git 状态）。

## [x] Task 10: 人工验收评审
- **Priority**: P1
- **Depends On**: Task 8
- **Description**:
  - 使用真实的当日提交运行一次脚本，对产出的报告进行人工评审：
    1. 关键变更总数是否落在 4–8 条范围内。
    2. 「需要关注」是否在 0–3 条。
    3. 是否出现明显的拼写/空白等低价值条目。
    4. 是否存在明显遗漏的重大 security/stability 变更。
- **Acceptance Criteria Addressed**: AC-9
- **Test Requirements**:
  - `human-judgment` TR-10.1: 评审人在 3 分钟内完成扫读并给出通过/不通过结论，不通过时需指出具体问题。
