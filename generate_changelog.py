#!/usr/bin/env python3
import os
import subprocess
import datetime
import re
import logging
import sys
from pathlib import Path
from collections import defaultdict

LOG_FORMAT = "%(asctime)s - %(levelname)s - %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

logging.basicConfig(
    level=logging.INFO,
    format=LOG_FORMAT,
    datefmt=LOG_DATE_FORMAT,
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("changelog_generator.log", encoding="utf-8")
    ]
)

logger = logging.getLogger(__name__)


REPOS = [
    {"url": "https://github.com/freebsd/freebsd-src", "name": "freebsd-src"},
    {"url": "https://github.com/freebsd/freebsd-doc", "name": "freebsd-doc"},
    {"url": "https://github.com/freebsd/freebsd-ports", "name": "freebsd-ports"},
]
BASE_DIR = Path(__file__).parent
REPOS_DIR = BASE_DIR / "repos"
OUTPUT_DIR = BASE_DIR / "output"

TRIVIAL_PATTERNS = [
    re.compile(r"^\s*(fix|correct|cleanup|style|whitespace|spelling|typo)\s+(a\s+)?(typo|spelling|comment|whitespace|style)\b", re.I),
    re.compile(r"^\s*remove\s+(trailing\s+)?whitespace", re.I),
    re.compile(r"^\s*fix\s+indent(ation)?", re.I),
    re.compile(r"^\s*minor\s+(fix|tweak|adjustment|cleanup)", re.I),
    re.compile(r"^\s*update\s+pkg-plist", re.I),
    re.compile(r"^\s*regen\s+pkg-plist", re.I),
    re.compile(r"^\s*bump\s+port\s+revision", re.I),
    re.compile(r"^\s*bump\s+revision", re.I),
    re.compile(r"^\s*mark\s+(broken|deprecated|forbidden)", re.I),
    re.compile(r"^\s*chase\s+(rename|renaming)", re.I),
    re.compile(r"^\s*adjust\s+(pkg-plist|plist)", re.I),
    re.compile(r"^\s*cleanup\s+(pkg-plist|plist)", re.I),
    re.compile(r"^\s*fix\s+(pkg-plist|plist)", re.I),
    re.compile(r"^\s*reorder\s+(pkg-plist|plist)", re.I),
]

SECURITY_PATTERNS = [
    re.compile(r"\b(security|cve-\d{4}-\d+|vulnerability|exploit|overflow|buffer\s+overflow|use-after-free|uaf|double\s+free|out-of-bounds)\b", re.I),
    re.compile(r"\b(privilege\s+escalation|sandbox\s+escape|remote\s+code\s+execution|rce|denial\s+of\s+service|dos)\b", re.I),
    re.compile(r"\b(sql\s+injection|sqli|path\s+traversal|directory\s+traversal|xss|cross-site\s+scripting|ssrf|server-side\s+request\s+forgery)\b", re.I),
    re.compile(r"\b(stack\s+overflow|heap\s+overflow|memory\s+corruption|integer\s+overflow|integer\s+underflow|buffer\s+over-read|buffer\s+overrun)\b", re.I),
    re.compile(r"\b(authentication\s+bypass|authorization\s+bypass|access\s+control|secure\s+boot|signature\s+verification|code\s+signing)\b", re.I),
    re.compile(r"\b(crypto|cryptographic|weak\s+crypto|ssl|tls|certificate|key\s+leak|secret\s+exposure|credential\s+leak)\b", re.I),
    re.compile(r"\b(sa-\d{2}:\d{2}|freebsd-sa-\d{2}:\d{2}|freebsd-sa-\d{4}-\d{2})\b", re.I),
    re.compile(r"\b(advisory|mitigation|hardening|patch\s+level|security\s+fix|security\s+update)\b", re.I),
    re.compile(r"\b(nvd|cwe|cvss|security\s+audit|security\s+review)\b", re.I),
]

STABILITY_PATTERNS = [
    re.compile(r"\b(fix|repair|correct|resolve|patch)\b.*\b(bug|crash|panic|deadlock|race|hang|leak|corrupt|regression|assert|fault|failure|broken)\b", re.I),
    re.compile(r"\b(bug|crash|panic|deadlock|race\s*condition|memory\s*leak|corruption|regression|assertion|kernel\s*panic)\b", re.I),
    re.compile(r"\b(workaround|hotfix|revert|backport)\b", re.I),
    re.compile(r"\b(abort|trap|segfault|segmentation\s*fault|sigsegv|page\s*fault|oops)\b", re.I),
    re.compile(r"\b(memory\s*corruption|data\s*corruption|buffer\s*overrun|buffer\s*overread)\b", re.I),
    re.compile(r"\b(resource\s*leak|fd\s*leak|file\s*descriptor\s*leak|socket\s*leak|thread\s*leak)\b", re.I),
    re.compile(r"\b(null\s*pointer|dereference|nullptr)\b", re.I),
    re.compile(r"\b(timeout|heartbeat|watchdog|livelock|spinlock|contention)\b", re.I),
    re.compile(r"\b(ioctl|syscall|driver)\b.*\b(fix|bug|crash|panic)\b", re.I),
    re.compile(r"\b(fsck|filesystem)\b.*\b(corrupt|repair|fix)\b", re.I),
    re.compile(r"\b(network|tcp|udp|socket)\b.*\b(drop|loss|reset|timeout)\b", re.I),
]

