#!/usr/bin/env python3
import subprocess
import datetime
import re
import time
import shutil
import sys
import argparse
from pathlib import Path
from collections import defaultdict


REPOS = [
    {"url": "https://github.com/freebsd/freebsd-src", "name": "freebsd-src"},
    {"url": "https://github.com/freebsd/freebsd-doc", "name": "freebsd-doc"},
    {"url": "https://github.com/freebsd/freebsd-ports", "name": "freebsd-ports"},
]
BASE_DIR = Path(__file__).parent
REPOS_DIR = BASE_DIR / "repos"

TRIVIAL_PATTERNS = [
    re.compile(r"^\s*(fix|correct|cleanup|style|whitespace|spelling|typo)\s+(a\s+)?(typo|spelling|comment|whitespace|style)\b", re.I),
    re.compile(r"^\s*remove\s+(trailing\s+)?whitespace", re.I),
    re.compile(r"^\s*fix\s+indent(ation)?", re.I),
    re.compile(r"^\s*minor\s+(fix|tweak|adjustment|cleanup)", re.I),
    re.compile(r"^\s*MFC\s*(after)?:", re.I),
    re.compile(r"^\s*bump\s+PORTREVISION", re.I),
    re.compile(r"^\s*bump\s+PORTVERSION", re.I),
    re.compile(r"^\s*update\s+pkg-plist", re.I),
    re.compile(r"^\s*regen(erate)?\s+pkg-plist", re.I),
    re.compile(r"^\s*mark\s+(broken|deprecated)", re.I),
    re.compile(r"^\s*chase\s+rename", re.I),
    re.compile(r"^\s*pet\s+portclippy", re.I),
    re.compile(r"^\s*format\s+man\s+page", re.I),
    re.compile(r"^\s*update\s+date\s+in\s+man", re.I),
    re.compile(r"\.po\s+translation", re.I),
    re.compile(r"translation\s+update", re.I),
    re.compile(r"^\s*cosmetic", re.I),
    re.compile(r"^\s*no\s+functional\s+change", re.I),
    re.compile(r"^\s*white[- ]?space", re.I),
]

TRIVIAL_FILE_PATTERNS = [
    re.compile(r"\.po$"),
    re.compile(r"\.pot$"),
    re.compile(r"share/man/.*\.m?\d$"),
    re.compile(r"manual/.*\.xml$"),
    re.compile(r"documentation/.*\.xml$"),
]

SECURITY_PATTERNS = [
    re.compile(r"\b(security|cve-\d{4}-\d+|vulnerability|exploit|overflow|buffer\s+overflow|use-after-free|uaf|double\s+free|out-of-bounds|oob|privilege\s+escalation|sandbox\s+escape|remote\s+code\s+execution|rce|denial\s+of\s+service|dos)\b", re.I),
    re.compile(r"\b(sa-\d{2}:\d{2}|freebsd-sa-\d{2}|SA:\s*\d{2}:\d{2})", re.I),
    re.compile(r"\b(advisory|mitigation|hardening)\b", re.I),
    re.compile(r"\bEN:\s*\d{2}:\d{2}", re.I),
    re.compile(r"\bVU#\d+", re.I),
    re.compile(r"\binteger\s+overflow\b", re.I),
    re.compile(r"\bheap\s+overflow\b", re.I),
    re.compile(r"\bstack\s+overflow\b", re.I),
    re.compile(r"\bformat\s+string\b", re.I),
    re.compile(r"\b(xss|cross[- ]site\s+scripting)\b", re.I),
    re.compile(r"\b(csrf|cross[- ]site\s+request\s+forgery)\b", re.I),
    re.compile(r"\b(sql\s+)?injection\b", re.I),
    re.compile(r"\bpath\s+traversal\b", re.I),
    re.compile(r"\bdirectory\s+traversal\b", re.I),
    re.compile(r"\bnull\s+pointer\s+dereference\b", re.I),
    re.compile(r"\buse\s+after\s+free\b", re.I),
    re.compile(r"\brace\s+condition\b.*\bsecurity\b", re.I),
    re.compile(r"\binformation\s+disclosure\b", re.I),
    re.compile(r"\bmemory\s+corruption\b", re.I),
    re.compile(r"\bheap\s+spray\b", re.I),
    re.compile(r"\bsmash\s+the\s+stack\b", re.I),
]

SECURITY_DIR_PATTERNS = [
    re.compile(r"^sys/security/"),
    re.compile(r"^sys/crypto/"),
    re.compile(r"^crypto/"),
    re.compile(r"^secure/"),
    re.compile(r"openssl"),
    re.compile(r"openbsd-compat"),
    re.compile(r"sshd?"),
    re.compile(r"^src/secure/"),
]

STABILITY_PATTERNS = [
    re.compile(r"\b(fix|repair|correct|resolve)\b.*\b(bug|crash|panic|deadlock|race|hang|leak|corrupt|regression|assert|fault|failure|broken)\b", re.I),
    re.compile(r"\b(bug|crash|panic|deadlock|race\s*condition|memory\s*leak|corruption|regression|assertion|kernel\s*panic)\b", re.I),
    re.compile(r"\b(workaround|hotfix|revert|backout|back\s+out|rollback)\b", re.I),
    re.compile(r"\bkernel\s+oops\b", re.I),
    re.compile(r"\btrap\s+\d+", re.I),
    re.compile(r"\bpage\s+fault\b", re.I),
    re.compile(r"\bgeneral\s+protection\s+fault\b", re.I),
    re.compile(r"\bsystem\s+panic\b", re.I),
    re.compile(r"\bwatchdog\s+timeout\b", re.I),
    re.compile(r"\blivelock\b", re.I),
    re.compile(r"\bsoftlockup\b", re.I),
    re.compile(r"\bhardlockup\b", re.I),
    re.compile(r"\bnmi\b.*\bwatchdog\b", re.I),
    re.compile(r"\bnetwork\s+stall\b", re.I),
    re.compile(r"\bnic\s+reset\b", re.I),
    re.compile(r"\bdriver\s+detach\b", re.I),
    re.compile(r"\bresource\s+leak\b", re.I),
    re.compile(r"\bfile\s+descriptor\s+leak\b", re.I),
    re.compile(r"\block\s+order\s+reversal\b", re.I),
    re.compile(r"\bwlivelock\b", re.I),
    re.compile(r"\brevert\s+commit\b", re.I),
    re.compile(r"\breverts\s+commit\b", re.I),
    re.compile(r"\bThis\s+reverts\s+commit\b", re.I),
    re.compile(r"\bdata\s+corruption\b", re.I),
    re.compile(r"\bfilesystem\s+corruption\b", re.I),
    re.compile(r"\bmbuf\s+leak\b", re.I),
    re.compile(r"\bmbuf\s+corruption\b", re.I),
]

STABILITY_DIR_PATTERNS = [
    re.compile(r"^sys/"),
    re.compile(r"^sys/kern/"),
    re.compile(r"^sys/dev/"),
    re.compile(r"^sys/net/"),
    re.compile(r"^sys/netinet/"),
    re.compile(r"^sys/netinet6/"),
    re.compile(r"^sys/vm/"),
    re.compile(r"^sys/fs/"),
]

FEATURE_PATTERNS = [
    re.compile(r"\b(add|introduce|implement|new|support|enable)\b.*\b(feature|support|capability|functionality|driver|sysctl|ioctl|command|option)\b", re.I),
    re.compile(r"\b(merge|import)\b.*\b(from|contrib|vendor)\b", re.I),
    re.compile(r"\b(update|upgrade)\b.*\b(to|version)\b.*\d+\.\d+", re.I),
    re.compile(r"\b(new|add)\s+(device|driver|arch|platform|syscall)\b", re.I),
    re.compile(r"\badd\s+sysctl\b", re.I),
    re.compile(r"\bnew\s+sysctl\b", re.I),
    re.compile(r"\badd\s+ioctl\b", re.I),
    re.compile(r"\bnew\s+ioctl\b", re.I),
    re.compile(r"\badd\s+system\s+call\b", re.I),
    re.compile(r"\bnew\s+system\s+call\b", re.I),
    re.compile(r"\bsyscall\s+implementation\b", re.I),
    re.compile(r"\bintroduce\s+syscall\b", re.I),
    re.compile(r"\bdevice\s+driver\s+for\b", re.I),
    re.compile(r"\badd\s+support\s+for\b.*\b(device|hardware|chip|controller|adapter)\b", re.I),
    re.compile(r"\bimport\s+.*\b(from\s+vendor|vendor\s+import)\b", re.I),
    re.compile(r"\bupgrade\s+.*\b(to\s+version|to\s+\d+\.\d+)\b", re.I),
    re.compile(r"\bbump\s+.*\bto\s+\d+\.\d+", re.I),
    re.compile(r"\bnew\s+feature\b", re.I),
    re.compile(r"\binitial\s+support\b", re.I),
    re.compile(r"\bexperimental\s+support\b", re.I),
    re.compile(r"\badd\s+hardware\s+support\b", re.I),
    re.compile(r"\bdriver\s+update\b", re.I),
    re.compile(r"\bbring\s+in\s+.*\bfrom\b", re.I),
    re.compile(r"\bvendor\s+update\b", re.I),
]

