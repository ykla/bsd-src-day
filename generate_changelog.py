#!/usr/bin/env python3
import os
import subprocess
import datetime
import re
from pathlib import Path
from collections import defaultdict


REPOS = [
    {"url": "https://github.com/freebsd/freebsd-src", "name": "freebsd-src"},
    {"url": "https://github.com/freebsd/freebsd-doc", "name": "freebsd-doc"},
    {"url": "https://github.com/freebsd/freebsd-ports", "name": "freebsd-ports"},
]
BASE_DIR = Path(__file__).parent
REPOS_DIR = BASE_DIR / "repos"
OUTPUT_DIR = BASE_DIR / "output"

TRIVIAL_PATTERNS = [
    re.compile(r"^\s*(fix(es)?|correct|cleanup|style|whitespace|typo)\s+(a\s+)?(typo|spelling|grammar|comment|whitespace|style|indent(ation)?)\b", re.I),
    re.compile(r"^\s*remove\s+(trailing\s+)?whitespace\b", re.I),
    re.compile(r"^\s*fix\s+indent(ation)?\b", re.I),
    re.compile(r"^\s*minor\s+(fix|tweak|adjustment|cleanup|style)\b", re.I),
]

SECURITY_PATTERNS = [
    re.compile(r"\b(security|vulnerability|exploit|overflow|buffer\s+overflow|use-after-free|uaf|double\s+free|out-of-bounds|out\sof\sbounds|privilege\sescalation|sandbox\sescape|remote\scode\sexecution|rce|denial\sof\sservice|dos|information\sleak|infoleak)\b", re.I),
    re.compile(r"\b(cve-\d{4}-\d+|cve\s*\d{4}\s*\d+)\b", re.I),
    re.compile(r"\b(sa-\d{2}:\d{2}|freebsd-sa|advisory|mitigation|hardening|exploit)\b", re.I),
]

STABILITY_PATTERNS = [
    re.compile(r"\b(fix(es)?|repair|correct|resolve|address)\b.*\b(bug|crash|panic|deadlock|race|hang|leak|corrupt|regression|assert(ion)?|fault|failure|broken|lockdep)\b", re.I),
    re.compile(r"\b(kernel\spanic|null\spointer|oops|segfault|use-after-free|double-free|memory\scorruption|data\scorruption|race\scondition|memory\sleak|resource\sleak|refcount|ref\sleak|memory-leak)\b", re.I),
    re.compile(r"\b(workaround|hotfix|revert|backout|rollback|fixup)\b", re.I),
]

FEATURE_PATTERNS = [
    re.compile(r"\b(add(ed)?|introduce(d)?|implement(ed)?|new|support(ed)?|enable(d)?|adds|introduces|implements|supports|enables)\b.*\b(feature|capability|functionality|driver|sysctl|ioctl|syscall|command|option|subsystem|framework)\b", re.I),
    re.compile(r"\b(merge|import)\b.*\b(from|contrib|vendor|contribs)\b", re.I),
    re.compile(r"\b(update|upgrade|bump)\b.*\b(to|version|release)\b.*\d+\.\d+\.\d+", re.I),
    re.compile(r"\b(new|add)\s+(device\s+)?(driver|arch|architecture|platform|syscall|interface)\b", re.I),
    re.compile(r"\b(initial\s+support|initial\s+import|add\s+support|adds\s+support|introduces|initial|enable|disable|add|new|rewrite|refactor|port\sto)\b", re.I),
]

DEPENDENCY_PATTERNS = [
    re.compile(r"\b(bump|update|upgrade)\s+(?:port\s+version|port\s+revision|version|to\s+\d[\d.]*)\b", re.I),
    re.compile(r"\b(openssl|openssh|zfs|zlib|clang|llvm|gcc|python|perl|ruby|lua|python2?3|libxo|libarchive|libfetch|libcompiler-rt|libunwind|libcxx|libc\+\+)\b.*\b(update|upgrade|bump|import|bump\s+port|update\s+to|update\s+from|update\s+version|import\s+version|update\s+lib)\b", re.I),
    re.compile(r"\b(dependency|depend|requires|require|lib\w*|runtime|lib\w+)\b", re.I),
]

