"""
Content-based recommendation engine.

Scores exercises (and workout plans) against a user's profile, goals,
equipment availability and workout history using simple weighted
similarity signals. Written so a future collaborative-filtering model or
external ML/embedding service could be swapped in behind the same
`recommend_exercises` / `recommend_workout_plans` interface.
"""
from collections import Counter

GOAL_TO_CATEGORY = {
    'weight_loss': {'cardio', 'hiit'},
    'weight_gain': {'strength'},
    'muscle_building': {'strength'},
    'strength': {'strength'},
    'endurance': {'cardio', 'hiit'},
    'flexibility': {'flexibility', 'balance'},
    'general_fitness': {'strength', 'cardio', 'flexibility', 'balance', 'hiit'},
    'habit_consistency': {'strength', 'cardio', 'flexibility', 'balance', 'hiit'},
}

LEVEL_TO_DIFFICULTY = {
    'beginner': {'beginner'},
    'intermediate': {'beginner', 'intermediate'},
    'advanced': {'beginner', 'intermediate', 'advanced'},
}


def _user_profile_and_goals(user):
    from fitness.models import FitnessGoal, UserProfile

    profile = UserProfile.objects.filter(user=user).first()
    active_goal = FitnessGoal.objects.filter(user=user, status='active').first()
    return profile, active_goal


def _recent_exercise_history(user, limit=50):
    from fitness.models import WorkoutLog

    return list(
        WorkoutLog.objects.filter(session__user=user)
        .select_related('exercise')
        .order_by('-created_at')[:limit]
    )


def score_exercise(exercise, profile, goal, history_muscle_counts, available_equipment=None):
    """Return (score, reasons) for a single exercise given user context."""
    score = 0.0
    reasons = []

    if goal:
        wanted_categories = GOAL_TO_CATEGORY.get(goal.goal_type, set())
        if exercise.category in wanted_categories:
            score += 3
            reasons.append(f"matches your {goal.get_goal_type_display().lower()} goal")

    if profile:
        allowed_difficulty = LEVEL_TO_DIFFICULTY.get(profile.fitness_level, {'beginner'})
        if exercise.difficulty in allowed_difficulty:
            score += 2
            reasons.append(f"suitable for your {profile.get_fitness_level_display().lower()} level")
        else:
            score -= 2

        if profile.preferred_workout_type == exercise.category or profile.preferred_workout_type == 'mixed':
            score += 1
            reasons.append("fits your preferred workout style")

    if available_equipment is not None:
        if exercise.equipment == 'none' or exercise.equipment in available_equipment:
            score += 1.5
            reasons.append("matches your available equipment")
        else:
            score -= 1.5

    # Favor variety: slightly deprioritize muscle groups trained heavily and recently.
    recent_count = history_muscle_counts.get(exercise.muscle_group, 0)
    if recent_count == 0:
        score += 0.5
        reasons.append("adds variety to your recent training")
    else:
        score -= min(recent_count * 0.2, 1.0)

    score += min(exercise.popularity_score, 20) * 0.02

    return score, reasons


def recommend_exercises(user, limit=10, available_equipment=None, category=None):
    """Return a ranked list of {exercise, score, reason} dicts for a user."""
    from fitness.models import Exercise

    profile, goal = _user_profile_and_goals(user)
    history = _recent_exercise_history(user)
    history_muscle_counts = Counter(log.exercise.muscle_group for log in history)

    qs = Exercise.objects.filter(is_active=True)
    if category:
        qs = qs.filter(category=category)

    scored = []
    for exercise in qs:
        score, reasons = score_exercise(exercise, profile, goal, history_muscle_counts, available_equipment)
        reason_text = "Recommended because it " + ", ".join(reasons) + "." if reasons else "General recommendation."
        scored.append({'exercise': exercise, 'score': round(score, 2), 'reason': reason_text})

    scored.sort(key=lambda item: item['score'], reverse=True)
    return scored[:limit]


def recommend_workout_plans(user, limit=5):
    """Rank the user's existing workout plans by relevance to their active goal."""
    from fitness.models import WorkoutPlan

    profile, goal = _user_profile_and_goals(user)
    qs = WorkoutPlan.objects.filter(user=user, is_active=True)

    scored = []
    for plan in qs:
        score = 0.0
        reasons = []
        if goal and plan.goal_id == goal.id:
            score += 3
            reasons.append("directly tied to your active goal")
        if profile and plan.difficulty == profile.fitness_level:
            score += 2
            reasons.append("matches your fitness level")
        if profile and plan.days_per_week <= profile.available_days_per_week:
            score += 1
            reasons.append("fits your available days per week")
        reason_text = "Recommended because it is " + ", ".join(reasons) + "." if reasons else "General recommendation."
        scored.append({'workout_plan': plan, 'score': round(score, 2), 'reason': reason_text})

    scored.sort(key=lambda item: item['score'], reverse=True)
    return scored[:limit]


def log_recommendations(user, recommendations, recommended_type='exercise'):
    """Persist recommendation results to RecommendationLog for auditability."""
    from fitness.models import RecommendationLog

    logs = []
    for item in recommendations:
        obj = item.get('exercise') or item.get('workout_plan')
        if obj is None:
            continue
        logs.append(RecommendationLog(
            user=user,
            recommended_type=recommended_type,
            object_id=obj.id,
            reason=item['reason'],
            score=item['score'],
        ))
    if logs:
        RecommendationLog.objects.bulk_create(logs)
    return logs
