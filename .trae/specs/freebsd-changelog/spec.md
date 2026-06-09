# FreeBSD 三仓库自动化变更日志工具 - Product Requirement Document

## Overview
- **Summary**: 针对 `freebsd-src`、`freebsd-doc`、`freebsd-ports` 三个 GitHub 仓库,构建一个自动化工具,每日拉取过去 24 小时内的所有提交,经过分类、过滤、归类聚合,输出一份按主题组织的精炼高价值变更摘要 markdown 文件(以年-月-日.md 命名),便于工程团队快速扫读关键动态。
- **Purpose**: 将三个 FreeBSD 上游仓库每天数十至数百条提交浓缩为 4–8 条关键变更与 1–3 条待跟进事项,去除拼写修复、格式调整等琐碎噪音,聚焦于引入新能力、影响系统行为、修复稳定性/安全问题、升级依赖等有意义变更。
- **Target Users**: FreeBSD 相关工程团队、下游发行版维护者、需要跟踪上游关键变更的开发者与运维。

## Goals
- 每日自动化拉取三个仓库的最新提交,确保分析基于近 24 小时窗口(东八区时区)。
- 将提交按「重要合并 / 稳定性与可靠性 / 安全与依赖」等主题归类,并以聚合方式呈现。
- 识别并标注「需要关注」的条目(缺少测试、高风险改动、遗留 TODO/FIXME 等)。
- 将结果写入 `YYYY-MM-DD.md` 文件,便于归档与查阅。

## Non-Goals (Out of Scope)
- 不做代码级深度审阅或语义理解(仅基于提交信息、变更文件路径、正则关键字)。
- 不提供 Web 界面或历史对比查询(仅单次生成当日文件)。
- 不发送邮件/Slack/飞书等通知(仅落盘 markdown)。
- 不翻译提交信息(保持英文原文或中文摘要不做强制翻译)。
- 不尝试抓取 GitHub Issue/PR 讨论(仅依赖 git 提交对象与本地 diff-tree 信息)。

## Background & Context
- 仓库:
  - `https://github.com/freebsd/freebsd-src` (操作系统源码,提交量大,核心稳定性与安全来源)
  - `https://github.com/freebsd/freebsd-doc` (文档)
  - `https://github.com/freebsd/freebsd-ports` (软件包集合,包含大量版本 bump 与依赖调整)
- 既有实现位于 `/workspace/generate_changelog.py`,已实现:
  - 仓库 clone/fetch (depth=200)
  - 基于 `git log --since` 拉取近 24 小时提交
  - 提交分类(security/stability/feature/dependency/todo/other)
  - 琐碎提交过滤(spelling/whitespace/typo/minor fix 等)
  - 按仓库+关键词重叠进行相关提交分组
  - 输出 markdown 到 `output/YYYY-MM-DD.md`
- 当前环境使用东八区时区,日期为 2026-06-09。

## Functional Requirements
- **FR-1**: 工具能通过 git 拉取(首次 clone、后续 fetch)三个 FreeBSD 仓库,并将工作副本维持在 `origin/main` 或默认主分支。
- **FR-2**: 以当前时间(东八区)倒推 24 小时为时间窗口,提取该窗口内所有提交。
- **FR-3**: 对每条提交,至少获取:commit hash、作者、提交时间、标题、完整 body、变更文件列表(用于路径判断与范围提示)。
- **FR-4**: 将提交按规则进行分类:
  - 安全(security):包含 CVE、vulnerability、overflow、SA 等关键词或模式。
  - 稳定性(stability):包含 crash、panic、bug fix、regression、leak、revert 等。
  - 重要合并/新能力(feature):引入新 feature、driver、sysctl、版本升级带具体版本号、merge from vendor/contrib 等。
  - 依赖(dependency):升级/import 重要依赖(OpenSSL、LLVM/Clang、OpenSSH、zlib 等)或 port 版本 bump。
  - TODO/follow-up:提交文本或代码中出现 TODO/FIXME/XXX/HACK。
  - other:以上皆非但通过「有意义」判定。
- **FR-5**: 过滤琐碎提交(拼写修复、缩进、空白、注释清理、pkg-plist 刷新、mark broken/deprecated 等)。
- **FR-6**: 将剩余有意义提交按主题聚合成 4–8 条条目,相关提交按仓库内关键词重叠聚合以避免逐条罗列。
- **FR-7**: 输出 markdown 文件,文件名为 `YYYY-MM-DD.md`,其中日期为当前东八区日期。
- **FR-8**: markdown 顶部需注明覆盖时间范围(精确到分钟,标注「东八区」)。
- **FR-9**: 主体包含至少一个主题区块(若该时段无有意义变更,整份文件只输出一句「过去 24 小时内无重大变更记录。」)。
- **FR-10**: 存在「需要关注」区块,列出 1–3 条潜在风险或需后续跟进事项(例如含 TODO 的提交)。
- **FR-11**: 每条陈述需附带来源证据(仓库名、作者、提交摘要),避免推测。

