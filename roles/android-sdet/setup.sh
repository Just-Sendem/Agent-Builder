#!/usr/bin/env bash
# Idempotent setup for the Android SDET agent bundle. Safe to re-run.
set -u
here="$(cd "$(dirname "$0")" && pwd)"
target="${1:-$PWD}"          # project to equip (default: current directory)
ok()   { printf '  \033[32mok\033[0m   %s\n' "$1"; }
miss() { printf '  \033[33mmiss\033[0m %s\n' "$1"; }

echo "Prerequisites"
for t in java adb emulator node npx python3 git; do
  command -v "$t" >/dev/null 2>&1 && ok "$t" || miss "$t"
done
[ -n "${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}" ] && ok "ANDROID_HOME=${ANDROID_HOME:-$ANDROID_SDK_ROOT}" || miss "ANDROID_HOME not set"
command -v gcloud >/dev/null 2>&1 && ok "gcloud (Firebase Test Lab)" || miss "gcloud (only needed for Test Lab)"
command -v appium >/dev/null 2>&1 && ok "appium" || miss "appium (npm i -g appium && appium driver install uiautomator2)"
[ -e /dev/kvm ] && ok "/dev/kvm (fast emulators)" || miss "/dev/kvm (Linux only; macOS/Windows use HVF/WHPX)"

echo "android-test-kit"
if command -v atk-mcp >/dev/null 2>&1; then ok "atk-mcp already installed"
else
  if command -v pipx >/dev/null 2>&1; then pipx install "$here/mcp/android-test-kit" >/dev/null && ok "installed with pipx"
  else python3 -m pip install --user "$here/mcp/android-test-kit" >/dev/null && ok "installed with pip --user" || miss "install failed: pip install $here/mcp/android-test-kit"
  fi
fi

echo "Skills -> $target/.claude/skills"
mkdir -p "$target/.claude/skills"
for d in "$here"/skills/*/; do
  name="$(basename "$d")"; mkdir -p "$target/.claude/skills/$name"
  sed 's#`kb/#`.sdet/kb/#g' "$d/SKILL.md" > "$target/.claude/skills/$name/SKILL.md"
done
ok "$(ls "$here/skills" | wc -l | tr -d ' ') skills copied"

echo "Knowledge base and role files -> $target/.sdet"
mkdir -p "$target/.sdet"
cp -R "$here/kb" "$here/tools" "$here/role-profile.md" "$target/.sdet/" && ok "copied"

echo "MCP config"
if [ -f "$target/.mcp.json" ]; then
  miss "$target/.mcp.json exists: merge entries from $here/.mcp.json by hand"
else
  cp "$here/.mcp.json" "$target/.mcp.json" && ok "wrote $target/.mcp.json"
fi
if [ ! -f "$target/CLAUDE.md" ]; then
  sed 's#`kb/#`.sdet/kb/#g; s#`tools/#`.sdet/tools/#g; s#`role-profile.md`#`.sdet/role-profile.md`#g' \
    "$here/CLAUDE.md" > "$target/CLAUDE.md" && ok "wrote $target/CLAUDE.md"
else
  miss "$target/CLAUDE.md exists: append $here/CLAUDE.md to it by hand"
fi
echo
echo "Remote servers (Atlassian, BrowserStack, GitHub) sign in on first use; run /mcp in Claude Code."
echo "In Claude, BrowserStack, Atlassian, Bitrise and CircleCI are also available as connectors."
