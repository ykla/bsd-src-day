# FreeBSD 三仓库自动化变更日志工具 - 实施计划

## [x] Task 1: 仓库主分支确认与拉取机制完善
- **Priority**: high
- **Depends On**: None
- **Description**: 
  - 确认三个 FreeBSD 仓库的主分支名称（main 或 master）
  - 完善 git 拉取逻辑，支持首次克隆和增量更新
  - 增加网络错误处理和重试机制
  - 确保拉取深度足够覆盖 24 小时内的提交
- **Acceptance Criteria Addressed**: [AC-1, AC-3]
- **Test Requirements**:
  - `programmatic` TR-1.1: 首次运行时三个仓库均被成功克隆到本地 repos 目录
  - `programmatic` TR-1.2: 二次运行时执行 fetch + reset 而非重新克隆
  - `programmatic` TR-1.3: 拉取失败时有明确错误信息且不中断整体流程
- **Notes**: freebsd-src 主分支可能是 main，需实际验证

## [x] Task 2: 时间窗口与提交提取模块
- **Priority**: high
- **Depends On**: [Task 1]
- **Description**: 
  - 实现东八区（UTC+8）时区的准确时间计算
  - 提取指定时间窗口内的所有提交（hash、作者、日期、标题、完整正文、修改文件列表）
  - 确保跨仓库提交获取的一致性
- **Acceptance Criteria Addressed**: [AC-2, AC-3]
- **Test Requirements**:
  - `programmatic` TR-2.1: 时间窗口计算准确，起始 = 当前东八区时间 - 24h
  - `programmatic` TR-2.2: 能正确获取三个仓库在时间窗口内的全部提交
  - `programmatic` TR-2.3: 每条提交包含 hash、author、date、subject、body、files 六个字段
- **Notes**: 使用 git log --since 结合 iso-strict 日期格式

## [x] Task 3: 琐碎提交过滤规则增强
- **Priority**: medium
- **Depends On**: [Task 2]
- **Description**: 
  - 扩展琐碎提交的识别模式（拼写、空白、格式、纯版本号 bump、pkg-plist 更新等）
  - 针对不同仓库特点定制过滤规则（ports 仓库有特殊的琐碎模式）
  - 确保不误删重要变更
- **Acceptance Criteria Addressed**: [AC-4]
- **Test Requirements**:
  - `programmatic` TR-3.1: 纯拼写/空白修复提交被过滤
  - `programmatic` TR-3.2: "bump port revision"、"update pkg-plist" 等 ports 常规操作被过滤
  - `programmatic` TR-3.3: 含有实质内容的提交不被误过滤
- **Notes**: 可基于提交标题 + 修改文件数量综合判断

## [x] Task 4: 智能分类引擎实现
- **Priority**: high
- **Depends On**: [Task 3]
- **Description**: 
  - 实现四类分类器：重要合并（feature）、稳定性与可靠性（stability）、安全与依赖（security + dependency）、待跟进事项（todo/risk）
  - 每类使用关键词模式匹配，结合文件路径上下文增强准确性
  - 优先级顺序：安全 > 稳定性 > 重要合并 > 依赖 > 待跟进
  - 为每条分类结果提供"证据"（匹配到的关键词或模式）
- **Acceptance Criteria Addressed**: [AC-5, AC-6, AC-7, AC-8]
- **Test Requirements**:
  - `programmatic` TR-4.1: 含 CVE/vulnerability 等关键词的提交被归类为安全类
  - `programmatic` TR-4.2: 含 fix/panic/crash/race 等关键词的提交被归类为稳定性类
  - `programmatic` TR-4.3: 含 add/new/implement/support 等关键词的新功能提交被归类为重要合并
  - `programmatic` TR-4.4: 含 TODO/FIXME 的提交被标记为待跟进
  - `programmatic` TR-4.5: 依赖升级（update/upgrade + 版本号）被归类为安全与依赖
- **Notes**: 分类基于提交标题 + 完整正文 + 修改文件路径

## [x] Task 5: 相关变更主题归纳
- **Priority**: medium
- **Depends On**: [Task 4]
- **Description**: 
  - 实现基于关键词相似度和文件路径关联的提交分组算法
  - 同一仓库内主题相关的提交归为一组
  - 为每组生成一个主题摘要
- **Acceptance Criteria Addressed**: [AC-9]
- **Test Requirements**:
  - `programmatic` TR-5.1: 同一主题的多个相关提交被归为一组
  - `human-judgement` TR-5.2: 分组结果符合人类对"相关变更"的判断
  - `programmatic` TR-5.3: 每组包含 1-5 条提交，过多时显示"及其他 N 项"
- **Notes**: 使用关键词交集 + 文件路径前缀相似度

## [x] Task 6: 报告生成与格式化输出
- **Priority**: high
- **Depends On**: [Task 5]
- **Description**: 
  - 生成结构化 Markdown 报告，包含：标题、覆盖时间范围、四个主题区块、需要关注部分
  - 关键变更总数控制在 4-8 条，需要关注 1-3 条
  - 每条变更包含：仓库标识、摘要描述、作者、范围提示
  - 实现空结果处理逻辑
- **Acceptance Criteria Addressed**: [AC-10, AC-11]
- **Test Requirements**:
  - `programmatic` TR-6.1: 输出 Markdown 文件结构正确，包含所有必要部分
  - `programmatic` TR-6.2: 有意义变更时，关键变更条目数在 4-8 之间
  - `programmatic` TR-6.3: 需要关注部分条目数在 1-3 之间
  - `programmatic` TR-6.4: 无有意义变更时，输出"过去 24 小时内无重大变更记录。"
  - `human-judgement` TR-6.5: 报告排版清晰，易于快速扫读
- **Notes**: 变更条数不足时显示全部，超出时按优先级截断

## [x] Task 7: 文件输出与集成测试
- **Priority**: high
- **Depends On**: [Task 6]
- **Description**: 
  - 将报告写入 `YYYY-MM-DD.md` 文件（输出目录可配置）
  - 确保 UTF-8 编码
  - 端到端测试：完整运行一次工具，验证各环节衔接
- **Acceptance Criteria Addressed**: [AC-12]
- **Test Requirements**:
  - `programmatic` TR-7.1: 输出文件名为 `YYYY-MM-DD.md` 格式（东八区日期）
  - `programmatic` TR-7.2: 文件编码为 UTF-8，中文内容正常显示
  - `programmatic` TR-7.3: 从 git 拉取到文件生成的完整流程可正常运行
- **Notes**: 输出目录默认为项目根目录的 output 子目录

## [x] Task 8: 错误处理与健壮性增强
- **Priority**: low
- **Depends On**: [Task 7]
- **Description**: 
  - 为各模块添加异常处理
  - 确保单个仓库拉取失败不影响其他仓库
  - 添加日志输出，便于排查问题
- **Acceptance Criteria Addressed**: [NFR-2]
- **Test Requirements**:
  - `programmatic` TR-8.1: 单个仓库拉取失败时工具继续运行
  - `programmatic` TR-8.2: 错误有明确日志输出
  - `programmatic` TR-8.3: 无网络时工具给出友好提示而非崩溃
- **Notes**: 使用 try/except 包裹各仓库的独立操作
