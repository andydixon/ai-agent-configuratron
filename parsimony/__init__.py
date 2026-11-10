# Modified for Parsimony: adapted from TokenEconomizer (Apache-2.0) tokeneconomizer/__init__.py; see docs/SOURCES_AND_LICENCES.md.
"""Parsimony: one local optimisation layer for AI coding agents.

The agent stays as it is. Parsimony adds, through one hook dispatcher and one configuration:

  * `policy`      -- the coding policy (adapted from Ponytail): the smallest complete, correct
                     change; modes lite / full (default) / ultra / off;
  * `compression` -- deterministic, local output compression (adapted from Token-Saver), applied
                     only where a host lets a hook replace a finished tool result;
  * `microskills` -- repository learning (adapted from TokenEconomizer): short, evidence-backed
                     facts learned from finished sessions and injected at the next start;
  * `toolprune`   -- tool pruning: unused tool definitions proposed for the agent's deny list;
  * `loopguard`   -- failure-loop protection: a turn stuck repeating a failure is redirected once,
                     then the person is told how to stop it. It never stops a turn itself.

The mechanisms share one trace reader (`trace`), one cost ledger (`ledger`, `pricing`) and one
domain interface (`domain.DomainAdapter`). `runtime` runs them inside real sessions through each
agent's hooks; the mechanisms never import it. Standard library only.
"""
__version__ = "0.1.0"

from .config import EconomizerConfig, InjectionConfig, SpiralConfig, ToolingConfig
from . import ledger, trace

__all__ = ["EconomizerConfig", "InjectionConfig", "ToolingConfig", "SpiralConfig", "ledger",
           "trace"]
