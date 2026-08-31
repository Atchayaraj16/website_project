"""
AI Fitness Assistant orchestrator.

This module is the single entry point for the natural-language assistant.
It performs lightweight, local intent detection (no external API required),
extracts simple entities from the question, and routes the request to the
appropriate domain service (recommendations, progress, nutrition,
statistics, search). It also renders the final answer text, adapting tone
and depth to the selected persona and explanation level.

Architecture (see README for the full diagram):
    Frontend -> Django REST API -> AI Service / Orchestrator ->
    Intent Detection -> Entity Extraction ->
    Database / Recommendation / Analytics Services -> Response Generator -> Frontend

If settings.AI_API_KEY is set, `call_external_llm` can be extended to call
an external provider; by default the app runs entirely in local mode.
"""
import re

from django.conf import settings

from fitness.services import nutrition as nutrition_service
from fitness.services import progress as progress_service
from fitness.services import recommendations as recommendation_service
from fitness.services import search as search_service
from fitness.services import statistics as statistics_service

INTENTS = [
    'WORKOUT_RECOMMENDATION',
    'WORKOUT_PLAN_GENERATION',
    'EXERCISE_SEARCH',
    'EXERCISE_INFO',
    'FITNESS_GOAL',
    'PROGRESS_ANALYSIS',
    'PROGRESS_PREDICTION',
    'NUTRITION_ANALYSIS',
    'HYDRATION_ANALYSIS',
    'HABIT_ANALYSIS',
    'STATISTICS',
    'FITNESS_COMPARISON',
    'GENERAL_FITNESS',
    'UNKNOWN',
]

_INTENT_KEYWORDS = [
    ('WORKOUT_PLAN_GENERATION', ['create a', 'build a plan', 'weekly plan', 'workout plan for', 'generate a plan', 'day plan', 'plan for']),
    ('WORKOUT_RECOMMENDATION', ['recommend', 'suggest a workout', 'suggest an exercise', 'what should i do', 'home workout']),
    ('EXERCISE_SEARCH', ['exercises for', 'target my', 'exercises that target', 'find exercises', 'search exercise']),
    ('EXERCISE_INFO', ['how do i do', 'explain progressive overload', 'what is', 'how to perform', 'explain']),
    ('FITNESS_GOAL', ['my goal', 'set a goal', 'fitness goal', 'goal progress']),
    ('PROGRESS_PREDICTION', ['predict', 'projection', 'will i reach', 'forecast', 'when will i']),
    ('PROGRESS_ANALYSIS', ['analyze my progress', 'progress this month', 'how is my progress', 'why is my progress']),
    ('NUTRITION_ANALYSIS', ['nutrition', 'calories', 'diet', 'protein', 'meal']),
    ('HYDRATION_ANALYSIS', ['water', 'hydration', 'drink']),
    ('HABIT_ANALYSIS', ['sleep', 'habit', 'consistency', 'streak']),
    ('STATISTICS', ['statistics', 'stats', 'summary of my', 'how many workouts']),
    ('FITNESS_COMPARISON', ['compare', 'versus', ' vs ', 'better than']),
]

GOAL_KEYWORDS = {
    'muscle building': 'muscle_building', 'muscle': 'muscle_building', 'strength': 'strength',
    'weight loss': 'weight_loss', 'lose weight': 'weight_loss', 'fat loss': 'weight_loss',
    'weight gain': 'weight_gain', 'endurance': 'endurance', 'flexibility': 'flexibility',
    'general fitness': 'general_fitness', 'consistency': 'habit_consistency',
}
MUSCLE_KEYWORDS = ['chest', 'back', 'legs', 'shoulders', 'arms', 'core', 'full body', 'cardio']
EQUIPMENT_KEYWORDS = ['dumbbell', 'barbell', 'resistance band', 'machine', 'kettlebell', 'bodyweight', 'no equipment']


