import pytest

from lab.users.notify import receipt_message
from lab.users.repo import UsernameTaken, create_user, get_user, signup


def test_create_and_get_user(conn):
    user = create_user(conn, 1, "asha", "asha@example.com")
    assert get_user(conn, user.id) == user


def test_get_missing_user_returns_none(conn):
    assert get_user(conn, 999) is None


def test_receipt_message(conn):
    user = create_user(conn, 1, "asha", "asha@example.com")
    message = receipt_message(conn, user.id, 7, "19.99")
    assert message["to"] == "asha@example.com"
    assert "invoice 7" in message["subject"]


def test_signup_creates_user(conn):
    user = signup(conn, 1, "ben", "ben@example.com")
    assert user.username == "ben"


def test_signup_rejects_taken_username(conn):
    signup(conn, 1, "ben", "ben@example.com")
    with pytest.raises(UsernameTaken):
        signup(conn, 1, "ben", "other@example.com")


def test_same_username_allowed_in_another_tenant(conn):
    signup(conn, 1, "ben", "ben@example.com")
    assert signup(conn, 2, "ben", "ben@example.org").tenant_id == 2