FEATURE_PATTERNS = [
    re.compile(r"\b(add|introduce|implement|new|support|enable|adds|introduces|implements)\b.*\b(feature|support|capability|functionality|driver|sysctl|ioctl|command|option)\b", re.I),
    re.compile(r"\b(merge|import)\b.*\b(from|contrib|vendor|upstream)\b", re.I),
    re.compile(r"\b(new|add|introduce)\s+(device|driver|arch|platform|syscall|system\s+call|kernel\s+module|service|daemon)\b", re.I),
    re.compile(r"\b(support|enable|add)\s+(new|additional|experimental)\b", re.I),
    re.compile(r"\b(initial|first)\s+(support|implementation|port)\b", re.I),
    re.compile(r"\b(enable|add)\s+(support\s+for|support\s+of)\b", re.I),
    re.compile(r"\b(implement|add|new)\s+(api|interface|abi|library|framework)\b", re.I),
    re.compile(r"\b(add|implement|new)\s+(command|tool|utility|program)\b", re.I),
    re.compile(r"\b(add|implement)\s+(option|flag|parameter|argument)\b", re.I),
    re.compile(r"\b(add|new)\s+(sysctl|tunable|variable|setting)\b", re.I),
    re.compile(r"\b(add|new|implement)\s+(file\s+system|fs|protocol|network\s+stack)\b", re.I),
    re.compile(r"\b(enable|support)\s+(ipv6|64-bit|big-endian|little-endian)\b", re.I),
]

DEPENDENCY_PATTERNS = [
    re.compile(r"\b(update|upgrade|bump)\b.*\b(to|version|release)\b", re.I),
    re.compile(r"\b(dependency|depend|requires)\b", re.I),
    re.compile(r"\b(llvm|openssl|openssh|zfs|zlib|clang|gcc)\b.*\b(update|upgrade|import)\b", re.I),
]

DOCUMENTATION_PATTERNS = [
    re.compile(r"\b(document|docs|documentation|man\s+page|manpage|manual|readme)\b.*\b(update|add|improve|fix|rewrite)\b", re.I),
    re.compile(r"\b(update|add|improve|fix|rewrite)\b.*\b(document|docs|documentation|man\s+page|manpage|manual|readme)\b", re.I),
    re.compile(r"\b(typo|spelling|grammar)\b.*\b(fix|correct)\b", re.I),
    re.compile(r"\b(add|update)\s+(example|sample|tutorial)\b", re.I),
    re.compile(r"\b(improve|enhance)\s+(docs|documentation|man)\b", re.I),
    re.compile(r"\b(add|update)\s+(comment|comments)\b", re.I),
    re.compile(r"\b(remove|delete)\s+(obsolete|outdated)\s+(docs|documentation|comment)\b", re.I),
]

PERFORMANCE_PATTERNS = [
    re.compile(r"\b(optimize|optimise|optimization|optimisation|performance)\b", re.I),
    re.compile(r"\b(benchmark|profile|profiling)\b", re.I),
    re.compile(r"\b(speed\s+up|speedup|accelerate|fast\s+path)\b", re.I),
    re.compile(r"\b(latency|throughput|bandwidth)\b.*\b(improve|reduce|increase)\b", re.I),
    re.compile(r"\b(memory|cache|buffer)\b.*\b(optimize|improve|reduce)\b", re.I),
    re.compile(r"\b(cpu|processor)\b.*\b(usage|load)\b.*\b(reduce|optimize)\b", re.I),
    re.compile(r"\b(prefetch|preload|lazy\s+load|eager\s+load)\b", re.I),
    re.compile(r"\b(lock\s+contention|mutex|spinlock)\b.*\b(reduce|improve)\b", re.I),
    re.compile(r"\b(parallel|parallelize|concurrency)\b.*\b(improve|add)\b", re.I),
    re.compile(r"\b(jit|just-in-time)\b.*\b(compiler|compile)\b", re.I),
]

REFACTOR_PATTERNS = [
    re.compile(r"\b(refactor|refactoring)\b", re.I),
    re.compile(r"\b(restructure|reorganize)\b", re.I),
    re.compile(r"\b(cleanup|clean\s+up)\b.*\b(code|structure)\b", re.I),
    re.compile(r"\b(rename|reorganize)\b.*\b(function|variable|class|struct|file)\b", re.I),
    re.compile(r"\b(move|relocate)\b.*\b(file|directory|code)\b", re.I),
    re.compile(r"\b(simplify|streamline)\b", re.I),
    re.compile(r"\b(remove|delete)\s+(dead|unused|obsolete)\b", re.I),
    re.compile(r"\b(deprecate|deprecated)\b", re.I),
    re.compile(r"\b(code\s+quality|lint|static\s+analysis)\b", re.I),
]

TEST_PATTERNS = [
    re.compile(r"\b(test|testing|tests)\b.*\b(add|update|fix|improve)\b", re.I),
    re.compile(r"\b(add|update|fix|improve)\b.*\b(test|testing|tests|testcase|test\s+case)\b", re.I),
    re.compile(r"\b(regression\s+test|unit\s+test|integration\s+test)\b", re.I),
    re.compile(r"\b(coverage|test\s+coverage)\b.*\b(improve|increase)\b", re.I),
    re.compile(r"\b(fix|update)\s+(test\s+suite|test\s+framework)\b", re.I),
]

TODO_PATTERNS = [
    re.compile(r"\b(TODO|FIXME|XXX|HACK|WORKAROUND)\b"),
    re.compile(r"\b(incomplete|unfinished|temporary|placeholder)\b", re.I),
]

CATEGORY_ORDER = ["security", "stability", "feature", "performance", "dependency", "refactor", "test", "documentation"]


