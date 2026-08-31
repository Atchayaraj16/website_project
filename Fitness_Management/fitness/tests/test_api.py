"""API tests: authentication, CRUD, permissions, and the AI ask endpoint."""
import pytest
from django.urls import reverse
from rest_framework import status

pytestmark = pytest.mark.django_db


class TestAuthenticationRequired:
    def test_goals_requires_auth(self, api_client):
        response = api_client.get('/api/goals/')
        assert response.status_code in (401, 403)

    def test_exercises_public_read(self, api_client, exercises):
        response = api_client.get('/api/exercises/')
        assert response.status_code == 200


class TestFitnessGoalAPI:
    def test_create_goal(self, auth_client):
        payload = {'goal_type': 'strength', 'title': 'Get Stronger', 'status': 'active'}
        response = auth_client.post('/api/goals/', payload)
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['title'] == 'Get Stronger'

    def test_list_goals_scoped_to_user(self, auth_client, active_goal, other_user):
        from fitness.models import FitnessGoal

        FitnessGoal.objects.create(user=other_user, goal_type='endurance', title='Other Goal')
        response = auth_client.get('/api/goals/')
        assert response.status_code == 200
        titles = [g['title'] for g in response.data['results']]
        assert 'Lose 5kg' in titles
        assert 'Other Goal' not in titles


class TestExerciseAPI:
    def test_filter_by_category(self, auth_client, exercises):
        response = auth_client.get('/api/exercises/?category=cardio')
        assert response.status_code == 200
        for item in response.data['results']:
            assert item['category'] == 'cardio'

    def test_non_admin_cannot_create_exercise(self, auth_client):
        response = auth_client.post('/api/exercises/', {
            'name': 'New Exercise', 'category': 'strength', 'muscle_group': 'core',
            'instructions': 'Do it', 'equipment': 'none', 'difficulty': 'beginner',
        })
        assert response.status_code in (403, 401)


class TestWorkoutSessionAPI:
    def test_create_session_sets_owner(self, auth_client, user):
        response = auth_client.post('/api/workout-sessions/', {'status': 'planned'})
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data['user'] == user.id


class TestAIAskEndpoint:
    def test_ai_ask_requires_question(self, auth_client):
        response = auth_client.post('/api/ai/ask/', {'question': ''})
        assert response.status_code == 400

    def test_ai_ask_returns_structured_response(self, auth_client, exercises):
        response = auth_client.post('/api/ai/ask/', {
            'question': 'Create a 3-day workout plan for muscle building.',
            'persona': 'personal_trainer', 'level': 'intermediate',
        })
        assert response.status_code == 200
        assert response.data['success'] is True
        assert response.data['intent'] == 'WORKOUT_PLAN_GENERATION'
        assert 'answer' in response.data

    def test_ai_ask_unauthenticated_rejected(self, api_client):
        response = api_client.post('/api/ai/ask/', {'question': 'Hello'})
        assert response.status_code in (401, 403)

    def test_ai_ask_logs_interaction(self, auth_client, user):
        from fitness.models import AIInteraction

        auth_client.post('/api/ai/ask/', {'question': 'What is my goal progress?'})
        assert AIInteraction.objects.filter(user=user).exists()


class TestStatisticsAndRecommendationsEndpoints:
    def test_statistics_endpoint(self, auth_client):
        response = auth_client.get('/api/statistics/')
        assert response.status_code == 200
        assert response.data['success'] is True

    def test_recommendations_endpoint(self, auth_client, exercises):
        response = auth_client.get('/api/recommendations/')
        assert response.status_code == 200
        assert 'results' in response.data


class TestGlobalSearchEndpoint:
    def test_search_returns_exercise_matches(self, api_client, exercises):
        response = api_client.get('/api/search/?q=Push')
        assert response.status_code == 200
        assert response.data['total'] >= 1

    def test_search_empty_query(self, api_client):
        response = api_client.get('/api/search/?q=')
        assert response.status_code == 200
        assert response.data['total'] == 0
