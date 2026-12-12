import contextlib
import os
import time
from pathlib import Path

import jwt
import psycopg
import pytest
from alembic import command
from alembic.config import Config
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from docker.errors import DockerException
from fastapi.testclient import TestClient

from app.api.deps import get_db
from app.core.config import settings
from app.main import app
from tests.postgres import temporary_postgres

FRONTEND = "http://localhost:3000"
ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"

_private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PUBLIC_PEM = (
    _private_key.public_key()
    .public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
    .decode()
)


def make_token(sub: str = "user_123", key=None, **overrides) -> str:
    """A Clerk-shaped session token signed with the test key (or `key`)."""
    now = int(time.time())
    claims = {"sub": sub, "iat": now, "nbf": now, "exp": now + 60, "azp": FRONTEND, **overrides}
    return jwt.encode(claims, key or _private_key, algorithm="RS256")


@pytest.fixture(autouse=True)
def clerk_settings(monkeypatch):
    monkeypatch.setattr(settings, "CLERK_JWT_KEY", PUBLIC_PEM)
    monkeypatch.setattr(settings, "CLERK_JWKS_URL", None)
    monkeypatch.setattr(settings, "CLERK_AUTHORIZED_PARTIES", [FRONTEND])
    monkeypatch.setattr(settings, "CLERK_SECRET_KEY", None)


@pytest.fixture
def client():
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture(scope="session")
def migrated_url():
    """A test database brought up to the latest migration, once per run.

    TEST_DATABASE_URL when it is set, as in CI. Otherwise a Postgres container that lives as long as the run.
    """
    with contextlib.ExitStack() as stack:
        url = os.environ.get("TEST_DATABASE_URL")
        if not url:
            try:
                url = stack.enter_context(temporary_postgres())
            except DockerException:
                pytest.skip("Start Docker or set TEST_DATABASE_URL")
        _migrate(url)
        yield url


def _migrate(url: str) -> None:
    # Both, because migrations prefer DATABASE_URL_UNPOOLED: setting only one would migrate the
    # database in .env.local.
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(settings, "DATABASE_URL", url)
        patch.setattr(settings, "DATABASE_URL_UNPOOLED", url)
        command.upgrade(Config(str(ALEMBIC_INI)), "head")


@pytest.fixture
def db(migrated_url):
    """Clean tables in the test database."""
    with psycopg.connect(migrated_url, autocommit=True) as conn:
        # Row by row, so ON DELETE CASCADE removes what users own and shared exercises stay:
        # TRUNCATE ... CASCADE would empty every table that refers to users, exercises included.
        conn.execute("DELETE FROM users")

        def override():
            yield conn

        app.dependency_overrides[get_db] = override
        yield conn