def detect_intent(question):
    text = question.lower().strip()
    if not text:
        return 'UNKNOWN'

    for intent, keywords in _INTENT_KEYWORDS:
        if any(keyword in text for keyword in keywords):
            return intent

    fitness_terms = ['workout', 'exercise', 'fitness', 'training', 'gym', 'rep', 'set', 'recovery']
    if any(term in text for term in fitness_terms):
        return 'GENERAL_FITNESS'

    return 'UNKNOWN'


def extract_entities(question):
    text = question.lower()
    entities = {}

    for phrase, goal_type in GOAL_KEYWORDS.items():
        if phrase in text:
            entities['goal'] = goal_type
            break

    duration_match = re.search(r'(\d{1,3})\s*-?\s*(minute|min)', text)
    if duration_match:
        entities['duration'] = int(duration_match.group(1))

    days_match = re.search(r'(\d)\s*-?\s*day', text)
    if days_match:
        entities['days'] = int(days_match.group(1))

    for muscle in MUSCLE_KEYWORDS:
        if muscle in text:
            entities['muscle_group'] = muscle.replace(' ', '_')
            break

    for equipment in EQUIPMENT_KEYWORDS:
        if equipment in text:
            entities['equipment'] = equipment.replace(' ', '_')
            break

    if 'beginner' in text:
        entities['level'] = 'beginner'
    elif 'advanced' in text:
        entities['level'] = 'advanced'
    elif 'intermediate' in text:
        entities['level'] = 'intermediate'

    return entities


# ---------------------------------------------------------------------------
# Persona / explanation-level tone adaptation
# ---------------------------------------------------------------------------
PERSONA_INTROS = {
    'casual_coach': "Hey! ",
    'beginner': "No worries, let's keep this simple. ",
    'student': "Here's a clear breakdown. ",
    'personal_trainer': "Alright, let's get to work. ",
    'fitness_enthusiast': "Love the energy! ",
    'data_analyst': "Here's the data-backed answer. ",
}

LEVEL_SUFFIXES = {
    'beginner': " I'll keep the explanation simple and avoid jargon.",
    'intermediate': " I'll include a bit more technical detail here.",
    'advanced': " I'll include more technical and programming detail.",
    'expert': " I'll include full technical detail, including relevant metrics.",
}


def _apply_tone(answer, persona='casual_coach', level='beginner'):
    intro = PERSONA_INTROS.get(persona, '')
    return f"{intro}{answer}"


# ---------------------------------------------------------------------------
# Workout plan generation
# ---------------------------------------------------------------------------
def generate_workout_plan(user, goal_type=None, days=None, duration=None, equipment=None, categories=None):
    """
    Build a structured weekly workout plan from user preferences and
    available data (profile, goals, history). Does not persist anything;
    callers may create WorkoutPlan/WorkoutExercise rows from the result.
    """
    from fitness.models import Exercise, FitnessGoal, UserProfile

    profile = UserProfile.objects.filter(user=user).first()
    goal = FitnessGoal.objects.filter(user=user, status='active').first()

    resolved_goal_type = goal_type or (goal.goal_type if goal else 'general_fitness')
    resolved_days = days or (profile.available_days_per_week if profile else 3)
    resolved_days = max(1, min(resolved_days, 7))
    resolved_duration = duration or (profile.workout_duration_preference if profile else 30)
    level = profile.fitness_level if profile else 'beginner'

    wanted_categories = categories or recommendation_service.GOAL_TO_CATEGORY.get(resolved_goal_type, {'strength', 'cardio'})
    allowed_difficulty = recommendation_service.LEVEL_TO_DIFFICULTY.get(level, {'beginner'})

    pool = list(Exercise.objects.filter(
        is_active=True, category__in=wanted_categories, difficulty__in=allowed_difficulty,
    ).order_by('-popularity_score', 'name'))

    if not pool:
        pool = list(Exercise.objects.filter(is_active=True).order_by('-popularity_score', 'name'))

    day_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    plan_days = []
    exercises_per_day = 5
    cursor = 0

    for day_index in range(resolved_days):
        day_exercises = []
        elapsed = 0
        attempts = 0
        while elapsed < resolved_duration and attempts < len(pool) * 2 and pool:
            exercise = pool[cursor % len(pool)]
            cursor += 1
            attempts += 1
            session_time = exercise.duration_minutes
            if elapsed + session_time > resolved_duration and day_exercises:
                break
            day_exercises.append({
                'exercise_id': exercise.id,
                'exercise_name': exercise.name,
                'sets': exercise.default_sets,
                'reps': exercise.default_reps,
                'rest_seconds': exercise.rest_seconds,
                'estimated_minutes': session_time,
            })
            elapsed += session_time
            if len(day_exercises) >= exercises_per_day:
                break

        plan_days.append({
            'day': day_names[day_index % 7],
            'exercises': day_exercises,
            'estimated_duration_minutes': elapsed,
        })

    explanation = (
        f"This {resolved_days}-day plan targets {resolved_goal_type.replace('_', ' ')} "
        f"at a {level} level, using sessions of about {resolved_duration} minutes built from "
        f"{'/'.join(sorted(wanted_categories))} exercises that match your profile."
    )

    return {
        'goal_type': resolved_goal_type,
        'days_per_week': resolved_days,
        'session_duration_minutes': resolved_duration,
        'fitness_level': level,
        'days': plan_days,
        'explanation': explanation,
    }


