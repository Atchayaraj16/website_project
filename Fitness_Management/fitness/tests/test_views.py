"""Frontend (template) view tests: dashboard, exercises, workouts, progress, nutrition, statistics, AI pages."""
import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db


class TestAuthPages:
    def test_home_redirects_authenticated_user_to_dashboard(self, client, user):
        client.force_login(user)
        response = client.get(reverse('home'))
        assert response.status_code == 302
        assert response.url == reverse('dashboard')

    def test_home_shows_landing_for_anonymous(self, client):
        response = client.get(reverse('home'))
        assert response.status_code == 200

    def test_register_creates_user_and_profile(self, client):
        response = client.post(reverse('register'), {
            'username': 'newuser', 'email': 'new@example.com',
            'password1': 'ComplexPass123!', 'password2': 'ComplexPass123!',
        })
        from django.contrib.auth.models import User
        from fitness.models import UserProfile

        assert User.objects.filter(username='newuser').exists()
        assert UserProfile.objects.filter(user__username='newuser').exists()

    def test_dashboard_requires_login(self, client):
        response = client.get(reverse('dashboard'))
        assert response.status_code == 302
        assert '/login/' in response.url


class TestDashboardPage:
    def test_dashboard_renders(self, client, user):
        client.force_login(user)
        response = client.get(reverse('dashboard'))
        assert response.status_code == 200
        assert b'Welcome back' in response.content


class TestExercisePages:
    def test_exercise_list_renders(self, client, user, exercises):
        client.force_login(user)
        response = client.get(reverse('exercises'))
        assert response.status_code == 200
        assert b'Push-Up' in response.content

    def test_exercise_list_filters_by_category(self, client, user, exercises):
        client.force_login(user)
        response = client.get(reverse('exercises'), {'category': 'cardio'})
        assert response.status_code == 200
        assert b'Running' in response.content

    def test_exercise_detail_renders(self, client, user, exercises):
        client.force_login(user)
        response = client.get(reverse('exercise_detail', args=[exercises[0].pk]))
        assert response.status_code == 200
        assert exercises[0].name.encode() in response.content

    def test_exercise_detail_404_for_missing(self, client, user):
        client.force_login(user)
        response = client.get(reverse('exercise_detail', args=[9999]))
        assert response.status_code == 404


class TestWorkoutPages:
    def test_workout_list_renders(self, client, user):
        client.force_login(user)
        response = client.get(reverse('workouts'))
        assert response.status_code == 200

    def test_create_workout_plan(self, client, user):
        client.force_login(user)
        response = client.post(reverse('workouts'), {
            'name': 'My New Plan', 'description': 'Test', 'difficulty': 'beginner',
            'days_per_week': 3, 'duration_weeks': 4, 'is_active': True,
        })
        from fitness.models import WorkoutPlan
        assert WorkoutPlan.objects.filter(user=user, name='My New Plan').exists()
        assert response.status_code == 302

    def test_generate_ai_workout(self, client, user, exercises):
        client.force_login(user)
        response = client.post(reverse('generate_ai_workout'))
        from fitness.models import WorkoutPlan
        assert response.status_code == 302
        assert WorkoutPlan.objects.filter(user=user, plan_type='ai_generated').exists()


class TestProgressAndNutritionPages:
    def test_progress_page_renders(self, client, user):
        client.force_login(user)
        response = client.get(reverse('progress'))
        assert response.status_code == 200

    def test_nutrition_page_renders(self, client, user):
        client.force_login(user)
        response = client.get(reverse('nutrition'))
        assert response.status_code == 200

    def test_hydration_page_renders(self, client, user):
        client.force_login(user)
        response = client.get(reverse('hydration'))
        assert response.status_code == 200

    def test_habits_page_renders(self, client, user):
        client.force_login(user)
        response = client.get(reverse('habits'))
        assert response.status_code == 200


class TestStatisticsAndRecommendationsPages:
    def test_statistics_page_renders(self, client, user):
        client.force_login(user)
        response = client.get(reverse('statistics'))
        assert response.status_code == 200

    def test_recommendations_page_renders(self, client, user, exercises):
        client.force_login(user)
        response = client.get(reverse('recommendations'))
        assert response.status_code == 200


class TestAIAssistantPage:
    def test_ai_assistant_page_shows_welcome_message(self, client, user):
        client.force_login(user)
        response = client.get(reverse('ai_assistant'))
        assert response.status_code == 200
        assert b'AI Fitness Assistant' in response.content

    def test_ai_assistant_post_creates_messages(self, client, user, exercises):
        client.force_login(user)
        client.get(reverse('ai_assistant'))  # ensure session + welcome message exist
        response = client.post(reverse('ai_assistant'), {
            'question': 'Suggest a 30-minute home workout.', 'persona': 'casual_coach', 'level': 'beginner',
        })
        assert response.status_code == 302
        from fitness.models import ChatMessage

        assert ChatMessage.objects.filter(session__user=user, role='user').exists()
        assert ChatMessage.objects.filter(session__user=user, role='assistant').count() >= 2


class TestSearchPage:
    def test_search_page_renders(self, client, exercises):
        response = client.get(reverse('search'), {'q': 'Push'})
        assert response.status_code == 200
