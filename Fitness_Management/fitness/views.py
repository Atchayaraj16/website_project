"""
Template-based frontend views for the AI Fitness Hub.

Business logic lives in fitness/services/*; views stay thin and focus on
orchestrating requests, forms and context for templates.
"""
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from fitness.forms import (
    BodyMeasurementForm, FitnessGoalForm, FoodItemForm, HabitLogForm,
    HydrationLogForm, MealForm, RegisterForm, UserProfileForm,
    WorkoutPlanForm, WorkoutSessionForm,
)
from fitness.models import (
    Achievement, BodyMeasurement, Challenge, ChatMessage, ChatSession,
    Exercise, FitnessGoal, HabitLog, HydrationLog, Meal, NutritionLog,
    UserProfile, WorkoutExercise, WorkoutLog, WorkoutPlan, WorkoutSession,
)
from fitness.services import ai as ai_service
from fitness.services import nutrition as nutrition_service
from fitness.services import progress as progress_service
from fitness.services import recommendations as recommendation_service
from fitness.services import search as search_service
from fitness.services import sentiment as sentiment_service
from fitness.services import statistics as statistics_service


def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'home.html')


def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserProfile.objects.create(user=user)
            login(request, user)
            messages.success(request, "Welcome to AI Fitness Hub! Let's set up your profile.")
            return redirect('profile')
    else:
        form = RegisterForm()
    return render(request, 'registration/register.html', {'form': form})


@login_required
def dashboard(request):
    summary = statistics_service.build_dashboard_summary(request.user)
    recent_sessions = WorkoutSession.objects.filter(user=request.user).order_by('-scheduled_date')[:5]
    recommended = recommendation_service.recommend_exercises(request.user, limit=3)
    active_goal = FitnessGoal.objects.filter(user=request.user, status='active').first()
    insight = nutrition_service.generate_wellness_insight(request.user)
    achievements = Achievement.objects.filter(user=request.user).order_by('-earned_at')[:5]

    context = {
        'summary': summary,
        'recent_sessions': recent_sessions,
        'recommended': recommended,
        'active_goal': active_goal,
        'daily_insight': insight,
        'achievements': achievements,
    }
    return render(request, 'dashboard.html', context)


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('profile')
    else:
        form = UserProfileForm(instance=profile)
    return render(request, 'profile/profile.html', {'form': form, 'profile': profile})


@login_required
def goal_list(request):
    goals = FitnessGoal.objects.filter(user=request.user)
    if request.method == 'POST':
        form = FitnessGoalForm(request.POST)
        if form.is_valid():
            goal = form.save(commit=False)
            goal.user = request.user
            goal.save()
            messages.success(request, 'Goal created.')
            return redirect('goals')
    else:
        form = FitnessGoalForm()
    return render(request, 'goals/goals.html', {'goals': goals, 'form': form})


@login_required
def goal_delete(request, pk):
    goal = get_object_or_404(FitnessGoal, pk=pk, user=request.user)
    if request.method == 'POST':
        goal.delete()
        messages.success(request, 'Goal removed.')
    return redirect('goals')


@login_required
def exercise_list(request):
    exercises = Exercise.objects.filter(is_active=True)
    category = request.GET.get('category')
    muscle_group = request.GET.get('muscle_group')
    difficulty = request.GET.get('difficulty')
    query = request.GET.get('q')

    if category:
        exercises = exercises.filter(category=category)
    if muscle_group:
        exercises = exercises.filter(muscle_group=muscle_group)
    if difficulty:
        exercises = exercises.filter(difficulty=difficulty)
    if query:
        exercises = exercises.filter(name__icontains=query)

    paginator = Paginator(exercises.order_by('name'), 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'page_obj': page_obj,
        'categories': Exercise.CATEGORY_CHOICES,
        'muscle_groups': Exercise.MUSCLE_GROUP_CHOICES,
        'difficulties': Exercise.DIFFICULTY_CHOICES,
        'filters': {'category': category, 'muscle_group': muscle_group, 'difficulty': difficulty, 'q': query},
    }
    return render(request, 'exercises/exercise_list.html', context)


@login_required
def exercise_detail(request, pk):
    exercise = get_object_or_404(Exercise, pk=pk)
    return render(request, 'exercises/exercise_detail.html', {'exercise': exercise})


@login_required
def workout_list(request):
    plans = WorkoutPlan.objects.filter(user=request.user)
    if request.method == 'POST':
        form = WorkoutPlanForm(request.POST, user=request.user)
        if form.is_valid():
            plan = form.save(commit=False)
            plan.user = request.user
            plan.plan_type = 'manual'
            plan.save()
            messages.success(request, 'Workout plan created.')
            return redirect('workout_detail', pk=plan.pk)
    else:
        form = WorkoutPlanForm(user=request.user)
    return render(request, 'workouts/workout_list.html', {'plans': plans, 'form': form})


