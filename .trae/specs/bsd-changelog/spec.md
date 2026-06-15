# FreeBSD 三仓库自动变更日志工具 - Product Requirement Document

## Overview
- **Summary**: 构建一个命令行 Python 工具，每日从 `freebsd-src`、`freebsd-doc`、`freebsd-ports` 三个 GitHub 仓库拉取过去 24 小时（东八区时区）内的提交，自动分类、过滤琐碎项，并生成一份按主题组织的高价值精炼摘要 Markdown 文件。
- **Purpose**: 让工程团队在不翻阅数百条 commit 的情况下，快速感知过去一天内 FreeBSD 生态中真正值得关注的变化——新能力、稳定性补丁、安全相关项、依赖升级、以及需要后续跟进的风险点。
- **Target Users**: FreeBSD 开发与运维工程师、下游依赖 FreeBSD 的产品团队、需要跟踪上游仓库变化的开发者。

## Goals
- **G1**: 自动从三个指定仓库拉取/更新 Git 提交，覆盖过去 24 小时（东八区）。
- **G2**: 基于提交信息、正文、受影响文件，将提交分类为「重要合并 / 稳定性与可靠性 / 安全与依赖 / 待跟进事项」四大主题，并过滤掉琐碎或常规变更。
- **G3**: 按主题组织输出，总计 4–8 条精炼高价值条目，辅以 1–3 条「需要关注」事项，并注明覆盖日期范围。
- **G4**: 将结果写入 `YYYY-MM-DD.md`（东八区当日）文件，便于版本化和归档。
- **G5**: 在无重大变更时输出统一样式的占位文本「过去 24 小时内无重大变更记录。」。

## Non-Goals (Out of Scope)
- 不做实时监控或 Web UI（仅 CLI + 单文件产出）。
- 不做跨仓库 PR 级别的自动关联（仅基于 commit 级别证据）。
- 不接入 GitHub API / Issues，仅使用本地 `git` 命令（避免 token 依赖）。
- 不做自然语言生成（LLM）摘要，严格基于 commit 文本与规则式分类。
- 不处理仓库内部的分支策略、回退流程等复杂工作流（只看 origin 默认分支的 commit 流）。

