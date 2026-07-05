#!/usr/bin/env python3
import os
import subprocess
import datetime
import re
from pathlib import Path
from collections import defaultdict


REPOS = [
    {"url": "https://github.com/freebsd/freebsd-src", "name": "freebsd-src", "branch": "main"},
    {"url": "https://github.com/freebsd/freebsd-doc", "name": "freebsd-doc", "branch": "main"},
    {"url": "https://github.com/freebsd/freebsd-ports", "name": "freebsd-ports", "branch": "main"},
]
BASE_DIR = Path(__file__).parent
REPOS_DIR = Path("/workspace/repos")
OUTPUT_DIR = BASE_DIR / "output"

TRIVIAL_PATTERNS = [
    re.compile(r"^\s*(fix|correct|cleanup|style|whitespace|spelling|typo)\s+(a\s+)?(typo|spelling|comment|whitespace|style)\b", re.I),
    re.compile(r"^\s*remove\s+(trailing\s+)?whitespace", re.I),
    re.compile(r"^\s*fix\s+indent(ation)?", re.I),
    re.compile(r"^\s*minor\s+(fix|tweak|adjustment|cleanup)", re.I),
    re.compile(r"^\s*(format|formatting|reformat|beautify)\b", re.I),
    re.compile(r"^\s*cosmetic\b", re.I),
    re.compile(r"^\s*(no-?op|no change|nop)\b", re.I),
    re.compile(r"^\s*(rename|move)\s+(file|dir|directory)\b", re.I),
    re.compile(r"^\s*update\s+changelog", re.I),
    re.compile(r"^\s*bump\s+version", re.I),
    re.compile(r"^\s*\.(gitignore|gitattributes|editorconfig)\b", re.I),
]

TRIVIAL_PATTERNS_PORTS = [
    re.compile(r"^\s*bump\s+PORTREVISION", re.I),
    re.compile(r"^\s*pet\s+portlint", re.I),
    re.compile(r"^\s*(update|upgrade)\s+to\s+\d+\.\d+\.\d+$", re.I),
    re.compile(r"^\s*update\s+pkg-plist", re.I),
    re.compile(r"^\s*regen\s+pkg-plist", re.I),
    re.compile(r"^\s*mark\s+(broken|deprecated)", re.I),
    re.compile(r"^\s*chase\s+rename", re.I),
    re.compile(r"^\s*remove\s+empty\s+(lines|dirs|directories)", re.I),
    re.compile(r"^\s*fix\s+plist", re.I),
    re.compile(r"^\s*add\s+missing\s+pkg-plist", re.I),
]

TRIVIAL_PATTERNS_DOC = [
    re.compile(r"^\s*(update|fix|correct)\s+(translation|translate|zh[-_]cn|zh[-_]tw|ja|ko|fr|de|es)", re.I),
    re.compile(r"^\s*(grammar|spelling|typo)\s+(fix|correction)", re.I),
    re.compile(r"^\s*format(ting)?\s+(fix|update|adjust)", re.I),
    re.compile(r"^\s*reword\b", re.I),
    re.compile(r"^\s*clarif(y|ication)\b", re.I),
    re.compile(r"^\s*(minor|small)\s+(doc|documentation)", re.I),
    re.compile(r"^\s*(add|update|fix)\s+comment", re.I),
]

TRIVIAL_PATTERNS_SRC = [
    re.compile(r"^\s*MFC\s*(after|with)?\s*:", re.I),
    re.compile(r"^\s*MFC\s+\d+\.\d+", re.I),
    re.compile(r"^\s*style\s*(change|fix|cleanup)?\s*:", re.I),
    re.compile(r"^\s*(no\s+functional|no\s+behavior)\s*(change|difference)", re.I),
    re.compile(r"^\s*KNF\b", re.I),
    re.compile(r"^\s*style\s+\(.*\):", re.I),
    re.compile(r"^\s*Remove\s+unused\b", re.I),
    re.compile(r"^\s*White?space\s*(fix|cleanup)", re.I),
]

