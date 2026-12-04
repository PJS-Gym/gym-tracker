from collections.abc import Iterator
from contextlib import contextmanager

from testcontainers.community.postgres import PostgresContainer

# The same version as compose.yaml and CI.
IMAGE = "postgres:18"


@contextmanager
def temporary_postgres() -> Iterator[str]:
    """The URL of an empty Postgres in Docker, removed on exit. Raises when Docker is not running."""
    with PostgresContainer(IMAGE, driver=None) as postgres:
        yield postgres.get_connection_url()
