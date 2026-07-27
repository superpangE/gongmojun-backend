import sqlite3

import pytest

from app import db


def test_duplicate_provider_and_provider_id_rejected():
    db.create_user(provider="kakao", provider_id="dup-id", nickname="철수")

    with pytest.raises(sqlite3.IntegrityError):
        db.create_user(provider="kakao", provider_id="dup-id", nickname="영희")


def test_same_provider_id_allowed_for_different_provider():
    db.create_user(provider="kakao", provider_id="shared-id", nickname="철수")
    other = db.create_user(provider="naver", provider_id="shared-id", nickname="영희")

    assert other["provider"] == "naver"
