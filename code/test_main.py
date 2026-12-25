import asyncio

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from database import Base, get_session
from main import app


@pytest.fixture
def client():
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def setup():
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    async def get_test_session():
        async with session_factory() as session:
            yield session

    asyncio.run(setup())
    app.dependency_overrides[get_session] = get_test_session

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())


def create_recipe(client, name="омлет", cook_time=10):
    return client.post(
        "/recipes",
        json={
            "name": name,
            "cook_time": cook_time,
            "ingredients": ["яйца", "молоко"],
            "description": "взбить и пожарить",
        },
    )


def test_create_recipe(client):
    response = create_recipe(client)
    assert response.status_code == 201
    assert response.json()["name"] == "омлет"
    assert response.json()["views"] == 0


def test_recipe_details(client):
    recipe_id = create_recipe(client).json()["id"]
    response = client.get(f"/recipes/{recipe_id}")
    assert response.status_code == 200
    assert response.json()["ingredients"] == ["яйца", "молоко"]
    assert response.json()["views"] == 1


def test_recipes_sorting(client):
    first_id = create_recipe(client, "омлет", 20).json()["id"]
    create_recipe(client, "суп", 10)
    create_recipe(client, "паста", 5)
    client.get(f"/recipes/{first_id}")
    response = client.get("/recipes")
    assert response.status_code == 200
    assert [recipe["name"] for recipe in response.json()] == ["омлет", "паста", "суп"]


def test_recipe_not_found(client):
    response = client.get("/recipes/9999999")
    assert response.status_code == 404
