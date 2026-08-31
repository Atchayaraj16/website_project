"""Model-level tests: fields, computed properties, constraints."""
import pytest
from django.db import IntegrityError
from django.utils import timezone

from fitness.models import (
    BodyMeasurement, Exercise, FitnessGoal, UserProfile, WorkoutPlan, WorkoutSession,
)

pytestmark = pytest.mark.django_db


class TestUserProfile:
    def test_bmi_calculation(self, user):
        profile = user.profile
        profile.height_cm = 180
        profile.weight_kg = 81
        profile.save()
        assert profile.bmi == 25.0

    def test_bmi_none_without_height(self, user):
        profile = user.profile
        profile.height_cm = None
        profile.save()
        assert profile.bmi is None


class TestFitnessGoal:
    def test_progress_percentage(self, active_goal):
        # start=85, target=80, current=82.5 -> 50% progress
        assert active_goal.progress_percentage == 50.0

    def test_progress_percentage_clamped(self, user):
        goal = FitnessGoal.objects.create(
            user=user, goal_type='strength', start_value=0, target_value=10, current_value=15,
        )
        assert goal.progress_percentage == 100

    def test_progress_percentage_no_data(self, user):
        goal = FitnessGoal.objects.create(user=user, goal_type='general_fitness')
        assert goal.progress_percentage == 0


class TestExercise:
    def test_estimated_calories(self):
        exercise = Exercise.objects.create(
            name='Test Exercise', category='strength', muscle_group='core',
            instructions='x', duration_minutes=10, calories_per_minute=5,
        )
        assert exercise.estimated_calories == 50.0

    def test_str_representation(self):
        exercise = Exercise.objects.create(
            name='Test Exercise', category='cardio', muscle_group='cardio', instructions='x',
        )
        assert str(exercise) == 'Test Exercise'


class TestWorkoutPlan:
    def test_total_exercise_count(self, user, exercises):
        plan = WorkoutPlan.objects.create(user=user, name='My Plan', difficulty='beginner')
        from fitness.models import WorkoutExercise
        WorkoutExercise.objects.create(workout_plan=plan, exercise=exercises[0], day_of_week=1, order=1)
        WorkoutExercise.objects.create(workout_plan=plan, exercise=exercises[1], day_of_week=1, order=2)
        assert plan.total_exercise_count == 2


class TestBodyMeasurement:
    def test_unique_per_day_constraint(self, user):
        today = timezone.localdate()
        BodyMeasurement.objects.create(user=user, date=today, weight_kg=80)
        with pytest.raises(IntegrityError):
            BodyMeasurement.objects.create(user=user, date=today, weight_kg=81)


class TestWorkoutSession:
    def test_default_status_is_planned(self, user):
        session = WorkoutSession.objects.create(user=user)
        assert session.status == 'planned'