# ---------------------------------------------------------------------------
# Intent handlers -> (answer_text, data)
# ---------------------------------------------------------------------------
def _handle_workout_plan_generation(user, entities, level):
    plan = generate_workout_plan(
        user,
        goal_type=entities.get('goal'),
        days=entities.get('days'),
        duration=entities.get('duration'),
    )
    summary_lines = [f"{d['day']}: {len(d['exercises'])} exercises (~{d['estimated_duration_minutes']} min)" for d in plan['days']]
    answer = "Here's a personalized plan:\n" + "\n".join(summary_lines) + f"\n\n{plan['explanation']}"
    return answer, plan


def _handle_workout_recommendation(user, entities, level):
    equipment = {entities['equipment']} if 'equipment' in entities else None
    category = None
    if 'goal' in entities:
        cats = recommendation_service.GOAL_TO_CATEGORY.get(entities['goal'])
        category = next(iter(cats)) if cats else None
    recs = recommendation_service.recommend_exercises(user, limit=5, available_equipment=equipment, category=category)
    if not recs:
        return "I couldn't find matching exercises yet — try logging your profile and goals first.", {'recommendations': []}
    lines = [f"- {r['exercise'].name}: {r['reason']}" for r in recs]
    answer = "Here are some recommended exercises:\n" + "\n".join(lines)
    data = {'recommendations': [{'exercise': r['exercise'].name, 'score': r['score'], 'reason': r['reason']} for r in recs]}
    return answer, data


def _handle_exercise_search(user, entities, level):
    from fitness.models import Exercise

    query = entities.get('muscle_group', '').replace('_', ' ')
    if query:
        results = Exercise.objects.filter(muscle_group__icontains=query, is_active=True)[:8]
    else:
        results = Exercise.objects.filter(is_active=True)[:8]
    if not results:
        return f"I couldn't find exercises for '{query}'. Try a different muscle group.", {'results': []}
    lines = [f"- {ex.name} ({ex.get_muscle_group_display()}, {ex.get_difficulty_display()})" for ex in results]
    answer = "Here are some matching exercises:\n" + "\n".join(lines)
    return answer, {'results': [ex.name for ex in results]}


def _handle_exercise_info(user, entities, level):
    explanations = {
        'beginner': "Progressive overload means gradually doing a little more over time — more reps, weight, or sets — so your body keeps adapting.",
        'intermediate': "Progressive overload is the gradual increase of training stress (load, volume, or frequency) over time to drive continued strength and hypertrophy adaptations.",
        'advanced': "Progressive overload refers to systematically increasing training variables (intensity, volume, density) beyond the body's current adaptation threshold, typically periodized across mesocycles.",
        'expert': "Progressive overload operates on the principle of the general adaptation syndrome: incremental increases in mechanical tension, metabolic stress, and muscle damage stimuli must exceed prior exposure to elicit continued neuromuscular and hypertrophic adaptation, managed through periodized load/volume progression and fatigue management.",
    }
    answer = explanations.get(level, explanations['beginner'])
    return answer, {'topic': 'progressive_overload'}


