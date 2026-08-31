"""
Global search service across exercises, workout plans, fitness goals and
meals, with basic category filters and lightweight relevance ranking.
"""
from django.db.models import Q


def search_exercises(query, limit=20):
    from fitness.models import Exercise

    if not query:
        return Exercise.objects.none()
    return Exercise.objects.filter(
        Q(name__icontains=query) | Q(muscle_group__icontains=query) | Q(category__icontains=query)
    ).filter(is_active=True)[:limit]


def search_workout_plans(query, user=None, limit=20):
    from fitness.models import WorkoutPlan

    if not query:
        return WorkoutPlan.objects.none()
    qs = WorkoutPlan.objects.filter(Q(name__icontains=query) | Q(description__icontains=query))
    if user is not None:
        qs = qs.filter(user=user)
    return qs[:limit]


def search_goals(query, user, limit=20):
    from fitness.models import FitnessGoal

    if not query:
        return FitnessGoal.objects.none()
    return FitnessGoal.objects.filter(user=user).filter(
        Q(title__icontains=query) | Q(goal_type__icontains=query) | Q(description__icontains=query)
    )[:limit]


def search_meals(query, user, limit=20):
    from fitness.models import Meal

    if not query:
        return Meal.objects.none()
    return Meal.objects.filter(user=user).filter(
        Q(name__icontains=query) | Q(meal_type__icontains=query)
    )[:limit]


def global_search(query, user=None, limit_per_category=10):
    """
    Search across all major content types and return categorized results.
    When `user` is None (anonymous), only public content (exercises) is
    searched — user-scoped data always respects ownership.
    """
    query = (query or '').strip()
    if not query:
        return {'query': query, 'exercises': [], 'workout_plans': [], 'goals': [], 'meals': [], 'total': 0}

    exercises = list(search_exercises(query, limit_per_category))
    workout_plans = list(search_workout_plans(query, user, limit_per_category)) if user else []
    goals = list(search_goals(query, user, limit_per_category)) if user else []
    meals = list(search_meals(query, user, limit_per_category)) if user else []

    total = len(exercises) + len(workout_plans) + len(goals) + len(meals)

    return {
        'query': query,
        'exercises': exercises,
        'workout_plans': workout_plans,
        'goals': goals,
        'meals': meals,
        'total': total,
    }
