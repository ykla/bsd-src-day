#!/usr/bin/env python3
"""FreeBSD 每日变更日志生成器。

从多个 FreeBSD Git 仓库获取提交记录，自动分类并生成 Markdown 格式的每日变更摘要。
"""

import datetime
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path


# =============================================================================
# 仓库配置
# =============================================================================

REPOS = [
    {"url": "https://github.com/freebsd/freebsd-src", "name": "freebsd-src"},
    {"url": "https://github.com/freebsd/freebsd-doc", "name": "freebsd-doc"},
    {"url": "https://github.com/freebsd/freebsd-ports", "name": "freebsd-ports"},
]

BASE_DIR = Path(__file__).parent
REPOS_DIR = BASE_DIR / "repos"


# =============================================================================
# 正则模式组 - 提交分类用
# =============================================================================

# 无足轻重的提交（纯拼写、格式、版本号等小改动）
TRIVIAL_PATTERNS = [
    re.compile(r"^\s*(fix|correct|cleanup|style|whitespace|spelling|typo)\s+(a\s+)?(typo|spelling|comment|whitespace|style)\b", re.I),
    re.compile(r"^\s*remove\s+(trailing\s+)?whitespace", re.I),
    re.compile(r"^\s*fix\s+indent(ation)?", re.I),
    re.compile(r"^\s*minor\s+(fix|tweak|adjustment|cleanup)", re.I),
    re.compile(r"^\s*mfc\s*:\s*trivial", re.I),
    re.compile(r"^\s*mfp4\s*:\s*trivial", re.I),
    re.compile(r"^\s*mfs\s*:\s*trivial", re.I),
    re.compile(r"^\s*bump\s+(port)?revision", re.I),
    re.compile(r"^\s*bump\s+(port)?version", re.I),
    re.compile(r"^\s*update\s+master_sites", re.I),
    re.compile(r"^\s*(regen|regenerate)\s+patch", re.I),
    re.compile(r"^\s*pet\s+portlint", re.I),
    re.compile(r"^\s*(switch|use)\s+to\s+github", re.I),
    re.compile(r"^\s*take\s+maintainership", re.I),
    re.compile(r"^\s*reset\s+maintainer", re.I),
    re.compile(r"^\s*(add|update)\s+www", re.I),
]

# 安全相关提交（CVE、漏洞、安全公告等）
SECURITY_PATTERNS = [
    re.compile(r"\b(security|cve-\d{4}-\d+|vulnerability|exploit|overflow|buffer\s+overflow|use-after-free|uaf|double\s+free|out-of-bounds|privilege\s+escalation|sandbox\s+escape|remote\s+code\s+execution|rce|denial\s+of\s+service|dos)\b", re.I),
    re.compile(r"\b(sa-\d{2}:\d{2}|freebsd-sa-\d{2}|freebsd-en-\d{2}|en-\d{2}:\d{2})", re.I),
    re.compile(r"\b(advisory|mitigation|hardening|errata\s+notice)\b", re.I),
    re.compile(r"\bopenssl\b.*\b(fix|security|vulnerability|cve|patch|update|upgrade)\b", re.I),
    re.compile(r"\b(fix|security|vulnerability|cve|patch|update|upgrade)\b.*\bopenssl\b", re.I),
    re.compile(r"\b(openssh|ssh)\b.*\b(fix|security|vulnerability|cve|patch|update|upgrade)\b", re.I),
    re.compile(r"\b(fix|security|vulnerability|cve|patch|update|upgrade)\b.*\b(openssh|ssh)\b", re.I),
]

# 稳定性相关提交（Bug 修复、崩溃、死锁等）
STABILITY_PATTERNS = [
    re.compile(r"\b(fix|repair|correct|resolve)\b.*\b(bug|crash|panic|deadlock|live\s*lock|race|hang|leak|corrupt|regression|assert|fault|failure|broken)\b", re.I),
    re.compile(r"\b(bug|crash|panic|deadlock|live\s*lock|race\s*condition|memory\s*leak|corruption|data\s+corruption|filesystem\s+corruption|regression|assertion|kernel\s*panic|null\s+pointer|null\s+dereference)\b", re.I),
    re.compile(r"\b(workaround|hotfix|revert)\b", re.I),
]

