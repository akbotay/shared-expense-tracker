import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import httpx

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:8766"
PASSWORD = "http-test-123"


def start():
    proc = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8766"],
                            cwd=ROOT / "backend", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(100):
        try:
            if httpx.get(BASE + "/login.html", timeout=1, trust_env=False).status_code == 200:
                return proc
        except httpx.HTTPError:
            time.sleep(0.1)
        if proc.poll() is not None:
            break
    proc.terminate()
    raise RuntimeError("Backend failed to start.")


def stop(proc):
    proc.terminate()
    proc.wait(timeout=15)


def register(client, name):
    email = uuid4().hex + "@example.com"
    response = client.post("/api/auth/register", json={"name": name, "email": email, "password": PASSWORD})
    assert response.status_code == 201, response.text
    user = response.json()
    token = client.post("/api/auth/login", json={"email": email, "password": PASSWORD}).json()["access_token"]
    return user, {"Authorization": "Bearer " + token}


def main():
    from urllib.parse import urlsplit
    if not urlsplit(os.environ.get("DATABASE_URL", "")).path.endswith("_test"):
        raise RuntimeError("A disposable PostgreSQL database ending in _test is required.")
    process = start()
    try:
        with httpx.Client(base_url=BASE, trust_env=False, timeout=10) as client:
            for path in ("/", "/login.html", "/register.html", "/group.html", "/css/style.css", "/js/group.js", "/assets/logo.svg", "/docs", "/openapi.json"):
                assert client.get(path).status_code == 200, path
            a, ah = register(client, "Alice")
            b, bh = register(client, "Bob")
            g = client.post("/api/groups", headers=ah, json={"name": "HTTP test group"}).json()
            assert g["member_count"] == 1
            def join():
                return client.post("/api/groups/join", headers=bh, json={"join_code": g["join_code"]}).status_code
            with ThreadPoolExecutor(max_workers=2) as pool:
                assert sorted(pool.map(lambda _: join(), range(2))) == [200, 409]
            r = client.post(f"/api/groups/{g['id']}/expenses", headers=ah, json={
                "description": "Dinner", "amount": 101, "payer_id": a["id"], "participant_ids": [a["id"], b["id"]]
            })
            assert r.status_code == 201, r.text
            e = r.json()
            stop(process)
            process = start()
            result = client.get(f"/api/groups/{g['id']}", headers=ah).json()
            assert result["total_tiyn"] == 10100
            assert result["balance_tiyn"] == 5050
            assert result["expense_count"] == 1
            assert result["expenses"][0]["description"] == "Dinner"
            assert client.get(f"/api/expenses/{e['id']}", headers=bh).json()["can_edit"] is False
            assert client.delete(f"/api/expenses/{e['id']}", headers=ah).status_code == 204
            assert client.get(f"/api/groups/{g['id']}", headers=ah).json()["total_tiyn"] == 0
            print("PASS: real HTTP frontend files, API login, concurrent duplicate join, database persistence after backend restart, deletion, refreshed balances.")
    finally:
        if process.poll() is None:
            stop(process)


if __name__ == "__main__":
    main()
