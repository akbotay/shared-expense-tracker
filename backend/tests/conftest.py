import os

import pytest
from alembic import command
from alembic.config import Config
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

load_dotenv()
TEST_URL = os.environ.get("TEST_DATABASE_URL", "")
if not TEST_URL:
    raise RuntimeError("Set TEST_DATABASE_URL to a separate PostgreSQL test database.")
target = make_url(TEST_URL)
if target.get_backend_name() != "postgresql" or not (target.database or "").endswith("_test"):
    raise RuntimeError("TEST_DATABASE_URL must name a PostgreSQL database ending in _test.")
app_url = os.environ.get("DATABASE_URL")
if app_url and make_url(app_url).database == target.database:
    raise RuntimeError("Application and test databases must have different names.")
os.environ["DATABASE_URL"] = TEST_URL
os.environ.setdefault("JWT_SECRET", "automated-test-only-not-a-production-secret")

from fastapi.testclient import TestClient
from app.database import get_db
from app.main import app


@pytest.fixture(scope="session")
def engine():
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", TEST_URL.replace("%", "%%"))
    command.upgrade(config, "head")
    engine = create_engine(TEST_URL)
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine):
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint", expire_on_commit=False) as session:
            yield session
        transaction.rollback()


@pytest.fixture
def client(db):
    def override():
        yield db
    app.dependency_overrides[get_db] = override
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
