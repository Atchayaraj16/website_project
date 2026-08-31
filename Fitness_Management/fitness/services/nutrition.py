"""
Nutrition analytics service.

Summarizes logged meals/food items into daily/weekly nutrition figures and
generates broad, non-medical wellness observations. Never provides medical
diagnoses or individualized medical treatment advice.
"""
from datetime import timedelta

from django.db.models import Sum
from django.utils import timezone


def recompute_daily_nutrition_log(user, date):
    """Recalculate and persist the NutritionLog aggregate for a given day."""
    from fitness.models import FoodItem, Meal, NutritionLog

    items = FoodItem.objects.filter(meal__user=user, meal__date=date)
    totals = items.aggregate(
        calories=Sum('calories'), protein=Sum('protein_g'),
        carbs=Sum('carbs_g'), fat=Sum('fat_g'),
    )

    log, _ = NutritionLog.objects.update_or_create(
        user=user, date=date,
        defaults={
            'total_calories': totals['calories'] or 0,
            'total_protein_g': totals['protein'] or 0,
            'total_carbs_g': totals['carbs'] or 0,
            'total_fat_g': totals['fat'] or 0,
        },
    )
    return log


def daily_summary(user, date=None):
    from fitness.models import NutritionLog

    date = date or timezone.localdate()
    try:
        log = NutritionLog.objects.get(user=user, date=date)
        return {
            'date': date.isoformat(),
            'total_calories': log.total_calories,
            'total_protein_g': log.total_protein_g,
            'total_carbs_g': log.total_carbs_g,
            'total_fat_g': log.total_fat_g,
        }
    except NutritionLog.DoesNotExist:
        return {'date': date.isoformat(), 'total_calories': 0, 'total_protein_g': 0, 'total_carbs_g': 0, 'total_fat_g': 0}


def weekly_average(user, days=7):
    from fitness.models import NutritionLog

    end = timezone.localdate()
    start = end - timedelta(days=days - 1)
    logs = NutritionLog.objects.filter(user=user, date__range=(start, end))
    count = logs.count()
    if count == 0:
        return {'avg_calories': 0, 'avg_protein_g': 0, 'avg_carbs_g': 0, 'avg_fat_g': 0, 'days_logged': 0}

    totals = logs.aggregate(
        calories=Sum('total_calories'), protein=Sum('total_protein_g'),
        carbs=Sum('total_carbs_g'), fat=Sum('total_fat_g'),
    )
    return {
        'avg_calories': round((totals['calories'] or 0) / count, 1),
        'avg_protein_g': round((totals['protein'] or 0) / count, 1),
        'avg_carbs_g': round((totals['carbs'] or 0) / count, 1),
        'avg_fat_g': round((totals['fat'] or 0) / count, 1),
        'days_logged': count,
    }


def generate_wellness_insight(user):
    """
    Produce a general, non-medical wellness observation from recent
    nutrition and hydration patterns. Explicitly avoids diagnostic claims.
    """
    from fitness.models import HydrationLog

    avg = weekly_average(user)
    if avg['days_logged'] == 0:
        return "No nutrition logs yet this week — log a few meals to see personalized wellness insights."

    notes = []
    if avg['avg_protein_g'] < 50:
        notes.append("your average protein intake looks on the lower side, which can affect muscle recovery")
    if avg['avg_calories'] < 1200:
        notes.append("your average logged calories look quite low for most active adults")
    elif avg['avg_calories'] > 3000:
        notes.append("your average logged calories are on the higher side relative to typical activity levels")

    hydration_total = HydrationLog.objects.filter(
        user=user, date__gte=timezone.localdate() - timedelta(days=7)
    ).aggregate(total=Sum('amount_ml'))['total'] or 0
    avg_hydration_ml = hydration_total / 7
    if avg_hydration_ml < 1500:
        notes.append("your average daily hydration looks below the commonly suggested range")

    if not notes:
        return (
            "Your recent nutrition and hydration logs look broadly balanced. "
            "This is a general wellness observation, not medical advice."
        )

    observation = "Based on your recent logs, " + "; and ".join(notes) + "."
    return observation + " This is a general wellness observation, not medical advice — consult a professional for personalized guidance."
