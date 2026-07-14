# FreeBSD 三仓库自动化变更日志工具 - 实施计划（任务分解与优先级）

## [ ] Task 1: 仓库管理模块 — 克隆与更新
- **Priority**: high
- **Depends On**: None
- **Description**:
  - 实现 `init_repos()` 函数，支持首次克隆和增量更新
  - 三个仓库：freebsd-src、freebsd-doc、freebsd-ports
  - 使用浅克隆（`--depth 200`）以加快速度和节省空间
  - 增量更新使用 `git fetch` + `git reset --hard origin/main`
- **Acceptance Criteria Addressed**: [AC-1]
- **Test Requirements**:
  - `programmatic` TR-1.1: 首次运行时，三个仓库目录均被创建且包含 git 历史
  - `programmatic` TR-1.2: 二次运行时，执行 fetch 而非重新克隆
  - `programmatic` TR-1.3: git 命令失败时抛出明确异常而非静默失败
- **Notes**: 注意 FreeBSD 仓库的默认分支名可能为 main 或 master，需确认

## [ ] Task 2: 提交获取模块 — 按时间范围拉取
- **Priority**: high
- **Depends On**: [Task 1]
- **Description**:
  - 实现 `get_commits_since()` 函数，获取指定时间之后的提交
  - 时间计算使用东八区（UTC+8）
  - 解析 git log 输出，提取 hash、作者、日期、提交消息
  - 实现 `get_commit_body()` 获取完整提交正文
  - 实现 `get_commit_files()` 获取变更文件列表
- **Acceptance Criteria Addressed**: [AC-2]
- **Test Requirements**:
  - `programmatic` TR-2.1: 时间范围为当前时间向前推 24 小时，以东八区计算
  - `programmatic` TR-2.2: 每条提交包含 hash、author、date、message 字段
  - `programmatic` TR-2.3: 提交正文中包含换行符等格式信息时解析正确
- **Notes**: 使用 `--date=iso-strict` 确保日期格式可解析

## [ ] Task 3: 分类引擎 — 模式匹配与重要性判定
- **Priority**: high
- **Depends On**: [Task 2]
- **Description**:
  - 定义各类别正则模式：安全（SECURITY_PATTERNS）、稳定性（STABILITY_PATTERNS）、功能特性（FEATURE_PATTERNS）、依赖升级（DEPENDENCY_PATTERNS）、TODO 标记（TODO_PATTERNS）
  - 实现 `is_trivial()` 过滤琐碎变更（拼写、空格、缩进、bump port revision、pkg-plist 等）
  - 实现 `classify_commit()` 按优先级分类（安全 > 稳定性 > 功能 > 依赖 > TODO > 其他）
  - 实现 `is_significant()` 判定是否为重要变更（分类结果 + 文件类型 + 文件数量）
- **Acceptance Criteria Addressed**: [AC-3, AC-4]
- **Test Requirements**:
  - `programmatic` TR-3.1: "Fix typo in comment" 等琐碎提交被 is_trivial 判定为 True
  - `programmatic` TR-3.2: 含 "CVE-2024-1234" 的提交被分类为 security
  - `programmatic` TR-3.3: 含 "fix kernel panic" 的提交被分类为 stability
  - `programmatic` TR-3.4: 含 "add new driver" 的提交被分类为 feature
  - `programmatic` TR-3.5: 含 "TODO" 或 "FIXME" 的提交被标记为 todo
  - `programmatic` TR-3.6: 变更涉及 .c/.h 等源码文件的提交被判定为重要
- **Notes**: 分类优先级很重要，一条提交可能匹配多个模式，取最高优先级类别

## [ ] Task 4: 归组与摘要生成
- **Priority**: medium
- **Depends On**: [Task 3]
- **Description**:
  - 实现 `group_related()` 函数，基于关键词重叠将同一仓库内相关提交归组
  - 实现 `generate_summary()` 函数，为每条提交生成一行摘要（含消息截断 + 范围提示）
  - 摘要长度控制在合理范围内，变更范围以前缀目录名标识
- **Acceptance Criteria Addressed**: [AC-5]
- **Test Requirements**:
  - `programmatic` TR-4.1: 关键词重叠 >= 2 个（4 字母以上单词）的提交被归为同一组
  - `programmatic` TR-4.2: 摘要消息超过 120 字符时被截断并加省略号
  - `human-judgment` TR-4.3: 归组结果在主题层面合理，不出现明显误分组
- **Notes**: 归组算法使用简单的词袋模型，避免过度复杂

## [ ] Task 5: Markdown 报告生成器
- **Priority**: high
- **Depends On**: [Task 4]
- **Description**:
  - 实现 `generate_changelog()` 主函数，组织各章节输出
  - 按顺序输出章节：重要合并（feature）、稳定性与可靠性（stability）、安全与依赖（security + dependency）、需要关注（todo）
  - 总条目控制 4–8 条，待跟进 1–3 条
  - 输出文件命名为 `YYYY-MM-DD.md`（东八区当日日期）
  - 无重大变更时输出指定占位文本
- **Acceptance Criteria Addressed**: [AC-6, AC-7, AC-8]
- **Test Requirements**:
  - `programmatic` TR-5.1: 输出文件路径为 `output/YYYY-MM-DD.md`，日期以东八区为准
  - `programmatic` TR-5.2: 无重要变更时，文件内容为「过去 24 小时内无重大变更记录。」
  - `programmatic` TR-5.3: 文件包含日期范围标注行，格式为「覆盖时间范围：起始 至 结束 (东八区)」
  - `human-judgment` TR-5.4: 输出结构清晰，章节标题正确，条目为项目符号列表
- **Notes**: 章节出现顺序按重要性排序；某章节无内容时不输出该章节

## [ ] Task 6: 主入口与错误处理
- **Priority**: medium
- **Depends On**: [Task 5]
- **Description**:
  - 实现 `main()` 函数，分阶段打印进度
  - 为各阶段添加清晰的控制台输出
  - 对网络错误、git 命令失败等异常场景做基本处理
- **Acceptance Criteria Addressed**: [AC-1]
- **Test Requirements**:
  - `programmatic` TR-6.1: 运行脚本无异常退出码为 0
  - `programmatic` TR-6.2: 控制台输出包含各阶段进度提示
  - `human-judgment` TR-6.3: 错误场景下提示信息清晰，便于排查
- **Notes**: 不做过度的错误恢复，重点是明确报错

## [ ] Task 7: 端到端集成测试与验证
- **Priority**: high
- **Depends On**: [Task 6]
- **Description**:
  - 完整运行一次工具，验证从克隆到输出的全流程
  - 检查输出文件格式和内容的合理性
  - 确认三个仓库均被正确处理
- **Acceptance Criteria Addressed**: [AC-1, AC-2, AC-6, AC-8]
- **Test Requirements**:
  - `programmatic` TR-7.1: 工具完整运行无崩溃
  - `programmatic` TR-7.2: output 目录下生成正确命名的 Markdown 文件
  - `human-judgment` TR-7.3: 输出内容可读、分类合理、格式规范
- **Notes**: 首次运行会克隆三个仓库，耗时较长