@login_required
def workout_detail(request, pk):
    plan = get_object_or_404(WorkoutPlan, pk=pk, user=request.user)
    exercises_by_day = {}
    for we in plan.workout_exercises.select_related('exercise').order_by('day_of_week', 'order'):
        exercises_by_day.setdefault(we.get_day_of_week_display(), []).append(we)
    return render(request, 'workouts/workout_detail.html', {'plan': plan, 'exercises_by_day': exercises_by_day})


@login_required
def workout_delete(request, pk):
    plan = get_object_or_404(WorkoutPlan, pk=pk, user=request.user)
    if request.method == 'POST':
        plan.delete()
        messages.success(request, 'Workout plan deleted.')
    return redirect('workouts')


@login_required
def generate_ai_workout(request):
    if request.method == 'POST':
        plan_data = ai_service.generate_workout_plan(request.user)
        plan = WorkoutPlan.objects.create(
            user=request.user,
            name=f"AI Plan - {plan_data['goal_type'].replace('_', ' ').title()}",
            description='Automatically generated based on your profile and goals.',
            difficulty=plan_data['fitness_level'],
            plan_type='ai_generated',
            days_per_week=plan_data['days_per_week'],
            duration_weeks=4,
            ai_explanation=plan_data['explanation'],
        )
        order_counter = {}
        for day_index, day in enumerate(plan_data['days'], start=1):
            for order, ex in enumerate(day['exercises'], start=1):
                WorkoutExercise.objects.create(
                    workout_plan=plan,
                    exercise_id=ex['exercise_id'],
                    day_of_week=day_index,
                    order=order,
                    sets=ex['sets'],
                    reps=ex['reps'],
                    rest_seconds=ex['rest_seconds'],
                )
        messages.success(request, 'AI-generated workout plan created.')
        return redirect('workout_detail', pk=plan.pk)
    return redirect('workouts')


@login_required
def workout_session_view(request):
    sessions = WorkoutSession.objects.filter(user=request.user)[:20]
    if request.method == 'POST':
        form = WorkoutSessionForm(request.POST, user=request.user)
        if form.is_valid():
            session = form.save(commit=False)
            session.user = request.user
            if session.status == 'completed' and not session.completed_at:
                session.completed_at = timezone.now()
            session.save()
            messages.success(request, 'Workout session logged.')
            return redirect('workout_session')
    else:
        form = WorkoutSessionForm(user=request.user)
    return render(request, 'workouts/workout_session.html', {'sessions': sessions, 'form': form})


@login_required
@require_http_methods(['POST'])
def log_exercise_feedback(request, session_id):
    session = get_object_or_404(WorkoutSession, pk=session_id, user=request.user)
    exercise_id = request.POST.get('exercise_id')
    exercise = get_object_or_404(Exercise, pk=exercise_id)
    feedback_text = request.POST.get('feedback_text', '')
    sentiment_label = sentiment_service.sentiment_label(feedback_text) if feedback_text else ''

    WorkoutLog.objects.create(
        session=session,
        exercise=exercise,
        sets_completed=request.POST.get('sets_completed') or 0,
        reps_completed=request.POST.get('reps_completed') or None,
        feedback_text=feedback_text,
        sentiment=sentiment_label,
    )
    exercise.popularity_score += 1
    exercise.save(update_fields=['popularity_score'])
    messages.success(request, 'Feedback logged.')
    return redirect('workout_detail', pk=session.workout_plan_id) if session.workout_plan_id else redirect('workout_session')


@login_required
def progress_view(request):
    if request.method == 'POST':
        form = BodyMeasurementForm(request.POST)
        if form.is_valid():
            measurement = form.save(commit=False)
            measurement.user = request.user
            measurement.save()
            messages.success(request, 'Measurement logged.')
            return redirect('progress')
    else:
        form = BodyMeasurementForm(initial={'date': timezone.localdate()})

    measurements = BodyMeasurement.objects.filter(user=request.user)[:30]
    report = progress_service.build_progress_report(request.user)
    return render(request, 'progress/progress.html', {'form': form, 'measurements': measurements, 'report': report})


@login_required
def measurements_view(request):
    measurements = BodyMeasurement.objects.filter(user=request.user)
    return render(request, 'progress/measurements.html', {'measurements': measurements})


@login_required
def nutrition_view(request):
    from fitness.services.nutrition import recompute_daily_nutrition_log

    meals = Meal.objects.filter(user=request.user).prefetch_related('food_items')[:20]
    if request.method == 'POST':
        meal_form = MealForm(request.POST)
        if meal_form.is_valid():
            meal = meal_form.save(commit=False)
            meal.user = request.user
            meal.save()
            recompute_daily_nutrition_log(request.user, meal.date)
            messages.success(request, 'Meal logged.')
            return redirect('nutrition')
    else:
        meal_form = MealForm(initial={'date': timezone.localdate()})

    summary = nutrition_service.daily_summary(request.user)
    weekly = nutrition_service.weekly_average(request.user)
    insight = nutrition_service.generate_wellness_insight(request.user)

    context = {'meals': meals, 'meal_form': meal_form, 'summary': summary, 'weekly': weekly, 'insight': insight}
    return render(request, 'nutrition/nutrition.html', context)


