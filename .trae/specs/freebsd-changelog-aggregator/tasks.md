# FreeBSD 变更日志整理工具 - 任务清单

## 任务 1：创建脚本框架和目录结构

- [ ] 创建主脚本 `freebsd-changelog.sh`
- [ ] 定义配置变量（仓库 URL、本地路径、时区设置）
- [ ] 实现目录创建逻辑
- [ ] 设置错误处理和日志输出

## 任务 2：实现仓库同步功能

- [ ] 实现 `clone_or_fetch_repo()` 函数
  - 检查本地是否存在仓库
  - 存在则执行 `git fetch` 更新
  - 不存在则执行 `git clone`
- [ ] 为三个仓库调用同步函数
  - freebsd-src
  - freebsd-doc
  - freebsd-ports

## 任务 3：实现提交记录提取功能

- [ ] 实现时间窗口计算逻辑（北京时间过去 24 小时）
- [ ] 实现 `get_commits_since()` 函数
  - 使用 `git log` 获取指定时间后的提交
  - 提取：commit hash、作者、日期、提交信息
  - 按仓库分组返回

## 任务 4：实现变更分类引擎

- [ ] 实现 `classify_changes()` 函数
- [ ] 实现分类检测逻辑：
  - 重要合并：包含 "Merge pull request"、新功能关键词
  - 稳定性修复：包含 fix、bug、crash、panic、regression
  - 安全依赖：包含 security、CVE、vulnerability、update
  - 待跟进：包含 TODO、FIXME、XXX、HACK、missing test
- [ ] 实现内容过滤（过滤琐碎变更）

## 任务 5：实现报告生成功能

- [ ] 实现 `generate_report()` 函数
- [ ] 实现主题归纳逻辑
- [ ] 实现输出格式化（符合规范要求）
- [ ] 实现无变更情况处理

## 任务 6：集成测试与验证

- [ ] 运行脚本生成当日报告
- [ ] 验证输出文件格式正确
- [ ] 验证内容符合质量标准
- [ ] 清理测试仓库（可选）

## 任务依赖关系

- 任务 1 完成后可并行执行任务 2、3、4、5
- 任务 2、3、4 是任务 5 的前置条件
- 任务 6 依赖所有其他任务完成