def run_cmd(cmd, cwd=None, env=None):
    try:
        cmd_str = " ".join(cmd) if isinstance(cmd, list) else str(cmd)
        logger.debug(f"Executing command: {cmd_str}")
        if cwd:
            logger.debug(f"Working directory: {cwd}")

        result = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, check=True)
        logger.debug(f"Command succeeded (return code: {result.returncode})")
        return result.returncode, result.stdout, result.stderr
    except subprocess.CalledProcessError as e:
        stdout = e.stdout or ""
        stderr = e.stderr or ""
        logger.error(f"Command failed (return code: {e.returncode}): {cmd_str}")
        logger.error(f"  Stdout: {stdout.strip()[:200]}")
        logger.error(f"  Stderr: {stderr.strip()[:200]}")
        return e.returncode, stdout, stderr
    except subprocess.TimeoutExpired as e:
        logger.error(f"Command timed out: {cmd_str}")
        return -1, "", f"Command timed out: {e}"
    except FileNotFoundError as e:
        logger.error(f"Command not found: {cmd_str}")
        return -1, "", f"Command not found: {e}"
    except PermissionError as e:
        logger.error(f"Permission denied for command: {cmd_str}")
        return -1, "", f"Permission denied: {e}"
    except Exception as e:
        logger.error(f"Unexpected error executing command: {cmd_str}")
        logger.error(f"  Error: {str(e)}")
        return -1, "", str(e)


def init_repos():
    try:
        REPOS_DIR.mkdir(exist_ok=True)
        logger.info(f"Repositories directory: {REPOS_DIR}")
    except Exception as e:
        logger.error(f"Failed to create repositories directory: {REPOS_DIR}")
        logger.error(f"  Error: {str(e)}")
        raise

    for repo in REPOS:
        repo_dir = REPOS_DIR / repo["name"]
        if repo_dir.exists():
            logger.info(f"Updating {repo['name']}...")
            rc, stdout, stderr = run_cmd(["git", "fetch", "origin", "--depth", "200"], cwd=repo_dir)
            if rc != 0:
                logger.error(f"  Fetch failed for {repo['name']} (return code: {rc})")
                continue
            rc, stdout, stderr = run_cmd(["git", "reset", "--hard", "origin/main"], cwd=repo_dir)
            if rc != 0:
                logger.error(f"  Reset failed for {repo['name']} (return code: {rc})")
                continue
            rc, stdout, stderr = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir)
            if rc == 0:
                logger.info(f"  Updated successfully, HEAD: {stdout.strip()[:8]}")
            else:
                logger.warning(f"  Verification failed for {repo['name']}, cannot get HEAD")
        else:
            logger.info(f"Cloning {repo['name']}...")
            rc, stdout, stderr = run_cmd(["git", "clone", "--depth", "200", repo["url"], str(repo_dir)])
            if rc != 0:
                if "Permission denied" in stderr or "403" in stderr:
                    logger.error(f"  Clone failed for {repo['name']}: permission denied")
                elif "Could not resolve host" in stderr or "Connection refused" in stderr:
                    logger.error(f"  Clone failed for {repo['name']}: network connection issue")
                else:
                    logger.error(f"  Clone failed for {repo['name']} (return code: {rc})")
                continue
            rc, stdout, stderr = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_dir)
            if rc == 0:
                logger.info(f"  Cloned successfully, HEAD: {stdout.strip()[:8]}")
            else:
                logger.warning(f"  Verification failed for {repo['name']}, repository may be incomplete")


def get_commits_since(repo_dir, since_date):
    try:
        env = os.environ.copy()
        env["TZ"] = "Asia/Shanghai"

        cmd = [
            "git", "log",
            "--since", since_date.strftime("%Y-%m-%d %H:%M:%S"),
            "--pretty=format:%H|%an|%ad|%s",
            "--date=iso-strict"
        ]
        rc, stdout, stderr = run_cmd(cmd, cwd=repo_dir, env=env)

        if rc != 0:
            logger.warning(f"git log command failed for {repo_dir}")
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
            else:
                logger.debug(f"Skipping malformed commit line: {line[:100]}")
        return commits
    except Exception as e:
        logger.error(f"Failed to get commits since {since_date}")
        logger.error(f"  Error: {str(e)}")
        return []


def get_commit_body(repo_dir, commit_hash):
    try:
        cmd = ["git", "log", "-1", "--format=%B", commit_hash]
        rc, stdout, stderr = run_cmd(cmd, cwd=repo_dir)
        if rc != 0:
            logger.debug(f"Failed to get commit body for {commit_hash[:8]}")
            return ""
        return stdout.strip()
    except Exception as e:
        logger.debug(f"Error getting commit body for {commit_hash[:8]}: {str(e)}")
        return ""


def get_commit_files(repo_dir, commit_hash):
    try:
        cmd = ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", commit_hash]
        rc, stdout, stderr = run_cmd(cmd, cwd=repo_dir)
        if rc != 0:
            logger.debug(f"Failed to get commit files for {commit_hash[:8]}")
            return []
        return [f for f in stdout.strip().split("\n") if f]
    except Exception as e:
        logger.debug(f"Error getting commit files for {commit_hash[:8]}: {str(e)}")
        return []