TODO_PATTERNS = [
    re.compile(r"\b(TODO|FIXME|XXX|HACK|WORKAROUND|TBD|PLACEHOLDER|TEMPORARY|INCOMPLETE|NOT\s+YET|NOT\s+IMPLEMENTED|NO\s+TEST|NO\s+TESTS|MISSING\s+TEST|UNCOVERED|NO\s+COVER|NEED\s+FOLLOW\s+UP|NEED\s+REVIEW|UNTESTED|IN\s+PROGRESS|REMOVE\s+ME|DELETE\s+ME|TEMP\s+CODE|TEMPORARY\s+WORKAROUND)\b"),
    re.compile(r"\b(incomplete|unfinished|temporary|placeholder|workaround|hack|hacky)\b", re.I),
]

FRAGILE_AREAS = [
    "sys/kern/", "sys/net/", "sys/netinet/", "sys/net80211/",
    "sys/vm/", "sys/fs/", "sys/dev/", "stand/",
    "contrib/",
]

STOPWORDS = {
    "the", "for", "and", "not", "but", "from", "with", "that", "this",
    "update", "updates", "updated", "fix", "fixes", "fixed", "fixing",
    "add", "adds", "added", "adding", "new", "make", "makes", "makefile",
    "remove", "removes", "change", "changes", "use", "uses", "using", "used",
    "bump", "bumped", "bumping", "bumpers",
    "port", "ports", "revision", "version", "versions", "build", "builds",
    "file", "files", "patch", "patches", "commit", "commits",
    "one", "two", "three", "also", "more", "some", "only", "just",
    "when", "where", "which", "will", "would", "could", "should",
    "after", "before", "between", "about", "into", "through", "across",
}

CATEGORY_ORDER = ["security", "stability", "feature", "dependency", "todo", "other"]


def run_cmd(cmd, cwd=None):
    try:
        result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True)
        return result.returncode, result.stdout, result.stderr
    except subprocess.CalledProcessError as e:
        return e.returncode, (e.stdout or ""), (e.stderr or "")


def run_cmd_safe(cmd, cwd=None, timeout=300):
    """执行外部命令，返回 (returncode, stdout, stderr)。出错时不会抛异常，returncode 非零即可。"""
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return result.returncode, result.stdout, result.stderr
    except FileNotFoundError:
        return 127, "", "命令未找到: %s" % " ".join(cmd)
    except subprocess.TimeoutExpired:
        return 124, "", "命令超时（%ds）: %s" % (timeout, " ".join(cmd))
    except Exception as e:
        return 1, "", "执行失败: %s" % e


def detect_default_branch(repo_dir):
    """探测 origin 的默认分支。优先用 `git symbolic-ref refs/remotes/origin/HEAD`；
    失败时在 origin 的远端分支列表中寻找 master/main 回退。"""
    candidates = []
    rc, out, _ = run_cmd_safe(
        ["git", "symbolic-ref", "--quiet", "refs/remotes/origin/HEAD"],
        cwd=repo_dir,
        timeout=30,
    )
    if rc == 0 and out.strip():
        ref = out.strip()
        # ref 形如 refs/remotes/origin/master
        name = ref.rsplit("/", 1)[-1]
        if name:
            return name
        candidates.append(name)

    # 回退：列出 origin 远端分支，按 master -> main 顺序偏好
    rc, out, _ = run_cmd_safe(
        ["git", "branch", "--remotes", "--list", "origin/*"],
        cwd=repo_dir,
        timeout=30,
    )
    if rc == 0 and out.strip():
        remote_branches = []
        for line in out.strip().splitlines():
            line = line.strip()
            # 去掉 ' -> ' 的 HEAD 别名
            if "->" in line:
                line = line.split("->", 1)[0].strip()
            if line.startswith("origin/"):
                remote_branches.append(line[len("origin/"):])
        for preferred in ("master", "main"):
            if preferred in remote_branches:
                return preferred
        if remote_branches:
            return remote_branches[0]

    # 最终回退：master
    return "master"


