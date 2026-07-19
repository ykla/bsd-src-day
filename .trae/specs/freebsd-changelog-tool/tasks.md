# FreeBSD 三仓库自动化变更日志工具 - The Implementation Plan (Decomposed and Prioritized Task List)

## [ ] Task 1: 重构重要性评分系统与过滤逻辑
- **Priority**: high
- **Depends On**: None
- **Description**: 
  - 引入提交重要性评分机制，综合考虑：仓库权重（src > ports > doc）、分类优先级、影响文件数量、核心路径匹配
  - 增强琐碎变更过滤规则，补充 ports 仓库的常见琐碎模式（如纯 PORTVERSION bump、pkg-plist 自动生成等）
  - 按评分排序，确保只保留最高价值的条目
- **Acceptance Criteria Addressed**: AC-2, AC-5
- **Test Requirements**:
  - `programmatic` TR-1.1: 构造包含不同类型提交的测试集，验证琐碎提交被过滤
  - `programmatic` TR-1.2: 验证重要性评分排序符合预期（安全 > 稳定性 > 功能，src > ports > doc）
  - `programmatic` TR-1.3: 验证输出条目总数不超过 8 条关键变更 + 3 条待跟进

## [ ] Task 2: 改进主题归纳与分组算法
- **Priority**: high
- **Depends On**: Task 1
- **Description**: 
  - 改进 `group_related` 函数，基于文件路径前缀（子系统）、关键词相似度、提交时间邻近性多维度分组
  - 每组生成主题标题和摘要描述，而非简单罗列提交信息
  - 每组最多展示 3 条具体提交，超出则合并说明
- **Acceptance Criteria Addressed**: AC-6
- **Test Requirements**:
  - `programmatic` TR-2.1: 同一子系统（如 sys/net/）的多条提交被归为一组
  - `human-judgement` TR-2.2: 评审输出的主题描述是否具有连贯性和可读性
  - `programmatic` TR-2.3: 每组超过 3 条时正确显示「及其他 N 项」

## [ ] Task 3: 增强「需要关注」识别逻辑
- **Priority**: high
- **Depends On**: Task 1
- **Description**: 
  - 除了 TODO/FIXME 模式匹配，增加以下风险识别：
    - 触及历史脆弱区域（如网络栈、文件系统、内存管理）的大改动
    - 提交信息中包含 "may break", "incomplete", "needs review" 等风险关键词
    - 缺少测试文件变更的核心功能改动
  - 按风险程度排序，仅取前 1-3 条
- **Acceptance Criteria Addressed**: AC-4
- **Test Requirements**:
  - `programmatic` TR-3.1: 包含 TODO/FIXME 的提交被识别
  - `programmatic` TR-3.2: 风险关键词被正确匹配
  - `programmatic` TR-3.3: 需要关注条目数量在 0-3 之间

## [ ] Task 4: 调整输出格式与文件输出
- **Priority**: high
- **Depends On**: Task 2, Task 3
- **Description**: 
  - 输出文件从 `output/YYYY-MM-DD.md` 改为工作目录根目录下的 `YYYY-MM-DD.md`
  - 调整 Markdown 结构：日期范围 → 重要合并 → 稳定性与可靠性 → 安全与依赖 → 需要关注
  - 确保空变更日输出：「过去 24 小时内无重大变更记录。」
  - 每条目包含仓库标识、主题描述、涉及范围（模块/目录）
- **Acceptance Criteria Addressed**: AC-7, AC-8
- **Test Requirements**:
  - `programmatic` TR-4.1: 输出文件位于工作目录根目录，命名为 YYYY-MM-DD.md
  - `programmatic` TR-4.2: 文件包含所有要求的章节
  - `programmatic` TR-4.3: 空变更日输出指定文本

## [ ] Task 5: 时区与时间范围校准
- **Priority**: medium
- **Depends On**: None
- **Description**: 
  - 确保所有时间计算基于东八区（UTC+8）
  - 输出日期以当天东八区日期为准
  - 验证 `git log --since` 参数的时区处理正确
- **Acceptance Criteria Addressed**: AC-1, AC-9
- **Test Requirements**:
  - `programmatic` TR-5.1: 设置不同系统时区，验证输出日期始终为东八区
  - `programmatic` TR-5.2: git log --since 的时间范围覆盖过去 24 小时整

## [ ] Task 6: 错误处理与优雅降级
- **Priority**: medium
- **Depends On**: None
- **Description**: 
  - 仓库克隆/更新失败时，使用本地已有数据继续分析并给出警告
  - git 命令异常时的错误捕获和友好提示
  - 网络超时处理
- **Acceptance Criteria Addressed**: NFR-2
- **Test Requirements**:
  - `programmatic` TR-6.1: 模拟网络故障，验证工具不崩溃且输出有意义的错误信息
  - `programmatic` TR-6.2: 仓库已存在但远端不可达时，使用本地数据继续

## [ ] Task 7: 端到端测试与文档更新
- **Priority**: medium
- **Depends On**: Task 4, Task 5, Task 6
- **Description**: 
  - 运行完整流程，验证输出质量
  - 更新 README.md 说明使用方法
  - 清理未使用的代码和变量
- **Acceptance Criteria Addressed**: AC-1 through AC-9
- **Test Requirements**:
  - `programmatic` TR-7.1: 完整运行工具，成功生成当日变更日志
  - `human-judgement` TR-7.2: 人工评审输出内容的质量和可读性
  - `programmatic` TR-7.3: README 包含安装和使用说明
