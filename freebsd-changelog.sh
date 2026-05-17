#!/bin/bash

set -e

REPOS_DIR="freebsd-repos"
REPOSITORIES=(
    "https://github.com/freebsd/freebsd-src.git"
    "https://github.com/freebsd/freebsd-doc.git"
    "https://github.com/freebsd/freebsd-ports.git"
)

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

filter_critical() {
    local subject="$1"
    local body="$2"
    local combined="$subject $body"

    if echo "$combined" | grep -qiE "(^[[:space:]]*update|^[[:space:]]*bump.*revision|^[[:space:]]*Update to|trivial|minor|typo|doc.*update|update.*doc|whitespace|copyright|flake)"; then
        return 1
    fi

    if echo "$subject" | grep -qiE "^\*\*.*\*\*: .*update"; then
        return 1
    fi

    if echo "$combined" | grep -qiE "(fix.*build.*on.*[a-z0-9]+$|fix.*build.*[a-z0-9]+$)"; then
        return 1
    fi

    return 0
}

get_commits_from_repo() {
    local repo_path="$1"
    local since_date="$2"
    local -a important=()
    local -a stability=()
    local -a security=()
    local -a attention=()

    if [ ! -d "$repo_path" ]; then
        return
    fi

    cd "$repo_path"

    while IFS= read -r line; do
        [ -z "$line" ] && continue

        local commit_hash=$(echo "$line" | awk '{print $1}')
        local commit_subject=$(echo "$line" | awk '{$1=""; print $0}' | sed 's/^ //')
        local commit_body=$(git log -1 --format="%b" "$commit_hash" 2>/dev/null || echo "")

        if ! filter_critical "$commit_subject" "$commit_body"; then
            continue
        fi

        local full_info="${commit_hash}: ${commit_subject}"

        if echo "$commit_subject $commit_body" | grep -qiE "(add.*new.*port|new.*capability|implement|introduce.*feature|break.*change|critical.*fix)"; then
            important+=("$full_info")
        elif echo "$commit_subject $commit_body" | grep -qiE "(cve|panic|assert|revert|incident)"; then
            security+=("$full_info")
        elif echo "$commit_subject $commit_body" | grep -qiE "(fix.*crash|fix.*bug|security.*fix)"; then
            stability+=("$full_info")
        elif echo "$commit_subject $commit_body" | grep -qiE "(todo|skip.*test|release.*risk|regression)"; then
            attention+=("$full_info")
        fi
    done < <(git log --since="$since_date" --format="%H %s" --no-merges 2>/dev/null || true)

    cd "$SCRIPT_DIR"

    printf "IMPORTANT\n"
    for c in "${important[@]}"; do
        printf '%s\n' "$c"
    done

    printf "STABILITY\n"
    for c in "${stability[@]}"; do
        printf '%s\n' "$c"
    done

    printf "SECURITY\n"
    for c in "${security[@]}"; do
        printf '%s\n' "$c"
    done

    printf "ATTENTION\n"
    for c in "${attention[@]}"; do
        printf '%s\n' "$c"
    done
}

generate_report() {
    cd "$SCRIPT_DIR"

    local current_date=$(TZ='Asia/Shanghai' date '+%Y-%m-%d')
    local since_date=$(TZ='Asia/Shanghai' date -d '24 hours ago' '+%Y-%m-%d %H:%M:%S')
    local output_file="${SCRIPT_DIR}/${current_date}.md"

    local -a important_all=()
    local -a stability_all=()
    local -a security_all=()
    local -a attention_all=()

    local current_category=""

    for repo_url in "${REPOSITORIES[@]}"; do
        local repo_name=$(basename "$repo_url" .git)
        local repo_path="${SCRIPT_DIR}/${REPOS_DIR}/${repo_name}"

        if [ ! -d "$repo_path" ]; then
            echo "Cloning repository: $repo_name"
            mkdir -p "${SCRIPT_DIR}/${REPOS_DIR}"
            git clone --depth 100 "$repo_url" "$repo_path" >/dev/null 2>&1 || {
                echo "Warning: Failed to clone $repo_name"
                continue
            }
        else
            echo "Updating repository: $repo_name"
            cd "$repo_path"
            git fetch --all >/dev/null 2>&1 || true
            git reset --hard origin/main >/dev/null 2>&1 || {
                git reset --hard origin/master >/dev/null 2>&1 || true
            }
            cd "$SCRIPT_DIR"
        fi

        while IFS= read -r line; do
            case "$line" in
                IMPORTANT)
                    current_category="important"
                    ;;
                STABILITY)
                    current_category="stability"
                    ;;
                SECURITY)
                    current_category="security"
                    ;;
                ATTENTION)
                    current_category="attention"
                    ;;
                *)
                    if [ -n "$current_category" ] && [ -n "$line" ]; then
                        case "$current_category" in
                            important)
                                important_all+=("$line")
                                ;;
                            stability)
                                stability_all+=("$line")
                                ;;
                            security)
                                security_all+=("$line")
                                ;;
                            attention)
                                attention_all+=("$line")
                                ;;
                        esac
                    fi
                    ;;
            esac
        done < <(get_commits_from_repo "$repo_path" "$since_date")
    done

    local total_items=$((${#important_all[@]} + ${#stability_all[@]} + ${#security_all[@]} + ${#attention_all[@]}))

    {
        echo "# FreeBSD 变更日志摘要"
        echo ""
        echo "**覆盖时间范围**: ${since_date} 至 $(TZ='Asia/Shanghai' date '+%Y-%m-%d %H:%M:%S') (Asia/Shanghai)"
        echo ""
        echo "**涉及仓库**:"
        echo "- freebsd-src"
        echo "- freebsd-doc"
        echo "- freebsd-ports"
        echo ""

        if [ $total_items -eq 0 ]; then
            echo "过去 24 小时内无重大变更记录。"
        else
            if [ ${#important_all[@]} -gt 0 ]; then
                echo "## 重要合并"
                echo ""
                for commit in "${important_all[@]}"; do
                    echo "- ${commit}"
                done
                echo ""
            fi

            if [ ${#stability_all[@]} -gt 0 ]; then
                echo "## 稳定性与可靠性"
                echo ""
                for commit in "${stability_all[@]}"; do
                    echo "- ${commit}"
                done
                echo ""
            fi

            if [ ${#security_all[@]} -gt 0 ]; then
                echo "## 安全与依赖"
                echo ""
                for commit in "${security_all[@]}"; do
                    echo "- ${commit}"
                done
                echo ""
            fi

            if [ ${#attention_all[@]} -gt 0 ]; then
                echo "## 需要关注"
                echo ""
                for commit in "${attention_all[@]}"; do
                    echo "- ${commit}"
                done
                echo ""
            fi
        fi

        echo "---"
        echo "*本报告由 FreeBSD Changelog 工具自动生成*"
    } > "$output_file"

    echo "报告已生成: $output_file"
}

main() {
    echo "开始生成 FreeBSD 变更日志..."
    echo ""

    generate_report

    echo ""
    echo "完成!"
}

main