def init_repos():
    REPOS_DIR.mkdir(parents=True, exist_ok=True)
    for repo in REPOS:
        repo_dir = REPOS_DIR / repo["name"]
        try:
            if repo_dir.exists() and (repo_dir / ".git").exists():
                print(f"  更新 {repo['name']}...")
                rc, _, err = run_cmd_safe(
                    ["git", "fetch", "origin", "--depth", "500", "--prune"],
                    cwd=repo_dir,
                )
                if rc != 0:
                    print(f"    [warn] fetch 失败: {err.strip()[:200]}")
                    continue
                branch = detect_default_branch(repo_dir)
                print(f"    使用 origin/{branch}")
                rc, _, err = run_cmd_safe(
                    ["git", "reset", "--hard", f"origin/{branch}"],
                    cwd=repo_dir,
                )
                if rc != 0:
                    print(f"    [warn] reset 失败: {err.strip()[:200]}")
            else:
                print(f"  克隆 {repo['name']}...")
                rc, _, err = run_cmd_safe(
                    ["git", "clone", "--depth", "500", repo["url"], str(repo_dir)]
                )
                if rc != 0:
                    print(f"    [warn] clone 失败: {err.strip()[:200]}")
        except Exception as e:
            print(f"    [warn] 处理 {repo['name']} 时出错: {e}")
            continue


def get_commits_since(repo_dir, since_date):
    cmd = [
        "git", "log",
        "--since", since_date.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "--pretty=format:%H|%an|%ad|%s",
        "--date=iso-strict"
    ]
    rc, stdout, stderr = run_cmd_safe(cmd, cwd=repo_dir)
    if rc != 0:
        print(f"  [warn] 获取提交失败 {repo_dir.name if hasattr(repo_dir, 'name') else repo_dir}: {stderr.strip()[:200]}")
        return []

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
    cmd = ["git", "log", "-1", "--format=%B", commit_hash]
    rc, stdout, stderr = run_cmd_safe(cmd, cwd=repo_dir)
    if rc != 0:
        print(f"  [warn] 获取 commit body 失败 {commit_hash[:8]}: {stderr.strip()[:200]}")
        return ""
    return stdout.strip()


def get_commit_files(repo_dir, commit_hash):
    cmd = ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", commit_hash]
    rc, stdout, stderr = run_cmd_safe(cmd, cwd=repo_dir)
    if rc != 0:
        print(f"  [warn] 获取 commit files 失败 {commit_hash[:8]}: {stderr.strip()[:200]}")
        return []
    return [f for f in stdout.strip().split("\n") if f]


