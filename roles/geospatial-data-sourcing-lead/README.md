# Magellan: Geospatial Data Sourcing Lead agent bundle

Produced by the `jd-to-agent` meta-skill from the internal "Geospatial Data Sourcing Lead (Digital
Cartographer)" job description, including its legal appendix, plus 8 comparison postings for map and
places data sourcing, licensing and conflation roles (2026-12-10). Hand this folder to a fresh Claude
Code session and it works as Magellan, a senior lead who finds, vets, licenses, conflates and
quality-scores place data, with lawful provenance first.

## What's inside
| Part | Count | Where |
|---|---|---|
| Role profile (9 postings, frequency table, tiers, duties) | 1 | `role-profile.md` |
| Knowledge base | 15 files + index | `kb/` |
| Tool map (tool → MCP / CLI / built / skip decision) | 54 tools mapped, plus libraries, formats and standards listed for KB only | `tools/tool-map.md` |
| MCP config | 7 servers + 20 optional | `.mcp.json`, `.mcp.optional.json` |
| Built MCP + CLI (gaps no maintained server covers) | 1 kit, 16 MCP tools, 78 tests passing | `mcp/geo-sourcing-kit/` (`gsk`, `gsk-mcp`) |
| Role skills | 15 | `skills/` |
| Persona and rules | 1 | `CLAUDE.md` |
| Acceptance trace and gaps | see file | `acceptance.md` |

The kit covers: license string → risk tier, the source compliance register with the JD's 7 intake
questions and sign-off rules, ATTRIBUTION.md generation, Wayback CDX dating, ArcGIS REST / Socrata /
CKAN portal sweeps, robots-aware schema.org JSON-LD extraction, spatially blocked candidate matching,
and ISO 19157 audit sampling and scoring with Wilson intervals. Test plan and results:
`mcp/geo-sourcing-kit/TEST.md`.

## Load it into a session
```bash
# from the project you want Magellan to work in
/path/to/roles/geospatial-data-sourcing-lead/setup.sh "$PWD"
claude            # CLAUDE.md, skills and .mcp.json are picked up; run /mcp to check the servers
```
`setup.sh` is safe to re-run. It:
- checks prerequisites: python3, pipx/pip, git, duckdb, psql, GDAL/OGR, osmium, node/npx, uvx and the
  `overturemaps` CLI (suggests `pip install overturemaps`); docker, osm2pgsql, qgis_process and
  tippecanoe are reported as optional;
- installs `geo-sourcing-kit` with pipx (or `uv tool`, or `pip --user`), building from a temporary
  copy so nothing is written into the bundle;
- copies the skills to `.claude/skills/` with KB paths rewritten to `.geosourcing/kb/`, and the KB,
  tool map, role profile, `.mcp.optional.json` and kit docs to `.geosourcing/`;
- creates `sources/` (with `terms/` and `memos/`) for the compliance register, which
  `gsk register add` writes to `sources/register.json`;
- writes `.mcp.json` and `CLAUDE.md` only if they don't exist (otherwise it tells you to merge).

Then: set `POSTGRES_HOST/PORT/DATABASE/USER/PASSWORD` for a SELECT-only PostGIS role (default user
`gsl_agent_ro`), set `GITHUB_PAT` or use the GitHub connector, and copy any optional servers you
need from `.mcp.optional.json`. In Claude (web/desktop), BigQuery, Snowflake, MotherDuck, Felt,
Atlassian, Notion, Google Drive, Dagster+, AWS and the NPI Registry are also available as connectors.

To load it by hand instead: copy `skills/*` to `~/.claude/skills/` or the project's `.claude/skills/`,
merge `.mcp.json`, install the kit with `pipx install ./mcp/geo-sourcing-kit`, and open the session
in this folder so `CLAUDE.md` loads.

## Defaults chosen
- **Role reading.** The target JD asks for a hybrid the comparison postings split in two: five are
  sourcing, licensing and partnership roles, three are places data engineering or ML roles. The bundle
  follows the target and weights both halves equally (`role-profile.md`). Legal work is first-line
  spotting and briefing counsel, never legal advice.
- **Risk tiers.** The JD appendix tiers are enforced as written: red sources are never used, yellow
  sources need counsel sign-off with a risk memo, green sources need the Sourcing Lead's sign-off. Every
  collecting skill routes through `source-intake-review` and `gsk register`.
- **ODbL.** The ODbL strategy (collective database vs. accepting share-alike) is left to leadership, as
  the JD says. Until they decide, OSM-derived and other ODbL layers stay in separate tables, tilesets and
  API fields; a merged OSM + proprietary table is treated as a Derivative Database and escalated; CC
  BY-SA data (Mapillary) never enters proprietary layers (`skills/attribution-and-license-obligations`,
  `kb/05`, `kb/15`). The agent never edits or imports into OSM.
- **MCP servers** (reasons in `tools/tool-map.md`):
  - `duckdb` (official MotherDuck server, in-memory) for Overture GeoParquet and quick spatial SQL;
  - `postgres` (Google MCP Toolbox prebuilt, official) for PostGIS; it has no read-only switch, so it
    points at a SELECT-only role and loads go through ogr2ogr/osm2pgsql. Postgres MCP Pro is optional:
    it has a real read-only mode but its last release is from 2025-05;
  - `fetch` (reference server) to read and keep dated copies of licenses and terms, robots.txt obeyed;
  - `openstreetmap` (cyanheads, community) for Overpass and Nominatim, chosen over stale OSM servers
    because it respects their usage policies; bulk pulls use Geofabrik extracts instead;
  - `wikidata` (official WMDE hosted server) for QIDs and SPARQL;
  - `github` (official remote);
  - `gsk-mcp` (built) for the gaps above.
- **Overture** through the official `overturemaps` CLI plus DuckDB, not the community Overture MCPs,
  because those hide the release version and provenance requires pinning it.
- **Skipped on purpose:** Google Maps, Apple MapKit, Yelp and Mapbox search/geocoding servers and
  connectors (their terms limit caching and ban building competing datasets); the most complete
  Wayback MCP (CC BY-NC-SA, red tier for a commercial team); community GDAL, PostGIS, Earth Engine,
  Mapillary, OpenCorporates and SEC EDGAR wrappers (Bash or `gsk` does the same with fewer risks).
- **Paid or outward-facing actions** (Planet orders, ArcGIS stored geocodes, BigQuery scans, vendor
  contact, accepting terms, publishing tiles or data) always need a person's confirmation.

## Known gaps
Full trace of sample tasks to skills, KB and tools, and the gaps list with proposed fixes, is in
`acceptance.md`. In short:
- Human-only steps stay human: counsel sign-off on yellow sources, vendor negotiation and signature,
  field and phone verification, OSM imports, and leadership decisions (ODbL strategy, licensed-data
  budget, retaining counsel).
- Not exercised live: `gsk jsonld` against a real business site (register the site first) and the
  optional servers (QGIS, Planet, STAC, Airflow/Dagster, dbt, warehouses), which need accounts or local
  installs. ArcGIS Pro automation is Windows-only.
- Local tooling on the build machine lacked GDAL/OGR, osmium, osm2pgsql, qgis_process and tippecanoe;
  commands for them come from official docs, not from runs here.
- Items the KB could not verify are marked `(verify)` in each file; re-check them before relying on them.
- Out of scope: automotive map standards (NDS, ADASIS, Lanelet2, OpenDRIVE), reseller partner
  programs, certifications.
