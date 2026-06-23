import re
from pathlib import Path

BASE_DIR = Path(__file__).parent.parent
REPOS_DIR = BASE_DIR / "repos"
OUTPUT_DIR = BASE_DIR / "output"

REPOS = [
    {"url": "https://github.com/freebsd/freebsd-src", "name": "freebsd-src"},
    {"url": "https://github.com/freebsd/freebsd-doc", "name": "freebsd-doc"},
    {"url": "https://github.com/freebsd/freebsd-ports", "name": "freebsd-ports"},
]

TRIVIAL_PATTERNS = [
    re.compile(r"^\s*(fix|correct|cleanup|style|whitespace|spelling|typo)\s+(a\s+)?(typo|spelling|comment|whitespace|style)\b", re.I),
    re.compile(r"^\s*remove\s+(trailing\s+)?whitespace", re.I),
    re.compile(r"^\s*fix\s+indent(ation)?", re.I),
    re.compile(r"^\s*minor\s+(fix|tweak|adjustment|cleanup)", re.I),
    re.compile(r"^\s*format\s+fix\b", re.I),
    re.compile(r"^\s*formatting\s+fix\b", re.I),
    re.compile(r"^\s*reformat\b", re.I),
    re.compile(r"^\s*beautify\b", re.I),
    re.compile(r"^\s*update\s+comment\b", re.I),
    re.compile(r"^\s*fix\s+comment\b", re.I),
    re.compile(r"^\s*doc\s+update\b", re.I),
    re.compile(r"^\s*documentation\s+update\b", re.I),
    re.compile(r"^\s*remove\s+trailing\s+newline\b", re.I),
    re.compile(r"^\s*add\s+newline\b", re.I),
    re.compile(r"^\s*line\s+ending\b", re.I),
    re.compile(r"^\s*crlf\b", re.I),
    re.compile(r"^\s*style\s+fix\b", re.I),
    re.compile(r"^\s*lint\s+fix\b", re.I),
    re.compile(r"^\s*coding\s+style\b", re.I),
    re.compile(r"^\s*translation\s+update\b", re.I),
    re.compile(r"^\s*update\s+zh[-_]cn", re.I),
    re.compile(r"^\s*update\s+zh_cn\.utf-8", re.I),
    re.compile(r"^\s*po\s+update\b", re.I),
    re.compile(r"^\s*pot\s+update\b", re.I),
    re.compile(r"^\s*punctuation\s+fix\b", re.I),
    re.compile(r"^\s*grammar\s+fix\b", re.I),
]

SECURITY_PATTERNS = [
    re.compile(r"\b(security|cve-\d{4}-\d+|vulnerability|exploit|exploit\s+mitigation|overflow|buffer\s+overflow|integer\s+overflow|heap\s+overflow|stack\s+overflow|format\s+string|use[-\s]after[-\s]free|uaf|double\s+free|out-of-bounds|privilege\s+escalation|sandbox\s+escape|remote\s+code\s+execution|rce|denial\s+of\s+service|dos|sql\s+injection|xss|csrf|path\s+traversal|directory\s+traversal)\b", re.I),
    re.compile(r"\b(freebsd-sa-\d{2}:\d{2}|sa-\d{2}:\d{2}|en-\d{2}:\d{2})", re.I),
    re.compile(r"\b(advisory|security\s+advisory|mitigation|hardening|security\s+fix|security\s+patch)\b", re.I),
    re.compile(r"\b(openssl|openssh|libssl|certificate|tls|ssl)\b", re.I),
]

STABILITY_PATTERNS = [
    re.compile(r"\b(fix|repair|correct|resolve)\b.*\b(bug|crash|panic|deadlock|race|hang|leak|corrupt|regression|assert|fault|failure|broken)\b", re.I),
    re.compile(r"\b(kernel\s+panic|kernel\s+oops|system\s+crash|system\s+hang|watchdog)\b", re.I),
    re.compile(r"\b(race\s+condition|deadlock|live\s+lock|mutex|semaphore|locking)\b", re.I),
    re.compile(r"\b(memory\s+leak|memory\s+corruption|use\s+after\s+free|double\s+free|null\s+pointer\s+dereference)\b", re.I),
    re.compile(r"\b(filesystem\s+corruption|fsck|zfs\s+panic|ufs)\b", re.I),
    re.compile(r"\b(network\s+hang|tcp\s+crash|socket\s+leak)\b", re.I),
    re.compile(r"\b(fix\s+panic|fix\s+crash|fix\s+deadlock|fix\s+race|fix\s+leak)\b", re.I),
    re.compile(r"\b(revert|backout|regression\s+fix)\b", re.I),
    re.compile(r"\b(bug|crash|panic|deadlock|race\s*condition|memory\s*leak|corruption|regression|assertion)\b", re.I),
    re.compile(r"\b(workaround|hotfix)\b", re.I),
]

FEATURE_PATTERNS = [
    re.compile(r"\b(mfc|mfs|vendor\s+import|upgrade\s+vendor|import\s+from)\b", re.I),
    re.compile(r"\b(add\s+new|introduce|implement|initial\s+support|initial\s+import)\b", re.I),
    re.compile(r"\b(new\s+driver|add\s+driver|enable\s+driver)\b", re.I),
    re.compile(r"\b(arm64|riscv|amd64|aarch64)\b", re.I),
    re.compile(r"\b(new\s+syscall|add\s+sysctl)\b", re.I),
    re.compile(r"\b(bump\s+version)\b", re.I),
    re.compile(r"\b(add|introduce|implement|new|support|enable)\b.*\b(feature|support|capability|functionality|driver|sysctl|ioctl|command|option)\b", re.I),
    re.compile(r"\b(merge|import)\b.*\b(from|contrib|vendor)\b", re.I),
    re.compile(r"\b(new|add)\s+(device|driver|arch|platform|syscall)\b", re.I),
]

DEPENDENCY_PATTERNS = [
    re.compile(r"\b(openssl|openssh|zlib|bzip2|xz|zstd|curl|wget|python|perl|ruby|node)\b.*\b(update|upgrade|bump|import)\b", re.I),
    re.compile(r"\b(llvm|clang|gcc|binutils)\b.*\b(update|upgrade|bump|import)\b", re.I),
    re.compile(r"\b(bump\s+port\s+version|update\s+port|upgrade\s+port)\b", re.I),
    re.compile(r"\b(update|upgrade|bump)\b.*\b(to|version|release)\b", re.I),
    re.compile(r"\b(dependency|depend|requires)\b", re.I),
]

TODO_PATTERNS = [
    re.compile(r"\b(TODO|FIXME|XXX|HACK|WORKAROUND)\b"),
    re.compile(r"\b(incomplete|unfinished|temporary|placeholder)\b", re.I),
]

CATEGORY_ORDER = ["security", "stability", "feature", "dependency"]