## Non-Functional Requirements
- **NFR-1** (可维护): 工具以单文件 Python 脚本形式存在,不引入外部 PyPI 依赖,仅使用标准库 + 系统 git。
- **NFR-2** (可预测与可重复): 同一组仓库状态下多次运行输出一致(时间窗口除外)。
- **NFR-3** (性能/带宽友好): 使用 `--depth=200` 做浅克隆/浅 fetch,避免全量历史下载。
- **NFR-4** (健壮): 网络失败或分支名差异时给出清晰错误或降级输出,而非 crash。
- **NFR-5** (可读性): 输出结构清晰,便于扫读(使用 Markdown 二级标题、项目符号、简短语句)。

## Constraints
- **Technical**: Python 3 (标准库);系统需安装 `git`;仅 Linux 环境测试(当前环境为 linux)。
- **Business**: 不访问 GitHub API(通过 https 走 git 协议),避免 Token 与速率限制。
- **Dependencies**: 外部仅依赖 `git` 可执行文件与三个仓库的可连通性。

## Assumptions
- 三个仓库的默认主分支为 `main`(若不同,`git reset --hard origin/main` 会失败,需回退到默认分支;当前脚本依赖 `origin/main` 存在)。
- 系统已安装 Python 3.7+ 与 `git`。
- 目录 `/workspace/repos` 与 `/workspace/output` 可写入(首次运行自动创建)。
- 网络可访问 `github.com` 的 443 端口(HTTPS)。

## Acceptance Criteria

### AC-1: 工具可运行
- **Given**: `/workspace/generate_changelog.py` 存在,系统安装 Python 3 与 git,网络可访问 GitHub
- **When**: 执行 `python3 /workspace/generate_changelog.py`
- **Then**: 脚本退出码为 0,并在 `/workspace/output/` 目录下生成一份 `YYYY-MM-DD.md` 文件
- **Verification**: `programmatic`

### AC-2: 输出文件名与日期格式正确
- **Given**: 当前东八区日期为 2026-06-09
- **When**: 脚本完成运行
- **Then**: 输出文件名形如 `2026-06-09.md`,且文件可被 `head`/文件系统识别为文本
- **Verification**: `programmatic`

### AC-3: 文件首行包含日期范围与东八区标识
- **Given**: 已生成 `output/2026-06-09.md`
- **When**: 检查文件头部内容
- **Then**: 出现「覆盖时间范围」或同等含义段落,并明确标注「东八区」或 `UTC+8`
- **Verification**: `programmatic`

### AC-4: 内容按主题组织(重要合并/稳定性/安全与依赖)
- **Given**: 当天存在有效提交(过滤后非空)
- **When**: 查看生成的 markdown 文件
- **Then**: 至少包含一个对应主题区块,区块内条目为项目符号且带 `[freebsd-src]`/`[freebsd-doc]`/`[freebsd-ports]` 等仓库标识
- **Verification**: `human-judgment` + `programmatic` 关键字校验

### AC-5: 存在「需要关注」区块或等效的后续事项提示
- **Given**: 识别到含 TODO/FIXME/XXX/HACK 的提交或其他高风险条目
- **When**: 查看 markdown 末尾
- **Then**: 出现「需要关注」或「待跟进事项」标题,下方有 1–3 条简短描述
- **Verification**: `programmatic` (若当天无匹配条目则不作硬性要求)

### AC-6: 空窗期输出正确兜底语句
- **Given**: 过去 24 小时内三个仓库均未产生有效变更(或当前窗口确实无有意义提交)
- **When**: 脚本完成运行
- **Then**: `output/YYYY-MM-DD.md` 文件内容仅包含一行:「过去 24 小时内无重大变更记录。」(可带末尾换行)
- **Verification**: `programmatic`

### AC-7: 关键变更条目总量合理(4–8 条)
- **Given**: 当天存在大量提交
- **When**: 查看 markdown 主体
- **Then**: 主要条目总数在 4–8 条区间(相关提交已合并为同一条目,不逐条罗列)
- **Verification**: `human-judgment` + `programmatic` 数量统计

### AC-8: 不依赖外部 Python 包
- **Given**: 干净 Python 3 环境(`pip list` 为空亦可)
- **When**: 运行脚本
- **Then**: 不因缺少第三方库而失败
- **Verification**: `programmatic`

## Open Questions
- [ ] 三个仓库的主分支名称是否确实均为 `main`?是否存在 `master` 或需要动态检测的分支?(当前脚本假设为 `origin/main`)
- [ ] 当 `freebsd-ports` 出现大量 port 版本 bump 时,是否需要进一步按软件类别聚合,或只保留「重要依赖」清单中的条目?
- [ ] 输出路径是否需要改为 `/workspace/` 根目录(而非 `/workspace/output/`)?本 PRD 以当前脚本为准,若后续要求更改需调整。
