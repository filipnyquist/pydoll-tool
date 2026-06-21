import pathlib

import pytest

from pydoll_tools.config import BrowserConfig
from pydoll_tools.core.session import SessionManager

FIXTURE_URL = (pathlib.Path(__file__).parent / "fixture.html").resolve().as_uri()


@pytest.fixture
async def manager():
    # stealth on (exercises the bootstrap); humanize off for test speed.
    mgr = SessionManager(BrowserConfig(headless=True, humanize=False))
    yield mgr
    await mgr.close_all()
