import requests
import os

import asyncio

def http_get_sync(url: str, **kwargs):
    response = requests.get(url, **kwargs)
    return response.json()


async def http_get(url: str, **kwargs):
    return await asyncio.to_thread(http_get_sync, url, **kwargs)


NUTRITION_ENDPOINT = 'https://api.calorieninjas.com/v1/nutrition'
RECIPIE_ENDPOINT = 'https://api.api-ninjas.com/v3/recipe'

EXERCISE_ENDPOINT='https://api.api-ninjas.com/v1/exercises'

header ={
    'X-Api-Key': os.getenv('API_KEY'),
}

nutrition_header ={
    'X-Api-Key': os.getenv('NUTRITION_API_KEY'),
}

class FetchData:
    @staticmethod
    async def nutrition_data(ingredients:str) -> dict:
        """
        :param ingredients: information about various food items
        :return: a dictionary of nutritional facts regarding the specified item(s) per 100g/ml unless explicitly specified
        """
        params={
            'query': ingredients,
        }
        response=await http_get(url=NUTRITION_ENDPOINT, params=params, headers=nutrition_header)
        return response.json()

    @staticmethod
    async def recipies(dish:str) -> dict:
        """
        :param dish: The name of the dish the user would like to make
        :return: a dictionary outlining the guide to making this dish
        """
        params={
            'title': dish,
        }
        response = await http_get(url=RECIPIE_ENDPOINT, params=params, headers=header)
        return response.json()

    @staticmethod
    async def exercises(name:str = None,exercise_type:str = None,muscle:str = None,difficulty:str = None,equipments:str = None) -> dict:
        """
        :param name: name of the exercise
        :param exercise_type: the type of exercise, either being cardio, olympic_weightlifting, plyometrics, powerlifting, strength, stretching or strongman.
        :param muscle: the muscle group
        :param difficulty: the level of difficulty, either beginner, intermediate or expert
        :param equipments: Equipment required for the exercise. Multiple equipments can be specified using comma separation (e.g. dumbbell,flat bench). This value can be partial (e.g. dumbbell will match exercises using dumbbells).
        If equipment is not specified then rely on the user's own equipments (via .equipments). If no equipments whatsoever then simply resort to None.
        :return:a dictionary providing a guide on how to perform exercises determined by the above criteria (random exercises if no criteria is specified)
        """
        params={
            'name': name,
            'type': exercise_type,
            'muscle': muscle,
            'difficulty': difficulty,
            'equipments': equipments
        }
        response=await http_get(url=EXERCISE_ENDPOINT, params=params, headers=header)
        return response.json()
