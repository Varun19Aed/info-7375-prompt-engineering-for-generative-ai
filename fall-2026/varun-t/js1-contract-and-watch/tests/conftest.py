import pytest

from jobagent.models import Resume
from tests.support import RESUME


@pytest.fixture
def resume():
    return Resume(**RESUME)
