import pytest

from lab.users.notify import receipt_message
from lab.users.repo import UserNotFound, create_user, get_user


def test_create_and_get_user(conn):
    user = create_user(conn, 1, "asha", "asha@example.com")
    assert get_user(conn, user.id) == user


def test_get_missing_user_raises(conn):
    with pytest.raises(UserNotFound):
        get_user(conn, 999)


def test_receipt_message(conn):
    user = create_user(conn, 1, "asha", "asha@example.com")
    message = receipt_message(conn, user.id, 7, "19.99")
    assert message["to"] == "asha@example.com"
    assert "invoice 7" in message["subject"]