## Background & Context
- 现有实现位于 [generate_changelog.py](file:///workspace/generate_changelog.py)，包含仓库克隆、提交获取、正则分类、Markdown 输出四个阶段，但在分支名检测、分类准确度、摘要精炼度、以及「需要关注」事项识别上有明显改进空间。
- FreeBSD 三个仓库默认分支为 `master`，而不是常见的 `main`；当前实现硬编码 `origin/main` 会失败。
- 三个仓库的 commit 量级差异很大：`freebsd-ports` 日均可达数百条，多数为端口 bump；`freebsd-src` 日均可变；`freebsd-doc` 相对较少。过滤策略必须对 ports 更严格。
- 时区要求为东八区（UTC+8），时间范围需要使用带时区信息的 ISO 时间戳传递给 `git log --since`。

## Functional Requirements
- **FR-1 仓库准备**: 工具支持首次克隆和增量更新三个仓库：`freebsd-src`、`freebsd-doc`、`freebsd-ports`；自动检测默认分支（优先 `master`，回退 `main`），避免硬编码分支名。
- **FR-2 时间范围**: 以当前东八区时间为终点，向前推 24 小时作为起始时间；在 git 命令中传入带时区信息的 ISO 时间戳。
- **FR-3 提交抓取**: 对每个仓库，抓取时间范围内的 commit 哈希、作者、提交日期、标题、正文、受影响文件列表。
- **FR-4 琐碎过滤**: 使用基于正则与关键字的规则过滤掉拼写修正、空白调整、端口版本号机械 bump、pkg-plist 重生成、mark broken/deprecated 等无价值提交。
- **FR-5 分类**: 将未被过滤的提交按优先级分类为 `security` → `stability` → `feature` → `dependency` → `todo` → `other`；分类同时考虑标题与正文。
- **FR-6 主题归纳**: 同一仓库内共享关键词（≥2 个 4+ 字符关键词重合）的提交视为一组，以主题方式显示，避免逐条罗列。
- **FR-7 摘要生成**: 每条目包含仓库名、被截断但可读的 commit 标题、受影响的顶层目录范围提示、作者名；正文信息中的关键段落不强行写入（避免过密）。
- **FR-8 输出 Markdown**: 输出包含：标题、覆盖日期范围说明、四大主题分区、「需要关注」小节（最多 3 条，来自包含 TODO/FIXME/XXX/HACK、或有明显风险信号的提交）；最终文件路径为 `output/YYYY-MM-DD.md`（以东八区日期）。
- **FR-9 空结果占位**: 如过滤后无有意义变更，输出内容仅为一行文本：「过去 24 小时内无重大变更记录。」。
- **FR-10 日志与可调试输出**: 运行过程中打印每个仓库抓到的提交数、过滤后有效数、按分类的统计，便于判断过滤是否过于激进或宽松。

## Non-Functional Requirements
- **NFR-1 可执行性**: 工具为单文件 Python 3 脚本，仅使用标准库（`subprocess`, `pathlib`, `datetime`, `re`, `collections`），不依赖第三方包。
- **NFR-2 健壮性**: `git` 命令失败不应导致工具崩溃；应打印错误并继续处理其他仓库或干净退出。
- **NFR-3 可重现性**: 同一运行窗口内重复执行，输出文件内容稳定（不依赖随机排序）。
- **NFR-4 时间性能**: 首次克隆三个大型仓库可能耗时较长，但应使用 `--depth` 控制增量下载体积；增量执行应在 2 分钟内完成。
- **NFR-5 时区一致性**: 所有时间计算与输出文件命名统一使用东八区（UTC+8）。
- **NFR-6 代码风格**: 与现有 [generate_changelog.py](file:///workspace/generate_changelog.py) 风格一致，避免大的重写。

## Constraints
- **Technical**: 仅 Python 3 标准库；使用 `git` CLI 而非 Git 库；不使用 GitHub API / Token。
- **Business**: 输出必须对工程师可读，强调相关性与扫读友好；总条目建议 4–8；「需要关注」1–3 条。
- **Dependencies**: 运行环境需安装 `git` 并具备访问 `github.com` 的网络；需要可用磁盘空间保存三个本地仓库（几十 MB～数 GB 级别）。

## Assumptions
- 运行环境有可用的 Python 3.8+ 与 `git` 2.x。
- 三个仓库默认分支为 `master`，脚本可回退至 `main`。
- 每日运行一次或按需运行，不会被要求维持长驻进程。
- 抓不到提交（无网络、仓库为空、时间范围内无新 commit）视为合法状态，不是崩溃。

## Acceptance Criteria

### AC-1: 仓库可克隆与增量更新
- **Given**: 干净工作目录且未存在本地仓库副本
- **When**: 运行工具执行初始化
- **Then**: `repos/freebsd-src`、`repos/freebsd-doc`、`repos/freebsd-ports` 三个目录存在并已完成浅克隆；再次运行时执行 fetch + reset 到默认分支而不是固定 `main`
- **Verification**: `programmatic`

### AC-2: 时间范围正确（东八区 24 小时窗口）
- **Given**: 执行脚本的本地时区可以是任意
- **When**: 脚本计算时间窗口并向 git 传参
- **Then**: `git log --since` 传入的参数为带 +0800 时区的 ISO 时间；输出 Markdown 中的「覆盖时间范围」与文件名均使用东八区当日日期
- **Verification**: `programmatic`

### AC-3: 琐碎项被过滤且不污染输出
- **Given**: 过去 24 小时内存在明显琐碎提交（如 `Fix typo in README`、`Bump port revision`、`Regen pkg-plist`）
- **When**: 脚本执行 `is_trivial` 与 `is_significant` 判断
- **Then**: 这类提交不会出现在最终 Markdown 正文里；它们的数量可在控制台统计中显示
- **Verification**: `programmatic`

### AC-4: 分类结果覆盖四大主题并按优先级排序
- **Given**: 存在安全、稳定性、特性、依赖四类提交
- **When**: 脚本对其分类
- **Then**: 安全类不被误判为其他；输出按「重要合并 → 稳定性与可靠性 → 安全与依赖」顺序出现
- **Verification**: `programmatic`

### AC-5: 「需要关注」小节存在且内容合理
- **Given**: 提交中包含 `TODO` / `FIXME` / `XXX` / `HACK` 关键字，或被识别为潜在风险（如涉及已知脆弱区域但缺少测试信息）
- **When**: 脚本扫描并汇总
- **Then**: 最终 Markdown 存在「## 需要关注」小节（1–3 条，按需），每条均含仓库名与 commit 摘要
- **Verification**: `human-judgment`

### AC-6: 输出结构符合约定 Markdown 样式
- **Given**: 有有效变更
- **When**: 生成输出文件
- **Then**: 文件包含一级标题、覆盖时间范围、2–4 个二级标题区块，总条目 4–8 条；结构与用户需求描述一致
- **Verification**: `human-judgment`

### AC-7: 无重大变更时输出占位文本
- **Given**: 时间窗口内无有效提交
- **When**: 脚本写文件
- **Then**: `output/YYYY-MM-DD.md` 仅含一行「过去 24 小时内无重大变更记录。」
- **Verification**: `programmatic`

### AC-8: 脚本不依赖第三方包且可直接执行
- **Given**: 仅有 Python 3 标准库与系统 `git`
- **When**: `python3 generate_changelog.py`
- **Then**: 脚本无 `ModuleNotFoundError` 等依赖类错误，完整运行到结束并产出文件
- **Verification**: `programmatic`

### AC-9: 失败安全——单个仓库失败不阻塞其他
- **Given**: 其中一个仓库 fetch 失败或目录不可写
- **When**: 运行脚本
- **Then**: 脚本输出错误信息并尽可能继续处理其他仓库；不抛未捕获异常
- **Verification**: `programmatic`

## Open Questions
- [ ] 是否需要把分类规则做成外部配置文件（yaml/toml）以便团队自定义？当前以代码内置正则实现即可，但未来可考虑。
- [ ] 是否需要对输出 Markdown 追加 commit 链接（指向 GitHub）？当前需求未强调，留作后续迭代。
- [ ] `--depth 200` 在极端繁忙日可能不足，是否改为按时间窗口 `--shallow-since`？可在后续版本优化。