SECURITY_PATTERNS = [
    re.compile(r"\b(security|cve-\d{4}-\d+|vulnerability|exploit|overflow|buffer\s+overflow|use-after-free|uaf|double\s+free|out-of-bounds|oob|privilege\s+escalation|sandbox\s+escape|remote\s+code\s+execution|rce|denial\s+of\s+service|dos|ddos)\b", re.I),
    re.compile(r"\b(sa-\d{2}:\d{2}|freebsd-sa-\d{2}|security\s+advisory)\b", re.I),
    re.compile(r"\b(advisory|mitigation|hardening|patch|fixup)\b.*\b(security|cve|vuln)\b", re.I),
    re.compile(r"\b(xss|csrf|sqli|injection|man-in-the-middle|mitm|timing\s+attack|side\s+channel)\b", re.I),
    re.compile(r"\b(integer\s+overflow|heap\s+overflow|stack\s+overflow|format\s+string|race\s+condition.*security)\b", re.I),
    re.compile(r"\b(cryptograph|crypto|encryption|decryption|ssl|tls|certificate|public\s+key|private\s+key|signature)\b.*\b(fix|vuln|issue|bug)\b", re.I),
]

SECURITY_PATH_PATTERNS = [
    re.compile(r"^sys/security/", re.I),
    re.compile(r"^sys/crypto/", re.I),
    re.compile(r"^crypto/", re.I),
    re.compile(r"^secure/", re.I),
    re.compile(r"(^|/)openssl/", re.I),
    re.compile(r"(^|/)openssh/", re.I),
    re.compile(r"(^|/)libressl/", re.I),
    re.compile(r"(^|/)bearssl/", re.I),
    re.compile(r"\b(security|crypto|auth|cert|ssl|tls)\b", re.I),
]

STABILITY_PATTERNS = [
    re.compile(r"\b(fix|repair|correct|resolve)\b.*\b(bug|crash|panic|deadlock|race|hang|leak|corrupt|regression|assert|fault|failure|broken|stability)\b", re.I),
    re.compile(r"\b(bug|crash|panic|deadlock|race\s*condition|memory\s*leak|corruption|regression|assertion|kernel\s*panic|system\s*crash|bsod)\b", re.I),
    re.compile(r"\b(workaround|hotfix|revert|backout|rollback|revert\s+commit|back\s+out)\b", re.I),
    re.compile(r"\b(null\s+pointer|null\s+deref|dangling\s+pointer|wild\s+pointer)\b", re.I),
    re.compile(r"\b(lock\s+order|locking\s+bug|mutex|semaphore|rwlock|sx\s+lock)\b.*\b(fix|bug|issue)\b", re.I),
    re.compile(r"\b(data\s+corruption|file\s+system\s+corruption|memory\s+corruption)\b", re.I),
    re.compile(r"\b(panic\s+in|panic:|fatal\s+ trap|trap\s+fault)\b", re.I),
]

STABILITY_PATH_PATTERNS = [
    re.compile(r"^sys/kern/", re.I),
    re.compile(r"^sys/vm/", re.I),
    re.compile(r"^sys/net/", re.I),
    re.compile(r"^sys/fs/", re.I),
    re.compile(r"^sys/sys/", re.I),
    re.compile(r"^sys/ddb/", re.I),
    re.compile(r"^sys/i386/", re.I),
    re.compile(r"^sys/amd64/", re.I),
    re.compile(r"^sys/arm/", re.I),
    re.compile(r"^sys/arm64/", re.I),
    re.compile(r"^lib/libc/", re.I),
    re.compile(r"^lib/libthr/", re.I),
    re.compile(r"^lib/libutil/", re.I),
]