# 新功能相关提交
FEATURE_PATTERNS = [
    re.compile(r"\b(add|introduce|implement|new|support|enable)\b.*\b(feature|support|capability|functionality|driver|sysctl|ioctl|command|option)\b", re.I),
    re.compile(r"\b(merge|import)\b.*\b(from|contrib|vendor)\b", re.I),
    re.compile(r"\b(update|upgrade)\b.*\b(to|version)\b.*\d+\.\d+", re.I),
    re.compile(r"\b(new|add)\s+(device|driver|arch|platform|syscall|port)\b", re.I),
    re.compile(r"\b(initial\s+import|new\s+port)\b", re.I),
    re.compile(r"\badd\s+(sysctl|ioctl)\b", re.I),
    re.compile(r"\benable\s+by\s+default\b", re.I),
]

# 依赖更新相关提交
DEPENDENCY_PATTERNS = [
    re.compile(r"\b(update|upgrade|bump)\b.*\b(to|version|release)\b", re.I),
    re.compile(r"\b(dependency|depend|requires)\b", re.I),
    re.compile(r"\b(llvm|openssl|openssh|zfs|zlib|clang|gcc)\b.*\b(update|upgrade|import)\b", re.I),
    re.compile(r"\bbump\b.*\d+(\.\d+)+", re.I),
    re.compile(r"\b(lib_depends|run_depends|build_depends)\b", re.I),
    re.compile(r"\b(python|perl|ruby|golang|rust)\b.*\b(update|upgrade|bump|version)\b", re.I),
    re.compile(r"\b(update|upgrade|bump|version)\b.*\b(python|perl|ruby|golang|rust)\b", re.I),
]

# TODO/FIXME 等待办标记
TODO_PATTERNS = [
    re.compile(r"\b(TODO|FIXME|XXX|HACK|WORKAROUND)\b"),
    re.compile(r"\b(incomplete|unfinished|temporary|placeholder)\b", re.I),
]

# 分类优先级顺序
CATEGORY_ORDER = ["security", "stability", "feature", "dependency"]


# =============================================================================
# 正则模式组 - 关键词提取与文件判断用
# =============================================================================

# 重要文件类型（源代码和构建文件，用于判断提交重要性）
SIGNIFICANT_FILE_PATTERNS = [
    re.compile(r"\.(c|h|cpp|hpp|rs|go|py|sh|pl|asm|s)$"),
    re.compile(r"^(Makefile|CMakeLists\.txt|meson\.build|Cargo\.toml)$"),
    re.compile(r"^(configure|config\.\w+)$"),
]

# 关键词提取用的核心关键词
KEY_KEYWORDS = [
    re.compile(r"\b(fix|add|update|remove|implement|support|enable|disable|refactor|optimize|improve|introduce|import|merge|upgrade|bump|security|vulnerability|cve|bug|crash|panic|leak|race|deadlock|regression|driver|kernel|network|filesystem|zfs|usb|pci|smp|arm|amd64|i386|riscv|powerpc)\b", re.I),
    re.compile(r"\b(sys|dev|net|fs|kern|vm|arch|include|lib|bin|sbin|usr|ports|doc|share)\b", re.I),
]

# 停用词集合（关键词提取时忽略）
STOP_WORDS = {
    "the", "and", "for", "with", "from", "that", "this", "these", "those",
    "are", "was", "were", "been", "being", "have", "has", "had", "will",
    "would", "could", "should", "may", "might", "shall", "can", "need",
    "used", "using", "use", "make", "made", "take", "took",
    "when", "where", "what", "which", "who", "whom", "how", "why",
    "also", "more", "most", "other", "some", "such", "than", "then",
    "there", "here", "very", "just", "only", "about", "after", "before",
    "between", "through", "during", "above", "below", "under", "over",
    "into", "onto", "upon", "out", "off", "down", "up", "back",
    "again", "further", "once", "both", "each",
    "all", "any", "few", "many", "much", "own", "same", "so",
    "too", "s", "t", "don", "now", "mfc", "mfs", "mfp",
}


# =============================================================================
# 输出配置
# =============================================================================

# 每个分类最大分组数
MAX_GROUPS_PER_SECTION = 3

# 每个分组最大展示的提交数
MAX_COMMITS_PER_GROUP = 2

