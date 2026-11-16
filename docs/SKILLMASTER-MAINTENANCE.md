# Maintaining the Skillmaster integration

This guide describes the implemented import and delivery process. The
[integration review](SKILLMASTER-INTEGRATION.md) records the supplied snapshots;
the [user guide](SKILLMASTER.md) describes their use. Changes to the three
optimisation upstreams follow [UPSTREAM-SYNC.md](UPSTREAM-SYNC.md) separately.

## Ownership and source layout

```text
parsimony/skillmaster/
  __init__.py             catalog API, CLI and explicit execution bridge
  catalog.json            generated discoverable components
  snapshot.json           generated source inventory and findings
  sources/
    andy/                 supplied codex-skills-main tree
    ecc/                  supplied ECC-main tree
    matt/                 supplied skills-main tree
plugin/skills/skillmaster/SKILL.md
plugin/codex-skills/skillmaster/SKILL.md   generated shared-skill copy
scripts/import_skillmaster.py
scripts/document_reference.py
setup.py
```

Maintain the catalog/bridge and router as Parsimony code. Treat the snapshots
as preserved source resources. Put integration advice in the router or guides
instead of silently editing an upstream skill. A deliberate snapshot adaptation
needs a recorded reason and a new inventory that accurately describes it.

The original source directories have no supplied Git revisions. Their byte
inventory is the reproducible source reference. Package versions and declared
licences are metadata, not proof of a particular public repository revision.

## Reproduce the import

The input directory must contain all three expected children:

```text
Skillmaster/
  codex-skills-main/
  ECC-main/
  skills-main/
```

From the Parsimony checkout:

```sh
python3 scripts/import_skillmaster.py /path/to/Skillmaster
python3 scripts/document_reference.py
python3 scripts/generate_plugin.py
python3 -m parsimony skillmaster verify
```

The importer reads all three collections before copying. It compares the bytes
of every candidate file with an existing destination file. **Any difference
causes refusal**, including a legitimate newer source version. There is no
`--force`, `--dry-run`, automatic merge or obsolete-file removal option.

With matching inputs, it can reproduce the JSON metadata and restore missing
files. It copies resource files with `copy2`, including source permission
metadata. It does not execute scripts, fetch repositories or install dependencies.
An interruption during copying can leave a partial resource tree; use the
recorded inventory and a reviewed repair before distributing it.

### Selection rules

- Exclude path components `.DS_Store`, `.git`, `node_modules`, `__pycache__`
  and `.pytest_cache`, plus `.pyc` and `.pyo` files.
- Materialise internal file symlinks and record their original link text.
  External or unsupported symlinks are excluded with a finding. Directory
  symlinks are not a mechanism for importing another tree.
- Catalog canonical `skills/**/SKILL.md` files, and Andy's direct skill
  directories. Translations and host copies remain resources without duplicate
  canonical discovery entries.
- Catalog Markdown under top-level `agents`, `commands`, `rules`, `contexts`
  and `workflows`; supported script extensions under `scripts`; JSON under
  `hooks`. A preserved file outside those rules is not necessarily catalogued.
- Derive descriptions from scalar frontmatter, then a heading or filename.
  The helper reads the metadata needed for discovery; it is not a general
  YAML parser and does not normalise the original skill document.
- Mark Matt's `in-progress` skills experimental and record
  `disable-model-invocation: true`. Preserve other invocation guidance in the
  original files and router.
- Record missing root licence files, unsupported links and missing manifest
  skill references. A skill-root directory containing nested skills is valid.

## Review an updated collection

1. Preserve a clean baseline or isolate unrelated changes. Keep the candidate
   sources outside the live snapshots while reviewing them.
2. Compare source manifests, content, script imports, runtime requirements,
   host assumptions, licences, external calls and state writes. Identify new
   or removed components and collisions. Do not execute an installer as a
   way to discover what it would change.
3. Inspect candidate metadata without copying by calling `collect` directly:

   ```sh
   python3 - <<'PY'
   from pathlib import Path
   from scripts.import_skillmaster import collect
   snapshot, catalog = collect(Path('/path/to/Skillmaster'))
   print(snapshot['file_count'], snapshot['components'])
   print(snapshot['findings'])
   print('components:', len(catalog['entries']))
   PY
   ```

4. Prepare the reviewed resource changes explicitly. The importer will not
   overwrite differing old files for you. Account for every replacement and
   removal, preserve notices, and remove only obsolete resources identified
   by the review. Never use a repository-wide reset to clear the way.