def is_trivial(commit, repo_name):
    message = commit["message"]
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
        "portrevision++",
        "portrevision bump",
        "portversion bump",
        "bump portversion",
        "increment portrevision",
        "increment portversion",
        "port revision bump",
        "port version bump",
        "fix pkg-plist",
        "adjust pkg-plist",
        "cleanup pkg-plist",
        "sort pkg-plist",
        "reorder pkg-plist",
        "pkg-plist adjustment",
        "pkg-plist fix",
        "pkg-plist cleanup",
        "pkg-plist reorder",
        "pkg-plist sort",
        "fix plist",
        "adjust plist",
        "cleanup plist",
        "sort plist",
        "reorder plist",
        "plist adjustment",
        "plist fix",
        "plist cleanup",
        "plist reorder",
        "plist sort",
        "mark forbidden",
        "mark unfree",
        "mark nofetch",
        "mark noarch",
        "update distinfo",
        "regen distinfo",
        "bump distinfo",
        "fix distinfo",
        "chase rename",
        "chase renaming",
        "follow rename",
        "follow renaming",
    ]
    for ind in trivial_indicators:
        if ind in lower_msg:
            return True

    trivial_regex_patterns = [
        re.compile(r"^bump\s+revision\s*$", re.I),
        re.compile(r"^portrevision\s*\+\+$", re.I),
        re.compile(r"^portversion\s*\+\+$", re.I),
        re.compile(r"^increment\s+revision$", re.I),
        re.compile(r"^bump\s+revision\s+for\s+", re.I),
        re.compile(r"^revbump", re.I),
        re.compile(r"^rev-bump", re.I),
        re.compile(r"^revision\s+bump$", re.I),
        re.compile(r"^revision\s*\+\+$", re.I),
        re.compile(r"^update\s+revision$", re.I),
        re.compile(r"^bump\s+for\s+.*(pkg-plist|plist|distinfo)", re.I),
        re.compile(r"^cleanup\s+after\s+", re.I),
        re.compile(r"^post-cleanup\s+", re.I),
        re.compile(r"^finish\s+cleanup", re.I),
        re.compile(r"^minor\s+bump", re.I),
        re.compile(r"^micro\s+bump", re.I),
        re.compile(r"^\d+\.\d+(\.\d+)?\s*->\s*\d+\.\d+(\.\d+)?$", re.I),
        re.compile(r"^version\s+bump\s*\d+\.\d+", re.I),
        re.compile(r"^update\s+to\s+\d+\.\d+(\.\d+)?$", re.I),
    ]
    for pat in trivial_regex_patterns:
        if pat.match(message):
            return True

    return False


def classify_commit(commit, repo_name):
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
        elif cat == "performance":
            for pat in PERFORMANCE_PATTERNS:
                if pat.search(full_text):
                    return cat
        elif cat == "dependency":
            for pat in DEPENDENCY_PATTERNS:
                if pat.search(full_text):
                    return cat
        elif cat == "refactor":
            for pat in REFACTOR_PATTERNS:
                if pat.search(full_text):
                    return cat
        elif cat == "test":
            for pat in TEST_PATTERNS:
                if pat.search(full_text):
                    return cat
        elif cat == "documentation":
            for pat in DOCUMENTATION_PATTERNS:
                if pat.search(full_text):
                    return cat

    for pat in TODO_PATTERNS:
        if pat.search(full_text):
            return "todo"

    return "other"


def is_significant(commit, repo_name):
    if commit["category"] in ("security", "stability", "feature", "performance"):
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