# 总提交总数上限
MAX_TOTAL_COMMITS = 8

# 总提交总数下限
MIN_TOTAL_COMMITS = 4

# TODO 条目最大展示数
MAX_TODO_ITEMS = 3

# 摘要最大字符数
MAX_SUMMARY_LENGTH = 120

# 时区偏移（东八区）
TIMEZONE_OFFSET = 8


# =============================================================================
# 工具函数
# =============================================================================

def run_cmd(cmd, cwd=None):
    """执行 shell 命令并返回结果。

    Args:
        cmd: 命令参数列表。
        cwd: 工作目录，默认为 None。

    Returns:
        元组 (returncode, stdout, stderr)。
    """
    try:
        result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True)
        return result.returncode, result.stdout, result.stderr
    except subprocess.CalledProcessError as e:
        return e.returncode, (e.stdout or ""), (e.stderr or "")
    except FileNotFoundError as e:
        return 127, "", f"命令未找到: {e}"
    except (OSError, ValueError) as e:
        return 1, "", f"执行命令出错: {e}"


def check_git_available():
    """检查 git 命令是否可用。

    Returns:
        如果 git 可用返回 True，否则返回 False。
    """
    try:
        subprocess.run(
            ["git", "--version"],
            capture_output=True,
            text=True,
            check=True
        )
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


# =============================================================================
# 仓库操作
# =============================================================================

def init_repos():
    """初始化所有仓库，已存在则更新，不存在则克隆。"""
    REPOS_DIR.mkdir(exist_ok=True)
    for repo in REPOS:
        repo_dir = REPOS_DIR / repo["name"]
        try:
            if repo_dir.exists() and (repo_dir / ".git").exists():
                print(f"  Updating {repo['name']}...")
                returncode, _, stderr = run_cmd(
                    ["git", "fetch", "origin", "--depth", "200"],
                    cwd=repo_dir
                )
                if returncode != 0:
                    print(f"  警告: {repo['name']} fetch 失败: {stderr.strip()}")
                    continue
                returncode, _, stderr = run_cmd(
                    ["git", "reset", "--hard", "origin/main"],
                    cwd=repo_dir
                )
                if returncode != 0:
                    print(f"  警告: {repo['name']} reset 失败: {stderr.strip()}")
                    continue
            else:
                print(f"  Cloning {repo['name']}...")
                returncode, _, stderr = run_cmd(
                    ["git", "clone", "--depth", "200", repo["url"], str(repo_dir)]
                )
                if returncode != 0:
                    print(f"  警告: {repo['name']} 克隆失败: {stderr.strip()}")
                    continue
        except Exception as e:
            print(f"  警告: 处理 {repo['name']} 时发生错误: {e}")
            continue


def get_commits_since(repo_dir, since_date):
    """获取指定日期之后的所有提交记录。

    Args:
        repo_dir: 仓库目录路径。
        since_date: 起始日期（datetime 对象）。

    Returns:
        提交字典列表，每个字典包含 hash、author、date、message。
    """
    cmd = [
        "git", "log",
        "--since", since_date.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "--pretty=format:%H|%an|%ad|%s",
        "--date=iso-strict"
    ]
    _, stdout, _ = run_cmd(cmd, cwd=repo_dir)

    commits = []
    for line in stdout.strip().split("\n"):
        if not line:
            continue
        parts = line.split("|", 3)
        if len(parts) == 4:
            commit_hash, author, date, message = parts
            commits.append({
                "hash": commit_hash,
                "author": author,
                "date": date,
                "message": message.strip()
            })
    return commits


def get_commit_body(repo_dir, commit_hash):
    """获取提交的完整正文内容。

    Args:
        repo_dir: 仓库目录路径。
        commit_hash: 提交哈希。

    Returns:
        提交正文字符串。
    """
    cmd = ["git", "log", "-1", "--format=%B", commit_hash]
    _, stdout, _ = run_cmd(cmd, cwd=repo_dir)
    return stdout.strip()


def get_commit_files(repo_dir, commit_hash):
    """获取提交修改的文件列表。

    Args:
        repo_dir: 仓库目录路径。
        commit_hash: 提交哈希。

    Returns:
        文件路径列表。
    """
    cmd = ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", commit_hash]
    _, stdout, _ = run_cmd(cmd, cwd=repo_dir)
    return [f for f in stdout.strip().split("\n") if f]