def _handle_fitness_goal(user, entities, level):
    from fitness.models import FitnessGoal

    goals = FitnessGoal.objects.filter(user=user, status='active')
    if not goals:
        return "You don't have any active fitness goals yet. Set one from the Goals page to get personalized guidance.", {'goals': []}
    lines = [f"- {g.title or g.get_goal_type_display()}: {g.progress_percentage}% complete" for g in goals]
    answer = "Here is your current goal progress:\n" + "\n".join(lines)
    return answer, {'goals': [{'title': g.title or g.get_goal_type_display(), 'progress': g.progress_percentage} for g in goals]}


def _handle_progress_analysis(user, entities, level):
    summary = statistics_service.build_dashboard_summary(user)
    freq = summary['workout_frequency']
    answer = (
        f"In the last 7 days you completed {freq['completed']} of {freq['total']} scheduled workouts, "
        f"with a current streak of {summary['streak']} day(s) and an average session length of "
        f"{summary['avg_duration']} minutes over the last 30 days."
    )
    if freq['total'] and freq['completed'] < freq['total'] / 2:
        answer += " Your completion rate has dipped recently — consider shorter or lighter sessions to rebuild consistency."
    return answer, summary


def _handle_progress_prediction(user, entities, level):
    report = progress_service.build_progress_report(user)
    weight = report['weight_projection']
    if weight.get('available'):
        answer = (
            f"Based on your recent trend, your {weight['metric']} is projected to move from "
            f"{weight['current_value']} to about {weight['projected_value']} over the next {weight['horizon_days']} days. "
            f"{report['disclaimer']}"
        )
    else:
        answer = weight.get('message', 'Not enough data yet for a projection.') + f" {report['disclaimer']}"
    return answer, report


def _handle_nutrition_analysis(user, entities, level):
    avg = nutrition_service.weekly_average(user)
    insight = nutrition_service.generate_wellness_insight(user)
    answer = (
        f"Over the last 7 days you averaged {avg['avg_calories']} kcal, {avg['avg_protein_g']}g protein, "
        f"{avg['avg_carbs_g']}g carbs and {avg['avg_fat_g']}g fat per day ({avg['days_logged']} day(s) logged). {insight}"
    )
    return answer, avg


def _handle_hydration_analysis(user, entities, level):
    trend = statistics_service.hydration_trend(user, days=7)
    if not trend:
        return "No hydration logs yet this week — try logging your water intake.", {'trend': []}
    total = sum(item['total_ml'] for item in trend)
    avg = round(total / len(trend), 0)
    answer = f"Your average daily hydration over the last {len(trend)} logged day(s) is about {avg}ml."
    return answer, {'trend': trend, 'average_ml': avg}


def _handle_habit_analysis(user, entities, level):
    sleep_trend = statistics_service.sleep_trend(user, days=7)
    forecast = progress_service.consistency_forecast(user)
    valid_sleep = [s['sleep_hours'] for s in sleep_trend if s['sleep_hours'] is not None]
    avg_sleep = round(sum(valid_sleep) / len(valid_sleep), 1) if valid_sleep else None
    answer = f"Your workout consistency outlook is '{forecast['outlook']}' at {forecast['avg_completed_sessions_per_week']} sessions/week."
    if avg_sleep is not None:
        answer += f" Average sleep over the last week is {avg_sleep} hours."
    return answer, {'consistency': forecast, 'avg_sleep_hours': avg_sleep}