def is_trivial(commit, repo_name):
    message = commit["message"]
    lower_msg = message.lower()

    # 通用琐碎模式
    for pat in TRIVIAL_PATTERNS:
        if pat.search(message):
            return True

    # 通用关键字
    trivial_keywords = [
        "typo", "spelling", "grammar", "whitespace", "indentation", "indent",
        "minor fix", "minor tweak", "cleanup", "style", "formatting",
        "cosmetic", "nit", "nits",
    ]
    for kw in trivial_keywords:
        if kw in lower_msg:
            # 保守地只在标题中出现才算
            if lower_msg.startswith(kw) or "typo" in lower_msg.split() or \
               (" " + kw + " ") in (" " + lower_msg + " "):
                return True

    # freebsd-ports 专有的机械变更
    if repo_name == "freebsd-ports":
        ports_trivial_patterns = [
            r"^\s*bump\s+port(revision)?\b",
            r"^\s*regen(erate)?\s+(pkg[-_]?plist|makefile)\b",
            r"^\s*update\s+master[-_]sites\b",
            r"^\s*mark\s+(broken|deprecated|for\s+removal|ignore)\b",
            r"^\s*(pet\s+portlint|fix\s+portlint|portlint\s+fix)\b",
            r"^\s*(add\s+license|update\s+license|update\s+license[-_]file)\b",
            r"^\s*chase\s+(?:a\s+)?(?:llvm|gcc|update|upgrade|bump|rename|move)\b",
            r"^\s*remove\s+(empty|blank)\s+line\b",
            # 允许 category/port: update ... 的常见格式（但不含 security/cve/panic 的除外
            r"^\s*[a-z0-9][-a-z0-9_./]+(?:\/[a-z0-9][-a-z0-9_.]*)?\s*:\s*(?:update\s+to|bump\s+to|update\s+version|update|bump|version)\b",
            r"^\s*convert\s+to\s+(?:github|meson|cmake)\b",
        ]
        security_blocklist_keywords = ["cve", "security", "vulnerability", "advisory", "panic", "exploit", "overflow", "cve-", "fixing cve", "fix cve", "security fix", "security update"]
        if not any(kw in lower_msg for kw in security_blocklist_keywords):
            for pat in ports_trivial_patterns:
                if re.search(pat, lower_msg):
                    return True
            if re.search(r"\bbump\s+portrevision\b", lower_msg):
                return True
            if re.search(r"^[a-z0-9][-a-z0-9_./]+\s*:\s*\d", lower_msg):
                return True

    # 完全由简短机械条目组成
    if len(message.strip()) <= 20 and not any(
        keyword in lower_msg for keyword in [
            "cve", "security", "panic", "vulnerability",
        ]
    ):
        if any(
            t in lower_msg for t in ["typo", "whitespace", "minor", "style", "formatting"]
        ):
            return True

    return False


def classify_commit(commit, repo_name):
    message = commit["message"]
    body = commit.get("body", "")
    files = commit.get("files", [])
    full_text = message + "\n" + body

    # 1) 若消息显著以 TODO/FIXME/XXX/HACK/WORKAROUND 开头，则优先标记为 todo
    #    （这是作者明确声明"此处有工作未完成/需要跟进"的信号）
    leading_todo = re.match(
        r"^\s*(todo|fixme|xxx|hack|workaround|tbd|placeholder|note)\b",
        message,
        re.I,
    )

    # 2) security 级别最高
    for pat in SECURITY_PATTERNS:
        if pat.search(full_text):
            return "security"

    # 3) 显式 todo 提示：作者明确说"未完成"，放在 stability 之前但在 security 之后
    if leading_todo:
        return "todo"

    # 4) stability 补丁
    for pat in STABILITY_PATTERNS:
        if pat.search(full_text):
            return "stability"

    # 5) 依赖升级/工具链更新（openssl/openssh/llvm 等关键字词 + update/upgrade 动词）
    #    针对像 "Update OpenSSH to 9.8p1" 这种短消息的专属匹配
    dep_verbs = re.search(
        r"\b(update|upgrade|bump|import|merge|port)\b",
        message,
        re.I,
    )
    dep_noun = re.search(
        r"\b(openssl|openssh|llvm|clang|gcc|python|perl|ruby|lua|libxo|"
        r"libarchive|libfetch|zlib|curl|git|bash|node|rust|go|gnupg|openssl3|"
        r"sqlite|postgresql|mysql|mariadb|nginx|apache|httpd|libressl|"
        r"libevent|libuv|boost|icu|jpeg|png|tiff|freetype|libxml2|libxslt)\b",
        message,
        re.I,
    )
    if dep_verbs and dep_noun:
        return "dependency"

    # 6) 常规 dependency 规则
    for pat in DEPENDENCY_PATTERNS:
        if pat.search(full_text):
            return "dependency"

    # 7) feature
    for pat in FEATURE_PATTERNS:
        if pat.search(full_text):
            return "feature"

    # 8) 正文包含 TODO/FIXME 等，也视作 todo
    for pat in TODO_PATTERNS:
        if pat.search(full_text):
            return "todo"

    # 9) 脆弱区域二次检查
    if files:
        for f in files:
            for area in FRAGILE_AREAS:
                if f.startswith(area):
                    return "stability"

    return "other"


