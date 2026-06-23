# FreeBSD 三仓库变更日志工具 - The Implementation Plan (Decomposed and Prioritized Task List)

## [x] Task 1: 重构代码结构，拆分模块
- **Priority**: P0
- **Depends On**: None
- **Description**: 
  - 将现有的 `generate_changelog.py` 单文件拆分为更清晰的模块结构
  - 提取常量配置（仓库列表、正则模式）到独立模块
  - 提取 git 操作、分类逻辑、输出生成等为独立函数/模块
  - 保持向后兼容，主入口函数不变
- **Acceptance Criteria Addressed**: [NFR-4]
- **Test Requirements**:
  - `programmatic` TR-1.1: 重构后脚本能正常运行，不报错
  - `programmatic` TR-1.2: 核心功能（仓库拉取、提交获取）保持一致
  - `human-judgement` TR-1.3: 代码结构清晰，各模块职责单一，便于后续扩展
- **Notes**: 在现有基础上重构，不改变外部行为

## [x] Task 2: 增强分类规则，提升准确性
- **Priority**: P0
- **Depends On**: Task 1
- **Description**: 
  - 扩展安全相关模式：增加更多 CVE、SA、漏洞类型关键词
  - 扩展稳定性相关模式：增加 panic、deadlock、race condition、use-after-free 等内核相关术语
  - 扩展功能/重要合并模式：增加 MFC、merge from head、vendor import 等 FreeBSD 特有术语
  - 扩展依赖升级模式：针对 ports 仓库增加版本升级的识别，但需区分重大升级和常规 bump
  - 增加分类优先级和多标签支持：一个提交可匹配多个类别，取最高优先级
- **Acceptance Criteria Addressed**: [AC-4, AC-5, AC-6]
- **Test Requirements**:
  - `programmatic` TR-2.1: 包含 "CVE-2024-" 的提交被正确分类为 security
  - `programmatic` TR-2.2: 包含 "panic" 或 "deadlock" 的提交被分类为 stability
  - `programmatic` TR-2.3: 包含 "add support for" 或 "new driver" 的提交被分类为 feature
  - `programmatic` TR-2.4: 包含 "openssl update" 或 "bump" 关键库的提交被分类为 dependency
- **Notes**: 分类优先级：security > stability > feature > dependency

## [x] Task 3: 增强琐碎变更过滤
- **Priority**: P0
- **Depends On**: Task 2
- **Description**: 
  - 增强 ports 仓库的琐碎变更过滤：过滤纯版本号 bump、revision bump、pkg-plist 更新
  - 增加 doc 仓库的琐碎变更过滤：过滤纯翻译更新、格式调整
  - 增加基于文件数量和影响范围的判断：单文件单行修改的高概率为琐碎变更
  - 优化 is_trivial 函数，增加更多模式匹配
- **Acceptance Criteria Addressed**: [AC-3]
- **Test Requirements**:
  - `programmatic` TR-3.1: 仅含 "bump PORTREVISION" 的 ports 提交被过滤
  - `programmatic` TR-3.2: 仅含 "Update pkg-plist" 的提交被过滤
  - `programmatic` TR-3.3: 修复拼写错误的提交被过滤
  - `human-judgement` TR-3.4: 不过滤真正有意义的变更（如新端口添加、重大版本升级）
- **Notes**: 需注意避免误过滤，宁可多保留也不错过重要变更

## [x] Task 4: 改进相关变更主题分组算法
- **Priority**: P1
- **Depends On**: Task 3
- **Description**: 
  - 改进 group_related 函数，使用更智能的分组策略
  - 基于文件路径相似度：修改相同子系统/目录的提交归为一组
  - 基于提交信息关键词重叠：提高关键词匹配的准确性
  - 增加组内摘要生成：每组生成一句话总结，而非罗列每条提交
  - 限制每组最大显示条目数，超出时显示「及 N 项相关变更」
- **Acceptance Criteria Addressed**: [AC-8]
- **Test Requirements**:
  - `programmatic` TR-4.1: 修改同一目录下多个文件的提交被归为同一组
  - `programmatic` TR-4.2: 提交信息共享多个关键词的提交被归为同一组
  - `human-judgement` TR-4.3: 分组结果符合人工判断，主题连贯
- **Notes**: 分组是提升可读性的关键，需平衡准确性和实现复杂度

## [x] Task 5: 增强「待跟进事项」识别
- **Priority**: P1
- **Depends On**: Task 4
- **Description**: 
  - 扩展待跟进识别维度：不仅是 TODO/FIXME，还包括
    - 提交信息中提到 "needs test" 或 "no test" 的变更
    - 大跨度版本升级（如 major version bump）
    - 修改历史脆弱区域（如网络栈、文件系统核心）的变更
    - 提交信息中提到 "regression" 或 "risk" 的变更
  - 对待跟进事项按风险程度排序，取前 1-3 条
  - 每条待跟进事项说明关注原因
- **Acceptance Criteria Addressed**: [AC-7]
- **Test Requirements**:
  - `programmatic` TR-5.1: diff 中包含 "TODO" 或 "FIXME" 的提交被识别
  - `programmatic` TR-5.2: 提交信息包含 "needs testing" 的被识别为待跟进
  - `programmatic` TR-5.3: 「需要关注」部分条目数不超过 3 条
- **Notes**: 待跟进事项需要有明确的关注理由，避免空泛

## [x] Task 6: 优化输出格式和数量控制
- **Priority**: P0
- **Depends On**: Task 5
- **Description**: 
  - 优化输出结构：确保包含日期范围、四个主题分类、需要关注部分
  - 实现智能数量控制：关键变更总计 4-8 条，按类别优先级分配
  - 每条变更包含仓库标识和简短提交 hash（前 7 位）
  - 优化摘要生成：更精炼的语言，突出「意图」和「范围」
  - 输出文件命名为 `YYYY-MM-DD.md`，放在项目根目录
  - 确保无变更时输出固定文本
- **Acceptance Criteria Addressed**: [AC-9, AC-10, AC-11, AC-2, AC-12]
- **Test Requirements**:
  - `programmatic` TR-6.1: 输出文件命名格式正确（YYYY-MM-DD.md）
  - `programmatic` TR-6.2: 文件中包含明确的时间范围标注（东八区）
  - `programmatic` TR-6.3: 关键变更总数在 4-8 条之间（有足够变更时）
  - `programmatic` TR-6.4: 「需要关注」部分 1-3 条
  - `programmatic` TR-6.5: 无变更时输出「过去 24 小时内无重大变更记录。」
  - `human-judgement` TR-6.6: 输出结构清晰，易于扫读
- **Notes**: 数量控制是核心 UX 要求，需确保输出精炼

## [ ] Task 7: 端到端测试与验证
- **Priority**: P0
- **Depends On**: Task 6
- **Description**: 
  - 运行完整脚本，拉取三个仓库，生成当日变更日志
  - 验证输出文件格式和内容符合所有验收标准
  - 检查异常情况处理（网络失败、仓库不存在等）
  - 修复运行中发现的 bug
- **Acceptance Criteria Addressed**: [AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8, AC-9, AC-10, AC-11, AC-12]
- **Test Requirements**:
  - `programmatic` TR-7.1: 脚本成功运行，退出码为 0
  - `programmatic` TR-7.2: 三个仓库均被正确拉取/更新
  - `programmatic` TR-7.3: 生成的 md 文件存在且格式正确
  - `programmatic` TR-7.4: 所有验收标准的 programmatic 项均通过
  - `human-judgement` TR-7.5: 输出内容质量高，变更分类合理
- **Notes**: 这是最终验收步骤，需确保所有功能正常工作
