import psycopg
import pytest


def test_a_user_needs_only_a_clerk_id(db):
    row = db.execute(
        "INSERT INTO users (clerk_id) VALUES ('user_a') RETURNING email, created_at, weekly_report_email"
    ).fetchone()
    assert row[0] is None
    assert row[1].tzinfo is not None
    assert row[2] is True


def test_clerk_id_is_unique(db):
    db.execute("INSERT INTO users (clerk_id) VALUES ('user_a')")
    with pytest.raises(psycopg.errors.UniqueViolation):
        db.execute("INSERT INTO users (clerk_id) VALUES ('user_a')")


@pytest.mark.parametrize("column", ["clerk_id", "created_at"])
def test_required_columns_cannot_be_cleared(db, column):
    db.execute("INSERT INTO users (clerk_id) VALUES ('user_a')")
    with pytest.raises(psycopg.errors.NotNullViolation):
        db.execute(f"UPDATE users SET {column} = NULL")
