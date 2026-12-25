from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import Base, engine, get_session
from models import Recipe
from schemas import RecipeCreate, RecipeDetails, RecipeList


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title="Кулинарная книга",
    description="api для создания и просмотра рецептов",
    version="1.0",
    lifespan=lifespan,
)

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@app.get(
    "/recipes",
    response_model=list[RecipeList],
    summary="получить список рецептов",
    description="сортировка по просмотрам и по времени приготовления",
)
async def get_recipes(session: SessionDep) -> list[Recipe]:
    result = await session.scalars(
        select(Recipe).order_by(
            Recipe.views.desc(),
            Recipe.cook_time.asc(),
            Recipe.id.asc(),
        )
    )
    return list(result.all())


@app.get(
    "/recipes/{recipe_id}",
    response_model=RecipeDetails,
    summary="получить рецепт",
    description="возврат полного рецепта и рост счетчика просмотров",
    responses={404: {"description": "рецепт не найден"}},
)
async def get_recipe(recipe_id: int, session: SessionDep) -> Recipe:
    recipe = await session.get(Recipe, recipe_id)

    if recipe is None:
        raise HTTPException(status_code=404, detail="рецепт не найден")

    recipe.views += 1
    await session.commit()
    await session.refresh(recipe)

    return recipe


@app.post(
    "/recipes",
    response_model=RecipeDetails,
    status_code=status.HTTP_201_CREATED,
    summary="создать рецепт",
    description="сохранение нового рецепта",
)
async def create_recipe(recipe: RecipeCreate, session: SessionDep) -> Recipe:
    new_recipe = Recipe(**recipe.model_dump())
    session.add(new_recipe)
    await session.commit()
    await session.refresh(new_recipe)
    return new_recipe