def is_significant(commit, repo_name):
    if commit["category"] in ("security", "stability", "feature"):
        return True

    message = commit["message"].lower()
    files = commit.get("files", [])

    significant_file_patterns = [
        re.compile(r"\.(c|h|cpp|hpp|rs|go|py|sh|pl|asm|s)$"),
        re.compile(r"^(Makefile|CMakeLists\.txt|meson\.build|Cargo\.toml)$"),
        re.compile(r"^(configure|config\.\w+)$"),
    ]
    for f in files:
        for pat in significant_file_patterns:
            if pat.search(f):
                return True

    # freebsd-ports 提高阈值，且需命中关键字才算 significant
    if repo_name == "freebsd-ports":
        ports_keywords = [
            "security", "cve", "panic", "vulnerability",
            "advisory", "exploit", "overflow",
        ]
        if len(files) > 8 and any(kw in message for kw in ports_keywords):
            return True
        return False

    if len(files) > 5:
        return True

    return False


def generate_summary(commit, repo_name):
    message = commit["message"]
    files = commit.get("files", [])

    # 1) 截断标题
    if len(message) > 140:
        # 尝试在空格处截断，避免切断单词
        cut = message[:137].rfind(" ")
        if cut > 0:
            message = message[:cut] + "..."
        else:
            message = message[:137] + "..."

    # 2) 顶层目录提示（ports 特别处理）
    scope_hint = ""
    if files:
        if repo_name == "freebsd-ports":
            top_dirs = set()
            for f in files:
                parts = f.split("/")
                if len(parts) >= 2:
                    top_dirs.add(parts[0] + "/" + parts[1])
            if top_dirs:
                ordered = sorted(top_dirs)[:3]
                scope_hint = " (" + ", ".join(ordered) + ")"
        else:
            top_dirs = set()
            for f in files[:5]:
                parts = f.split("/")
                if parts:
                    top_dirs.add(parts[0])
            if top_dirs:
                ordered = sorted(top_dirs)[:3]
                scope_hint = " (" + ", ".join(ordered) + ")"

    # 3) 作者简化
    author = commit.get("author", "")
    if author and ("@" in author) and author.lower().endswith(("freebsd.org",)):
        author = author.split("@", 1)[0]

    return f"{message}{scope_hint}"


def group_related(commits):
    """按仓库 + 共享关键词分组。去 STOPWORDS，用 ≥5 长度内容词，阈值 ≥3 个共有关键词。"""
    # 先按仓库分组
    by_repo = defaultdict(list)
    for c in commits:
        by_repo[c["repo"]].append(c)

    groups = []
    for _, repo_commits in by_repo.items():
        used = [False] * len(repo_commits)
        for i, c1 in enumerate(repo_commits):
            if used[i]:
                continue
            group = [c1]
            used[i] = True

            msg1 = c1["message"].lower()
            words1 = set(w for w in re.findall(r"[a-zA-Z][a-zA-Z0-9_-]{4,}", msg1)
                         if w not in STOPWORDS)
            if not words1:
                groups.append(group)
                continue

            for j in range(i + 1, len(repo_commits)):
                if used[j]:
                    continue
                c2 = repo_commits[j]
                if c2["repo"] != c1["repo"]:
                    continue
                msg2 = c2["message"].lower()
                words2 = set(w for w in re.findall(r"[a-zA-Z][a-zA-Z0-9_-]{4,}", msg2)
                             if w not in STOPWORDS)
                common = words1 & words2
                if len(common) >= 3:
                    group.append(c2)
                    used[j] = True
            groups.append(group)
    return groups


