# Parsimony documentation

Parsimony combines an optimisation runtime with a library of workflows loaded
on demand. Start with the [project README](../README.md) for installation.

## Use Parsimony

| Guide | Contents |
|---|---|
| [Commands](COMMANDS.md) | Everyday commands, arguments, aliases, state changes and internal workers |
| [CLI reference](CLI-REFERENCE.md) | Generated argument help for every main command and Skillmaster action |
| [Configuration](CONFIGURATION.md) | Settings, precedence, defaults, model calls and environment variables |
| [Configuration reference](CONFIGURATION-REFERENCE.md) | Complete generated defaults, ranges, compression keys and aliases |
| [Troubleshooting](TROUBLESHOOTING.md) | Python, discovery, permissions, ambiguous names, missing resources and packaging |
| [Host compatibility](HOST-COMPATIBILITY.md) | What each host supports and the evidence behind that support |

## Use Skillmaster

| Guide | Contents |
|---|---|
| [Skillmaster user guide](SKILLMASTER.md) | Find a workflow, read its instructions, resolve resources and invoke optional tools |
| [Complete catalog](SKILLMASTER-CATALOG.md) | All 1,027 discoverable components, including 357 skills, with source links |
| [Integration review](SKILLMASTER-INTEGRATION.md) | Inventory, overlaps, inactive components, supplied-source gaps and validation |
| [Skillmaster maintenance](SKILLMASTER-MAINTENANCE.md) | Data formats, importer behaviour, reviewed updates, packaging and releases |

## Understand and maintain the implementation

| Document | Contents |
|---|---|
| [Architecture](ARCHITECTURE.md) | Runtime flow, modules, configuration, state, host adapters and model calls |
| [Security](../SECURITY.md) | Trust boundaries, privacy, guarantees and optional-tool limitations |
| [Benchmarks](BENCHMARKS.md) | Reproducible corpus results and measurement limits |
| [Upstream map](UPSTREAM-MAP.md) | Origin of runtime files and adaptations |
| [Sources and licences](SOURCES_AND_LICENCES.md) | Attribution, licence texts and incomplete Skillmaster provenance |
| [Upstream synchronisation](UPSTREAM-SYNC.md) | Procedure for updating the three optimisation upstreams |
| [Update prompt](UPSTREAM-UPDATE-PROMPT.md) | Agent instructions for the runtime maintenance procedure |
| [16 November review](UPSTREAM-REVIEW-2026-11-16.md) | Applied patches, deferred changes, test results and measured compatibility |

`PLAN.md` records the earlier implementation plan. It is historical context;
the current source, references and validation reports describe shipped behaviour.

## Keeping references current

From the checkout root with Python 3.10 or newer:

```sh
python3 scripts/document_reference.py
python3 scripts/document_reference.py --check
python3 scripts/generate_plugin.py --check
```

The documentation generator reads local parsers, resolver defaults and catalog
metadata. It does not run imported scripts or install anything. Human guides
must be updated when behaviour changes. Generated references describe the
checked-out code; historical reports retain the results of their recorded run.
