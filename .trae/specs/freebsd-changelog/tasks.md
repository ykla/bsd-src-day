# FreeBSD 三仓库自动化变更日志工具 - 实施计划

## [x] Task 1: 确认代码库现状与工具能力
- **Priority**: P0
- **Depends On**: None
- **Description**: 
  - 审阅 `/workspace/generate_changelog.py` 的功能是否覆盖 PRD 中的 FR-1 ~ FR-11
  - 确认环境安装 Python 3 与 git;确认输出目录策略(写入 `/workspace/output/YYYY-MM-DD.md`)
- **Acceptance Criteria Addressed**: AC-1, AC-8
- **Test Requirements**:
  - `programmatic` TR-1.1: `python3 --version` 可用;`git --version` 可用
  - `programmatic` TR-1.2: `/workspace/generate_changelog.py` 可被 `python3 -c "import ast; ast.parse(open('/workspace/generate_changelog.py').read())"` 解析成功

## [x] Task 2: 编写 PRD / 规格文档
- **Priority**: P0
- **Depends On**: Task 1
- **Description**: 
  - 将需求落盘为 `spec.md`(含 FR/NFR/AC/Open Questions),以及本 `tasks.md` 与 `checklist.md`
  - 保存于 `/workspace/.trae/specs/freebsd-changelog/`
- **Acceptance Criteria Addressed**: 流程要求;不直接对应产品 AC,但为所有 AC 的前置
- **Test Requirements**:
  - `programmatic` TR-2.1: `/workspace/.trae/specs/freebsd-changelog/spec.md`、`tasks.md`、`checklist.md` 文件存在
  - `human-judgement` TR-2.2: 审阅者确认规格覆盖「三仓库 / 24h 窗口 / 四类主题 / 需要关注 / 文件名 `YYYY-MM-DD.md`」

## [/] Task 3: 执行工具——拉取并分析三个仓库
- **Priority**: P0
- **Depends On**: Task 1
- **Description**: 
  - 运行 `python3 /workspace/generate_changelog.py`
  - 脚本会依次:
    1. 初始化/更新 `freebsd-src`、`freebsd-doc`、`freebsd-ports` 三个仓库到 `/workspace/repos/`
    2. 基于当前东八区时间倒推 24 小时,拉取窗口内提交
    3. 过滤琐碎提交,按 security/stability/feature/dependency/todo 分类,聚合相关提交
    4. 生成 markdown,写入 `/workspace/output/YYYY-MM-DD.md`
- **Acceptance Criteria Addressed**: AC-1, AC-2, AC-3, AC-4, AC-5, AC-6, AC-7, AC-8
- **Test Requirements**:
  - `programmatic` TR-3.1: 脚本退出码为 0
  - `programmatic` TR-3.2: `/workspace/repos/freebsd-src`、`freebsd-doc`、`freebsd-ports` 存在 `.git` 子目录
  - `programmatic` TR-3.3: `/workspace/output/2026-06-09.md` 存在
  - `programmatic` TR-3.4: 终端输出含 `时间范围: ... (东八区)` 与各仓库提交数量统计

## [ ] Task 4: 校验输出文件内容结构与质量
- **Priority**: P0
- **Depends On**: Task 3
- **Description**: 
  - 检查生成的 `output/2026-06-09.md` 的:
    - 文件名格式
    - 头部日期范围标注与「东八区」标识
    - 主题区块数量(4–8 条)
    - 是否存在仓库标签 `[freebsd-src]` / `[freebsd-doc]` / `[freebsd-ports]`
    - 是否存在「需要关注」或「过去 24 小时内无重大变更记录。」两种之一
- **Acceptance Criteria Addressed**: AC-2, AC-3, AC-4, AC-5, AC-6, AC-7
- **Test Requirements**:
  - `programmatic` TR-4.1: 文件名匹配 `^\d{4}-\d{2}-\d{2}\.md$`
  - `programmatic` TR-4.2: 文件头部存在覆盖时间范围行并出现「东八区」
  - `programmatic` TR-4.3: 若存在主体内容,至少出现一个二级标题(`## `),并出现 `[freebsd-` 标签
  - `human-judgement` TR-4.4: 人工审阅条目精炼度(是否避免逐条罗列,是否有意义而非 trivial)

## [ ] Task 5: 健壮性回归——检查脚本异常路径(轻量)
- **Priority**: P1
- **Depends On**: Task 3
- **Description**: 
  - 确认脚本无 `pip` 依赖,`import` 仅使用标准库
  - 确认 `run_cmd` 不会因 `subprocess.CalledProcessError` 崩溃(已捕获,仅返回错误码)
- **Acceptance Criteria Addressed**: AC-8, NFR-4
- **Test Requirements**:
  - `programmatic` TR-5.1: `grep -E '^(import|from)' /workspace/generate_changelog.py | grep -vE '^(import|from) (os|subprocess|datetime|re|pathlib|collections|io|sys)$'` 不产生任何非标准库匹配(标准库集合以实际脚本 imports 为准)