def _handle_statistics(user, entities, level):
    full_stats = statistics_service.build_full_statistics(user)
    answer = (
        f"In the last 30 days: {full_stats['workout_frequency_30d']['completed']} workouts completed, "
        f"{full_stats['completion_rate']}% completion rate, current streak {full_stats['streak']} day(s)."
    )
    return answer, full_stats


def _handle_fitness_comparison(user, entities, level):
    answer = (
        "Comparisons depend on your goal: strength training builds maximal force and muscle, "
        "while cardio/HIIT improves cardiovascular endurance and calorie expenditure. "
        "For most general fitness goals, a mix of both tends to outperform either alone."
    )
    return answer, {}


def _handle_general_fitness(user, entities, level):
    answer = (
        "I can help with workout plans, exercise recommendations, progress analysis, nutrition summaries, "
        "and more. Try asking something like 'Create a 4-day workout plan for muscle building.'"
    )
    return answer, {}


def _handle_unknown(user, entities, level):
    answer = (
        "I'm not sure I understood that. Try asking about a workout plan, exercise recommendations, "
        "your progress, nutrition, hydration, or habits."
    )
    return answer, {}


_INTENT_HANDLERS = {
    'WORKOUT_PLAN_GENERATION': _handle_workout_plan_generation,
    'WORKOUT_RECOMMENDATION': _handle_workout_recommendation,
    'EXERCISE_SEARCH': _handle_exercise_search,
    'EXERCISE_INFO': _handle_exercise_info,
    'FITNESS_GOAL': _handle_fitness_goal,
    'PROGRESS_ANALYSIS': _handle_progress_analysis,
    'PROGRESS_PREDICTION': _handle_progress_prediction,
    'NUTRITION_ANALYSIS': _handle_nutrition_analysis,
    'HYDRATION_ANALYSIS': _handle_hydration_analysis,
    'HABIT_ANALYSIS': _handle_habit_analysis,
    'STATISTICS': _handle_statistics,
    'FITNESS_COMPARISON': _handle_fitness_comparison,
    'GENERAL_FITNESS': _handle_general_fitness,
    'UNKNOWN': _handle_unknown,
}

SAFETY_TRIGGERS = [
    'chest pain', "can't breathe", 'cannot breathe', 'severe pain', 'passed out',
    'fainted', 'heart attack', 'suicidal', 'chest tightness',
]


def _safety_check(question):
    text = question.lower()
    for trigger in SAFETY_TRIGGERS:
        if trigger in text:
            return (
                "This sounds like it could be a serious health concern. I'm not able to provide medical "
                "advice — please consult a qualified healthcare professional or seek emergency care if needed."
            )
    return None


def process_question(user, question, persona='casual_coach', level='beginner'):
    """
    Main orchestrator entry point. Returns a dict matching the documented
    /api/ai/ask/ response shape:
        {"success", "intent", "answer", "data", "source"}
    """
    question = (question or '').strip()
    if not question:
        return {
            'success': False, 'intent': 'UNKNOWN',
            'answer': 'Please enter a question so I can help.',
            'data': {}, 'source': 'validation',
        }

    safety_message = _safety_check(question)
    if safety_message:
        return {
            'success': True, 'intent': 'UNKNOWN', 'answer': safety_message,
            'data': {'safety_flag': True}, 'source': 'safety_guard',
        }

    intent = detect_intent(question)
    entities = extract_entities(question)
    handler = _INTENT_HANDLERS.get(intent, _handle_unknown)

    try:
        raw_answer, data = handler(user, entities, level)
    except Exception as exc:  # noqa: BLE001 - never leak internals to the user
        return {
            'success': False, 'intent': intent,
            'answer': "Something went wrong while processing your request. Please try again.",
            'data': {'error_type': type(exc).__name__}, 'source': 'error',
        }

    answer = _apply_tone(raw_answer, persona, level) + LEVEL_SUFFIXES.get(level, '')

    return {
        'success': True,
        'intent': intent,
        'entities': entities,
        'answer': answer,
        'data': data,
        'source': 'database_and_fitness_service' if settings.AI_API_KEY == '' else 'external_ai_provider',
    }