# =============================================================================
# 提交分类与判断
# =============================================================================

def is_trivial(commit, repo_name):
    """判断提交是否为无足轻重的小改动。

    Args:
        commit: 提交字典。
        repo_name: 仓库名称。

    Returns:
        如果是小改动返回 True，否则返回 False。
    """
    message = commit["message"]
    for pat in TRIVIAL_PATTERNS:
        if pat.search(message):
            return True

    lower_msg = message.lower()
    trivial_indicators = [
        "bump port revision",
        "bump portversion",
        "update pkg-plist",
        "regen pkg-plist",
        "mark broken",
        "mark deprecated",
        "chase rename",
        "update master_sites",
        "regen patch",
        "regenerate patch",
        "pet portlint",
        "switch to github",
        "use github",
        "take maintainership",
        "reset maintainer",
        "add www",
        "update www",
        "mfc: trivial",
        "mfp4: trivial",
        "mfs: trivial",
    ]
    for ind in trivial_indicators:
        if ind in lower_msg:
            return True

    return False


def has_todo_pattern(commit):
    """检查提交是否包含 TODO/FIXME 等待办标记。

    Args:
        commit: 提交字典。

    Returns:
        包含待办标记返回 True，否则返回 False。
    """
    message = commit["message"]
    body = commit.get("body", "")
    full_text = message + "\n" + body
    for pat in TODO_PATTERNS:
        if pat.search(full_text):
            return True
    return False


def classify_commit(commit, repo_name):
    """对提交进行分类。

    按优先级顺序匹配 security > stability > feature > dependency > todo > other。

    Args:
        commit: 提交字典。
        repo_name: 仓库名称。

    Returns:
        分类字符串。
    """
    message = commit["message"]
    body = commit.get("body", "")
    full_text = message + "\n" + body

    for cat in CATEGORY_ORDER:
        if cat == "security":
            for pat in SECURITY_PATTERNS:
                if pat.search(full_text):
                    return cat
        elif cat == "stability":
            for pat in STABILITY_PATTERNS:
                if pat.search(full_text):
                    return cat
        elif cat == "feature":
            for pat in FEATURE_PATTERNS:
                if pat.search(full_text):
                    return cat
        elif cat == "dependency":
            for pat in DEPENDENCY_PATTERNS:
                if pat.search(full_text):
                    return cat

    if has_todo_pattern(commit):
        return "todo"

    return "other"


def is_significant(commit, repo_name):
    """判断提交是否值得关注。

    Args:
        commit: 提交字典。
        repo_name: 仓库名称。

    Returns:
        值得关注返回 True，否则返回 False。
    """
    if commit["category"] in ("security", "stability", "feature"):
        return True

    files = commit.get("files", [])

    for f in files:
        for pat in SIGNIFICANT_FILE_PATTERNS:
            if pat.search(f):
                return True

    if len(files) > 5:
        return True

    return False


# =============================================================================
# 摘要生成与关键词提取
# =============================================================================

def extract_key_sentence(body):
    """从提交正文中提取关键句子。

    Args:
        body: 提交正文。

    Returns:
        关键句子字符串，找不到返回空字符串。
    """
    if not body:
        return ""
    lines = body.strip().split("\n")
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith(("Summary:", "Description:", "详情:", "概述:")):
            return line.split(":", 1)[1].strip()
        if len(line) > 20 and not line.startswith(("-", "*", "MFC", "MFS", "MFP", "Reviewed", "Approved", "Differential", "PR:", "Fixes:", "Submitted by:")):
            return line
    return ""


def generate_summary(commit, repo_name):
    """生成提交的摘要文本。

    Args:
        commit: 提交字典。
        repo_name: 仓库名称。

    Returns:
        带范围提示的摘要字符串。
    """
    message = commit["message"]
    files = commit.get("files", [])
    body = commit.get("body", "")

    key_sentence = extract_key_sentence(body)
    if key_sentence and len(key_sentence) > len(message):
        summary = key_sentence
    else:
        summary = message

    summary = summary.strip()
    if len(summary) > MAX_SUMMARY_LENGTH:
        summary = summary[:MAX_SUMMARY_LENGTH - 3] + "..."

    scope_parts = set()
    if files:
        for f in files[:10]:
            parts = f.split("/")
            if len(parts) >= 2:
                scope_parts.add(f"{parts[0]}/{parts[1]}")
            elif parts:
                scope_parts.add(parts[0])
        if not scope_parts and files:
            scope_parts.add("root")

    scope_hint = ""
    if scope_parts:
        scope_list = sorted(scope_parts)[:3]
        scope_hint = " [" + ", ".join(scope_list) + "]"

    return f"{summary}{scope_hint}"