FEATURE_PATTERNS = [
    re.compile(r"\b(add|introduce|implement|new|support|enable)\b.*\b(feature|support|capability|functionality|driver|sysctl|ioctl|command|option|syscall)\b", re.I),
    re.compile(r"\b(merge|import)\b.*\b(from|contrib|vendor|upstream)\b", re.I),
    re.compile(r"\b(update|upgrade)\b.*\b(to|version)\b.*\d+\.\d+", re.I),
    re.compile(r"\b(new|add)\s+(device|driver|arch|platform|syscall|filesystem|fs|network\s+interface)\b", re.I),
    re.compile(r"\b(vendor\s+import|import\s+vendor|update\s+vendor|upgrade\s+vendor)\b", re.I),
    re.compile(r"\b(initial\s+support|add\s+support|introduce\s+support)\b", re.I),
    re.compile(r"\b(new\s+feature|new\s+capability|major\s+change)\b", re.I),
    re.compile(r"\b(bump|update|upgrade)\b.*\b(major|version|release)\b.*\d+", re.I),
    re.compile(r"\b(add|new|introduce)\b.*\b(sysctl|ioctl|syscall|system\s+call)\b", re.I),
]

FEATURE_PATH_PATTERNS = [
    re.compile(r"^sys/dev/", re.I),
    re.compile(r"^sys/modules/", re.I),
    re.compile(r"^usr.sbin/", re.I),
    re.compile(r"^usr.bin/", re.I),
    re.compile(r"^lib/lib\w+/", re.I),
]

DEPENDENCY_PATTERNS = [
    re.compile(r"\b(update|upgrade|bump)\b.*\b(to|version|release)\b", re.I),
    re.compile(r"\b(dependency|depend|requires)\b", re.I),
    re.compile(r"\b(llvm|openssl|openssh|zfs|zlib|clang|gcc)\b.*\b(update|upgrade|import)\b", re.I),
]

TODO_PATTERNS = [
    re.compile(r"\b(TODO|FIXME|XXX|HACK|WORKAROUND)\b"),
    re.compile(r"\b(incomplete|unfinished|temporary|placeholder)\b", re.I),
    re.compile(r"\b(regression|risk|dangerous|breaking\s+change|backward\s+incompatible)\b", re.I),
    re.compile(r"\b(needs?\s+test|missing\s+test|no\s+test|without\s+test)\b", re.I),
    re.compile(r"\b(to\s+be\s+(done|fixed|verified|confirmed))\b", re.I),
    re.compile(r"\b(caution|warning|danger|attention)\b.*\b(change|modification|update|code)\b", re.I),
]

CATEGORY_ORDER = ["security", "stability", "feature", "dependency"]


def run_cmd(cmd, cwd=None):
    try:
        result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True)
        return result.returncode, result.stdout, result.stderr
    except subprocess.CalledProcessError as e:
        return e.returncode, (e.stdout or ""), (e.stderr or "")


def init_repos():
    REPOS_DIR.mkdir(parents=True, exist_ok=True)
    depth = 500
    for repo in REPOS:
        repo_dir = REPOS_DIR / repo["name"]
        branch = repo.get("branch", "main")
        try:
            if repo_dir.exists():
                print(f"  Updating {repo['name']} (branch: {branch})...")
                ret, stdout, stderr = run_cmd(
                    ["git", "fetch", "origin", branch, "--depth", str(depth)],
                    cwd=repo_dir
                )
                if ret != 0:
                    print(f"  [ERROR] Failed to fetch {repo['name']}: {stderr.strip()}")
                    continue
                ret, stdout, stderr = run_cmd(
                    ["git", "reset", "--hard", f"origin/{branch}"],
                    cwd=repo_dir
                )
                if ret != 0:
                    print(f"  [ERROR] Failed to reset {repo['name']}: {stderr.strip()}")
                    continue
                print(f"  {repo['name']} updated successfully.")
            else:
                print(f"  Cloning {repo['name']} (branch: {branch}, depth: {depth})...")
                ret, stdout, stderr = run_cmd(
                    ["git", "clone", "--depth", str(depth), "--branch", branch, repo["url"], str(repo_dir)]
                )
                if ret != 0:
                    print(f"  [ERROR] Failed to clone {repo['name']}: {stderr.strip()}")
                    continue
                print(f"  {repo['name']} cloned successfully.")
        except Exception as e:
            print(f"  [ERROR] Unexpected error with {repo['name']}: {e}")


