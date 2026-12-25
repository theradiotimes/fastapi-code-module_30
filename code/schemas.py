from pydantic import BaseModel, ConfigDict, Field


class RecipeCreate(BaseModel):
    """данные для создания рецепта"""

    name: str = Field(min_length=1, max_length=200, description="название рецепта")
    cook_time: int = Field(ge=0, description="время приготовления в минутах")
    ingredients: list[str] = Field(min_length=1, description="список ингредиентов")
    description: str = Field(min_length=1, description="технология приготовления")


class RecipeList(BaseModel):
    """информация о рецепте в списке"""

    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    cook_time: int
    views: int


class RecipeDetails(BaseModel):
    """информация о рецепте"""

    model_config = ConfigDict(from_attributes=True)
    id: int
    views: int
    name: str
    ingredients: list[str]
    description: str
