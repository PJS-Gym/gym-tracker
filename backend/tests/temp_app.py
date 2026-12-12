"""The whole app on a temporary database, for clicking through by hand or with a browser agent.

Run from the repo root: make temp-app (or make temp-app USER_ID=new for a member before onboarding)

Starts Postgres in Docker, applies the migrations, imports the exercises, creates the demo account and
runs the backend and `next dev`, signed in without Clerk. Ctrl+C stops everything and removes the data.
Nothing reads or writes the database in .env.local.
"""

import argparse
import os
import signal
import socket
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path

import httpx

from tests.conftest import PUBLIC_PEM, make_token
from tests.postgres import temporary_postgres

BACKEND = Path(__file__).resolve().parents[1]
FRONTEND = BACKEND.parent / "frontend"
SESSION_SECONDS = 12 * 60 * 60


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def stop(process: subprocess.Popen) -> None:
    """Stop the process and its children: `bun run dev` starts Next.js as another process."""
    try:
        os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=10)
    except ProcessLookupError:
        pass
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)


def wait_for(url: str, process: subprocess.Popen, seconds: int = 120) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"{process.args} stopped before {url} answered")
        try:
            if httpx.get(url, timeout=30, follow_redirects=True).status_code < 500:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.5)
    raise RuntimeError(f"{url} did not answer within {seconds} s")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the whole app on a temporary database.")
    parser.add_argument("--user", choices=["demo", "new"], default="demo")
    user = parser.parse_args().user

    # `kill` cleans up the same way as Ctrl+C.
    signal.signal(signal.SIGTERM, signal.default_int_handler)

    with ExitStack() as stack:
        database_url = stack.enter_context(temporary_postgres())
        api_url = f"http://127.0.0.1:{free_port()}"
        app_url = f"http://localhost:{free_port()}"
        # Both database URLs, because .env.local fills in whichever is missing.
        backend_env = {
            **os.environ,
            "DATABASE_URL": database_url,
            "DATABASE_URL_UNPOOLED": database_url,
            "CLERK_JWT_KEY": PUBLIC_PEM,
            "CLERK_AUTHORIZED_PARTIES": f'["{app_url}"]',
        }

        def start(args: list[str], cwd: Path, env: dict[str, str]) -> subprocess.Popen:
            process = subprocess.Popen(args, cwd=cwd, env=env, start_new_session=True)
            stack.callback(stop, process)
            return process

        for module in (["alembic", "upgrade", "head"], ["app.seed.import_exercises"], ["app.seed.demo"]):
            subprocess.run([sys.executable, "-m", *module], cwd=BACKEND, env=backend_env, check=True)

        port = api_url.rsplit(":", 1)[1]
        api = start([sys.executable, "-m", "uvicorn", "app.main:app", "--port", port], BACKEND, backend_env)
        wait_for(f"{api_url}/api/v1/health/db", api)

        expires = int(time.time()) + SESSION_SECONDS
        token = make_token(sub=user, azp=app_url, exp=expires, email=f"{user}@example.com")
        frontend_env = {
            **os.environ,
            "API_URL": api_url,
            "NEXT_PUBLIC_TEST_SESSION": "1",
            "TEST_SESSION_TOKEN": token,
        }
        port = app_url.rsplit(":", 1)[1]
        # Only this machine: whoever opens the page is signed in.
        web = start(["bun", "run", "dev", "--hostname", "localhost", "--port", port], FRONTEND, frontend_env)
        wait_for(app_url, web)

        print(f"\nReady: {app_url}, signed in as {user!r}. API: {api_url}/docs", flush=True)
        print("Ctrl+C stops it.", flush=True)
        # Runs until Ctrl+C; a server that stops by itself is a failure.
        while api.poll() is None and web.poll() is None:
            time.sleep(1)
        raise RuntimeError("The frontend or the backend stopped, see the output above")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Stopped.")