def get_commits_since(repo_dir, since_date):
    cmd = [
        "git", "log",
        "--since", since_date.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "--pretty=format:%H|%an|%ad|%s",
        "--date=iso-strict"
    ]
    ret, stdout, stderr = run_cmd(cmd, cwd=repo_dir)
    if ret != 0:
        print(f"  [WARNING] Failed to get commits from {repo_dir}: {stderr.strip()}")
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
                "message": message.strip(),
                "body": "",
                "files": [],
                "repo": ""
            })
    return commits


def get_commit_body(repo_dir, commit_hash):
    cmd = ["git", "log", "-1", "--format=%B", commit_hash]
    ret, stdout, stderr = run_cmd(cmd, cwd=repo_dir)
    if ret != 0:
        print(f"  [WARNING] Failed to get commit body for {commit_hash}: {stderr.strip()}")
        return ""
    return stdout.strip()


def get_commit_files(repo_dir, commit_hash):
    cmd = ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", commit_hash]
    ret, stdout, stderr = run_cmd(cmd, cwd=repo_dir)
    if ret != 0:
        print(f"  [WARNING] Failed to get commit files for {commit_hash}: {stderr.strip()}")
        return []
    return [f for f in stdout.strip().split("\n") if f]


def is_trivial(commit, repo_name):
    message = commit["message"]
    body = commit.get("body", "")
    full_text = message + "\n" + body

    for pat in SECURITY_PATTERNS:
        if pat.search(full_text):
            return False
    for pat in STABILITY_PATTERNS:
        if pat.search(full_text):
            return False

    for pat in TRIVIAL_PATTERNS:
        if pat.search(message):
            return True

    if repo_name == "freebsd-ports":
        for pat in TRIVIAL_PATTERNS_PORTS:
            if pat.search(message):
                return True
    elif repo_name == "freebsd-doc":
        for pat in TRIVIAL_PATTERNS_DOC:
            if pat.search(message):
                return True
    elif repo_name == "freebsd-src":
        for pat in TRIVIAL_PATTERNS_SRC:
            if pat.search(message):
                return True

    files = commit.get("files", [])
    if files:
        doc_file_patterns = [
            re.compile(r"\.(md|txt|rst|adoc|html?)$", re.I),
            re.compile(r"(^|/)README(\.\w+)?$", re.I),
            re.compile(r"(^|/)CHANGELOG(\.\w+)?$", re.I),
            re.compile(r"(^|/)LICEN[SC]E(\.\w+)?$", re.I),
            re.compile(r"(^|/)AUTHORS?(\.\w+)?$", re.I),
            re.compile(r"(^|/)CONTRIBUTING(\.\w+)?$", re.I),
        ]
        all_doc = True
        for f in files:
            is_doc = False
            for pat in doc_file_patterns:
                if pat.search(f):
                    is_doc = True
                    break
            if not is_doc:
                all_doc = False
                break
        if all_doc and len(files) <= 3:
            return True

    return False


def get_top_dirs(files, count=3):
    top_dirs = set()
    for f in files[:10]:
        parts = f.split("/")
        if parts:
            top_dirs.add(parts[0])
    return sorted(top_dirs)[:count]


def has_core_subsystem_files(files):
    for f in files:
        for pat in STABILITY_PATH_PATTERNS:
            if pat.search(f):
                return True
    return False


def has_security_files(files):
    for f in files:
        for pat in SECURITY_PATH_PATTERNS:
            if pat.search(f):
                return True
    return False


def has_new_source_files(commit):
    files = commit.get("files", [])
    if not files:
        return False
    source_count = 0
    for f in files:
        if re.search(r"\.(c|h|cpp|hpp|rs|go)$", f, re.I):
            source_count += 1
    return len(files) >= 5 and source_count >= 3


def has_test_files(files):
    for f in files:
        if re.search(r"(^|/)(tests?|t_.*|test_.*|_test\.\w+|testing|regression)", f, re.I):
            return True
    return False


