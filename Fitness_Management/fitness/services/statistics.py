"""
Fitness analytics / statistics service.

Aggregates workout, measurement, nutrition, hydration and habit data into
summary statistics used by the dashboard, the statistics page and the AI
assistant's STATISTICS and PROGRESS_ANALYSIS intents.
"""
from collections import Counter
from datetime import timedelta

from django.db.models import Avg, Count, Sum
from django.utils import timezone


def _date_range(days):
    end = timezone.localdate()
    start = end - timedelta(days=days - 1)
    return start, end


def workout_frequency(user, days=30):
    from fitness.models import WorkoutSession

    start, end = _date_range(days)
    qs = WorkoutSession.objects.filter(user=user, scheduled_date__range=(start, end))
    completed = qs.filter(status='completed').count()
    total = qs.count()
    return {'completed': completed, 'total': total, 'days': days}


def average_workout_duration(user, days=30):
    from fitness.models import WorkoutSession

    start, end = _date_range(days)
    result = WorkoutSession.objects.filter(
        user=user, scheduled_date__range=(start, end), status='completed'
    ).aggregate(avg=Avg('total_duration_minutes'))
    return round(result['avg'] or 0, 1)


def exercise_completion_rate(user, days=30):
    from fitness.models import WorkoutSession

    start, end = _date_range(days)
    qs = WorkoutSession.objects.filter(user=user, scheduled_date__range=(start, end))
    total = qs.count()
    if total == 0:
        return 0.0
    completed = qs.filter(status='completed').count()
    return round((completed / total) * 100, 1)


def current_streak(user):
    """Consecutive days (ending today or yesterday) with a completed session."""
    from fitness.models import WorkoutSession

    completed_dates = set(
        WorkoutSession.objects.filter(user=user, status='completed').values_list('scheduled_date', flat=True)
    )
    if not completed_dates:
        return 0

    today = timezone.localdate()
    cursor = today if today in completed_dates else today - timedelta(days=1)
    if cursor not in completed_dates:
        return 0

    streak = 0
    while cursor in completed_dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def muscle_group_distribution(user, days=90):
    from fitness.models import WorkoutLog

    start, end = _date_range(days)
    logs = WorkoutLog.objects.filter(
        session__user=user, session__scheduled_date__range=(start, end)
    ).select_related('exercise')
    counter = Counter(log.exercise.muscle_group for log in logs)
    return dict(counter)


def difficulty_distribution(user, days=90):
    from fitness.models import WorkoutLog

    start, end = _date_range(days)
    logs = WorkoutLog.objects.filter(
        session__user=user, session__scheduled_date__range=(start, end)
    ).select_related('exercise')
    counter = Counter(log.exercise.difficulty for log in logs)
    return dict(counter)


def weight_trend(user, days=90):
    from fitness.models import BodyMeasurement

    start, end = _date_range(days)
    measurements = BodyMeasurement.objects.filter(
        user=user, date__range=(start, end), weight_kg__isnull=False
    ).order_by('date')
    return [{'date': m.date.isoformat(), 'weight_kg': m.weight_kg} for m in measurements]


def calories_trend(user, days=30):
    from fitness.models import WorkoutSession

    start, end = _date_range(days)
    sessions = WorkoutSession.objects.filter(
        user=user, scheduled_date__range=(start, end), calories_burned__isnull=False
    ).order_by('scheduled_date')
    return [{'date': s.scheduled_date.isoformat(), 'calories': s.calories_burned} for s in sessions]


def nutrition_trend(user, days=14):
    from fitness.models import NutritionLog

    start, end = _date_range(days)
    logs = NutritionLog.objects.filter(user=user, date__range=(start, end)).order_by('date')
    return [
        {'date': log.date.isoformat(), 'calories': log.total_calories, 'protein': log.total_protein_g}
        for log in logs
    ]


def hydration_trend(user, days=14):
    from fitness.models import HydrationLog

    start, end = _date_range(days)
    totals = (
        HydrationLog.objects.filter(user=user, date__range=(start, end))
        .values('date')
        .annotate(total_ml=Sum('amount_ml'))
        .order_by('date')
    )
    return [{'date': row['date'].isoformat(), 'total_ml': row['total_ml']} for row in totals]


def sleep_trend(user, days=14):
    from fitness.models import HabitLog

    start, end = _date_range(days)
    logs = HabitLog.objects.filter(user=user, date__range=(start, end)).order_by('date')
    return [{'date': log.date.isoformat(), 'sleep_hours': log.sleep_hours} for log in logs]


def goal_progress_summary(user):
    from fitness.models import FitnessGoal

    goals = FitnessGoal.objects.filter(user=user, status='active')
    return [{'title': g.title or g.get_goal_type_display(), 'progress': g.progress_percentage} for g in goals]


def build_dashboard_summary(user):
    """Aggregate everything the dashboard view needs in one call."""
    return {
        'workout_frequency': workout_frequency(user, days=7),
        'streak': current_streak(user),
        'avg_duration': average_workout_duration(user, days=30),
        'completion_rate': exercise_completion_rate(user, days=30),
        'goal_progress': goal_progress_summary(user),
        'weight_trend': weight_trend(user, days=30),
        'calories_trend': calories_trend(user, days=14),
        'hydration_trend': hydration_trend(user, days=7),
        'sleep_trend': sleep_trend(user, days=7),
    }


def build_full_statistics(user):
    """Aggregate everything the /statistics/ page needs."""
    return {
        'workout_frequency_30d': workout_frequency(user, days=30),
        'avg_duration': average_workout_duration(user, days=30),
        'completion_rate': exercise_completion_rate(user, days=30),
        'streak': current_streak(user),
        'muscle_group_distribution': muscle_group_distribution(user),
        'difficulty_distribution': difficulty_distribution(user),
        'weight_trend': weight_trend(user),
        'calories_trend': calories_trend(user),
        'nutrition_trend': nutrition_trend(user),
        'hydration_trend': hydration_trend(user),
        'sleep_trend': sleep_trend(user),
        'goal_progress': goal_progress_summary(user),
    }
