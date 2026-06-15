# FreeBSD 三仓库自动变更日志工具 - The Implementation Plan (Decomposed and Prioritized Task List)

> 主修改文件：[generate_changelog.py](file:///workspace/generate_changelog.py)

## [ ] Task 1: 仓库初始化与默认分支检测
- **Priority**: P0
- **Depends On**: None
- **Description**:
  - 在 `init_repos` 中新增 `get_default_branch(repo_dir)` 辅助函数，通过 `git remote show origin` 或 `git symbolic-ref refs/remotes/origin/HEAD` 检测默认分支；当检测失败时按 `master` → `main` 的顺序回退尝试。
  - 将硬编码的 `origin/main` 替换为检测到的默认分支（`origin/<branch>`）。
  - 对每个 `git` 命令执行加上 try/except，保证单个仓库失败不影响其他仓库，且打印可读错误。
  - 支持 `--depth` 控制浅克隆体积；首次 clone 与后续 fetch 统一使用合理 depth（例如 200）。
- **Acceptance Criteria Addressed**: AC-1, AC-8, AC-9
- **Test Requirements**:
  - `programmatic` TR-1.1: 执行脚本后 `repos/<name>/.git` 存在；`git -C repos/<name> rev-parse --abbrev-ref HEAD` 输出与默认分支一致（对 FreeBSD 仓库应为 `master`）。
  - `programmatic` TR-1.2: 将某仓库目录重命名为不可用（或故意断网），脚本不会抛未捕获异常，且仍会尝试处理其他仓库、最终写文件。
  - `programmatic` TR-1.3: `python3 -c "import generate_changelog"` 不触发任何 `ModuleNotFoundError`。
- **Notes**: 测试阶段可先仅对单个仓库做浅克隆，避免一次性等待 3 个大仓库下载完毕导致开发缓慢。

## [ ] Task 2: 提交分类与过滤逻辑优化
- **Priority**: P0
- **Depends On**: Task 1
- **Description**:
  - 修订 `TRIVIAL_PATTERNS` 与 `trivial_indicators`，新增对 `freebsd-ports` 常见机械变更（如 `foo: bump to X.Y.Z` 的纯版本号 bump、`update MASTER_SITES`、`add LICENSE_FILE` 等）更强的规则，同时保留真正引入新能力或修复关键问题的 ports 提交。
  - 扩展 `SECURITY_PATTERNS`、`STABILITY_PATTERNS`、`FEATURE_PATTERNS`、`DEPENDENCY_PATTERNS`、`TODO_PATTERNS` 的覆盖，对 FreeBSD 常见术语（如 `MFC after`, `security advisory`, `panic`, `panic in`, `use-after-free`, `ZFS`, `vnet`, `net80211`, `linuxulator`, `lua`, `bhyve`, `OpenSSL`, `OpenSSH`, `LLVM`, `clang`）提高识别率。
  - 保证 `classify_commit` 的优先级：`security > stability > feature > dependency > todo > other`，并在正文也参与匹配。
  - 在 `is_significant` 中：当仓库为 `freebsd-ports` 时适当收紧「文件数>5」等启发式（避免 ports 中批量 bump 被算作重要变更）。
- **Acceptance Criteria Addressed**: AC-3, AC-4
- **Test Requirements**:
  - `programmatic` TR-2.1: 构造单元样例——对 `message="Fix typo in comment"` 的提交，`is_trivial` 返回 True。
  - `programmatic` TR-2.2: 对 `message="Fix use-after-free in TCP receive path (CVE-2026-12345)"` 的提交，`classify_commit` 返回 `security`。
  - `programmatic` TR-2.3: 对 `message="bump portrevision"` 且仅改 `Makefile` 一行的 ports 提交，`is_significant` 返回 False。
  - `human-judgment` TR-2.4: 人工审核一次真实 24 小时抓取结果，确认安全补丁未被误判为 trivial 或 other。

## [ ] Task 3: 摘要生成与主题归纳
- **Priority**: P0
- **Depends On**: Task 2
- **Description**:
  - 增强 `generate_summary`：
    - 若 commit 标题过长（>120 字符）按句末或空格处截断并加 `…`。
    - 顶层目录聚合改为取出现频率最高的前 2–3 个目录；对 `freebsd-ports` 优先展示 `category/portname` 的二级目录（如 `sysutils/`）。
    - 作者名保留；如作者名是明显机器人账号（`ports@FreeBSD.org`）可简化显示为仓库默认作者。
  - 增强 `group_related`：
    - 关键词去停用词（如 `update`, `fix`, `the`, `for` 等常见无区分度词），使用长度 ≥5 的内容词做重合判断；阈值从 2 提至 3 或 4 以避免错误分组。
    - 每组最多展示 3 条代表性 commit，其余以「… 及其他 N 项相关变更」提示。
  - 按分类与组内提交数排序输出：先大组、再小组，保证条目总数量被控制在 4–8 条。
- **Acceptance Criteria Addressed**: AC-3, AC-5, AC-6
- **Test Requirements**:
  - `programmatic` TR-3.1: 针对 10 条以上 feature commit 输入，最终被合并为 ≤5 组。
  - `programmatic` TR-3.2: 输出字符串包含「## 需要关注」当且仅当存在 todo 分类或风险信号提交。
  - `human-judgment` TR-3.3: 组内条目语义相关（如同一 subsystem 的多条提交），肉眼扫读可识别其主题。

## [ ] Task 4: 输出格式与文件写入
- **Priority**: P0
- **Depends On**: Task 3
- **Description**:
  - 严格使用东八区（`UTC+8`）计算时间范围与文件名。文件名 `output/YYYY-MM-DD.md`。
  - 输出样式：
    - 标题：`# FreeBSD 变更日志 - YYYY-MM-DD`
    - 一行 `**覆盖时间范围**：YYYY-MM-DD HH:MM 至 YYYY-MM-DD HH:MM (东八区)`
    - 二级区块按顺序：「重要合并」（feature/import）、「稳定性与可靠性」（stability）、「安全与依赖」（security + dependency）、（可选）「其他值得关注的变更」（other）。
    - 「## 需要关注」小节，最多 3 条；每条列出仓库与摘要，并给出风险原因（如包含 TODO、缺少测试、有大的单一 commit 触及脆弱区域）。
  - 当无有效变更时，整个文件内容只有一行：`过去 24 小时内无重大变更记录。`
  - 使用 `utf-8` 写入文件，确保中文正确显示。
- **Acceptance Criteria Addressed**: AC-2, AC-6, AC-7
- **Test Requirements**:
  - `programmatic` TR-4.1: 文件存在且命名形如 `output/2026-06-15.md`（东八区当日）。
  - `programmatic` TR-4.2: 文件首行标题为 `# FreeBSD 变更日志 - YYYY-MM-DD`。
  - `programmatic` TR-4.3: 当输入为空提交列表，最终文件内容（去除末尾换行）等于 `过去 24 小时内无重大变更记录。`。
  - `human-judgment` TR-4.4: 文件整体结构清晰、无明显噪声，便于快速扫读。

## [ ] Task 5: 整体运行与回归验证
- **Priority**: P1
- **Depends On**: Task 1, Task 2, Task 3, Task 4
- **Description**:
  - 本地完整执行：`python3 generate_changelog.py`，要求：
    - 首次克隆或 fetch 三个仓库成功（或在允许失败的情况下不崩溃）。
    - 控制台日志打印每个仓库抓取数、过滤后有效数、分类统计。
    - 最终 `output/YYYY-MM-DD.md` 文件存在且结构符合 Task 4 要求。
  - 可手动调整系统时间或直接改 `since_date = now - timedelta(days=30)` 测试更大时间窗口下的健壮性。
- **Acceptance Criteria Addressed**: AC-1 到 AC-9 全量覆盖
- **Test Requirements**:
  - `programmatic` TR-5.1: `python3 generate_changelog.py` 退出码 0；文件实际写入。
  - `programmatic` TR-5.2: 在扩大 30 天窗口下，有效提交数量应为非零，且最终 Markdown 条目在 4–8 条范围内。
  - `human-judgment` TR-5.3: 人工阅读生成的摘要，能在 30 秒内对昨日的 FreeBSD 变化形成宏观判断；「需要关注」条目合理。