def is_large_change(commit):
    files = commit.get("files", [])
    return len(files) > 20


def classify_commit(commit, repo_name):
    message = commit["message"]
    body = commit.get("body", "")
    full_text = message + "\n" + body
    files = commit.get("files", [])
    evidence = []

    for cat in CATEGORY_ORDER:
        patterns = []
        path_patterns = []
        if cat == "security":
            patterns = SECURITY_PATTERNS
            path_patterns = SECURITY_PATH_PATTERNS
        elif cat == "stability":
            patterns = STABILITY_PATTERNS
            path_patterns = STABILITY_PATH_PATTERNS
        elif cat == "feature":
            patterns = FEATURE_PATTERNS
            path_patterns = FEATURE_PATH_PATTERNS
        elif cat == "dependency":
            patterns = DEPENDENCY_PATTERNS
            path_patterns = []

        for pat in patterns:
            m = pat.search(full_text)
            if m:
                evidence.append({
                    "type": "keyword",
                    "category": cat,
                    "detail": m.group(0)[:80]
                })
                break

        if not evidence and path_patterns:
            for f in files[:5]:
                matched = False
                for pat in path_patterns:
                    if pat.search(f):
                        evidence.append({
                            "type": "filepath",
                            "category": cat,
                            "detail": f
                        })
                        matched = True
                        break
                if matched:
                    break

        if cat == "feature" and not evidence and has_new_source_files(commit):
            evidence.append({
                "type": "new_source",
                "category": cat,
                "detail": f"{len(files)} 个文件变更，包含多个源码文件"
            })

        if evidence:
            return {"category": cat, "evidence": evidence}

    todo_evidence = []
    for pat in TODO_PATTERNS:
        m = pat.search(full_text)
        if m:
            todo_evidence.append({
                "type": "keyword",
                "category": "todo",
                "detail": m.group(0)[:80]
            })

    if is_large_change(commit):
        todo_evidence.append({
            "type": "large_change",
            "category": "todo",
            "detail": f"修改了 {len(files)} 个文件，属于大改动"
        })

    if has_core_subsystem_files(files) and len(files) > 10:
        todo_evidence.append({
            "type": "core_subsystem",
            "category": "todo",
            "detail": "涉及核心子系统的大规模修改"
        })

    feature_keyword_hit = False
    for pat in FEATURE_PATTERNS:
        if pat.search(full_text):
            feature_keyword_hit = True
            break
    if feature_keyword_hit and not has_test_files(files):
        todo_evidence.append({
            "type": "missing_tests",
            "category": "todo",
            "detail": "新增功能但未修改测试文件"
        })

    if todo_evidence:
        return {"category": "todo", "evidence": todo_evidence}

    return {"category": "other", "evidence": []}


def is_significant(commit, repo_name):
    if commit["category"] in ("security", "stability", "feature", "dependency", "todo"):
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

    if len(files) > 5:
        return True

    return False


def generate_summary(commit, repo_name):
    message = commit["message"]
    files = commit.get("files", [])
    body = commit.get("body", "")

    if len(message) > 120:
        message = message[:117] + "..."

    context = ""
    scope_hint = ""
    if files:
        top_dirs = set()
        for f in files[:5]:
            parts = f.split("/")
            if parts:
                top_dirs.add(parts[0])
        if top_dirs:
            scope_hint = " (" + ", ".join(sorted(top_dirs)[:3]) + ")"

    return f"{message}{scope_hint}"


def parse_date(date_str):
    try:
        return datetime.datetime.fromisoformat(date_str)
    except (ValueError, TypeError):
        return None


