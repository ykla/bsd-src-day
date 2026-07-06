# FreeBSD 三仓库自动化变更日志工具 - 实施计划

## [x] Task 1: 优化仓库拉取与初始化逻辑
- **Priority**: high
- **Depends On**: None
- **Description**: 
  - 优化现有 `init_repos` 函数，确保三个仓库正确拉取和更新
  - 处理网络异常和重试逻辑
  - 确保使用正确的主分支名称（main）
- **Acceptance Criteria Addressed**: AC-1
- **Test Requirements**:
  - `programmatic` TR-1.1: 运行工具后，repos 目录下存在三个仓库目录（freebsd-src、freebsd-doc、freebsd-ports）
  - `programmatic` TR-1.2: 每个仓库的 git log 能正常输出最新提交
  - `programmatic` TR-1.3: 重复运行时执行 fetch + reset 而非重新 clone
- **Notes**: 现有基础代码已有此功能，需验证并确保稳定性

## [x] Task 2: 增强提交分类与过滤规则
- **Priority**: high
- **Depends On**: Task 1
- **Description**: 
  - 优化琐碎变更的识别规则，增加更多 FreeBSD 项目特有的琐碎模式
  - 增强四大类别（安全、稳定性、功能、依赖）的模式匹配精度
  - 增加提交正文（body）和受影响文件路径的分析权重
  - 优化分类优先级逻辑
- **Acceptance Criteria Addressed**: AC-3, AC-4
- **Test Requirements**:
  - `programmatic` TR-2.1: 包含 "Fix typo"、"Remove trailing whitespace" 等的提交被正确识别为琐碎
  - `programmatic` TR-2.2: 包含 "CVE"、"security"、"vulnerability" 的提交被分类为安全
  - `programmatic` TR-2.3: 包含 "fix crash"、"panic"、"regression" 的提交被分类为稳定性
  - `human-judgement` TR-2.4: 人工抽检 20 条提交，分类准确率达到 80% 以上
- **Notes**: 基于现有模式匹配规则进行增强

## [x] Task 3: 实现智能归组与摘要生成
- **Priority**: high
- **Depends On**: Task 2
- **Description**: 
  - 改进 `group_related` 函数，使用更智能的归组算法（关键词权重、文件路径相似度）
  - 优化摘要生成逻辑，确保每条摘要简洁且包含关键信息（仓库、范围、核心内容）
  - 实现变更重要性评分机制，用于排序和数量控制
- **Acceptance Criteria Addressed**: AC-10
- **Test Requirements**:
  - `programmatic` TR-3.1: 同一模块的多条相关提交被归为同一组
  - `human-judgement` TR-3.2: 归组结果符合人工判断的相关性
  - `human-judgement` TR-3.3: 摘要语言简洁，能快速传达核心信息
- **Notes**: 归组算法需要在精确性和性能之间取得平衡

## [x] Task 4: 优化输出格式与数量控制
- **Priority**: high
- **Depends On**: Task 3
- **Description**: 
  - 按用户要求的四个主题组织输出（重要合并、稳定性与可靠性、安全与依赖、待跟进事项）
  - 实现关键变更总数控制在 4-8 条的逻辑
  - 实现「需要关注」部分，列出 1-3 个风险事项
  - 调整输出文件路径，确保保存为 `年-月-日.md` 格式
  - 实现无重大变更时的输出逻辑
- **Acceptance Criteria Addressed**: AC-5, AC-6, AC-7, AC-8, AC-9
- **Test Requirements**:
  - `programmatic` TR-4.1: 输出文件命名为 `YYYY-MM-DD.md` 格式
  - `programmatic` TR-4.2: 报告包含日期范围说明（东八区）
  - `programmatic` TR-4.3: 关键变更总数在 4-8 条之间（有足够变更时）
  - `programmatic` TR-4.4: 「需要关注」部分有 1-3 个事项（有风险时）
  - `programmatic` TR-4.5: 无变更时输出指定文本
  - `human-judgement` TR-4.6: 输出结构清晰，易于扫读
- **Notes**: 数量控制需要智能选择最重要的变更，而非简单截断

## [x] Task 5: 端到端测试与优化
- **Priority**: medium
- **Depends On**: Task 4
- **Description**: 
  - 进行完整的端到端运行测试
  - 验证时区计算的正确性
  - 优化整体执行效率
  - 修复发现的 bug 和边界情况
- **Acceptance Criteria Addressed**: AC-2, NFR-1, NFR-2, NFR-3
- **Test Requirements**:
  - `programmatic` TR-5.1: 时间范围计算正确（东八区过去 24 小时）
  - `programmatic` TR-5.2: 完整运行在 10 分钟内完成
  - `human-judgement` TR-5.3: 整体报告质量符合预期
  - `programmatic` TR-5.4: 脚本退出码为 0，无运行时错误
- **Notes**: 可能需要调整 git clone depth 来平衡性能和数据完整性
