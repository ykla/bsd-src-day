# FreeBSD 三仓库自动变更日志工具 - Verification Checklist

> 验证对象：[generate_changelog.py](file:///workspace/generate_changelog.py)

- [ ] Checkpoint 1: 三个本地仓库目录 `repos/freebsd-src`、`repos/freebsd-doc`、`repos/freebsd-ports` 存在且已完成浅克隆（首次运行时）或已增量 fetch 到默认分支（再次运行时）。
- [ ] Checkpoint 2: 本地仓库当前分支为 `master`（FreeBSD 的默认分支），脚本不再依赖硬编码的 `main`。
- [ ] Checkpoint 3: 单个仓库 fetch 失败或目录异常时，脚本打印错误信息并继续处理其他仓库，不抛未捕获异常；退出码为 0 或显式错误码。
- [ ] Checkpoint 4: 时间窗口使用东八区（UTC+8）计算；`git log --since` 所传入的字符串含 `+0800` 或等价时区偏移。
- [ ] Checkpoint 5: 输出 Markdown 文件名形如 `output/YYYY-MM-DD.md`，日期与东八区当日一致。
- [ ] Checkpoint 6: 明显琐碎提交（`Fix typo`、`Bump portrevision`、`Regen pkg-plist`、`Mark BROKEN` 等）不会出现在最终 Markdown 正文中。
- [ ] Checkpoint 7: 安全类提交（含 `CVE-`、`security`、`use-after-free`、`panic` 等关键词）被分类为 `security`，不会被误判为 `other` 或被过滤。
- [ ] Checkpoint 8: 分类顺序与区块顺序为 `重要合并 → 稳定性与可靠性 → 安全与依赖`，保持用户指定的阅读顺序。
- [ ] Checkpoint 9: 相关提交被聚合为主题组，组内最多展示 3 条代表性 commit，其余以「… 及其他 N 项相关变更」形式提示。
- [ ] Checkpoint 10: 当输入中存在 `TODO` / `FIXME` / `XXX` / `HACK` 关键字时，最终 Markdown 存在「## 需要关注」小节；最多列出 3 条。
- [ ] Checkpoint 11: 最终 Markdown 总条目数在 4–8 条范围内；在极安静的窗口下可少于 4 条。
- [ ] Checkpoint 12: 最终 Markdown 首行标题为 `# FreeBSD 变更日志 - YYYY-MM-DD`，并在正文明确写出覆盖的时间范围与「东八区」说明。
- [ ] Checkpoint 13: 当时间窗口内无重大变更时，`output/YYYY-MM-DD.md` 仅包含一行 `过去 24 小时内无重大变更记录。`。
- [ ] Checkpoint 14: 脚本仅使用 Python 3 标准库，`python3 generate_changelog.py` 在未安装任何第三方包的环境中可完整运行并产出文件；无 `ModuleNotFoundError`。
- [ ] Checkpoint 15: 控制台输出包含每个仓库抓取的 commit 数量、过滤后有效数、按分类的小计，便于判断过滤强度。
- [ ] Checkpoint 16: 同一运行窗口内重复执行，输出文件内容稳定（commit 顺序、分组方式不随随机因素变化）。