5. Once destination files match the reviewed candidate, rerun the importer
   to reconstruct the inventory and catalog. Resolve any remaining mismatch;
   do not edit hashes simply to make verification pass.
6. Regenerate the router's host copy and documentation. Review current counts,
   examples, invocation flags and metadata. Preserve historical test results
   as historical results and write a new review for the new snapshot.
7. Run relevant validation and distribution checks below before release.

The importer leaves destination files that are no longer present in the input.
They are not automatically listed in the new inventory. A maintainer must
explicitly account for them; a successful `verify` alone does not prove that
an updated tree contains no stale files.

## Data formats

Both JSON files currently use `schema_version: 1`.

### `catalog.json`

| Field | Meaning |
|---|---|
| `snapshot_sha256` | Digest identifying the generated snapshot inventory |
| `entries` | Component records, sorted by ID |
| `entries[].id` | `source:kind:key`; includes bucket/subdirectory names where needed |
| `source`, `kind`, `name`, `description` | Discovery fields; a bare name need not be unique |
| `path` | Resource path relative to the Skillmaster package directory |
| `experimental` | Whether the importer marked this workflow experimental |
| `disable_model_invocation` | Recorded explicit-only frontmatter flag |

Search matches IDs and descriptions, not an independent full-text index.
IDs are exact selectors; the resolver rejects ambiguous names. New code must
not silently change collision priority or execute instruction documents.

### `snapshot.json`

| Field | Meaning |
|---|---|
| `sources` | Original directory names, supplied versions, declared licences and root-licence presence |
| `sha256` | SHA-256 of `json.dumps(files, sort_keys=True).encode()` using the importer's default JSON formatting |
| `file_count`, `bytes` | Number and total size of retained resources |
| `components` | Counts by discoverable kind |
| `findings` | Source completeness or import findings |
| `files[].source`, `path` | Source collection and relative original path |
| `files[].bytes`, `sha256` | Source length and content digest |
| `files[].executable` | Whether the original mode had an executable bit |
| `files[].materialized_symlink` | Original link text when an internal file link was materialised |

`verify` checks listed file bytes. It does not recompute the inventory digest,
validate publisher identity, compare every metadata field, verify executable
bits or enumerate unexpected destination files. The hashes document content;
they are not signatures. Preserve the trusted Git history and review inputs.

## Packaging and architecture boundaries

`setup.py` enumerates resource files explicitly, including dot-directories.
`pyproject.toml` excludes `parsimony.skillmaster.sources*` from package
discovery. These files ship as resources; Parsimony does not import upstream
modules into its hook process. `scripts/build_plugin.py` copies the Python
package into the standalone plugin's `lib/` tree.

The shared router is hand-maintained under `plugin/skills/`. Its Codex copy
and Pi manifest entries come from `scripts/generate_plugin.py`. Change the
generator when packaging changes; do not edit its output independently.

The execution bridge must retain argument-array forwarding, the caller's
target working directory, the correct source-root environment and child exit
status. Preserve the boundary between `show` and `exec`. New background hooks,
dependency installations or host settings writes are product changes, not a
routine catalog refresh.

## Validation and delivery

For a source or implementation change, use an environment with supported
Python and the development dependencies already installed:

```sh
python3 scripts/document_reference.py --check
python3 scripts/generate_plugin.py --check
python3 -m parsimony skillmaster verify
python3 -m pytest tests/parsimony/test_skillmaster.py tests/test_plugin_package.py
python3 -m pip wheel --no-build-isolation --no-deps --wheel-dir dist/wheels .
python3 scripts/build_plugin.py --out dist/marketplace
```

`--no-build-isolation` requires the build backend to be present already. The
wheel command does not install optional ECC dependencies. Check the built
wheel's resource entries against the inventory and exercise a separate wheel
installation and standalone bundle, rather than relying only on imports from
the checkout. Run additional relevant tests when runtime paths change.

`test_skillmaster.py` covers discovery, ambiguity, source integrity, path
containment, forwarding and a standalone bundle. Its collection-count
assertions deliberately detect inventory changes; update them only after
reviewing the source update. A full suite remains appropriate for runtime
updates as described by the separate upstream workflow.

Before redistribution, complete the source licence provenance described in
[SOURCES_AND_LICENCES.md](SOURCES_AND_LICENCES.md). A package manifest's MIT
declaration is not a replacement for absent source notices or a missing grant.