def extract_keywords(text):
    """从文本中提取关键词集合。

    Args:
        text: 输入文本。

    Returns:
        关键词集合。
    """
    if not text:
        return set()
    text = text.lower()
    keywords = set()
    for pat in KEY_KEYWORDS:
        for m in pat.finditer(text):
            keywords.add(m.group(0).lower())
    words = re.findall(r"\w{4,}", text)
    for w in words:
        if w not in STOP_WORDS:
            keywords.add(w)
    return keywords


# =============================================================================
# 提交分组
# =============================================================================

def group_related(commits):
    """根据关键词、文件、作者等相似度对相关提交进行分组。

    Args:
        commits: 提交列表。

    Returns:
        分组后的提交列表，每个元素是一个提交组。
    """
    if not commits:
        return []

    commits_list = list(commits)
    n = len(commits_list)
    used = [False] * n
    groups = []

    for i in range(n):
        if used[i]:
            continue
        group = [commits_list[i]]
        used[i] = True

        c1 = commits_list[i]
        msg1 = c1["message"].lower()
        keywords1 = extract_keywords(msg1)
        author1 = c1.get("author", "")
        files1 = set(c1.get("files", []))

        for j in range(i + 1, n):
            if used[j]:
                continue
            c2 = commits_list[j]
            if c2["repo"] != c1["repo"]:
                continue

            msg2 = c2["message"].lower()
            keywords2 = extract_keywords(msg2)
            author2 = c2.get("author", "")
            files2 = set(c2.get("files", []))

            common_keywords = keywords1 & keywords2
            keyword_score = len(common_keywords)

            file_overlap = files1 & files2
            file_score = len(file_overlap) * 2 if file_overlap else 0

            author_score = 3 if author1 == author2 else 0

            total_score = keyword_score + file_score + author_score

            if total_score >= 3 and keyword_score >= 1:
                group.append(c2)
                used[j] = True

        groups.append(group)

    return groups


# =============================================================================
# 主生成函数
# =============================================================================