def compute_similarity(c1, c2):
    score = 0.0

    msg1 = c1["message"].lower()
    msg2 = c2["message"].lower()
    words1 = set(re.findall(r"\w{4,}", msg1))
    words2 = set(re.findall(r"\w{4,}", msg2))
    common = words1 & words2
    if len(common) >= 2:
        score += min(len(common), 5) * 1.0

    files1 = c1.get("files", [])
    files2 = c2.get("files", [])
    dirs1 = set()
    dirs2 = set()
    for f in files1[:10]:
        parts = f.split("/")
        if len(parts) >= 2:
            dirs1.add(parts[0])
            if len(parts) >= 3:
                dirs1.add(parts[0] + "/" + parts[1])
    for f in files2[:10]:
        parts = f.split("/")
        if len(parts) >= 2:
            dirs2.add(parts[0])
            if len(parts) >= 3:
                dirs2.add(parts[0] + "/" + parts[1])
    common_dirs = dirs1 & dirs2
    if common_dirs:
        score += min(len(common_dirs), 3) * 1.5

    if c1.get("author") == c2.get("author"):
        score += 2.0

    d1 = parse_date(c1.get("date", ""))
    d2 = parse_date(c2.get("date", ""))
    if d1 and d2:
        diff_hours = abs((d1 - d2).total_seconds()) / 3600.0
        if diff_hours <= 24:
            score += max(0, 3.0 - diff_hours / 8.0)

    return score


def generate_topic_summary(group):
    if not group:
        return "相关变更"
    first = group[0]
    msg = first["message"]
    if len(msg) > 60:
        msg = msg[:57] + "..."
    return msg


def group_related(commits):
    groups = []
    used = set()

    for i, c1 in enumerate(commits):
        if i in used:
            continue
        group = [c1]
        used.add(i)

        for j, c2 in enumerate(commits):
            if j in used:
                continue
            if c2["repo"] != c1["repo"]:
                continue
            sim = compute_similarity(c1, c2)
            if sim >= 3.0:
                group.append(c2)
                used.add(j)

        topic = generate_topic_summary(group)
        repos = set(c["repo"] for c in group)
        groups.append({
            "commits": group,
            "topic": topic,
            "count": len(group),
            "repos": sorted(repos),
        })

    return groups


CATEGORY_PRIORITY = {
    "security": 0,
    "stability": 1,
    "feature": 2,
    "dependency": 3,
    "other": 4,
    "todo": 5,
}

def commit_priority_key(commit):
    cat_prio = CATEGORY_PRIORITY.get(commit.get("category", "other"), 99)
    file_count = len(commit.get("files", []))
    return (cat_prio, -file_count)


def sort_commits_by_priority(commits):
    return sorted(commits, key=commit_priority_key)


def trim_commits_by_category(commits, max_total):
    sorted_commits = sort_commits_by_priority(commits)
    return sorted_commits[:max_total]


def get_risk_reason(commit):
    evidence = commit.get("evidence", [])
    reasons = []
    for ev in evidence:
        ev_type = ev.get("type", "")
        detail = ev.get("detail", "")
        if ev_type == "keyword":
            reasons.append(f"包含风险关键词：{detail}")
        elif ev_type == "large_change":
            reasons.append(detail)
        elif ev_type == "core_subsystem":
            reasons.append(detail)
        elif ev_type == "missing_tests":
            reasons.append(detail)
    return reasons if reasons else ["待跟进"]