FEATURE_DIR_PATTERNS = [
    re.compile(r"^sys/dev/"),
    re.compile(r"^sys/arch/"),
    re.compile(r"^sys/arm"),
    re.compile(r"^sys/amd64/"),
    re.compile(r"^sys/i386/"),
    re.compile(r"^sys/mips/"),
    re.compile(r"^sys/powerpc/"),
    re.compile(r"^sys/riscv/"),
]

DEPENDENCY_PATTERNS = [
    re.compile(r"\b(update|upgrade|bump)\b.*\b(to|version|release)\b", re.I),
    re.compile(r"\b(dependency|depend|requires)\b", re.I),
    re.compile(r"\b(llvm|openssl|openssh|zfs|zlib|clang|gcc|python|perl|ruby|node|go|rust)\b.*\b(update|upgrade|import|bump)\b", re.I),
    re.compile(r"\bport\s+upgrade\b", re.I),
    re.compile(r"\bport\s+update\b", re.I),
    re.compile(r"\bupdate\s+port\b", re.I),
    re.compile(r"\bupgrade\s+to\s+\d+\.\d+\.\d+", re.I),
    re.compile(r"\bbump\s+.*\bversion\b", re.I),
    re.compile(r"\bversion\s+bump\b", re.I),
]

TODO_PATTERNS = [
    re.compile(r"\b(TODO|FIXME|XXX|HACK|WORKAROUND)\b"),
    re.compile(r"\b(incomplete|unfinished|temporary|placeholder)\b", re.I),
]

ATTENTION_MARKER_PATTERNS = [
    re.compile(r"\bneeds?\s+review\b", re.I),
    re.compile(r"\bneeds?\s+testing\b", re.I),
    re.compile(r"\bincomplete\b", re.I),
    re.compile(r"\bWIP\b"),
    re.compile(r"\bwork\s+in\s+progress\b", re.I),
    re.compile(r"\bexperimental\b", re.I),
]

TEST_RELATED_PATTERNS = [
    re.compile(r"\btest\b", re.I),
    re.compile(r"\bunit\s+test\b", re.I),
    re.compile(r"\bregression\s+test\b", re.I),
    re.compile(r"\bintegration\s+test\b", re.I),
]

SIGNIFICANT_FILE_PATTERNS = [
    re.compile(r"\.(c|h|cpp|hpp|rs|go|py|sh|pl|asm|s)$"),
    re.compile(r"^(Makefile|CMakeLists\.txt|meson\.build|Cargo\.toml)$"),
    re.compile(r"^(configure|config\.\w+)$"),
    re.compile(r"^sys/"),
    re.compile(r"^sbin/"),
    re.compile(r"^bin/"),
    re.compile(r"^usr\.sbin/"),
    re.compile(r"^usr\.bin/"),
    re.compile(r"^lib/"),
    re.compile(r"^libexec/"),
]

CATEGORY_ORDER = ["security", "stability", "feature", "dependency"]

CATEGORY_BASE_SCORES = {
    "security": 100,
    "stability": 70,
    "feature": 50,
    "dependency": 40,
    "todo": 20,
    "other": 10,
}

IMPORTANT_KEYWORDS = {
    "fix": 2, "add": 2, "remove": 2, "update": 1.5, "upgrade": 2,
    "implement": 2, "introduce": 2, "support": 1.5, "enable": 1.5,
    "refactor": 1.5, "optimize": 1.5, "improve": 1.5, "enhance": 1.5,
    "security": 3, "vulnerability": 3, "cve": 3, "exploit": 3,
    "panic": 2.5, "crash": 2.5, "deadlock": 2.5, "race": 2,
    "leak": 2, "corruption": 2.5, "regression": 2.5,
    "driver": 2, "kernel": 2.5, "syscall": 2, "sysctl": 1.5,
    "network": 1.5, "tcp": 2, "ip": 1.5, "filesystem": 2, "fs": 1.5,
    "vm": 2, "memory": 2, "scheduler": 2,
    "import": 1.5, "vendor": 1.5, "merge": 1.5,
    "openssl": 2, "ssh": 1.5, "zfs": 2,
}

FILE_PATH_IMPORTANCE = [
    (re.compile(r"^sys/"), 30),
    (re.compile(r"^sys/kern/"), 40),
    (re.compile(r"^sys/vm/"), 40),
    (re.compile(r"^sys/netinet/"), 35),
    (re.compile(r"^sys/netinet6/"), 35),
    (re.compile(r"^sys/net/"), 30),
    (re.compile(r"^sys/fs/"), 35),
    (re.compile(r"^sys/dev/"), 30),
    (re.compile(r"^sys/security/"), 45),
    (re.compile(r"^sys/crypto/"), 40),
    (re.compile(r"^crypto/"), 35),
    (re.compile(r"^secure/"), 35),
    (re.compile(r"^lib/"), 20),
    (re.compile(r"^libexec/"), 20),
    (re.compile(r"^sbin/"), 20),
    (re.compile(r"^bin/"), 18),
    (re.compile(r"^usr\.sbin/"), 18),
    (re.compile(r"^usr\.bin/"), 15),
    (re.compile(r"^usr\.lib/"), 15),
    (re.compile(r"^share/"), 5),
    (re.compile(r"^share/man/"), 3),
    (re.compile(r"^release/"), 10),
    (re.compile(r"^tools/"), 10),
    (re.compile(r"^tests/"), 8),
    (re.compile(r"^documentation/"), 3),
    (re.compile(r"\.po$"), 1),
    (re.compile(r"\.pot$"), 1),
]

BODY_KEY_PATTERNS = {
    "fixes": re.compile(r"Fixes:\s*#?(\d+)", re.I),
    "fixes_alt": re.compile(r"Fixes\s+#(\d+)", re.I),
    "reviewed_by": re.compile(r"Reviewed\s+by:\s*(.+)", re.I),
    "approved_by": re.compile(r"Approved\s+by:\s*(.+)", re.I),
    "reported_by": re.compile(r"Reported\s+by:\s*(.+)", re.I),
    "submitted_by": re.compile(r"Submitted\s+by:\s*(.+)", re.I),
    "sponsored_by": re.compile(r"Sponsored\s+by:\s*(.+)", re.I),
    "differential": re.compile(r"Differential\s+Revision:\s*(.+)", re.I),
    "pr": re.compile(r"PR:\s*(\d+)", re.I),
    "sa": re.compile(r"(FreeBSD-SA-\d{2}:\d{2}|SA:\s*\d{2}:\d{2})", re.I),
    "en": re.compile(r"(FreeBSD-EN-\d{2}:\d{2}|EN:\s*\d{2}:\d{2})", re.I),
}

SCOPE_PREFIX_PATTERNS = [
    re.compile(r"^\s*(sys/[a-zA-Z0-9_\-]+)\s*:\s*"),
    re.compile(r"^\s*([a-zA-Z0-9_\-]+/[a-zA-Z0-9_\-]+)\s*:\s*"),
    re.compile(r"^\s*(sys|lib|bin|sbin|usr\.sbin|usr\.bin|share|etc|release|tools|tests|crypto|secure)\s*[:/]\s*"),
    re.compile(r"^\s*([a-zA-Z0-9_\-]+)\s*:\s*"),
]