def generate_changelog():
    tz = datetime.timezone(datetime.timedelta(hours=8))
    now = datetime.datetime.now(tz)
    since_date = now - datetime.timedelta(hours=24)

    print(f"  时间范围: {since_date.strftime('%Y-%m-%d %H:%M')} ~ {now.strftime('%Y-%m-%d %H:%M')} (东八区)")

    all_commits = []

    for repo in REPOS:
        repo_dir = REPOS_DIR / repo["name"]
        commits = get_commits_since(repo_dir, since_date)
        print(f"  {repo['name']}: {len(commits)} 条提交")

        for commit in commits:
            commit["repo"] = repo["name"]
            commit["body"] = get_commit_body(repo_dir, commit["hash"])
            commit["files"] = get_commit_files(repo_dir, commit["hash"])
            commit["category"] = classify_commit(commit, repo["name"])
            all_commits.append(commit)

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
        content = f"# FreeBSD 变更日志 - {now.strftime('%Y-%m-%d')}\n\n"
        content += f"**覆盖时间范围**：{since_date.strftime('%Y-%m-%d %H:%M')} 至 {now.strftime('%Y-%m-%d %H:%M')} (东八区)\n\n"

        security_commits = [c for c in significant if c["category"] == "security"]
        stability_commits = [c for c in significant if c["category"] == "stability"]
        feature_commits = [c for c in significant if c["category"] == "feature"]
        dependency_commits = [c for c in significant if c["category"] == "dependency"]
        todo_commits = [c for c in significant if c["category"] == "todo"]

        sections_written = 0
        max_sections = 4
        max_items_per_section = 5

        special_todo_pattern = re.compile(r"\b(TODO|FIXME|XXX|HACK|WORKAROUND|TBD|PLACEHOLDER)\b")

        def is_todo_special(commit):
            msg = commit["message"]
            if not msg:
                return False
            if special_todo_pattern.search(msg):
                return True
            alpha_chars = [ch for ch in msg if ch.isalpha()]
            if len(alpha_chars) >= 5 and all(ch.isupper() for ch in alpha_chars):
                return True
            return False

        def write_section(title, commits_list, icon="", enforce_limit=None):
            nonlocal sections_written
            if not commits_list or sections_written >= max_sections:
                return
            content_block = f"## {title}\n\n"
            groups = group_related(commits_list)
            if enforce_limit is not None:
                groups = groups[:enforce_limit]
            for group in groups:
                for commit in group[:3]:
                    content_block += f"- **[{commit['repo']}]** {generate_summary(commit, commit['repo'])} — *{commit['author']}*\n"
                if len(group) > 3:
                    content_block += f"  - _...及其他 {len(group) - 3} 项相关变更_\n"
            content_block += "\n"
            sections_written += 1
            return content_block

        result = content

        if feature_commits:
            result += write_section("重要合并", feature_commits) or ""

        if stability_commits:
            result += write_section("稳定性与可靠性", stability_commits) or ""

        if security_commits or dependency_commits:
            combined = security_commits + dependency_commits
            result += write_section("安全与依赖", combined) or ""

        other_commits = [c for c in significant if c["category"] == "other"]
        if other_commits and sections_written < max_sections:
            if len(other_commits) <= 4:
                result += write_section("其他值得关注的变更", other_commits) or ""

        if todo_commits:
            result += "## 需要关注\n\n"
            for commit in todo_commits[:3]:
                summary = generate_summary(commit, commit["repo"])
                if is_todo_special(commit):
                    h = commit["hash"][:8]
                    result += f"- **[{commit['repo']}]** [{h}] {summary} — 包含 TODO/FIXME 或缺少测试，建议后续跟进\n"
                else:
                    result += f"- **[{commit['repo']}]** {summary} — 包含 TODO/FIXME，建议后续跟进\n"
            result += "\n"

        content = result

    print("\n  --- 生成内容摘要 (前 400 字符) ---")
    print(content[:400])
    print("  --- 摘要结束 ---\n")

    OUTPUT_DIR.mkdir(exist_ok=True)
    output_file = OUTPUT_DIR / f"{now.strftime('%Y-%m-%d')}.md"
    output_file.write_text(content, encoding="utf-8")

    print(f"\n  变更日志已生成: {output_file}")
    return output_file


def main():
    print("=== FreeBSD 变更日志生成器 ===")
    print()
    print("[1/2] 准备仓库...")
    init_repos()
    print()
    print("[2/2] 分析提交并生成报告...")
    generate_changelog()
    print()
    print("=== 完成 ===")


if __name__ == "__main__":
    main()