STOP_WORDS = {
    "the", "and", "for", "are", "but", "not", "all", "can", "had", "her", "was", "one", "our", "out", "day", "get",
    "has", "him", "his", "how", "its", "may", "new", "now", "old", "see", "way", "who", "boy", "did", "too", "use",
    "that", "have", "with", "this", "will", "your", "from", "they", "be", "at", "by", "on", "to", "of", "in", "a",
    "is", "it", "you", "he", "she", "we", "do", "or", "as", "if", "an", "so", "up", "no", "me", "my", "than", "into",
    "over", "such", "then", "some", "more", "most", "what", "when", "where", "which", "while", "why", "would", "could",
    "should", "about", "after", "again", "only", "very", "just", "also", "even", "been", "each", "every", "own", "same",
    "through", "under", "never", "always", "might", "must", "need", "shall", "used", "well", "much", "many", "few",
    "little", "other", "another", "any", "both", "either", "neither", "first", "last", "next", "previous", "between",
    "among", "during", "before", "above", "below", "off", "down", "without", "within", "throughout", "toward", "towards",
    "onto", "beneath", "beside", "besides", "near", "far", "back", "forward", "here", "there", "everywhere", "nowhere",
    "somewhere", "anywhere", "elsewhere", "somehow", "somewhat", "sometime", "sometimes", "soon", "still", "yet",
    "already", "merely", "barely", "hardly", "scarcely", "almost", "nearly", "approximately", "around", "roughly",
    "moreover", "furthermore", "nevertheless", "however", "otherwise", "therefore", "thus", "hence", "consequently",
    "accordingly", "similarly", "likewise", "meanwhile", "once", "instantly", "immediately", "quickly", "rapidly",
    "slowly", "gradually", "suddenly", "abruptly", "finally", "eventually", "lately", "recently", "shortly", "presently",
    "currently", "formerly", "previously", "originally", "initially", "ultimately", "hopefully", "fortunately",
    "unfortunately", "regrettably", "thankfully", "sadly", "happily", "gladly", "willingly", "reluctantly",
    "unwillingly", "carefully", "cautiously", "carelessly", "recklessly", "thoughtfully", "mindfully", "intentionally",
    "deliberately", "purposely", "accidentally", "incidentally", "occasionally", "regularly", "frequently", "constantly",
    "continually", "repeatedly", "periodically", "rarely", "seldom", "infrequently", "sparingly", "economically",
    "efficiently", "effectively", "successfully", "unsuccessfully", "partially", "completely", "fully", "totally",
    "entirely", "wholly", "perfectly", "absolutely", "definitely", "certainly", "surely", "probably", "likely",
    "possibly", "perhaps", "maybe", "presumably", "supposedly", "reportedly", "allegedly", "apparently", "seemingly",
    "ostensibly", "officially", "formally", "informally", "casually", "naturally", "normally", "typically", "generally",
    "usually", "commonly", "ordinarily", "routinely", "habitually", "customarily", "traditionally", "conventionally",
    "historically", "second", "third", "final", "end", "beginning", "start", "finish", "complete", "done", "quit",
    "cease", "continue", "resume", "restart", "proceed", "advance", "progress", "go", "come", "arrive", "leave",
    "depart", "return", "stay", "remain", "keep", "hold", "maintain", "preserve", "save", "store", "retain", "possess",
    "own", "contain", "include", "comprise", "consist", "exist", "occur", "happen", "take", "place", "arise", "emerge",
    "appear", "disappear", "vanish", "fade", "diminish", "decrease", "reduce", "increase", "grow", "expand", "extend",
    "stretch", "shrink", "contract", "compress", "compact", "condense", "consolidate", "merge", "unite", "split",
    "divide", "separate", "break", "tear", "cut", "slice", "chop", "dice", "mince", "grind", "crush", "smash",
    "shatter", "crack", "fracture", "rip", "pull", "push", "drag", "carry", "lift", "raise", "lower", "drop",
    "throw", "toss", "catch", "grab", "seize", "snatch", "steal", "borrow", "lend", "give", "donate", "contribute",
    "provide", "supply", "offer", "present", "grant", "award", "bestow", "confer", "hand", "pass", "transfer",
    "deliver", "send", "mail", "post", "ship", "transport", "bring", "fetch", "obtain", "acquire", "gain", "earn",
    "win", "receive", "accept", "reject", "refuse", "decline", "deny", "approve", "disapprove", "permit", "allow",
    "forbid", "prohibit", "ban", "block", "prevent", "hinder", "impede", "obstruct", "interfere", "intervene",
    "mediate", "negotiate", "discuss", "debate", "argue", "dispute", "quarrel", "fight", "battle", "conflict",
    "clash", "collide", "crash", "hit", "strike", "beat", "attack", "assault", "defend", "protect", "guard",
    "shield", "secure", "safeguard", "ensure", "guarantee", "promise", "pledge", "undertake", "agree", "consent",
    "assent", "comply", "conform", "obey", "follow", "adhere", "stick", "uphold", "sustain", "persist", "last",
    "endure", "survive", "live", "dwell", "reside", "inhabit", "occupy", "make", "create", "produce", "generate",
    "manufacture", "construct", "develop", "design", "invent", "discover", "identify", "recognize", "know",
    "understand", "comprehend", "grasp", "learn", "study", "research", "investigate", "explore", "examine",
    "inspect", "review", "analyze", "evaluate", "assess", "measure", "calculate", "compute", "estimate", "predict",
    "forecast", "anticipate", "expect", "hope", "wish", "desire", "request", "ask", "inquire", "query", "question",
    "doubt", "suspect", "guess", "suppose", "assume", "presume", "believe", "think", "regard", "view", "look",
    "watch", "notice", "perceive", "sense", "feel", "experience", "undergo", "suffer", "bear", "tolerate",
    "withstand", "rival", "challenge", "test", "try", "attempt", "endeavor", "strive", "aim", "target", "goal",
    "objective", "purpose", "intent", "intention", "scheme", "strategy", "tactic", "method", "approach", "technique",
    "means", "mode", "manner", "style", "form", "shape", "size", "dimension", "length", "width", "height", "depth",
    "thickness", "weight", "mass", "volume", "area", "space", "distance", "speed", "velocity", "acceleration",
    "force", "pressure", "temperature", "degree", "level", "amount", "quantity", "number", "count", "total", "sum",
    "average", "mean", "median", "mode", "ratio", "proportion", "percentage", "fraction", "part", "whole", "half",
    "quarter", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth", "eleventh", "twelfth",
    "thirteenth", "fourteenth", "fifteenth", "sixteenth", "seventeenth", "eighteenth", "nineteenth", "twentieth",
    "hundredth", "thousandth", "millionth", "billionth", "trillionth", "one", "two", "three", "four", "five",
    "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
    "seventeen", "eighteen", "nineteen", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty",
    "ninety", "hundred", "thousand", "million", "billion", "trillion", "zero", "none", "nothing", "anything",
    "something", "everything", "someone", "anyone", "everyone", "noone", "nobody", "anybody", "everybody",
    "somebody", "whose", "these", "those", "enough", "various", "different", "similar", "alike", "unlike",
    "opposite", "contrary", "reverse", "inverse", "direct", "straight", "curved", "bent", "twisted", "crooked",
    "wavy", "zigzag", "circular", "round", "spherical", "cylindrical", "conical", "triangular", "square",
    "rectangular", "cubical", "cubic", "flat", "planar", "three-dimensional", "solid", "hollow", "empty",
    "fragmented", "perfect", "imperfect", "faulty", "flawed", "damaged", "defective", "malfunctioning", "worn",
    "torn", "frayed", "stained", "dirty", "neat", "tidy", "messy", "cluttered", "disorganized", "chaotic",
    "random", "arbitrary", "haphazard", "slipshod", "shoddy", "cheap", "inexpensive", "costly", "expensive",
    "priceless", "valuable", "worthless", "useless", "useful", "helpful", "harmful", "detrimental", "beneficial",
    "advantageous", "disadvantageous", "favorable", "unfavorable", "positive", "negative", "good", "bad",
    "excellent", "terrible", "awful", "wonderful", "marvelous", "fantastic", "great", "poor", "mediocre", "fair",
    "decent", "adequate", "sufficient", "insufficient", "inadequate", "deficient", "lacking", "missing", "absent",
    "available", "unavailable", "accessible", "inaccessible", "reachable", "unreachable", "attainable",
    "unattainable", "achievable", "unachievable", "impossible", "probable", "improbable", "uncertain", "unsure",
    "unconfident", "hopeless", "pessimistic", "bold", "timid", "shy", "brave", "courageous", "fearless",
    "cowardly", "feeble", "frail", "fit", "unfit", "capable", "incapable", "competent", "incompetent", "skilled",
    "unskilled", "talented", "untalented", "gifted", "ungifted", "clever", "dumb", "bright", "dull", "brilliant",
    "dim", "sensible", "senseless", "illogical", "irrational", "incoherent", "inconsistent", "unreliable",
    "undependable", "untrustworthy", "dishonest", "untruthful", "insincere", "fake", "false", "inauthentic",
    "copy", "replica", "imitation", "duplicate", "clone", "counterfeit", "forged", "faked", "tampered",
    "altered", "modified", "transformed", "converted", "adapted", "tweaked", "fine-tuned", "calibrated",
    "aligned", "balanced", "stabilized", "destabilized", "disrupted", "interrupted", "restored", "repaired",
    "mended", "patched", "healed", "cured", "treated", "diagnosed", "detected", "tracked", "traced", "pursued",
    "chased", "hunted", "sought"}