def generate_changelog():
    tz = datetime.timezone(datetime.timedelta(hours=8))
    now = datetime.datetime.now(tz)
    since_date = now - datetime.timedelta(hours=24)
    output_dir = Path("/workspace/output")
    output_file = output_dir / f"{now.strftime('%Y-%m-%d')}.md"

    try:
        print(f"  时间范围: {since_date.strftime('%Y-%m-%d %H:%M')} ~ {now.strftime('%Y-%m-%d %H:%M')} (东八区)")
        print(f"  Git since 参数: {since_date.strftime('%Y-%m-%dT%H:%M:%S%z')}")

        all_commits = []

        for repo in REPOS:
            repo_dir = REPOS_DIR / repo["name"]
            if not repo_dir.exists():
                print(f"  [WARNING] 仓库目录不存在，跳过: {repo_dir}")
                continue

            try:
                print(f"  [INFO] 正在处理仓库: {repo['name']}")
                commits = get_commits_since(repo_dir, since_date)
                print(f"  {repo['name']}: {len(commits)} 条提交")

                for i, commit in enumerate(commits):
                    try:
                        if (i + 1) % 50 == 0:
                            print(f"  [INFO] 已处理 {i + 1}/{len(commits)} 条提交...")
                        commit["repo"] = repo["name"]
                        commit["body"] = get_commit_body(repo_dir, commit["hash"])
                        commit["files"] = get_commit_files(repo_dir, commit["hash"])
                        result = classify_commit(commit, repo["name"])
                        commit["category"] = result["category"]
                        commit["evidence"] = result["evidence"]
                        all_commits.append(commit)
                    except Exception as e:
                        print(f"  [WARNING] 处理提交 {commit.get('hash', 'unknown')} 时出错: {e}")
                        continue
            except Exception as e:
                print(f"  [ERROR] 处理仓库 {repo['name']} 时出错: {e}")
                continue

        total = len(all_commits)
        print(f"  总计: {total} 条提交")

        if total == 0:
            print("  [INFO] 过去 24 小时内无任何提交记录。")
            content = "过去 24 小时内无重大变更记录。\n"
            output_dir.mkdir(parents=True, exist_ok=True)
            output_file.write_text(content, encoding="utf-8")
            print(f"\n  变更日志已生成: {output_file}")
            return output_file

        significant = []
        other_commits_list = []
        category_counts = defaultdict(int)
        for c in all_commits:
            try:
                if is_trivial(c, c["repo"]):
                    continue
                if is_significant(c, c["repo"]):
                    significant.append(c)
                    category_counts[c["category"]] += 1
                elif c["category"] == "other":
                    other_commits_list.append(c)
            except Exception as e:
                print(f"  [WARNING] 过滤提交时出错: {e}")
                continue

        print(f"  过滤后有效提交: {len(significant)} 条")
        for cat, count in sorted(category_counts.items()):
            print(f"    {cat}: {count}")

        security_commits = [c for c in significant if c["category"] == "security"]
        stability_commits = [c for c in significant if c["category"] == "stability"]
        feature_commits = [c for c in significant if c["category"] == "feature"]
        dependency_commits = [c for c in significant if c["category"] == "dependency"]
        todo_commits = [c for c in significant if c["category"] == "todo"]

        main_section_commits = security_commits + stability_commits + feature_commits + dependency_commits

        MIN_MAIN_ITEMS = 4
        MAX_MAIN_ITEMS = 8
        MAX_TODO_ITEMS = 3

        if len(main_section_commits) < MIN_MAIN_ITEMS and other_commits_list:
            print(f"  [INFO] 主条目不足 {MIN_MAIN_ITEMS} 条，从 other 类别补充...")
            sorted_others = sorted(other_commits_list, key=lambda c: -len(c.get("files", [])))
            need = MIN_MAIN_ITEMS - len(main_section_commits)
            supplement = sorted_others[:need]
            for c in supplement:
                c["category"] = "other"
            main_section_commits.extend(supplement)
            print(f"  [INFO] 补充了 {len(supplement)} 条 other 类提交")

        if len(main_section_commits) > MAX_MAIN_ITEMS:
            print(f"  [INFO] 主条目超过 {MAX_MAIN_ITEMS} 条，按优先级裁剪...")
            main_section_commits = trim_commits_by_category(main_section_commits, MAX_MAIN_ITEMS)
            print(f"  [INFO] 裁剪后保留 {len(main_section_commits)} 条")

        todo_commits = sort_commits_by_priority(todo_commits)[:MAX_TODO_ITEMS]

        security_commits_final = [c for c in main_section_commits if c["category"] == "security"]
        stability_commits_final = [c for c in main_section_commits if c["category"] == "stability"]
        feature_commits_final = [c for c in main_section_commits if c["category"] == "feature"]
        dependency_commits_final = [c for c in main_section_commits if c["category"] == "dependency"]
        other_commits_final = [c for c in main_section_commits if c["category"] == "other"]

        has_main_content = bool(security_commits_final or stability_commits_final or feature_commits_final or dependency_commits_final or other_commits_final)
        has_todo_content = bool(todo_commits)

        if not has_main_content and not has_todo_content:
            print("  [INFO] 无有意义的变更，输出空结果消息。")
            content = "过去 24 小时内无重大变更记录。\n"
        else:
            content = f"# FreeBSD 每日变更摘要 - {now.strftime('%Y-%m-%d')}\n\n"
            content += "---\n\n"
            content += f"**时间范围**：{since_date.strftime('%Y年%m月%d日 %H:%M')} 至 {now.strftime('%Y年%m月%d日 %H:%M')}（东八区）\n\n"
            content += f"**统计概览**：共分析 {total} 条提交，筛选出 {len(main_section_commits)} 条关键变更，{len(todo_commits)} 项需关注\n\n"
            content += "---\n\n"

            def sort_group_commits(group_commits):
                return sorted(group_commits, key=lambda c: -len(c.get("files", [])))

            def build_section(title, icon, commits_list):
                if not commits_list:
                    return ""
                block = f"## {icon} {title}\n\n"
                sorted_commits = sort_group_commits(commits_list)
                groups = group_related(sorted_commits)
                for group in groups:
                    block += f"### {group['topic']}\n\n"
                    block += f"> 共 {group['count']} 项提交 · 涉及仓库：{', '.join(group['repos'])}\n\n"
                    group_commits_sorted = sort_group_commits(group["commits"])
                    for commit in group_commits_sorted[:5]:
                        summary = generate_summary(commit, commit["repo"])
                        file_count = len(commit.get("files", []))
                        block += f"- **[{commit['repo']}]** {summary}  \n"
                        block += f"  _{commit['author']} · {file_count} 个文件变更_\n"
                    if group["count"] > 5:
                        block += f"  \n  _...及其他 {group['count'] - 5} 项相关变更_\n"
                    block += "\n"
                block += "\n"
                return block

            section_order = [
                ("安全与依赖", "🔒", security_commits_final + dependency_commits_final),
                ("稳定性与可靠性", "🛡️", stability_commits_final),
                ("新功能与重要更新", "✨", feature_commits_final + other_commits_final),
            ]

            for title, icon, commits in section_order:
                content += build_section(title, icon, commits)

            if todo_commits:
                content += "---\n\n"
                content += "## ⚠️ 需要关注\n\n"
                for commit in todo_commits:
                    reasons = get_risk_reason(commit)
                    summary = generate_summary(commit, commit["repo"])
                    content += f"### {summary}\n\n"
                    content += f"- **仓库**：{commit['repo']}\n"
                    content += f"- **作者**：{commit['author']}\n"
                    content += f"- **风险原因**：\n"
                    for reason in reasons:
                        content += f"  - {reason}\n"
                    content += "\n"
                content += "\n"

        output_dir.mkdir(parents=True, exist_ok=True)
        output_file.write_text(content, encoding="utf-8")

        print(f"\n  变更日志已生成: {output_file}")
        return output_file

    except Exception as e:
        print(f"  [ERROR] generate_changelog 发生严重错误: {e}")
        import traceback
        traceback.print_exc()
        try:
            content = f"生成变更日志时发生错误：{e}\n"
            output_dir.mkdir(parents=True, exist_ok=True)
            output_file.write_text(content, encoding="utf-8")
            print(f"  错误信息已写入: {output_file}")
        except Exception as e2:
            print(f"  [ERROR] 写入错误日志文件也失败了: {e2}")
        return None


def main():
    try:
        print("=== FreeBSD 变更日志生成器 ===")
        print()
        print("[1/2] 准备仓库...")
        init_repos()
        print()
        print("[2/2] 分析提交并生成报告...")
        result = generate_changelog()
        if result is None:
            print()
            print("[ERROR] 生成变更日志失败，请检查上面的错误信息。")
        else:
            print()
            print("=== 完成 ===")
    except Exception as e:
        print(f"[FATAL] 程序发生未预期的致命错误: {e}")
        import traceback
        traceback.print_exc()
        raise SystemExit(1)


if __name__ == "__main__":
    main()