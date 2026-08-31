"""Shared pytest fixtures for the fitness test suite."""
import pytest
from django.contrib.auth.models import User

from fitness.models import Exercise, FitnessGoal, UserProfile


@pytest.fixture
def user(db):
    user = User.objects.create_user(username='testuser', email='test@example.com', password='TestPass123!')
    UserProfile.objects.create(
        user=user, age=28, height_cm=175, weight_kg=80, fitness_level='beginner',
        preferred_workout_type='mixed', available_days_per_week=3, workout_duration_preference=30,
    )
    return user


@pytest.fixture
def other_user(db):
    return User.objects.create_user(username='otheruser', email='other@example.com', password='TestPass123!')


@pytest.fixture
def active_goal(db, user):
    return FitnessGoal.objects.create(
        user=user, goal_type='weight_loss', title='Lose 5kg',
        start_value=85, target_value=80, current_value=82.5, unit='kg', status='active',
    )


@pytest.fixture
def exercises(db):
    data = [
        ('Push-Up', 'strength', 'chest', 'none', 'beginner'),
        ('Squat', 'strength', 'legs', 'none', 'beginner'),
        ('Running', 'cardio', 'cardio', 'none', 'beginner'),
        ('Deadlift', 'strength', 'back', 'barbell', 'advanced'),
        ('Plank', 'strength', 'core', 'none', 'beginner'),
    ]
    created = []
    for name, category, muscle, equipment, difficulty in data:
        created.append(Exercise.objects.create(
            name=name, category=category, muscle_group=muscle, equipment=equipment,
            difficulty=difficulty, instructions='Do it correctly.', duration_minutes=10,
        ))
    return created


@pytest.fixture
def api_client():
    from rest_framework.test import APIClient
    return APIClient()


@pytest.fixture
def auth_client(api_client, user):
    api_client.force_authenticate(user=user)
    return api_client