def extract_keywords(text):
    text = text.lower()
    words = re.findall(r"\w{3,}", text)
    filtered = [w for w in words if w not in STOP_WORDS]
    return filtered


def calculate_similarity(keywords1, keywords2):
    set1 = set(keywords1)
    set2 = set(keywords2)
    if not set1 or not set2:
        return 0.0
    intersection = set1 & set2
    union = set1 | set2
    if not union:
        return 0.0
    return len(intersection) / len(union)


def generate_group_name(group):
    all_keywords = []
    for commit in group:
        full_text = commit["message"] + "\n" + commit.get("body", "")
        keywords = extract_keywords(full_text)
        all_keywords.extend(keywords)

    from collections import Counter
    counter = Counter(all_keywords)

    category_keywords = {
        "security": ["security", "cve", "vulnerability", "exploit", "overflow", "buffer", "uaf", "free", "memory",
                     "corruption", "privilege", "escalation", "sandbox", "escape", "remote", "code", "execution",
                     "denial", "service", "dos", "sql", "injection", "sqli", "path", "traversal", "directory", "xss",
                     "cross", "site", "scripting", "ssrf", "authentication", "bypass", "authorization", "access",
                     "control", "ssl", "tls", "certificate", "key", "leak", "secret", "exposure", "credential",
                     "crypto", "cryptographic", "hardening", "mitigation", "advisory"],
        "network": ["network", "tcp", "udp", "socket", "ip", "ipv6", "firewall", "router", "bridge", "interface",
                    "ethernet", "wifi", "wireless", "lan", "wan", "dns", "dhcp", "nat", "vpn", "tunnel", "protocol",
                    "connection", "packet", "traffic", "bandwidth", "throughput", "latency", "timeout", "retransmission",
                    "fragment", "icmp", "arp", "routing", "multicast", "broadcast", "unicast", "sdn", "switch", "port",
                    "gateway", "endpoint"],
        "filesystem": ["filesystem", "fs", "fsck", "mount", "unmount", "block", "inode", "journal", "cache", "buffer",
                       "page", "disk", "storage", "volume", "partition", "raid", "zfs", "ufs", "ext", "ntfs",
                       "fat", "btrfs", "xfs", "hfs", "apfs", "nfs", "smb", "cifs", "smbfs", "afp", "fuse",
                       "point", "path", "directory", "file", "link", "symlink", "hardlink", "permissions", "chmod",
                       "chown", "acl", "quota"],
        "kernel": ["kernel", "module", "driver", "syscall", "system", "call", "process", "thread", "cpu", "memory",
                   "virtual", "machine", "vm", "hypervisor", "kvm", "bhyve", "vmm", "smp", "multiprocessor", "scheduler",
                   "task", "work", "queue", "interrupt", "irq", "timer", "clock", "time", "rtc", "acpi", "bios",
                   "uefi", "boot", "init", "startup", "shutdown", "panic", "crash", "dump", "debug", "trace",
                   "profiling", "kld", "loadable", "device", "pci", "usb", "scsi", "sata", "nvme", "ahci",
                   "controller"],
        "performance": ["performance", "optimization", "optimize", "benchmark", "profile", "speed", "up", "latency",
                        "throughput", "bandwidth", "memory", "cache", "prefetch", "preload", "lazy", "eager",
                        "lock", "contention", "mutex", "spinlock", "parallel", "concurrency", "jit", "compiler",
                        "cpu", "usage", "load", "reduce", "improve", "increase", "fast", "path"],
        "build": ["build", "make", "cmake", "meson", "configure", "compile", "link", "library", "static", "dynamic",
                  "binary", "executable", "object", "file", "target", "rule", "dependency", "include", "header",
                  "source", "code", "project", "solution", "workspace", "toolchain", "compiler", "clang", "gcc",
                  "llvm", "flags", "options", "release", "debug", "profile", "sanitize", "coverage", "test"],
        "documentation": ["document", "docs", "documentation", "man", "page", "manual", "readme", "guide", "tutorial",
                          "example", "sample", "comment", "help", "faq", "wiki", "api", "reference", "specification",
                          "standard", "format", "schema"],
        "api": ["api", "interface", "abi", "library", "framework", "function", "method", "call", "parameter",
                "argument", "return", "value", "error", "code", "status", "handle", "pointer", "reference", "callback",
                "event", "signal", "slot", "delegate", "invocation", "binding", "wrapper", "adapter", "bridge",
                "facade", "pattern", "design"],
        "testing": ["test", "testing", "tests", "unit", "integration", "regression", "acceptance", "performance",
                    "benchmark", "coverage", "suite", "framework", "case", "scenario", "mock", "stub", "fixture",
                    "assert", "verify", "validate", "check", "pass", "fail", "failure", "defect", "bug"],
        "dependency": ["dependency", "depend", "requires", "llvm", "openssl", "openssh", "zfs", "zlib", "clang",
                       "gcc", "update", "upgrade", "bump", "version", "release", "import", "vendor", "upstream"],
        "refactor": ["refactor", "refactoring", "restructure", "reorganize", "cleanup", "rename", "move", "relocate",
                     "simplify", "streamline", "remove", "delete", "dead", "unused", "obsolete", "deprecate",
                     "deprecated", "code", "quality", "lint", "static", "analysis"],
        "tool": ["tool", "utility", "command", "program", "script", "shell", "bash", "python", "perl", "ruby",
                 "awk", "sed", "grep", "find", "xargs", "make", "cmake", "meson", "ninja", "git", "svn", "hg",
                 "diff", "patch", "tar", "gzip", "bzip2", "xz", "zip", "unzip", "cp", "mv", "rm", "mkdir",
                 "rmdir"],
        "hardware": ["hardware", "device", "driver", "pci", "usb", "scsi", "sata", "nvme", "ahci", "controller",
                     "gpu", "video", "display", "sound", "audio", "network", "wireless", "bluetooth", "serial",
                     "parallel", "port", "adapter", "card", "chipset", "processor", "ram", "ssd", "hdd",
                     "optical", "cd", "dvd", "firmware"],
        "configuration": ["config", "configuration", "setting", "option", "parameter", "variable", "tunable",
                          "sysctl", "kernel", "boot", "loader", "rc", "service", "daemon", "startup", "shutdown",
                          "default", "value", "override", "customize", "modify", "change", "update", "set", "get"],
        "security-hardening": ["hardening", "mitigation", "patch", "level", "fix", "update", "audit", "review",
                               "nvd", "cwe", "cvss", "sa", "freebsd"],
    }

    for cat_name, cat_kw in category_keywords.items():
        matched = [kw for kw in all_keywords if kw in cat_kw]
        if matched:
            return cat_name.replace("-", " ").title()

    top_keywords = [kw for kw, _ in counter.most_common(3)]
    if top_keywords:
        return " ".join(top_keywords).title()

    return "Miscellaneous"


