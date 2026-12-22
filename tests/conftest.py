"""Every test gets its own publish ledger, so none reads or writes the host's."""

import pytest


@pytest.fixture(autouse=True)
def isolated_ledger(tmp_path_factory, monkeypatch):
    directory = tmp_path_factory.mktemp("state")
    monkeypatch.setenv("TRNDSTTR_MEDIA_STATE", str(directory))
    return directory
