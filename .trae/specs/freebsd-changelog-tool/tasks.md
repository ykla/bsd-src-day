# FreeBSD 三仓库变更日志工具 - 实施计划

## 总体改造思路
现有 [generate_changelog.py](file:///workspace/generate_changelog.py) 已具备基础框架，本次在其基础上进行增强和重构，使其完全符合 PRD 要求。

---

## [ ] Task 1: 增强错误处理与容错机制
- **Priority**: high
- **Depends On**: None
- **Description**:
  - 重构 `init_repos()` 函数，添加 try/except 包裹每个仓库的克隆/拉取操作
  - 单个仓库失败时打印错误日志并继续，不中断整体流程
  - 为 `run_cmd()` 添加超时参数，防止 git 命令永久挂起
  - 增加仓库目录有效性检查（如 .git 目录存在性）
  - 添加网络异常时的友好提示
- **Acceptance Criteria Addressed**: AC-1, AC-11
- **Test Requirements**:
  - `programmatic` TR-1.1: 模拟某仓库 URL 无效，工具应跳过并继续处理其他仓库，退出码为 0
  - `programmatic` TR-1.2: 验证三个仓库目录均成功创建且含 .git 子目录（正常网络下）
  - `programmatic` TR-1.3: 验证 `run_cmd()` 在 git 命令失败时不抛出未捕获异常
- **Notes**: 网络异常模拟可通过临时修改某个 repo URL 实现

## [ ] Task 2: 优化分类规则与琐碎变更过滤
- **Priority**: high
- **Depends On**: None
- **Description**:
  - 扩充并细化 TRIVIAL_PATTERNS，增加更多琐碎变更模式（如 MFC 标记、纯文档格式调整）
  - 优化 SECURITY_PATTERNS，增加 FreeBSD 特有的安全相关关键词（如 FreeBSD-SA、Errata Notice）
  - 优化 STABILITY_PATTERNS，增加内核 panic、kernel trap、lock order reversal 等 FreeBSD 常见稳定性关键词
  - 优化 FEATURE_PATTERNS，增加 MFC（Merge From Current/stable）、backport、cherry-pick 等合并相关模式
  - 新增 DEPENDENCY_PATTERNS 中对 ports 仓库的特殊处理（区分主版本升级与 revision bump）
  - 重构 `classify_commit()` 使分类优先级更清晰，支持多标签（一个提交可同时属于多个类别，取最高优先级）
- **Acceptance Criteria Addressed**: AC-3, AC-4, AC-5, AC-6
- **Test Requirements**:
  - `programmatic` TR-2.1: 构造包含 "Fix typo" 的提交，验证被标记为 trivial
  - `programmatic` TR-2.2: 构造包含 "CVE-2024-1234" 的提交，验证被分类为 security
  - `programmatic` TR-2.3: 构造包含 "fix kernel panic" 的提交，验证被分类为 stability
  - `programmatic` TR-2.4: 构造包含 "add new driver" 的提交，验证被分类为 feature
  - `programmatic` TR-2.5: 构造包含 "bump portrevision" 的 ports 提交，验证被标记为 trivial
  - `human-judgement` TR-2.6: 评审分类规则覆盖的合理性，是否有明显遗漏的常见模式

## [ ] Task 3: 增强「需要关注」识别逻辑
- **Priority**: high
- **Depends On**: Task 2
- **Description**:
  - 扩充 TODO_PATTERNS，增加 XXX、HACK、WORKAROUND、temporary hack 等模式
  - 新增「缺少测试」检测逻辑：当提交修改了核心代码文件（.c/.h 等）但未包含任何测试文件变更时，标记为需关注
  - 新增「大型变更」检测逻辑：当提交修改文件数超过阈值（如 20 个）或增删行数超过阈值（如 500 行）时，标记为需关注
  - 新增「回退/撤销」检测：revert 提交出现在待关注中，说明可能有回归风险
  - 为每个需关注项生成具体的风险原因描述（而非统一模板）
  - 控制「需要关注」条目数为 1–3 条，按风险程度排序
- **Acceptance Criteria Addressed**: AC-7
- **Test Requirements**:
  - `programmatic` TR-3.1: 提交含 "TODO" 关键词时，验证出现在需要关注列表
  - `programmatic` TR-3.2: 提交修改 30 个 .c 文件但无测试文件变更时，验证出现在需要关注列表
  - `programmatic` TR-3.3: revert 提交验证出现在需要关注列表
  - `programmatic` TR-3.4: 需要关注条目数不超过 3 条

## [ ] Task 4: 改进主题归纳与摘要生成
- **Priority**: high
- **Depends On**: Task 2
- **Description**:
  - 改进 `group_related()` 算法，不仅基于关键词重合度，还考虑：
    - 相同作者的连续提交
    - 涉及相同文件/目录的提交
    - 提交消息中的引用关系（如 "follow-up to r12345"）
  - 为每个主题组生成更精炼的综合摘要（取组内首条为主，补充其他条目的关键信息）
  - 摘要中包含影响范围提示（涉及的核心子系统/顶层目录，最多 3 个）
  - 控制总条目数在 4–8 条之间，超出时按重要性排序截断
  - 为 ports 仓库的批量更新做特殊聚合（如同一类软件的批量升级）
- **Acceptance Criteria Addressed**: AC-6, AC-12
- **Test Requirements**:
  - `programmatic` TR-4.1: 同一作者的 3 条相关提交被聚合为一个主题组
  - `programmatic` TR-4.2: 涉及相同顶层目录的提交被归为一组
  - `programmatic` TR-4.3: 最终输出总条目数在 4–8 之间（有足够提交时）
  - `human-judgement` TR-4.4: 人工评估主题归纳的合理性，摘要语言是否精炼

## [ ] Task 5: 重构输出格式，对齐 PRD 要求
- **Priority**: high
- **Depends On**: Task 3, Task 4
- **Description**:
  - 报告标题格式：`# FreeBSD 每日变更摘要 - YYYY-MM-DD`
  - 时间范围说明使用清晰的中文格式，明确标注东八区
  - 四大主题板块顺序严格为：
    1. 重要合并（feature 类）
    2. 稳定性与可靠性（stability 类）
    3. 安全与依赖（security + dependency 类合并）
    4. 其他值得关注的变更（other 类，仅在有空位时显示）
  - 每条变更格式：`- **[仓库名]** 摘要描述 — *作者*`
  - 「需要关注」板块放在最后，每条说明具体风险原因
  - 空结果时输出纯文本：`过去 24 小时内无重大变更记录。`
  - 输出文件名为 `YYYY-MM-DD.md`，保存在 output/ 目录
- **Acceptance Criteria Addressed**: AC-8, AC-9, AC-10
- **Test Requirements**:
  - `programmatic` TR-5.1: 输出文件名格式正确（YYYY-MM-DD.md）
  - `programmatic` TR-5.2: 空结果时文件内容与指定文案完全一致
  - `programmatic` TR-5.3: 报告包含标题、时间范围、至少一个主题板块、需要关注板块（有数据时）
  - `human-judgement` TR-5.4: 人工检查排版美观度、语言简洁度、结构清晰度

## [ ] Task 6: 代码整体质量提升与日志完善
- **Priority**: medium
- **Depends On**: Task 1
- **Description**:
  - 添加详细的运行日志，包括每个步骤的开始/结束、统计数据（总提交数、过滤后数量、各分类数量）
  - 提取常量和配置到文件顶部，便于维护
  - 函数 docstring 补充（简要说明每个函数的作用）
  - 清理无用代码和冗余逻辑
  - 统一代码风格（命名、缩进等，遵循 PEP 8）
  - 确保脚本可直接执行（shebang + 可执行权限）
- **Acceptance Criteria Addressed**: NFR-3, NFR-5
- **Test Requirements**:
  - `programmatic` TR-6.1: 脚本无语法错误，可直接 python3 执行
  - `programmatic` TR-6.2: 运行日志清晰展示各步骤进度和统计数据
  - `human-judgement` TR-6.3: 代码结构清晰，分类规则集中易维护

## [ ] Task 7: 端到端验证与试运行
- **Priority**: high
- **Depends On**: Task 5, Task 6
- **Description**:
  - 在实际环境中运行完整脚本（拉取三个仓库 + 生成报告）
  - 检查生成的报告是否符合格式要求
  - 检查分类是否合理（抽查几条提交）
  - 验证总运行时间在可接受范围内
  - 确认无异常崩溃或错误
- **Acceptance Criteria Addressed**: AC-1, AC-2, AC-8, AC-10, NFR-1
- **Test Requirements**:
  - `programmatic` TR-7.1: 脚本完整运行无崩溃，退出码为 0
  - `programmatic` TR-7.2: output/ 目录下生成当日日期的 .md 文件
  - `programmatic` TR-7.3: 日志显示三个仓库均成功拉取
  - `human-judgement` TR-7.4: 人工审核生成的报告质量，确认内容有价值、分类合理
