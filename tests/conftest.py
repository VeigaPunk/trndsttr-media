"""Every test gets its own publish ledger and no token helper, so none touches the host's."""

import pytest


@pytest.fixture(autouse=True)
def isolated_ledger(tmp_path_factory, monkeypatch):
    directory = tmp_path_factory.mktemp("state")
    monkeypatch.setenv("TRNDSTTR_MEDIA_STATE", str(directory))
    # A helper configured in the developer's shell would fetch real tokens.
    monkeypatch.delenv("TRNDSTTR_MEDIA_TOKEN_HELPER", raising=False)
    return directory