def group_related(commits):
    groups = []
    used = set()
    n = len(commits)

    commit_keywords = []
    for commit in commits:
        full_text = commit["message"].lower() + "\n" + commit.get("body", "").lower()
        keywords = extract_keywords(full_text)
        commit_keywords.append(keywords)

    for i in range(n):
        if i in used:
            continue

        group_indices = [i]
        used.add(i)
        changed = True

        while changed:
            changed = False
            current_group_keywords = set()
            for idx in group_indices:
                current_group_keywords.update(commit_keywords[idx])

            for j in range(n):
                if j in used:
                    continue
                if commits[j]["repo"] != commits[i]["repo"]:
                    continue

                j_keywords = commit_keywords[j]
                if not j_keywords:
                    continue

                intersection = current_group_keywords & set(j_keywords)
                if len(intersection) >= 1:
                    group_indices.append(j)
                    used.add(j)
                    changed = True

        group_commits = [commits[idx] for idx in group_indices]
        group_name = generate_group_name(group_commits)
        groups.append({"name": group_name, "commits": group_commits})

    groups.sort(key=lambda g: len(g["commits"]), reverse=True)
    return groups


def generate_changelog():
    try:
        tz = datetime.timezone(datetime.timedelta(hours=8))
        now = datetime.datetime.now(tz)
        since_date = now - datetime.timedelta(hours=24)

        logger.info(f"Time range: {since_date.strftime('%Y-%m-%d %H:%M')} ~ {now.strftime('%Y-%m-%d %H:%M')} (UTC+8)")

        all_commits = []

        for repo in REPOS:
            repo_dir = REPOS_DIR / repo["name"]
            if not repo_dir.exists():
                logger.warning(f"Repository directory does not exist: {repo_dir}")
                continue

            try:
                commits = get_commits_since(repo_dir, since_date)
                logger.info(f"  {repo['name']}: {len(commits)} commits")

                for commit in commits:
                    commit["repo"] = repo["name"]
                    commit["body"] = get_commit_body(repo_dir, commit["hash"])
                    commit["files"] = get_commit_files(repo_dir, commit["hash"])
                    commit["category"] = classify_commit(commit, repo["name"])
                    all_commits.append(commit)
            except Exception as e:
                logger.error(f"Failed to process repository {repo['name']}")
                logger.error(f"  Error: {str(e)}")
                continue

        total = len(all_commits)
        logger.info(f"Total: {total} commits")

        significant = []
        category_counts = defaultdict(int)
        for c in all_commits:
            try:
                if is_trivial(c, c["repo"]):
                    continue
                if is_significant(c, c["repo"]):
                    significant.append(c)
                    category_counts[c["category"]] += 1
            except Exception as e:
                logger.error(f"Failed to classify commit: {c.get('hash', 'unknown')}")
                logger.error(f"  Error: {str(e)}")
                continue

        logger.info(f"Significant commits after filtering: {len(significant)}")
        for cat, count in sorted(category_counts.items()):
            logger.info(f"  {cat}: {count}")

        if not significant:
            content = "No significant changes in the past 24 hours.\n"
        else:
            content = f"# FreeBSD Changelog\n\n"

            content += f"**Date**: {now.strftime('%Y-%m-%d')}\n\n"
            content += f"**Time Range**: {since_date.strftime('%Y-%m-%d %H:%M')} to {now.strftime('%Y-%m-%d %H:%M')} (UTC+8)\n\n"
            content += f"**Statistics**: {len(significant)} significant changes\n\n"

            security_commits = [c for c in significant if c["category"] == "security"]
            stability_commits = [c for c in significant if c["category"] == "stability"]
            feature_commits = [c for c in significant if c["category"] == "feature"]
            performance_commits = [c for c in significant if c["category"] == "performance"]
            dependency_commits = [c for c in significant if c["category"] == "dependency"]
            refactor_commits = [c for c in significant if c["category"] == "refactor"]
            test_commits = [c for c in significant if c["category"] == "test"]
            doc_commits = [c for c in significant if c["category"] == "documentation"]
            todo_commits = [c for c in significant if c["category"] == "todo"]

            sections_config = [
                ("🔒 Security Updates", security_commits),
                ("🛡️ Stability Fixes", stability_commits),
                ("✨ New Features", feature_commits),
                ("⚡ Performance Improvements", performance_commits),
                ("📦 Dependency Updates", dependency_commits),
                ("🔧 Code Refactoring", refactor_commits),
                ("🧪 Testing Improvements", test_commits),
                ("📝 Documentation Updates", doc_commits),
            ]

            MAX_ITEMS_PER_SECTION = 6
            MAX_NOTEWORTHY = 3

            def write_section(title, commits_list):
                if not commits_list:
                    return ""
                content_block = f"## {title}\n\n"
                groups = group_related(commits_list)

                item_count = 0
                for group in groups:
                    if item_count >= MAX_ITEMS_PER_SECTION:
                        break

                    group_name = group["name"]
                    group_commits = group["commits"]
                    has_multiple = len(group_commits) > 1

                    if has_multiple:
                        content_block += f"### {group_name}\n\n"

                    for commit in group_commits:
                        if item_count >= MAX_ITEMS_PER_SECTION:
                            break
                        content_block += f"- **[{commit['repo']}]** {generate_summary(commit, commit['repo'])} — *{commit['author']}*\n"
                        item_count += 1

                    if has_multiple and item_count < MAX_ITEMS_PER_SECTION:
                        content_block += "\n"

                content_block += "\n"
                return content_block

            result = content

            for title, commits_list in sections_config:
                result += write_section(title, commits_list)

            noteworthy_commits = []
            if todo_commits:
                noteworthy_commits.extend(todo_commits)

            security_and_stability = security_commits + stability_commits
            if security_and_stability:
                noteworthy_commits.extend(security_and_stability)

            if noteworthy_commits:
                result += "## ⚠️ Noteworthy\n\n"
                for commit in noteworthy_commits[:MAX_NOTEWORTHY]:
                    summary = generate_summary(commit, commit["repo"])
                    reason = "contains TODO/FIXME" if commit["category"] == "todo" else "important security or stability fix"
                    result += f"- **[{commit['repo']}]** {summary} — {reason}\n"
                result += "\n"

            content = result

        try:
            OUTPUT_DIR.mkdir(exist_ok=True)
            output_file = OUTPUT_DIR / f"{now.strftime('%Y-%m-%d')}.md"
            output_file.write_text(content, encoding="utf-8")
            logger.info(f"Changelog generated successfully: {output_file}")
            return output_file
        except IOError as e:
            logger.error(f"Failed to write changelog file: {output_file}")
            logger.error(f"  I/O Error: {str(e)}")
            raise
        except PermissionError as e:
            logger.error(f"Permission denied when writing changelog file: {output_file}")
            logger.error(f"  Error: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error writing changelog file: {output_file}")
            logger.error(f"  Error: {str(e)}")
            raise
    except Exception as e:
        logger.error(f"Failed to generate changelog")
        logger.error(f"  Error: {str(e)}")
        raise


def main():
    try:
        logger.info("=== FreeBSD Changelog Generator ===")
        logger.info("Starting changelog generation process...")

        logger.info("[1/2] Preparing repositories...")
        init_repos()

        logger.info("[2/2] Analyzing commits and generating report...")
        output_file = generate_changelog()

        logger.info(f"=== Done ===")
        logger.info(f"Changelog successfully generated: {output_file}")
        return output_file
    except KeyboardInterrupt:
        logger.warning("Operation interrupted by user (Ctrl+C)")
        print("\n\nOperation interrupted by user.")
        sys.exit(1)
    except Exception as e:
        logger.error(f"An unexpected error occurred during changelog generation")
        logger.error(f"  Error type: {type(e).__name__}")
        logger.error(f"  Error message: {str(e)}")
        logger.exception("Traceback:", exc_info=True)
        print("\n\n❌ An unexpected error occurred:")
        print(f"  Error: {str(e)}")
        print("  Please check the log file for more details: changelog_generator.log")
        sys.exit(1)


if __name__ == "__main__":
    main()
