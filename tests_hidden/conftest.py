import pytest

from lab.cache import memo
from lab.db import connect


@pytest.fixture
def conn():
    memo.clear()
    connection = connect()
    yield connection
    connection.close()
