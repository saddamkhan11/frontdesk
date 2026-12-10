"""Shared test fixtures: two buildings, an admin and residents, technicians."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))  # so tests can `import fake_db`

from app.auth import Member  # noqa: E402
from fake_db import FakeDB  # noqa: E402


@pytest.fixture
def db():
    d = FakeDB()
    d.add("buildings", id="bA", name="Gulshan Heights", join_code="GH-4821")
    d.add("buildings", id="bB", name="Clifton Towers", join_code="CT-1111")
    d.add("technicians", id="t-plumb", building_id="bA", name="Aslam", trade="plumber", phone="03001234567")
    d.add("technicians", id="t-elec", building_id="bA", name="Imran", trade="electrician", phone="03007654321")
    d.add("technicians", id="t-B", building_id="bB", name="Other Bldg Plumber", trade="plumber", phone="0300")
    d.add("memberships", user_id="u-admin", building_id="bA", role="admin", flat_number=None,
          full_name="Admin", email="admin@example.com", phone="03000000000")
    d.add("memberships", user_id="u-res", building_id="bA", role="resident", flat_number="B-304",
          full_name="Sara", email="sara@example.com", phone="03111111111")
    d.add("memberships", user_id="u-res2", building_id="bA", role="resident", flat_number="A-101",
          full_name="Ali", email="ali@example.com", phone="03222222222")
    return d


@pytest.fixture
def admin():
    return Member(user_id="u-admin", building_id="bA", role="admin", flat_number=None)


@pytest.fixture
def resident():
    return Member(user_id="u-res", building_id="bA", role="resident", flat_number="B-304")


@pytest.fixture
def other_admin():
    """Admin of a DIFFERENT building — used to prove isolation."""
    return Member(user_id="u-adminB", building_id="bB", role="admin", flat_number=None)
