"""
Progress analytics & prediction service.

Implements simple, transparent statistical estimation (linear trend
projection) rather than a black-box ML model, so behaviour is easy to
reason about and test. All outputs are explicitly framed as estimates.
"""
from datetime import timedelta

from django.utils import timezone

from fitness.services import statistics as stats_service


def _linear_trend(points):
    """
    Given a list of (x, y) numeric pairs, return (slope, intercept) using
    ordinary least squares. Returns (0, y_mean) if fewer than 2 points.
    """
    n = len(points)
    if n == 0:
        return 0.0, 0.0
    if n == 1:
        return 0.0, points[0][1]

    mean_x = sum(p[0] for p in points) / n
    mean_y = sum(p[1] for p in points) / n
    numerator = sum((p[0] - mean_x) * (p[1] - mean_y) for p in points)
    denominator = sum((p[0] - mean_x) ** 2 for p in points)
    if denominator == 0:
        return 0.0, mean_y
    slope = numerator / denominator
    intercept = mean_y - slope * mean_x
    return slope, intercept


def project_measurement_trend(user, field='weight_kg', horizon_days=30):
    """Project a body-measurement metric forward using a linear trend."""
    from fitness.models import BodyMeasurement

    qs = BodyMeasurement.objects.filter(user=user, **{f'{field}__isnull': False}).order_by('date')
    if not qs.exists():
        return {
            'available': False,
            'message': 'Not enough measurement history to make a projection yet. Log a few more entries.',
        }

    first_date = qs.first().date
    points = [((m.date - first_date).days, getattr(m, field)) for m in qs]
    slope, intercept = _linear_trend(points)

    last_x = points[-1][0]
    projected_x = last_x + horizon_days
    projected_value = round(slope * projected_x + intercept, 2)
    current_value = points[-1][1]

    return {
        'available': True,
        'metric': field,
        'current_value': current_value,
        'projected_value': projected_value,
        'horizon_days': horizon_days,
        'daily_rate': round(slope, 4),
        'is_estimate': True,
    }


def project_goal_completion(goal):
    """
    Estimate whether/when a FitnessGoal is likely to be completed based on
    its recorded progress history (ProgressRecord entries), using a simple
    linear trend. Returns an estimate, never a guarantee.
    """
    from fitness.models import ProgressRecord

    records = ProgressRecord.objects.filter(goal=goal).order_by('date')
    if records.count() < 2 or goal.target_value is None:
        return {
            'available': False,
            'message': 'Not enough progress history yet to project a completion date for this goal.',
        }

    first_date = records.first().date
    points = [((r.date - first_date).days, r.metric_value) for r in records]
    slope, intercept = _linear_trend(points)

    if slope == 0:
        return {
            'available': False,
            'message': 'Progress has been flat recently, so a completion date cannot be estimated yet.',
        }

    # Solve for x where slope*x + intercept == target_value
    days_needed = (goal.target_value - intercept) / slope
    last_x = points[-1][0]
    remaining_days = round(days_needed - last_x)

    if remaining_days < 0:
        risk = 'goal_likely_already_met_or_off_track'
    elif remaining_days <= 14:
        risk = 'on_track'
    elif remaining_days <= 60:
        risk = 'moderate_risk'
    else:
        risk = 'high_risk'

    projected_date = timezone.localdate() + timedelta(days=max(remaining_days, 0))

    return {
        'available': True,
        'estimated_days_remaining': max(remaining_days, 0),
        'estimated_completion_date': projected_date.isoformat(),
        'goal_risk_indicator': risk,
        'is_estimate': True,
    }


def consistency_forecast(user, lookback_days=28):
    """
    Estimate expected weekly workout consistency based on recent history.
    """
    freq = stats_service.workout_frequency(user, days=lookback_days)
    weeks = max(lookback_days / 7, 1)
    avg_per_week = round(freq['completed'] / weeks, 1)

    if avg_per_week >= 4:
        outlook = 'strong'
    elif avg_per_week >= 2:
        outlook = 'moderate'
    else:
        outlook = 'needs_improvement'

    return {
        'avg_completed_sessions_per_week': avg_per_week,
        'lookback_days': lookback_days,
        'outlook': outlook,
        'is_estimate': True,
    }


def weekly_activity_trend(user, weeks=6):
    """Return completed-session counts bucketed by week for the last N weeks."""
    from fitness.models import WorkoutSession

    today = timezone.localdate()
    buckets = []
    for i in range(weeks - 1, -1, -1):
        week_end = today - timedelta(days=7 * i)
        week_start = week_end - timedelta(days=6)
        count = WorkoutSession.objects.filter(
            user=user, status='completed', scheduled_date__range=(week_start, week_end)
        ).count()
        buckets.append({'week_start': week_start.isoformat(), 'completed_sessions': count})
    return buckets


def build_progress_report(user):
    """Full progress-prediction bundle used by the AI PROGRESS_PREDICTION intent."""
    from fitness.models import FitnessGoal

    active_goals = FitnessGoal.objects.filter(user=user, status='active')
    goal_projections = []
    for goal in active_goals:
        projection = project_goal_completion(goal)
        projection['goal'] = goal.title or goal.get_goal_type_display()
        goal_projections.append(projection)

    return {
        'weight_projection': project_measurement_trend(user, 'weight_kg'),
        'consistency_forecast': consistency_forecast(user),
        'weekly_activity_trend': weekly_activity_trend(user),
        'goal_projections': goal_projections,
        'disclaimer': (
            'These figures are statistical estimates based on your logged data, '
            'not medical or guaranteed outcomes.'
        ),
    }