@login_required
@require_http_methods(['POST'])
def add_food_item(request, meal_id):
    from fitness.services.nutrition import recompute_daily_nutrition_log

    meal = get_object_or_404(Meal, pk=meal_id, user=request.user)
    form = FoodItemForm(request.POST)
    if form.is_valid():
        item = form.save(commit=False)
        item.meal = meal
        item.save()
        recompute_daily_nutrition_log(request.user, meal.date)
        messages.success(request, 'Food item added.')
    return redirect('nutrition')


@login_required
def hydration_view(request):
    logs = HydrationLog.objects.filter(user=request.user)[:30]
    if request.method == 'POST':
        form = HydrationLogForm(request.POST)
        if form.is_valid():
            log = form.save(commit=False)
            log.user = request.user
            log.save()
            messages.success(request, 'Hydration logged.')
            return redirect('hydration')
    else:
        form = HydrationLogForm(initial={'date': timezone.localdate()})

    trend = statistics_service.hydration_trend(request.user)
    return render(request, 'nutrition/hydration.html', {'logs': logs, 'form': form, 'trend': trend})


@login_required
def habits_view(request):
    logs = HabitLog.objects.filter(user=request.user)[:30]
    if request.method == 'POST':
        form = HabitLogForm(request.POST)
        if form.is_valid():
            log = form.save(commit=False)
            log.user = request.user
            log.save()
            messages.success(request, 'Habit log saved.')
            return redirect('habits')
    else:
        form = HabitLogForm(initial={'date': timezone.localdate()})

    trend = statistics_service.sleep_trend(request.user)
    return render(request, 'nutrition/habits.html', {'logs': logs, 'form': form, 'trend': trend})


@login_required
def statistics_view(request):
    period = request.GET.get('period', 'monthly')
    days = 7 if period == 'weekly' else 30
    stats = statistics_service.build_full_statistics(request.user)
    return render(request, 'statistics/statistics.html', {'stats': stats, 'period': period, 'days': days})


@login_required
def recommendations_view(request):
    category = request.GET.get('category')
    exercise_recs = recommendation_service.recommend_exercises(request.user, limit=12, category=category)
    plan_recs = recommendation_service.recommend_workout_plans(request.user)
    context = {
        'exercise_recs': exercise_recs,
        'plan_recs': plan_recs,
        'categories': Exercise.CATEGORY_CHOICES,
        'selected_category': category,
    }
    return render(request, 'recommendations/recommendations.html', context)


@login_required
def challenges_view(request):
    challenges = Challenge.objects.filter(is_active=True)
    user_achievements = Achievement.objects.filter(user=request.user).values_list('challenge_id', flat=True)
    return render(request, 'challenges/challenges.html', {'challenges': challenges, 'user_achievement_challenge_ids': set(user_achievements)})


@login_required
def achievements_view(request):
    achievements = Achievement.objects.filter(user=request.user)
    return render(request, 'challenges/achievements.html', {'achievements': achievements})


@login_required
def ai_assistant_view(request):
    session, _ = ChatSession.objects.get_or_create(user=request.user, is_active=True)
    if not session.messages.exists():
        ChatMessage.objects.create(
            session=session, role='assistant',
            content=(
                "👋 Welcome to AI Fitness Hub! I'm your AI Fitness Assistant. "
                "How can I help you with your fitness journey today?"
            ),
        )

    if request.method == 'POST':
        question = request.POST.get('question', '').strip()
        persona = request.POST.get('persona', session.persona)
        level = request.POST.get('level', session.level)
        session.persona = persona
        session.level = level
        session.save(update_fields=['persona', 'level'])

        if question:
            ChatMessage.objects.create(session=session, role='user', content=question)
            result = ai_service.process_question(request.user, question, persona=persona, level=level)
            ChatMessage.objects.create(
                session=session, role='assistant', content=result['answer'], intent=result.get('intent', ''),
            )
        return redirect('ai_assistant')

    messages_qs = session.messages.order_by('created_at')
    context = {
        'session': session,
        'chat_messages': messages_qs,
        'personas': ChatSession.PERSONA_CHOICES,
        'levels': ChatSession.LEVEL_CHOICES,
    }
    return render(request, 'ai/assistant.html', context)


def global_search_view(request):
    query = request.GET.get('q', '')
    user = request.user if request.user.is_authenticated else None
    results = search_service.global_search(query, user=user)
    return render(request, 'search/search.html', {'results': results})