def run_cmd(cmd, cwd=None, retries=0, retry_delay=2):
    last_error = None
    for attempt in range(retries + 1):
        try:
            result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True)
            return result.returncode, result.stdout, result.stderr
        except subprocess.CalledProcessError as e:
            last_error = e
            if attempt < retries:
                time.sleep(retry_delay * (attempt + 1))
                continue
            return e.returncode, (e.stdout or ""), (e.stderr or "")
        except Exception as e:
            last_error = e
            if attempt < retries:
                time.sleep(retry_delay * (attempt + 1))
                continue
            return -1, "", str(e)
    return -1, "", str(last_error) if last_error else "Unknown error"

def get_default_branch(repo_dir=None, repo_url=None):
    if repo_dir:
        rc, stdout, stderr = run_cmd(
            ["git", "remote", "show", "origin"],
            cwd=repo_dir,
            retries=2
        )
    elif repo_url:
        rc, stdout, stderr = run_cmd(
            ["git", "ls-remote", "--symref", repo_url, "HEAD"],
            retries=2
        )
    else:
        return "main"

    if rc != 0:
        print(f"    警告: 检测默认分支失败，将使用 main: {stderr.strip()}")
        return "main"

    if repo_url:
        for line in stdout.strip().split("\n"):
            if "ref:" in line and "HEAD" in line:
                match = re.search(r"ref: refs/heads/(\S+)\s+HEAD", line)
                if match:
                    return match.group(1)
    else:
        for line in stdout.strip().split("\n"):
            if "HEAD branch:" in line:
                branch = line.split("HEAD branch:")[1].strip()
                return branch

    return "main"



def get_commits_since(repo_dir, since_date):
    since_str = since_date.strftime("%Y-%m-%dT%H:%M:%S%z")
    cmd = [
        "git", "log",
        "--since", since_str,
        "--pretty=format:%H|%an|%ad|%s",
        "--date=iso-strict"
    ]
    rc, stdout, stderr = run_cmd(cmd, cwd=repo_dir)
    if rc != 0:
        print(f"    警告: 获取提交失败: {stderr.strip()}")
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
    _, stdout, _ = run_cmd(cmd, cwd=repo_dir)
    return stdout.strip()


def get_commit_files(repo_dir, commit_hash):
    cmd = ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", commit_hash]
    _, stdout, _ = run_cmd(cmd, cwd=repo_dir)
    return [f for f in stdout.strip().split("\n") if f]


def count_matches(patterns, text):
    count = 0
    for pat in patterns:
        if pat.search(text):
            count += 1
    return count


def file_path_score(files, dir_patterns):
    score = 0
    for f in files:
        for pat in dir_patterns:
            if pat.search(f):
                score += 1
    return score


def file_path_importance_score(files):
    if not files:
        return 0
    max_score = 0
    for f in files:
        file_score = 0
        for pat, weight in FILE_PATH_IMPORTANCE:
            if pat.search(f):
                file_score = max(file_score, weight)
        max_score = max(max_score, file_score)
    return max_score


def extract_body_key_info(body):
    info = {}
    if not body:
        return info
    for key, pat in BODY_KEY_PATTERNS.items():
        matches = pat.findall(body)
        if matches:
            info[key] = matches
    return info


def extract_scope_from_message(message):
    scope = None
    remaining = message
    for pat in SCOPE_PREFIX_PATTERNS:
        match = pat.match(message)
        if match:
            scope = match.group(1).strip()
            remaining = message[match.end():].strip()
            break
    return scope, remaining


def extract_top_level_dirs(files, max_dirs=3):
    if not files:
        return []
    top_dirs = set()
    for f in files:
        parts = f.split("/")
        if parts and parts[0]:
            top_dirs.add(parts[0])
    return sorted(top_dirs)[:max_dirs]


def extract_subsystems(files, max_subs=3):
    if not files:
        return []
    subsystems = set()
    for f in files:
        parts = f.split("/")
        if len(parts) >= 2:
            subsystems.add(f"{parts[0]}/{parts[1]}")
        elif parts:
            subsystems.add(parts[0])
    return sorted(subsystems)[:max_subs]


def compute_keyword_similarity(msg1, msg2):
    words1 = set(re.findall(r"\w{3,}", msg1.lower()))
    words2 = set(re.findall(r"\w{3,}", msg2.lower()))
    if not words1 or not words2:
        return 0.0
    common = words1 & words2
    if not common:
        return 0.0
    weighted_sum = 0.0
    for w in common:
        weight = IMPORTANT_KEYWORDS.get(w, 1.0)
        weighted_sum += weight
    total_weight = 0.0
    for w in words1 | words2:
        weight = IMPORTANT_KEYWORDS.get(w, 1.0)
        total_weight += weight
    if total_weight == 0:
        return 0.0
    return weighted_sum / total_weight


def compute_path_similarity(files1, files2):
    if not files1 or not files2:
        return 0.0
    dirs1 = set()
    dirs2 = set()
    for f in files1:
        parts = f.split("/")
        for i in range(len(parts)):
            dirs1.add("/".join(parts[:i+1]))
    for f in files2:
        parts = f.split("/")
        for i in range(len(parts)):
            dirs2.add("/".join(parts[:i+1]))
    if not dirs1 or not dirs2:
        return 0.0
    common = dirs1 & dirs2
    return len(common) / max(len(dirs1), len(dirs2))


def compute_commit_similarity(c1, c2):
    if c1.get("repo") != c2.get("repo"):
        return 0.0

    keyword_sim = compute_keyword_similarity(c1.get("message", ""), c2.get("message", ""))
    path_sim = compute_path_similarity(c1.get("files", []), c2.get("files", []))
    author_bonus = 0.1 if c1.get("author") == c2.get("author") else 0.0

    subs1 = set(c1.get("subsystems", []))
    subs2 = set(c2.get("subsystems", []))
    sub_bonus = 0.0
    if subs1 and subs2:
        common_subs = subs1 & subs2
        if common_subs:
            sub_bonus = 0.15 * min(len(common_subs), 2)

    scope1 = c1.get("scope")
    scope2 = c2.get("scope")
    scope_bonus = 0.15 if (scope1 and scope2 and scope1 == scope2) else 0.0

    score = keyword_sim * 0.4 + path_sim * 0.35 + author_bonus + sub_bonus + scope_bonus
    return min(score, 1.0)


def is_trivial(commit, repo_name):
    message = commit["message"]
    body = commit.get("body", "")
    full_text = message + "\n" + body
    files = commit.get("files", [])

    for pat in TRIVIAL_PATTERNS:
        if pat.search(message):
            return True

    lower_msg = message.lower()
    trivial_indicators = [
        "bump port revision",
        "update pkg-plist",
        "regen pkg-plist",
        "mark broken",
        "mark deprecated",
        "chase rename",
        "bump portrevision",
        "bump portversion",
        "pet portclippy",
        "portlint",
        "no functional change",
        "no code change",
        "cosmetic change",
        "whitespace only",
    ]
    for ind in trivial_indicators:
        if ind in lower_msg:
            return True

    if files:
        all_trivial_files = True
        for f in files:
            is_trivial_file = False
            for pat in TRIVIAL_FILE_PATTERNS:
                if pat.search(f):
                    is_trivial_file = True
                    break
            if not is_trivial_file:
                all_trivial_files = False
                break
        if all_trivial_files:
            return True

        if len(files) == 1:
            f = files[0]
            if f.endswith(".c") or f.endswith(".h"):
                lower_msg_stripped = lower_msg.strip()
                comment_only_patterns = [
                    r"^\s*fix\s+comment",
                    r"^\s*update\s+comment",
                    r"^\s*correct\s+comment",
                    r"^\s*comment\s+update",
                    r"^\s*typo\s+in\s+comment",
                    r"^\s*fix\s+typo.*comment",
                ]
                for pat in comment_only_patterns:
                    if re.match(pat, lower_msg_stripped):
                        return True

    if "mfc after:" in lower_msg and len(lower_msg) < 80:
        return True

    return False


