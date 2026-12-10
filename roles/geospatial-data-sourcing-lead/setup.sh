#!/usr/bin/env bash
# Idempotent setup for Magellan, the Geospatial Data Sourcing Lead agent bundle. Safe to re-run.
# Usage: ./setup.sh [target-project-dir]   (default: current directory)
set -u
here="$(cd "$(dirname "$0")" && pwd)"
target="${1:-$PWD}"
mkdir -p "$target" && target="$(cd "$target" && pwd)"
ok()   { printf '  \033[32mok\033[0m   %s\n' "$1"; }
miss() { printf '  \033[33mmiss\033[0m %s\n' "$1"; }
have() { command -v "$1" >/dev/null 2>&1; }
# Bundle paths -> where they land in the target project
rewrite() {
  sed -E 's#(^|[ `("])kb/#\1.geosourcing/kb/#g;
          s#(^|[ `("])tools/tool-map\.md#\1.geosourcing/tools/tool-map.md#g;
          s#(^|[ `("])role-profile\.md#\1.geosourcing/role-profile.md#g;
          s#(^|[ `("])mcp/geo-sourcing-kit/#\1.geosourcing/mcp/geo-sourcing-kit/#g;
          s#(^|[ `("])\.mcp\.optional\.json#\1.geosourcing/.mcp.optional.json#g' "$1"
}

echo "Magellan (Geospatial Data Sourcing Lead) -> $target"
echo
echo "Prerequisites"
for t in python3 git duckdb psql node npx uvx; do
  have "$t" && ok "$t" || miss "$t"
done
if have pipx; then ok "pipx"
elif python3 -m pip --version >/dev/null 2>&1; then ok "pip (pipx not found; brew install pipx is preferred)"
else miss "pipx / pip"
fi
have ogr2ogr && have gdalinfo && ok "GDAL/OGR ($(gdalinfo --version 2>/dev/null | cut -d, -f1))" \
  || miss "GDAL/OGR ogr2ogr, gdalinfo (brew install gdal, or conda-forge gdal)"
have osmium && ok "osmium" || miss "osmium (brew install osmium-tool)"
have osm2pgsql && ok "osm2pgsql" || miss "osm2pgsql (optional: loading OSM into PostGIS; brew install osm2pgsql)"
have overturemaps && ok "overturemaps CLI" || miss "overturemaps CLI (pip install overturemaps, or run it as: uvx overturemaps)"
have docker && ok "docker (optional: Pelias, Valhalla, Martin, Hootenanny)" || miss "docker (optional)"
have qgis_process && ok "qgis_process (optional)" || miss "qgis_process (optional: headless QGIS algorithms)"
have tippecanoe && ok "tippecanoe (optional)" || miss "tippecanoe (optional: vector tiles; brew install tippecanoe)"

echo "geo-sourcing-kit (gsk, gsk-mcp)"
if have gsk-mcp && have gsk; then ok "gsk and gsk-mcp already installed"
else
  # Build from a temporary copy so no build/ or *.egg-info is left in the bundle.
  src="$(mktemp -d)"; cp -R "$here/mcp/geo-sourcing-kit" "$src/"
  rm -rf "$src/geo-sourcing-kit/tests" "$src"/geo-sourcing-kit/*.egg-info "$src/geo-sourcing-kit/build"
  kit="geo-sourcing-kit[match] @ file://$src/geo-sourcing-kit"
  if have pipx; then
    pipx install --force "$kit" >/dev/null 2>&1 && ok "installed with pipx" || miss "pipx install failed: pipx install '$here/mcp/geo-sourcing-kit[match]'"
  elif have uv; then
    uv tool install --force "$kit" >/dev/null 2>&1 && ok "installed with uv tool" || miss "uv tool install failed: uv tool install '$here/mcp/geo-sourcing-kit[match]'"
  else
    python3 -m pip install --user "$kit" >/dev/null 2>&1 && ok "installed with pip --user" \
      || miss "install failed: pipx install '$here/mcp/geo-sourcing-kit[match]' (pip --user is refused on externally managed Pythons)"
  fi
  rm -rf "$src"
  have gsk-mcp || miss "gsk-mcp is not on PATH: add the pipx/uv/pip bin directory (pipx ensurepath or uv tool update-shell)"
fi

echo "Skills -> $target/.claude/skills"
mkdir -p "$target/.claude/skills"
n=0
for d in "$here"/skills/*/; do
  name="$(basename "$d")"; mkdir -p "$target/.claude/skills/$name"
  rewrite "$d/SKILL.md" > "$target/.claude/skills/$name/SKILL.md" && n=$((n + 1))
done
ok "$n skills copied (kb paths -> .geosourcing/kb/)"

echo "Knowledge base and role files -> $target/.geosourcing"
mkdir -p "$target/.geosourcing/mcp/geo-sourcing-kit"
rm -rf "$target/.geosourcing/kb" "$target/.geosourcing/tools"
cp -R "$here/kb" "$here/tools" "$here/role-profile.md" "$here/.mcp.optional.json" "$target/.geosourcing/" \
  && ok "kb ($(ls "$here/kb" | wc -l | tr -d ' ') files), tools, role-profile.md, .mcp.optional.json"
for f in README.md SKILL.md TEST.md; do
  [ -f "$here/mcp/geo-sourcing-kit/$f" ] && cp "$here/mcp/geo-sourcing-kit/$f" "$target/.geosourcing/mcp/geo-sourcing-kit/"
done
ok "gsk docs -> .geosourcing/mcp/geo-sourcing-kit/"

echo "Source compliance register -> $target/sources"
mkdir -p "$target/sources/terms" "$target/sources/memos"
[ -f "$target/sources/register.json" ] && ok "sources/register.json exists (kept)" \
  || ok "sources/ ready (gsk register add creates register.json)"

echo "MCP config and CLAUDE.md"
if [ -f "$target/.mcp.json" ]; then
  miss "$target/.mcp.json exists: merge entries from $here/.mcp.json by hand"
else
  cp "$here/.mcp.json" "$target/.mcp.json" && ok "wrote $target/.mcp.json"
fi
if [ -f "$target/CLAUDE.md" ]; then
  miss "$target/CLAUDE.md exists: append $here/CLAUDE.md to it by hand"
else
  rewrite "$here/CLAUDE.md" | sed 's#`skills/` (installed to `.claude/skills/`)#`.claude/skills/`#' \
    > "$target/CLAUDE.md" && ok "wrote $target/CLAUDE.md"
fi

echo
echo "Next:"
echo "  - postgres server: set POSTGRES_HOST/PORT/DATABASE/USER/PASSWORD for a SELECT-only role (default user gsl_agent_ro)."
echo "  - github server: set GITHUB_PAT, or swap in the GitHub connector."
echo "  - Optional servers (BigQuery, Snowflake, QGIS, STAC, Planet, Airflow, dbt, ...) are in .geosourcing/.mcp.optional.json."
echo "  - Start Claude Code in $target and run /mcp to check the servers."
