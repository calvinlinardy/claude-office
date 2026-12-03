# Claude Office: share your plan usage (5-hour session + weekly) with the office.
# Paste these two lines into your status line script, right after it reads its input:  input=$(cat)
# Claude Code includes `rate_limits` in the status line JSON for Pro and Max plans. This saves it to
# ~/.claude/office-usage.json, which the office reads. It doesn't change what your status line shows.
office_usage=$(printf '%s' "$input" | jq -c 'select(.rate_limits) | {at: (now|floor), rate_limits}' 2>/dev/null)
[ -n "$office_usage" ] && printf '%s\n' "$office_usage" > "$HOME/.claude/office-usage.json.$$" && mv "$HOME/.claude/office-usage.json.$$" "$HOME/.claude/office-usage.json"
