"""Shared fixtures for the known-defect suite.

Every test in this directory describes the behaviour we want and currently does not
have, marked `xfail(strict=True)`. The suite therefore stays green today, and the
moment a defect is fixed its test turns into a failure that asks for the marker to
be removed, after which it guards the fix like any other regression test.

`raises=` is always given so that an unrelated error (a renamed import, a changed
signature) is reported as a real failure instead of being taken for the defect.
"""

from __future__ import annotations

import pytest

from mindor.core.component.component import ComponentInstances


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def reset_component_instances():
    ComponentInstances.clear()
    yield
    ComponentInstances.clear()
