import re
from .config import (
    TRIVIAL_PATTERNS,
    SECURITY_PATTERNS,
    STABILITY_PATTERNS,
    FEATURE_PATTERNS,
    DEPENDENCY_PATTERNS,
    TODO_PATTERNS,
    CATEGORY_ORDER,
)

CATEGORY_PATTERNS = {
    "security": SECURITY_PATTERNS,
    "stability": STABILITY_PATTERNS,
    "feature": FEATURE_PATTERNS,
    "dependency": DEPENDENCY_PATTERNS,
}


def is_trivial(commit, repo_name):
    category = classify_commit(commit, repo_name)
    if category in ("security", "stability"):
        return False

    message = commit["message"]
    lower_msg = message.lower()
    body = commit.get("body", "")
    lower_body = body.lower()
    full_lower = lower_msg + "\n" + lower_body

    for pat in TRIVIAL_PATTERNS:
        if pat.search(message):
            return True

    if repo_name == "freebsd-ports":
        ports_trivial_patterns = [
            r"bump\s+portrevision",
            r"portrevision\s+bump",
            r"pkg-plist",
            r"\bplist\b",
            r"mark\s+broken",
            r"mark\s+as\s+broken",
            r"mark\s+deprecated",
            r"chase",
            r"bump\s+after",
            r"bump\s+following",
            r"remove\s+empty",
            r"delete\s+unused",
        ]
        for pat in ports_trivial_patterns:
            if re.search(pat, full_lower):
                return True

    if repo_name == "freebsd-doc":
        doc_trivial_indicators = [
            "translation",
            "translate",
            "zh-cn",
            "zh_cn",
            "ja",
            "de",
            "fr",
            "format",
            "typo",
            "spelling",
            "grammar",
            "reorder",
            "reorganize",
        ]
        has_new_content = bool(re.search(
            r"\b(add|new|create|introduce|initial)\s+(chapter|section|document|doc|page|guide|tutorial|article)\b",
            full_lower
        ))
        if has_new_content:
            return False
        for ind in doc_trivial_indicators:
            if ind in full_lower:
                return True

    files = commit.get("files", [])
    if len(files) == 1:
        f = files[0].lower()
        single_file_trivial = (
            f.endswith("/makefile") or f == "makefile"
            or f.endswith(".mk")
            or f.endswith("/pkg-plist") or f.endswith("pkg-plist")
            or f.endswith(".po") or f.endswith(".pot")
        )
        if single_file_trivial:
            for pat in TRIVIAL_PATTERNS:
                if pat.search(message):
                    return True
            if repo_name == "freebsd-ports":
                if ("bump" in lower_msg and "portrevision" in lower_msg):
                    return True
                if "pkg-plist" in lower_msg or "plist" in lower_msg:
                    return True

    return False


def _match_category(full_text, patterns):
    for pat in patterns:
        if pat.search(full_text):
            return True
    return False


def classify_commit(commit, repo_name):
    message = commit["message"]
    body = commit.get("body", "")
    full_text = message + "\n" + body

    for cat in CATEGORY_ORDER:
        patterns = CATEGORY_PATTERNS.get(cat, [])
        if _match_category(full_text, patterns):
            return cat

    if _match_category(full_text, TODO_PATTERNS):
        return "todo"

    return "other"


def get_all_categories(commit, repo_name):
    message = commit["message"]
    body = commit.get("body", "")
    full_text = message + "\n" + body
    categories = []

    for cat in CATEGORY_ORDER:
        patterns = CATEGORY_PATTERNS.get(cat, [])
        if _match_category(full_text, patterns):
            categories.append(cat)

    if _match_category(full_text, TODO_PATTERNS):
        categories.append("todo")

    return categories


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

    if len(files) > 5:
        return True

    return False