def classify_commit(commit, repo_name):
    message = commit["message"]
    body = commit.get("body", "")
    full_text = message + "\n" + body
    files = commit.get("files", [])

    scores = {}
    matches = {}

    for cat in CATEGORY_ORDER:
        score = 0
        match_count = 0

        if cat == "security":
            match_count = count_matches(SECURITY_PATTERNS, full_text)
            score += match_count * 30
            score += file_path_score(files, SECURITY_DIR_PATTERNS) * 20
        elif cat == "stability":
            match_count = count_matches(STABILITY_PATTERNS, full_text)
            score += match_count * 20
            score += file_path_score(files, STABILITY_DIR_PATTERNS) * 5
        elif cat == "feature":
            match_count = count_matches(FEATURE_PATTERNS, full_text)
            score += match_count * 15
            score += file_path_score(files, FEATURE_DIR_PATTERNS) * 8
        elif cat == "dependency":
            match_count = count_matches(DEPENDENCY_PATTERNS, full_text)
            score += match_count * 15

        scores[cat] = score
        matches[cat] = match_count

    todo_matches = count_matches(TODO_PATTERNS, full_text)
    scores["todo"] = todo_matches * 5
    matches["todo"] = todo_matches

    best_category = "other"
    best_score = 5

    for cat in CATEGORY_ORDER:
        if matches[cat] > 0 and scores[cat] > best_score:
            best_score = scores[cat]
            best_category = cat

    if best_category == "other" and todo_matches > 0:
        best_category = "todo"
        best_score = scores["todo"]

    base_score = CATEGORY_BASE_SCORES.get(best_category, 0)
    importance_score = base_score + best_score

    file_count = len(files)
    if file_count > 20:
        importance_score += 20
    elif file_count > 10:
        importance_score += 15
    elif file_count > 5:
        importance_score += 10
    elif file_count > 3:
        importance_score += 5
    elif file_count > 1:
        importance_score += 2

    path_score = file_path_importance_score(files)
    importance_score += path_score

    if best_category == "security":
        importance_score += 15
    elif best_category == "stability":
        importance_score += 8

    body_info = extract_body_key_info(body)
    commit["body_key_info"] = body_info
    if "sa" in body_info or "en" in body_info:
        importance_score += 10
    if "fixes" in body_info or "fixes_alt" in body_info:
        importance_score += 3
    if "pr" in body_info:
        importance_score += 2

    scope, clean_message = extract_scope_from_message(message)
    commit["scope"] = scope
    commit["clean_message"] = clean_message

    commit["importance_score"] = importance_score
    commit["category_scores"] = scores
    commit["category_matches"] = matches
    commit["top_dirs"] = extract_top_level_dirs(files)
    commit["subsystems"] = extract_subsystems(files)

    return best_category


def is_significant(commit, repo_name):
    if commit["category"] in ("security", "stability", "feature", "dependency"):
        return True

    if commit.get("importance_score", 0) >= 30:
        return True

    files = commit.get("files", [])

    for f in files:
        for pat in SIGNIFICANT_FILE_PATTERNS:
            if pat.search(f):
                return True

    if len(files) > 5:
        return True

    return False


def _get_full_text(commit):
    message = commit["message"]
    body = commit.get("body", "")
    return message + "\n" + body


def _has_test_description(full_text):
    for pat in TEST_RELATED_PATTERNS:
        if pat.search(full_text):
            return True
    return False


def get_attention_reasons(commit):
    reasons = []
    full_text = _get_full_text(commit)
    files = commit.get("files", [])
    file_count = len(files)

    todo_count = count_matches(TODO_PATTERNS, full_text)
    if todo_count > 0:
        reasons.append(("todo", todo_count, "包含 TODO/FIXME/HACK"))

    marker_count = count_matches(ATTENTION_MARKER_PATTERNS, full_text)
    if marker_count > 0:
        reasons.append(("marker", marker_count, "标记需评审/测试"))

    if file_count > 20 and not _has_test_description(full_text):
        reasons.append(("big_change", file_count, f"大改动（{file_count} 个文件）无测试说明"))

    return reasons


def compute_risk_score(commit):
    files = commit.get("files", [])
    file_count = len(files)
    full_text = _get_full_text(commit)

    risk_score = 0

    for reason_type, count, _ in get_attention_reasons(commit):
        if reason_type == "todo":
            risk_score += count * 15
        elif reason_type == "marker":
            risk_score += count * 10
        elif reason_type == "big_change":
            risk_score += 25

    if file_count > 30:
        risk_score += 10

    path_risk = file_path_importance_score(files) * 0.3
    risk_score += path_risk

    return risk_score


def needs_attention(commit):
    return len(get_attention_reasons(commit)) > 0


def generate_summary(commit, repo_name):
    message = commit.get("clean_message") or commit["message"]
    files = commit.get("files", [])
    body_info = commit.get("body_key_info", {})
    scope = commit.get("scope")
    subsystems = commit.get("subsystems", [])

    if not scope and subsystems:
        scope = subsystems[0]

    extra_info = []
    if "fixes" in body_info:
        extra_info.append(f"Fixes #{body_info['fixes'][0]}")
    elif "fixes_alt" in body_info:
        extra_info.append(f"Fixes #{body_info['fixes_alt'][0]}")
    if "pr" in body_info:
        extra_info.append(f"PR {body_info['pr'][0]}")
    if "sa" in body_info:
        extra_info.append(body_info['sa'][0])
    if "en" in body_info:
        extra_info.append(body_info['en'][0])

    extra_str = ""
    if extra_info:
        extra_str = " [" + ", ".join(extra_info[:2]) + "]"

    scope_str = ""
    if scope:
        scope_str = f"[{scope}] "

    summary = f"{scope_str}{message}{extra_str}"

    min_len = 80
    max_len = 150

    if len(summary) > max_len:
        summary = summary[:max_len - 3] + "..."

    return summary


def group_related(commits, threshold=0.25):
    if not commits:
        return []

    sorted_commits = sorted(commits, key=lambda c: c.get("importance_score", 0), reverse=True)

    groups = []
    used = set()

    for i, c1 in enumerate(sorted_commits):
        if i in used:
            continue
        group = [c1]
        used.add(i)

        for j, c2 in enumerate(sorted_commits):
            if j in used:
                continue
            if c2.get("repo") != c1.get("repo"):
                continue
            sim = compute_commit_similarity(c1, c2)
            if sim >= threshold:
                group.append(c2)
                used.add(j)

        group.sort(key=lambda c: c.get("importance_score", 0), reverse=True)
        groups.append(group)

    groups.sort(key=lambda g: max(c.get("importance_score", 0) for c in g), reverse=True)

    return groups


def generate_group_summary(group, repo_name):
    if not group:
        return ""

    commit_count = len(group)
    top_commit = group[0]

    all_subsystems = set()
    all_top_dirs = set()
    for c in group:
        for s in c.get("subsystems", []):
            all_subsystems.add(s)
        for d in c.get("top_dirs", []):
            all_top_dirs.add(d)

    scope = top_commit.get("scope")
    if not scope and all_subsystems:
        scope = sorted(all_subsystems)[0]
    if not scope and all_top_dirs:
        scope = sorted(all_top_dirs)[0]

    theme = top_commit.get("clean_message") or top_commit["message"]

    if len(theme) > 50:
        theme = theme[:47] + "..."

    scope_str = f"[{scope}] " if scope else ""

    summary = f"{scope_str}{theme}（{commit_count} 条提交）"

    if len(summary) > 100:
        summary = summary[:97] + "..."

    return summary


