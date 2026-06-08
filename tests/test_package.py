"""Tests for the public package surface."""

import schemalive


def test_public_exports_are_available():
    for name in schemalive.__all__:
        assert hasattr(schemalive, name)

    assert schemalive.__version__ == "0.1.0"
    assert schemalive.SnapshotRecord.__name__ == "SnapshotRecord"
