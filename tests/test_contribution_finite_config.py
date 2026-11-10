# Modified for Parsimony: adapted from TokenEconomizer (Apache-2.0) tests/test_contribution_finite_config.py; see docs/SOURCES_AND_LICENCES.md.
import pytest
from parsimony.runtime.config import LiveConfig

@pytest.mark.parametrize("key,value", [("loopguard.judge_confidence", "nan"), ("loopguard.envelope_margin", "inf"), ("loopguard.min_turns", float("inf")), ("repomap_tokens", float("inf"))])
def test_nonfinite_config_is_rejected(key, value):
    cfg = LiveConfig()
    before = cfg.as_dict()
    assert cfg.set(key, value) is False
    assert cfg.as_dict() == before
    assert cfg.warnings
