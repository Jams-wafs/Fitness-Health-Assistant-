from flask import Flask
from dotenv import load_dotenv
from resources import FetchData
from database import UserDatabase
from pydantic_ai import Agent, RunContext
from pydantic_ai.toolsets import FunctionToolset
from pydantic import BaseModel, Field, computed_field, field_validator
import asyncio
from typing import Annotated, Literal
from datetime import datetime
from dataclasses import dataclass

load_dotenv()

app = Flask(__name__)
user_database = UserDatabase(app=app)
fetch_data = FetchData()


@dataclass
class Dependencies:
    db: user_database


# ---- structure ----
class User(BaseModel):
    first_name: Annotated[str, Field(min_length=2, max_length=100)]
    last_name: Annotated[str, Field(min_length=2, max_length=100)]
    initial_height: Annotated[float, Field(ge=50, le=250)]
    starting_weight: Annotated[float, Field(ge=40, le=200)]
    age: Annotated[int, Field(ge=16, le=100)]
    equipments: list[str] = Field(default_factory=list)
    gender: Literal['male', 'female', 'not specified'] = 'not specified'
    extra_notes: Annotated[str | None, Field(max_length=250)] = None
    date_joined: datetime | str = Field(default_factory=lambda: datetime.now())

    @computed_field
    @property
    def full_name(self) -> str:
        return f'{self.first_name} {self.last_name}'

    @field_validator("first_name", "last_name")
    @classmethod
    def make_lowercase(cls, value: str) -> str:
        return value.lower()

    @computed_field
    @property
    def bmi(self) -> float:
        height_m=self.initial_height/100
        return round(self.starting_weight / (height_m ** 2), 1)

    model_config = {
        'from_attributes': True,
    }


class FitnessDataFields(BaseModel):
    exercises: str
    current_achievements: str
    current_weight: Annotated[float, Field(ge=40, le=200)]
    height_increase: Annotated[float | None, Field(ge=50, le=250)] = None
    extra_notes: Annotated[str | None, Field(max_length=250)] = None

    date: datetime = Field(default_factory=lambda: datetime.now())

    model_config = {
        'from_attributes': True,
    }


# ---- pydantic agent ----
callable_tools = FunctionToolset([fetch_data.nutrition_data, fetch_data.exercises, fetch_data.recipies])

fitness_agent = Agent(
    'gemini-3-flash-preview',
    system_prompt='You are a fitness coach. You register new users to the database and use that information to aid your construction'
                  'of an exercise and diet plan when requested. You use the metrics measurement system. You can track user progress overtime via referring to '
                  'their child table database entries.',
    toolsets=[callable_tools],
    deps_type=Dependencies,
    tool_timeout=10,
    retries=3,
)

# --- utility function ---
async def get_user(ctx, user_name):
    return await ctx.deps.db.retrieve_user(user_name=user_name.lower())

# ---- context handlers ----
@fitness_agent.tool
async def register_user(ctx: RunContext[Dependencies], data: User) -> None:
    return await ctx.deps.db.add_user(
        new_data=data.model_dump()
    )


@fitness_agent.tool
async def record_user_progression(ctx: RunContext[Dependencies], data: FitnessDataFields, user_fullname: str) -> None:
    user=await get_user(ctx, user_fullname)
    return await ctx.deps.db.add_fitness_data(
        user_id= user.id,
        new_data=data.model_dump()
    )

@fitness_agent.tool
async def update_user_equipments(ctx: RunContext[Dependencies], new_equipment: list, user_fullname: str) -> None:
    user=await get_user(ctx,user_fullname)
    return await ctx.deps.db.update_equipment(new_equipment=new_equipment, user=user)


@fitness_agent.tool
async def get_user_info(ctx: RunContext[Dependencies], user_fullname: str) -> dict:
    user=await get_user(ctx,user_fullname)
    if type(user) == str:
        return user

    pydantic_user = User.model_validate(user, strict=True)
    return pydantic_user.model_dump()


@fitness_agent.tool
async def get_user_progress(ctx: RunContext[Dependencies], user_fullname: str) -> list[dict]:
    user=await get_user(ctx,user_fullname)
    user_info=await ctx.deps.db.retrieve_fitness_data(user_id=user.id)
    if type(user) == str:
        return user

    pydantic_info=[FitnessDataFields.model_validate(info).model_dump() for info in user_info]
    return pydantic_info


# ---- main coroutine ----
async def main():
    history = []
    while True:
        user_prompt = input("\n~ ")
        if user_prompt == 'exit':
            break

        response = await fitness_agent.run(user_prompt, message_history=history, deps=Dependencies(db=user_database))
        print(response.output)
        history = response.all_messages()

if __name__ == '__main__':
    asyncio.run(main())