def generate_changelog():
    """生成每日变更日志并写入 Markdown 文件。

    Returns:
        输出文件路径。
    """
    tz = datetime.timezone(datetime.timedelta(hours=TIMEZONE_OFFSET))
    now = datetime.datetime.now(tz)
    since_date = now - datetime.timedelta(hours=24)

    print(f"  时间范围: {since_date.strftime('%Y-%m-%d %H:%M')} ~ {now.strftime('%Y-%m-%d %H:%M')} (东八区)")

    all_commits = []

    for repo in REPOS:
        repo_dir = REPOS_DIR / repo["name"]
        if not repo_dir.exists():
            print(f"  警告: {repo['name']} 仓库目录不存在，跳过")
            continue

        try:
            commits = get_commits_since(repo_dir, since_date)
        except Exception as e:
            print(f"  警告: 获取 {repo['name']} 提交记录失败: {e}")
            continue

        if not commits:
            print(f"  {repo['name']}: 0 条提交")
            continue

        print(f"  {repo['name']}: {len(commits)} 条提交")

        for commit in commits:
            try:
                commit["repo"] = repo["name"]
                commit["body"] = get_commit_body(repo_dir, commit["hash"])
                commit["files"] = get_commit_files(repo_dir, commit["hash"])
                commit["category"] = classify_commit(commit, repo["name"])
                commit["has_todo"] = has_todo_pattern(commit)
                all_commits.append(commit)
            except Exception as e:
                print(f"  警告: 处理 {repo['name']} 提交 {commit.get('hash', 'unknown')} 失败: {e}")
                continue

    total = len(all_commits)
    print(f"  总计: {total} 条提交")

    significant = []
    category_counts = defaultdict(int)
    for c in all_commits:
        if is_trivial(c, c["repo"]):
            continue
        if is_significant(c, c["repo"]):
            significant.append(c)
            category_counts[c["category"]] += 1

    print(f"  过滤后有效提交: {len(significant)} 条")
    for cat, count in sorted(category_counts.items()):
        print(f"    {cat}: {count}")

    if not significant:
        content = "过去 24 小时内无重大变更记录。\n"
    else:
        content = f"# FreeBSD 每日变更摘要 - {now.strftime('%Y-%m-%d')}\n\n"
        content += f"**覆盖时间范围**：{since_date.strftime('%Y-%m-%d %H:%M')} 至 {now.strftime('%Y-%m-%d %H:%M')} (东八区)\n\n"

        feature_commits = [c for c in significant if c["category"] == "feature"]
        stability_commits = [c for c in significant if c["category"] == "stability"]
        security_commits = [c for c in significant if c["category"] == "security"]
        dependency_commits = [c for c in significant if c["category"] == "dependency"]
        todo_commits = [c for c in all_commits if c["has_todo"]]

        total_commits_used = 0

        def format_commit_line(commit, show_author=True):
            summary = generate_summary(commit, commit["repo"])
            line = f"- [{commit['repo']}] {summary}"
            if show_author:
                line += f" — {commit['author']}"
            return line + "\n"

        def build_section(title, commits_list):
            nonlocal total_commits_used
            if not commits_list:
                return ""

            remaining_quota = MAX_TOTAL_COMMITS - total_commits_used
            if remaining_quota <= 0:
                return ""

            groups = group_related(commits_list)
            section_block = f"## {title}\n\n"
            section_commits_count = 0
            groups_written = 0

            for group in groups:
                if groups_written >= MAX_GROUPS_PER_SECTION:
                    break
                if total_commits_used >= MAX_TOTAL_COMMITS:
                    break

                commits_to_show = group[:MAX_COMMITS_PER_GROUP]
                actual_show = []
                for c in commits_to_show:
                    if total_commits_used + len(actual_show) < MAX_TOTAL_COMMITS:
                        actual_show.append(c)

                if not actual_show:
                    break

                for commit in actual_show:
                    section_block += format_commit_line(commit)
                    section_commits_count += 1
                    total_commits_used += 1

                if len(group) > MAX_COMMITS_PER_GROUP:
                    section_block += f"  - …及其他 {len(group) - MAX_COMMITS_PER_GROUP} 项相关变更\n"

                groups_written += 1

            if section_commits_count == 0:
                return ""

            section_block += "\n"
            return section_block

        result = content

        result += build_section("重要合并", feature_commits)
        result += build_section("稳定性与可靠性", stability_commits)

        sec_dep_commits = security_commits + dependency_commits
        result += build_section("安全与依赖", sec_dep_commits)

        if total_commits_used < MIN_TOTAL_COMMITS:
            other_commits = [c for c in significant if c["category"] == "other"]
            result += build_section("其他值得关注", other_commits)

        if todo_commits:
            todo_to_show = todo_commits[:MAX_TODO_ITEMS]
            if todo_to_show:
                result += "## 需要关注\n\n"
                for commit in todo_to_show:
                    summary = generate_summary(commit, commit["repo"])
                    result += f"- [{commit['repo']}] {summary} — 包含 TODO/FIXME 标记\n"
                result += "\n"

        content = result

    output_file = BASE_DIR / f"{now.strftime('%Y-%m-%d')}.md"
    output_file.write_text(content, encoding="utf-8")

    print(f"\n  变更日志已生成: {output_file}")
    return output_file


def main():
    """主入口函数。"""
    print("=== FreeBSD 变更日志生成器 ===")
    print()

    if not check_git_available():
        print("错误: 未找到 git 命令，请先安装 git 后再运行此脚本。")
        print("可以通过以下命令安装:")
        print("  - Ubuntu/Debian: sudo apt-get install git")
        print("  - CentOS/RHEL: sudo yum install git")
        print("  - macOS: brew install git")
        sys.exit(1)

    print("[1/2] 准备仓库...")
    init_repos()
    print()
    print("[2/2] 分析提交并生成报告...")
    generate_changelog()
    print()
    print("=== 完成 ===")


if __name__ == "__main__":
    main()