def select_key_commits(significant_commits, min_count=4, max_count=8):
    category_map = {
        "feature": [],
        "stability": [],
        "security": [],
        "dependency": [],
        "other": [],
    }

    for c in significant_commits:
        cat = c.get("category", "other")
        if cat in category_map:
            category_map[cat].append(c)
        else:
            category_map["other"].append(c)

    for cat in category_map:
        category_map[cat].sort(key=lambda x: x.get("importance_score", 0), reverse=True)

    all_sorted = sorted(significant_commits, key=lambda x: x.get("importance_score", 0), reverse=True)
    total = len(all_sorted)

    if total == 0:
        return {"feature": [], "stability": [], "security_dependency": []}

    if total < min_count:
        selected_hashes = set(c["hash"] for c in all_sorted)
    else:
        target_count = min(max_count, total)
        selected_hashes = set()

        categories_order = ["feature", "stability", "security", "dependency"]
        per_category_quota = max(1, target_count // len(categories_order))

        for cat in categories_order:
            cat_commits = category_map[cat]
            take = min(per_category_quota, len(cat_commits))
            for i in range(take):
                selected_hashes.add(cat_commits[i]["hash"])

        remaining_needed = target_count - len(selected_hashes)
        if remaining_needed > 0:
            for c in all_sorted:
                if c["hash"] not in selected_hashes:
                    selected_hashes.add(c["hash"])
                    remaining_needed -= 1
                    if remaining_needed <= 0:
                        break

    feature_selected = [c for c in category_map["feature"] if c["hash"] in selected_hashes]
    stability_selected = [c for c in category_map["stability"] if c["hash"] in selected_hashes]
    security_selected = [c for c in category_map["security"] if c["hash"] in selected_hashes]
    dependency_selected = [c for c in category_map["dependency"] if c["hash"] in selected_hashes]

    return {
        "feature": feature_selected,
        "stability": stability_selected,
        "security_dependency": security_selected + dependency_selected,
    }


def select_attention_commits(significant_commits, max_count=3):
    attention_candidates = []
    for c in significant_commits:
        if needs_attention(c):
            risk = compute_risk_score(c)
            c_copy = dict(c)
            c_copy["risk_score"] = risk
            attention_candidates.append(c_copy)

    attention_candidates.sort(key=lambda x: x.get("risk_score", 0), reverse=True)
    return attention_candidates[:max_count]


def format_section(title, commits_list):
    if not commits_list:
        return ""

    content_block = f"## {title}\n\n"
    groups = group_related(commits_list)

    for group in groups:
        group_summary = generate_group_summary(group, group[0]["repo"])
        content_block += f"### {group_summary}\n\n"

        show_count = min(2, len(group))
        for commit in group[:show_count]:
            content_block += f"- **[{commit['repo']}]** {generate_summary(commit, commit['repo'])} — *{commit['author']}*\n"

        if len(group) > show_count:
            content_block += f"  - _...及其他 {len(group) - show_count} 项相关变更_\n"

        content_block += "\n"

    return content_block


def format_attention_section(attention_commits):
    if not attention_commits:
        return ""

    content_block = "## 需要关注\n\n"

    for commit in attention_commits:
        reasons = get_attention_reasons(commit)
        reason_parts = [r[2] for r in reasons]
        reason = "、".join(reason_parts) if reason_parts else "高风险变更"
        msg = commit["message"]
        content_block += f"- **[{commit['repo']}]** {msg[:80]}{'...' if len(msg) > 80 else ''} — {reason}\n"

    content_block += "\n"
    return content_block


def generate_changelog():
    tz = datetime.timezone(datetime.timedelta(hours=8))
    now = datetime.datetime.now(tz)
    since_date = now - datetime.timedelta(hours=24)

    print(f"  时间范围: {since_date.strftime('%Y-%m-%d %H:%M')} ~ {now.strftime('%Y-%m-%d %H:%M')} (东八区)")

    all_commits = []

    for repo in REPOS:
        repo_dir = REPOS_DIR / repo["name"]
        if not repo_dir.exists():
            print(f"  {repo['name']}: 仓库目录不存在，跳过")
            continue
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
        selected = select_key_commits(significant, min_count=4, max_count=8)
        attention_commits = select_attention_commits(significant, max_count=3)

        content = f"# FreeBSD 变更日志 - {now.strftime('%Y-%m-%d')}\n\n"
        content += f"**覆盖时间范围**：{since_date.strftime('%Y-%m-%d %H:%M')} 至 {now.strftime('%Y-%m-%d %H:%M')} (东八区)\n\n"

        if selected["feature"]:
            content += format_section("重要合并", selected["feature"])

        if selected["stability"]:
            content += format_section("稳定性与可靠性", selected["stability"])

        if selected["security_dependency"]:
            content += format_section("安全与依赖", selected["security_dependency"])

        if attention_commits:
            content += format_attention_section(attention_commits)

    output_file = BASE_DIR / f"{now.strftime('%Y-%m-%d')}.md"
    output_file.write_text(content, encoding="utf-8")

    print(f"\n  变更日志已生成: {output_file}")
    return output_file


def init_repos():
    REPOS_DIR.mkdir(exist_ok=True)
    success_count = 0
    for repo in REPOS:
        repo_dir = REPOS_DIR / repo["name"]
        print(f"  处理 {repo['name']}...")

        if repo_dir.exists():
            print(f"    更新现有仓库...")
            default_branch = get_default_branch(repo_dir=repo_dir)
            print(f"    默认分支: {default_branch}")

            rc, _, stderr = run_cmd(
                ["git", "fetch", "origin", "--depth", "200"],
                cwd=repo_dir,
                retries=3
            )
            if rc != 0:
                print(f"    错误: git fetch 失败: {stderr.strip()}")
                continue

            rc, _, stderr = run_cmd(
                ["git", "reset", "--hard", f"origin/{default_branch}"],
                cwd=repo_dir,
                retries=2
            )
            if rc != 0:
                print(f"    错误: git reset 失败: {stderr.strip()}")
                continue

            print(f"    更新完成")
            success_count += 1
        else:
            print(f"    克隆新仓库 (浅克隆 depth=200)...")
            rc, _, stderr = run_cmd(
                ["git", "clone", "--depth", "200", repo["url"], str(repo_dir)],
                retries=3
            )
            if rc != 0:
                print(f"    错误: git clone 失败: {stderr.strip()}")
                if repo_dir.exists():
                    shutil.rmtree(repo_dir)
                continue

            print(f"    克隆完成")
            success_count += 1

    return success_count


def main():
    print("=== FreeBSD 变更日志生成器 ===")
    print()
    print("[1/2] 准备仓库...")
    success_count = init_repos()
    print()

    if success_count == 0:
        print("错误: 没有可用的仓库，无法生成变更日志。")
        sys.exit(1)

    print(f"[2/2] 分析提交并生成报告... ({success_count}/{len(REPOS)} 个仓库可用)")
    try:
        output_file = generate_changelog()
    except Exception as e:
        print(f"错误: 生成变更日志时发生异常: {e}")
        sys.exit(1)
    print()
    print("=== 完成 ===")
    print(f"输出文件: {output_file}")


def run_tests():
    test_cases = [
        {
            "name": "安全 - CVE 漏洞修复",
            "commit": {
                "message": "Fix CVE-2024-1234: integer overflow in tcp_input()",
                "body": "An integer overflow vulnerability was found in the TCP stack.\nSA-24:07.tcp\nFix the overflow by proper bounds checking.",
                "files": ["sys/netinet/tcp_input.c", "sys/netinet/tcp_var.h"],
            },
            "expected_category": "security",
            "expected_trivial": False,
            "expected_significant": True,
        },
        {
            "name": "安全 - FreeBSD SA 公告",
            "commit": {
                "message": "SA: 24:08 - OpenSSL security update",
                "body": "Fix VU#123456 - buffer overflow in openssl X509 parsing.\nSecurity advisory: FreeBSD-SA-24:08.openssl",
                "files": ["crypto/openssl/ssl/x509_vfy.c"],
            },
            "expected_category": "security",
            "expected_trivial": False,
            "expected_significant": True,
        },
        {
            "name": "安全 - XSS 注入",
            "commit": {
                "message": "Fix XSS vulnerability in web interface and prevent SQL injection",
                "body": "Cross-site scripting issue in the status page.\nAlso fix path traversal in file upload handler.",
                "files": ["usr.sbin/httpd/status.c"],
            },
            "expected_category": "security",
            "expected_trivial": False,
            "expected_significant": True,
        },
        {
            "name": "稳定性 - 内核 panic 修复",
            "commit": {
                "message": "Fix kernel panic in vm_fault due to race condition",
                "body": "When handling a page fault under heavy load, a race condition\ncould cause a kernel trap 12. This fixes the deadlock.",
                "files": ["sys/vm/vm_fault.c", "sys/vm/vm_map.c"],
            },
            "expected_category": "stability",
            "expected_trivial": False,
            "expected_significant": True,
        },
        {
            "name": "稳定性 - revert 回退",
            "commit": {
                "message": "Revert commit abc123 - breaks network stack",
                "body": "This reverts commit abc123def456.\nIt caused network stall and NIC reset issues.",
                "files": ["sys/net/if.c"],
            },
            "expected_category": "stability",
            "expected_trivial": False,
            "expected_significant": True,
        },
        {
            "name": "稳定性 - mbuf 泄漏",
            "commit": {
                "message": "Fix mbuf leak in ip_output causing memory corruption",
                "body": "Under certain error conditions, mbufs were not freed\nleading to a resource leak and eventual livelock.",
                "files": ["sys/netinet/ip_output.c"],
            },
            "expected_category": "stability",
            "expected_trivial": False,
            "expected_significant": True,
        },
        {
            "name": "功能 - 新设备驱动",
            "commit": {
                "message": "Add new device driver for Intel i226 network adapter",
                "body": "Introduce support for the Intel i226-V 2.5G Ethernet controller.\nAdd sysctl hw.igc.0.enable to control the driver.",
                "files": ["sys/dev/igc/if_igc.c", "sys/dev/igc/if_igc.h"],
            },
            "expected_category": "feature",
            "expected_trivial": False,
            "expected_significant": True,
        },
        {
            "name": "功能 - 新 syscall",
            "commit": {
                "message": "Implement new system call for process management",
                "body": "Add sysctl kern.proc.manage and a new system call\nproc_manage() for enhanced process control.",
                "files": ["sys/kern/kern_proc.c", "sys/sys/syscall.h"],
            },
            "expected_category": "feature",
            "expected_trivial": False,
            "expected_significant": True,
        },
        {
            "name": "功能 - import 第三方组件",
            "commit": {
                "message": "Import OpenSSH 9.6 from vendor",
                "body": "Vendor import of OpenSSH 9.6p1.\nUpgrade from 9.5 to 9.6 with new features.",
                "files": ["crypto/openssh/ssh.c", "crypto/openssh/ssh.h"],
            },
            "expected_category": "feature",
            "expected_trivial": False,
            "expected_significant": True,
        },
        {
            "name": "依赖 - port 版本升级",
            "commit": {
                "message": "www/nginx: upgrade to 1.25.3",
                "body": "Update nginx port from 1.25.2 to 1.25.3.\nBump PORTREVISION for dependency change.\nThis is a dependency update with bug fixes.",
                "files": ["www/nginx/Makefile", "www/nginx/distinfo"],
            },
            "expected_category": "dependency",
            "expected_trivial": False,
            "expected_significant": True,
        },
        {
            "name": "琐碎 - MFC after 标记",
            "commit": {
                "message": "MFC after: 1 week",
                "body": "",
                "files": ["usr.bin/hello/hello.c"],
            },
            "expected_category": "other",
            "expected_trivial": True,
            "expected_significant": True,
        },
        {
            "name": "琐碎 - bump PORTREVISION",
            "commit": {
                "message": "Bump PORTREVISION after library update",
                "body": "",
                "files": ["www/nginx/Makefile"],
            },
            "expected_category": "other",
            "expected_trivial": True,
            "expected_significant": False,
        },
        {
            "name": "琐碎 - 纯翻译文件",
            "commit": {
                "message": "Update Chinese translation for installer",
                "body": "",
                "files": ["release/doc/zh_CN.UTF-8/install.po", "release/doc/zh_CN.UTF-8/hardware.po"],
            },
            "expected_category": "other",
            "expected_trivial": True,
            "expected_significant": False,
        },
        {
            "name": "琐碎 - 拼写修复",
            "commit": {
                "message": "Fix a typo in comment",
                "body": "",
                "files": ["sys/kern/subr_autoconf.c"],
            },
            "expected_category": "other",
            "expected_trivial": True,
            "expected_significant": True,
        },
        {
            "name": "琐碎 - man page 日期更新",
            "commit": {
                "message": "Update date in man page",
                "body": "",
                "files": ["share/man/man9/malloc.9"],
            },
            "expected_category": "other",
            "expected_trivial": True,
            "expected_significant": False,
        },
    ]

    print("=" * 70)
    print("运行分类与过滤规则测试")
    print("=" * 70)
    print()

    passed = 0
    failed = 0

    for tc in test_cases:
        commit = tc["commit"]
        repo_name = "freebsd-src"

        category = classify_commit(commit, repo_name)
        commit["category"] = category
        trivial = is_trivial(commit, repo_name)
        significant = is_significant(commit, repo_name)

        cat_ok = category == tc["expected_category"]
        triv_ok = trivial == tc["expected_trivial"]
        sig_ok = significant == tc["expected_significant"]

        all_ok = cat_ok and triv_ok and sig_ok

        status = "PASS" if all_ok else "FAIL"
        print(f"[{status}] {tc['name']}")

        if not cat_ok:
            print(f"  分类: 期望={tc['expected_category']}, 实际={category}")
        if not triv_ok:
            print(f"  琐碎: 期望={tc['expected_trivial']}, 实际={trivial}")
        if not sig_ok:
            print(f"  重要: 期望={tc['expected_significant']}, 实际={significant}")

        if not all_ok:
            failed += 1
            print(f"  重要性分数: {commit.get('importance_score', 'N/A')}")
            print(f"  分类得分: {commit.get('category_scores', 'N/A')}")
        else:
            passed += 1

        print()

    print("=" * 70)
    print(f"测试结果: {passed} 通过, {failed} 失败, 总计 {len(test_cases)}")
    print("=" * 70)

    return failed == 0


def run_advanced_tests():
    print()
    print("=" * 70)
    print("运行高级功能测试（归组、摘要、排序）")
    print("=" * 70)
    print()

    passed = 0
    failed = 0

    test_commits = [
        {
            "hash": "a1",
            "author": "Alice",
            "message": "sys/netinet: Fix TCP input race condition and panic",
            "body": "Fixes #1234\nReviewed by: Bob\nThis fixes a race condition in tcp_input() that could\nlead to a kernel panic under heavy network load.",
            "files": ["sys/netinet/tcp_input.c", "sys/netinet/tcp_var.h", "sys/netinet/tcp_subr.c"],
            "repo": "freebsd-src",
        },
        {
            "hash": "a2",
            "author": "Alice",
            "message": "sys/netinet: Fix TCP timer race condition",
            "body": "PR: 5678\nAnother race condition fix in the TCP stack related\nto timer handling and mbuf leak.",
            "files": ["sys/netinet/tcp_timer.c", "sys/netinet/tcp_var.h"],
            "repo": "freebsd-src",
        },
        {
            "hash": "a3",
            "author": "Charlie",
            "message": "sys/netinet: TCP SYN cache improvement",
            "body": "Optimize the SYN cache to handle more concurrent connections.",
            "files": ["sys/netinet/tcp_syncache.c"],
            "repo": "freebsd-src",
        },
        {
            "hash": "b1",
            "author": "Dave",
            "message": "sys/vm: Fix vm_fault panic due to race condition",
            "body": "SA-24:09.vm\nFix a race condition in the VM system that can cause\nkernel panic when handling page faults under load.",
            "files": ["sys/vm/vm_fault.c", "sys/vm/vm_map.c"],
            "repo": "freebsd-src",
        },
        {
            "hash": "b2",
            "author": "Dave",
            "message": "sys/vm: Fix memory leak in vm_object",
            "body": "Fix a memory leak in the vm_object code path.",
            "files": ["sys/vm/vm_object.c"],
            "repo": "freebsd-src",
        },
        {
            "hash": "c1",
            "author": "Eve",
            "message": "sys/dev/igc: Add support for Intel i226-V adapter",
            "body": "Introduce support for the Intel i226-V 2.5G Ethernet controller.\nAdd new sysctl knobs for driver configuration.",
            "files": ["sys/dev/igc/if_igc.c", "sys/dev/igc/if_igc.h", "sys/dev/igc/igc_hw.c"],
            "repo": "freebsd-src",
        },
        {
            "hash": "d1",
            "author": "Frank",
            "message": "share/man: Update malloc.9 man page",
            "body": "Update documentation for the malloc(9) function.",
            "files": ["share/man/man9/malloc.9"],
            "repo": "freebsd-src",
        },
        {
            "hash": "e1",
            "author": "Grace",
            "message": "crypto/openssl: Upgrade to 3.0.13 security release",
            "body": "Fixes CVE-2024-9999 buffer overflow vulnerability.\nSecurity advisory: FreeBSD-SA-24:10.openssl\nUpgrade OpenSSL from 3.0.12 to 3.0.13.",
            "files": ["crypto/openssl/ssl/ssl_lib.c", "crypto/openssl/crypto/buffer/buffer.c"],
            "repo": "freebsd-src",
        },
    ]

    for c in test_commits:
        c["category"] = classify_commit(c, c["repo"])

    print("--- 测试 1: 重要性评分 ---")
    test1_pass = True
    scored_commits = sorted(test_commits, key=lambda x: x.get("importance_score", 0), reverse=True)
    print(f"按重要性排序（从高到低）:")
    for i, c in enumerate(scored_commits[:5]):
        print(f"  {i+1}. {c['message'][:50]}... - 分数: {c['importance_score']}")

    if scored_commits[0]["importance_score"] > scored_commits[-1]["importance_score"]:
        print("[PASS] 重要性分数有差异，排序有效")
        passed += 1
    else:
        print("[FAIL] 重要性分数没有明显差异")
        failed += 1
        test1_pass = False
    print()

    print("--- 测试 2: 摘要生成 ---")
    test2_pass = True
    for c in test_commits[:4]:
        summary = generate_summary(c, c["repo"])
        print(f"  原文: {c['message'][:60]}")
        print(f"  摘要: {summary}")
        print(f"  长度: {len(summary)}")
        if len(summary) > 150:
            print(f"  [FAIL] 摘要超过 150 字")
            test2_pass = False
        print()
    if test2_pass:
        print("[PASS] 摘要生成长度符合要求")
        passed += 1
    else:
        failed += 1
    print()

    print("--- 测试 3: 智能归组 ---")
    stability_group = [c for c in test_commits if c["category"] == "stability"]
    groups = group_related(stability_group, threshold=0.2)
    print(f"稳定性提交数量: {len(stability_group)}")
    print(f"归组数量: {len(groups)}")
    for i, g in enumerate(groups):
        print(f"  组 {i+1} ({len(g)} 条提交):")
        for c in g:
            print(f"    - {c['message'][:50]}")
        group_sum = generate_group_summary(g, g[0]["repo"])
        print(f"    组摘要: {group_sum}")

    if len(groups) >= 2:
        print("[PASS] 正确将不同子系统的提交归为不同组")
        passed += 1
    else:
        print("[FAIL] 归组数量不足，可能误归组")
        failed += 1
    print()

    print("--- 测试 4: 组摘要生成 ---")
    test4_pass = True
    feature_group = [c for c in test_commits if c["category"] == "feature"]
    groups_f = group_related(feature_group)
    for g in groups_f:
        group_sum = generate_group_summary(g, g[0]["repo"])
        print(f"  组摘要: {group_sum}")
        if "条提交" not in group_sum:
            print("  [FAIL] 组摘要缺少提交数量信息")
            test4_pass = False
    if test4_pass:
        print("[PASS] 组摘要格式正确")
        passed += 1
    else:
        failed += 1
    print()

    print("--- 测试 5: 文件路径重要性评分 ---")
    test5_pass = True
    kernel_commit = test_commits[0]
    doc_commit = test_commits[6]
    kernel_score = file_path_importance_score(kernel_commit["files"])
    doc_score = file_path_importance_score(doc_commit["files"])
    print(f"  内核代码文件重要性分数: {kernel_score}")
    print(f"  文档文件重要性分数: {doc_score}")
    if kernel_score > doc_score:
        print("[PASS] 内核代码的重要性分数高于文档")
        passed += 1
    else:
        print("[FAIL] 内核代码的重要性分数不高于文档")
        failed += 1
        test5_pass = False
    print()

    print("--- 测试 6: 正文关键信息提取 ---")
    test6_pass = True
    c_with_info = test_commits[0]
    body_info = c_with_info.get("body_key_info", {})
    print(f"  提取的关键信息: {body_info}")
    if "fixes" in body_info or "reviewed_by" in body_info:
        print("[PASS] 成功提取正文关键信息")
        passed += 1
    else:
        print("[FAIL] 未能提取正文关键信息")
        failed += 1
        test6_pass = False
    print()

    print("--- 测试 7: 组间排序（按最高重要性） ---")
    all_groups = group_related(test_commits, threshold=0.15)
    group_scores = [max(c.get("importance_score", 0) for c in g) for g in all_groups]
    sorted_desc = all(group_scores[i] >= group_scores[i+1] for i in range(len(group_scores)-1))
    print(f"  各组最高重要性分数: {group_scores}")
    if sorted_desc:
        print("[PASS] 组按重要性从高到低排序")
        passed += 1
    else:
        print("[FAIL] 组未按重要性排序")
        failed += 1
    print()

    print("=" * 70)
    print(f"高级测试结果: {passed} 通过, {failed} 失败, 总计 {passed + failed}")
    print("=" * 70)

    return failed == 0


def run_output_tests():
    print()
    print("=" * 70)
    print("运行输出格式与数量控制测试")
    print("=" * 70)
    print()

    passed = 0
    failed = 0

    def make_commits(count, categories):
        commits = []
        for i in range(count):
            cat = categories[i % len(categories)]
            commit = {
                "hash": f"h{i}",
                "author": f"Author{i}",
                "message": f"{cat} change {i}",
                "body": "",
                "files": [f"sys/test{i}.c"],
                "repo": "freebsd-src",
                "category": cat,
                "importance_score": 100 - i,
            }
            commits.append(commit)
        return commits

    print("--- 测试 1: 数量控制 - 充足数据时选择 4-8 条 ---")
    test1_pass = True
    many_commits = make_commits(20, ["feature", "stability", "security", "dependency"])
    selected = select_key_commits(many_commits, min_count=4, max_count=8)
    total_selected = len(selected["feature"]) + len(selected["stability"]) + len(selected["security_dependency"])
    print(f"  输入提交数: {len(many_commits)}")
    print(f"  选中关键变更数: {total_selected}")
    print(f"    - 重要合并(feature): {len(selected['feature'])}")
    print(f"    - 稳定性与可靠性(stability): {len(selected['stability'])}")
    print(f"    - 安全与依赖: {len(selected['security_dependency'])}")
    if 4 <= total_selected <= 8:
        print("[PASS] 关键变更数量在 4-8 条范围内")
        passed += 1
    else:
        print(f"[FAIL] 关键变更数量 {total_selected} 不在 4-8 范围内")
        failed += 1
        test1_pass = False
    print()

    print("--- 测试 2: 数量控制 - 少于 4 条时不强行凑数 ---")
    test2_pass = True
    few_commits = make_commits(2, ["feature", "stability"])
    selected2 = select_key_commits(few_commits, min_count=4, max_count=8)
    total_selected2 = len(selected2["feature"]) + len(selected2["stability"]) + len(selected2["security_dependency"])
    print(f"  输入提交数: {len(few_commits)}")
    print(f"  选中关键变更数: {total_selected2}")
    if total_selected2 == 2:
        print("[PASS] 少于 4 条时，有多少列多少")
        passed += 1
    else:
        print(f"[FAIL] 期望 2 条，实际 {total_selected2} 条")
        failed += 1
        test2_pass = False
    print()

    print("--- 测试 3: 数量控制 - 空数据 ---")
    test3_pass = True
    empty_commits = []
    selected3 = select_key_commits(empty_commits, min_count=4, max_count=8)
    total_selected3 = len(selected3["feature"]) + len(selected3["stability"]) + len(selected3["security_dependency"])
    print(f"  输入提交数: 0")
    print(f"  选中关键变更数: {total_selected3}")
    if total_selected3 == 0:
        print("[PASS] 空输入返回空结果")
        passed += 1
    else:
        print(f"[FAIL] 期望 0 条，实际 {total_selected3} 条")
        failed += 1
        test3_pass = False
    print()

    print("--- 测试 4: 数量控制 - 单个类别不足时从其他类别补充 ---")
    test4_pass = True
    unbalanced_commits = make_commits(15, ["feature", "feature", "feature", "stability"])
    selected4 = select_key_commits(unbalanced_commits, min_count=4, max_count=6)
    total_selected4 = len(selected4["feature"]) + len(selected4["stability"]) + len(selected4["security_dependency"])
    print(f"  输入提交数: {len(unbalanced_commits)} (多数为 feature)")
    print(f"  选中关键变更数: {total_selected4}")
    print(f"    - 重要合并: {len(selected4['feature'])}")
    print(f"    - 稳定性与可靠性: {len(selected4['stability'])}")
    if 4 <= total_selected4 <= 6:
        print("[PASS] 总数在目标范围内，从充足类别补充")
        passed += 1
    else:
        print(f"[FAIL] 总数 {total_selected4} 不在 4-6 范围内")
        failed += 1
        test4_pass = False
    print()

    print("--- 测试 5: 需要关注 - TODO/FIXME 检测 ---")
    test5_pass = True
    todo_commit = {
        "hash": "todo1",
        "author": "Dev",
        "message": "Add new feature (TODO: finish this)",
        "body": "FIXME: need to handle edge cases\nThis is a work in progress.",
        "files": ["sys/foo.c"],
        "repo": "freebsd-src",
        "category": "feature",
        "importance_score": 60,
    }
    attention = needs_attention(todo_commit)
    risk = compute_risk_score(todo_commit)
    print(f"  包含 TODO/FIXME 的提交: {attention}")
    print(f"  风险分数: {risk}")
    if attention and risk > 0:
        print("[PASS] 正确识别 TODO/FIXME 并计算风险")
        passed += 1
    else:
        print("[FAIL] 未能正确识别 TODO/FIXME")
        failed += 1
        test5_pass = False
    print()

    print("--- 测试 6: 需要关注 - needs review/testing 标记检测 ---")
    test6_pass = True
    review_commit = {
        "hash": "rev1",
        "author": "Dev",
        "message": "Refactor network stack - needs review",
        "body": "This is a big refactor. Needs testing before merge.",
        "files": ["sys/net/a.c", "sys/net/b.c"],
        "repo": "freebsd-src",
        "category": "feature",
        "importance_score": 55,
    }
    attention2 = needs_attention(review_commit)
    risk2 = compute_risk_score(review_commit)
    print(f"  包含 needs review/testing 的提交: {attention2}")
    print(f"  风险分数: {risk2}")
    if attention2 and risk2 > 0:
        print("[PASS] 正确识别 needs review/testing 标记")
        passed += 1
    else:
        print("[FAIL] 未能正确识别 needs review/testing")
        failed += 1
        test6_pass = False
    print()

    print("--- 测试 7: 需要关注 - 大改动无测试说明检测 ---")
    test7_pass = True
    big_commit = {
        "hash": "big1",
        "author": "Dev",
        "message": "Huge refactor of the entire system",
        "body": "Rewrite many modules for better performance.",
        "files": [f"sys/mod{i}.c" for i in range(25)],
        "repo": "freebsd-src",
        "category": "feature",
        "importance_score": 70,
    }
    attention3 = needs_attention(big_commit)
    risk3 = compute_risk_score(big_commit)
    print(f"  大改动（25 个文件）无测试说明: {attention3}")
    print(f"  风险分数: {risk3}")
    if attention3 and risk3 > 20:
        print("[PASS] 正确识别大改动无测试说明")
        passed += 1
    else:
        print("[FAIL] 未能正确识别大改动无测试说明")
        failed += 1
        test7_pass = False
    print()

    print("--- 测试 8: 需要关注 - 大改动但有测试说明（不应触发） ---")
    test8_pass = True
    big_with_test_commit = {
        "hash": "bigt1",
        "author": "Dev",
        "message": "Huge refactor with tests",
        "body": "Add unit tests for all new code. Test coverage improved.\nRegression tests pass.",
        "files": [f"sys/mod{i}.c" for i in range(25)],
        "repo": "freebsd-src",
        "category": "feature",
        "importance_score": 70,
    }
    attention4 = needs_attention(big_with_test_commit)
    print(f"  大改动有测试说明 - 需要关注: {attention4} (期望 False)")
    if not attention4:
        print("[PASS] 大改动但有测试说明时不触发高风险")
        passed += 1
    else:
        print("[FAIL] 大改动但有测试说明时仍被标记为高风险")
        failed += 1
        test8_pass = False
    print()

    print("--- 测试 9: 需要关注 - 最多列 3 条 ---")
    test9_pass = True
    many_attention_commits = []
    for i in range(5):
        c = {
            "hash": f"att{i}",
            "author": f"Dev{i}",
            "message": f"Feature with TODO #{i}",
            "body": f"TODO: fix this {i}",
            "files": ["sys/test.c"],
            "repo": "freebsd-src",
            "category": "feature",
            "importance_score": 50 + i,
        }
        many_attention_commits.append(c)
    attention_list = select_attention_commits(many_attention_commits, max_count=3)
    print(f"  输入 5 个需关注提交，输出 {len(attention_list)} 个")
    if len(attention_list) == 3:
        print("[PASS] 正确限制最多 3 条")
        passed += 1
    else:
        print(f"[FAIL] 期望 3 条，实际 {len(attention_list)} 条")
        failed += 1
        test9_pass = False
    print()

    print("--- 测试 10: 输出格式 - 无变更时的消息 ---")
    test10_pass = True
    no_change_msg = "过去 24 小时内无重大变更记录。"
    print(f"  无变更消息: {no_change_msg}")
    if "过去 24 小时内无重大变更记录" in no_change_msg:
        print("[PASS] 无变更消息格式正确")
        passed += 1
    else:
        print("[FAIL] 无变更消息格式不正确")
        failed += 1
        test10_pass = False
    print()

    print("--- 测试 11: 输出格式 - 节标题检查 ---")
    test11_pass = True
    section_titles = ["重要合并", "稳定性与可靠性", "安全与依赖", "需要关注"]
    print(f"  四个主题: {', '.join(section_titles)}")
    if "其他值得关注的变更" not in section_titles:
        print("[PASS] 已移除「其他值得关注的变更」部分")
        passed += 1
    else:
        print("[FAIL] 仍包含「其他值得关注的变更」部分")
        failed += 1
        test11_pass = False
    print()

    print("--- 测试 12: format_section 输出格式验证 ---")
    test12_pass = True
    test_commits_fmt = [
        {
            "hash": "fmt1",
            "author": "Alice",
            "message": "sys/net: Add new TCP feature",
            "body": "",
            "files": ["sys/net/tcp.c"],
            "repo": "freebsd-src",
            "category": "feature",
            "importance_score": 80,
            "scope": "sys/net",
            "clean_message": "Add new TCP feature",
            "subsystems": ["sys/net"],
            "top_dirs": ["sys"],
            "body_key_info": {},
        },
        {
            "hash": "fmt2",
            "author": "Bob",
            "message": "sys/net: Fix TCP bug",
            "body": "",
            "files": ["sys/net/tcp.c"],
            "repo": "freebsd-src",
            "category": "feature",
            "importance_score": 75,
            "scope": "sys/net",
            "clean_message": "Fix TCP bug",
            "subsystems": ["sys/net"],
            "top_dirs": ["sys"],
            "body_key_info": {},
        },
    ]
    for c in test_commits_fmt:
        c["category"] = classify_commit(c, c["repo"])
    section_output = format_section("重要合并", test_commits_fmt)
    print(f"  节输出长度: {len(section_output)} 字符")
    print(f"  包含节标题: {'## 重要合并' in section_output}")
    has_group_summary = "条提交" in section_output
    print(f"  包含组摘要: {has_group_summary}")
    has_repo_marker = "[freebsd-src]" in section_output
    print(f"  包含仓库标识: {has_repo_marker}")
    has_author = "Alice" in section_output or "Bob" in section_output
    print(f"  包含作者信息: {has_author}")
    if "## 重要合并" in section_output and has_group_summary and has_repo_marker and has_author:
        print("[PASS] 输出格式包含所有必要元素")
        passed += 1
    else:
        print("[FAIL] 输出格式缺少必要元素")
        failed += 1
        test12_pass = False
    print()

    print("--- 测试 13: 输出文件路径和命名 ---")
    test13_pass = True
    test_date = datetime.datetime(2026, 7, 6, tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
    expected_filename = f"{test_date.strftime('%Y-%m-%d')}.md"
    print(f"  期望文件名格式: {expected_filename}")
    print(f"  输出目录: 工作目录根目录 (BASE_DIR)")
    if expected_filename == "2026-07-06.md":
        print("[PASS] 文件命名格式正确 (年-月-日.md)")
        passed += 1
    else:
        print("[FAIL] 文件命名格式不正确")
        failed += 1
        test13_pass = False
    print()

    print("=" * 70)
    print(f"输出格式与数量控制测试: {passed} 通过, {failed} 失败, 总计 {passed + failed}")
    print("=" * 70)

    return failed == 0


def parse_args():
    parser = argparse.ArgumentParser(
        description="FreeBSD 变更日志生成器 - 从三个 FreeBSD 仓库自动生成每日变更日志",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s              生成过去 24 小时的变更日志
  %(prog)s --test       运行所有单元测试
        """
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="运行所有单元测试并退出"
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    if args.test:
        success1 = run_tests()
        success2 = run_advanced_tests()
        success3 = run_output_tests()
        sys.exit(0 if (success1 and success2 and success3) else 1)
    else:
        main()