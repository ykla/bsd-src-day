# FreeBSD 三仓库自动化变更日志工具 - 实施计划

## [x] Task 1: 重构输出路径与文件命名
- **Priority**: high
- **Depends On**: None
- **Description**:
  - 将输出文件从 `output/YYYY-MM-DD.md` 调整为工作目录根目录下的 `YYYY-MM-DD.md`
  - 确保日期格式为东八区当前日期
  - 移除 OUTPUT_DIR 变量或调整为工作目录
- **Acceptance Criteria Addressed**: AC-8, AC-9
- **Test Requirements**:
  - `programmatic` TR-1.1: 运行工具后，工作目录根目录下生成 `YYYY-MM-DD.md` 文件
  - `programmatic` TR-1.2: 文件名中的日期与东八区当前日期一致
- **Notes**: 现有代码输出到 output/ 目录，需调整到根目录

## [x] Task 2: 增强错误处理与可靠性
- **Priority**: high
- **Depends On**: None
- **Description**:
  - 仓库同步失败时（如网络问题），记录错误但不崩溃，跳过失败仓库继续处理其他仓库
  - 检查 git 命令是否可用，不可用时给出友好错误提示
  - 处理空提交列表、解析失败等边界情况
- **Acceptance Criteria Addressed**: NFR-2
- **Test Requirements**:
  - `programmatic` TR-2.1: 模拟一个仓库 URL 错误，工具仍能完成其他仓库的分析和报告生成
  - `programmatic` TR-2.2: git 未安装时给出明确错误提示并正常退出
- **Notes**: 现有代码中 run_cmd 已处理 CalledProcessError，但 init_repos 中未对失败情况做容错

## [x] Task 3: 优化提交分类与过滤逻辑
- **Priority**: high
- **Depends On**: None
- **Description**:
  - 完善安全、稳定性、新功能、依赖四大类别的正则模式，提高识别准确率
  - 增强琐碎变更过滤规则，覆盖更多 FreeBSD 常见的低价值提交（如 MFC 标记、版本回退等）
  - 优化分类优先级：安全 > 稳定性 > 新功能 > 依赖
  - 确保 "待跟进事项" 基于提交信息和 diff 内容中的 TODO/FIXME/XXX 标记
- **Acceptance Criteria Addressed**: AC-3, AC-4, AC-5, AC-6, AC-7
- **Test Requirements**:
  - `programmatic` TR-3.1: 包含 "CVE-2024-1234" 的提交被分类为 security
  - `programmatic` TR-3.2: 包含 "fix kernel panic" 的提交被分类为 stability
  - `programmatic` TR-3.3: 包含 "add new driver" 的提交被分类为 feature
  - `programmatic` TR-3.4: 标题为 "Fix typo" 的提交被标记为 trivial 并过滤
  - `programmatic` TR-3.5: 包含 "TODO" 标记的提交出现在待关注列表
- **Notes**: 现有分类逻辑已有基础，需完善模式和边界处理

## [x] Task 4: 优化报告生成与内容组织
- **Priority**: high
- **Depends On**: Task 1, Task 3
- **Description**:
  - 报告标题和结构调整为：日期范围、重要合并、稳定性与可靠性、安全与依赖、需要关注
  - 控制每个板块条目数量，总关键变更 4-8 条，需要关注 1-3 条
  - 优化变更摘要生成，更精炼地描述每条变更的意图和范围
  - 相关变更归组逻辑优化，确保同一主题的多条提交被正确归并
  - 提交链接或引用格式清晰，标注仓库来源
- **Acceptance Criteria Addressed**: AC-8, AC-10, NFR-3
- **Test Requirements**:
  - `programmatic` TR-4.1: 生成的报告包含四大板块（有内容时）和需要关注板块
  - `programmatic` TR-4.2: 报告开头注明覆盖的日期范围（东八区）
  - `programmatic` TR-4.3: 每条变更标注所属仓库
  - `human-judgement` TR-4.4: 报告整体结构清晰，语言简洁，易于快速扫读
- **Notes**: 现有报告结构基本可用，需调整顺序和精炼内容

## [x] Task 5: 时区正确性验证与测试
- **Priority**: medium
- **Depends On**: None
- **Description**:
  - 确保所有时间计算使用东八区（UTC+8）时区
  - 验证 git log --since 参数的时区格式正确
  - 验证输出文件名中的日期为东八区日期
- **Acceptance Criteria Addressed**: AC-2
- **Test Requirements**:
  - `programmatic` TR-5.1: since_date 和 now 均为带东八区时区的 datetime 对象
  - `programmatic` TR-5.2: 传递给 git log 的 --since 参数包含正确的 +0800 偏移
  - `programmatic` TR-5.3: 文件名日期与东八区当前日期一致
- **Notes**: 现有代码使用了 timezone(timedelta(hours=8))，需验证正确性

## [x] Task 6: 代码清理与可维护性提升
- **Priority**: medium
- **Depends On**: Task 2, Task 3, Task 4
- **Description**:
  - 所有正则模式集中管理，添加注释说明用途
  - 函数职责清晰，添加必要的 docstring
  - 移除未使用的代码和变量
  - 确保代码风格一致
- **Acceptance Criteria Addressed**: NFR-4
- **Test Requirements**:
  - `human-judgement` TR-6.1: 正则模式集中定义在文件顶部，有清晰注释
  - `human-judgement` TR-6.2: 函数有明确的输入输出说明
  - `programmatic` TR-6.3: 无未使用的导入或变量
- **Notes**: 代码质量优化任务

## [x] Task 7: 端到端运行验证
- **Priority**: high
- **Depends On**: Task 1, Task 2, Task 3, Task 4, Task 5, Task 6
- **Description**:
  - 完整运行工具，拉取真实仓库数据并生成报告
  - 验证输出文件内容符合规格要求
  - 检查报告中各板块内容是否合理
- **Acceptance Criteria Addressed**: AC-1, AC-8, AC-9, AC-10
- **Test Requirements**:
  - `programmatic` TR-7.1: 工具完整运行无崩溃，退出码为 0
  - `programmatic` TR-7.2: 输出文件存在且内容非空（或符合无变更格式）
  - `human-judgement` TR-7.3: 报告内容符合预期，分类和归纳合理
- **Notes**: 最终验证任务，确保整体功能正确
