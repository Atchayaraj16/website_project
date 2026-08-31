"""Tests for the recommendation engine and sentiment/statistics services."""
import pytest

from fitness.services import recommendations as recommendation_service
from fitness.services import sentiment as sentiment_service
from fitness.services import statistics as statistics_service

pytestmark = pytest.mark.django_db


class TestRecommendationEngine:
    def test_recommend_exercises_returns_ranked_list(self, user, exercises):
        recs = recommendation_service.recommend_exercises(user, limit=5)
        assert len(recs) <= 5
        scores = [r['score'] for r in recs]
        assert scores == sorted(scores, reverse=True)

    def test_recommend_exercises_includes_reason(self, user, exercises):
        recs = recommendation_service.recommend_exercises(user, limit=3)
        for rec in recs:
            assert 'reason' in rec
            assert isinstance(rec['reason'], str)

    def test_recommend_exercises_filters_by_category(self, user, exercises):
        recs = recommendation_service.recommend_exercises(user, limit=10, category='cardio')
        for rec in recs:
            assert rec['exercise'].category == 'cardio'

    def test_recommend_workout_plans_empty_when_no_plans(self, user):
        recs = recommendation_service.recommend_workout_plans(user)
        assert recs == []

    def test_log_recommendations_persists(self, user, exercises):
        from fitness.models import RecommendationLog

        recs = recommendation_service.recommend_exercises(user, limit=2)
        recommendation_service.log_recommendations(user, recs, recommended_type='exercise')
        assert RecommendationLog.objects.filter(user=user).count() == len(recs)


class TestSentimentService:
    @pytest.mark.parametrize('text,expected', [
        ("This was a great and awesome workout, I feel amazing!", 'positive'),
        ("I'm so tired and sore, this was terrible and painful.", 'negative'),
        ("It was a workout.", 'neutral'),
        ("", 'neutral'),
    ])
    def test_analyze_sentiment_labels(self, text, expected):
        assert sentiment_service.sentiment_label(text) == expected

    def test_negation_flips_sentiment(self):
        result = sentiment_service.analyze_sentiment("This was not good at all")
        assert result['label'] in ('negative', 'neutral')


class TestStatisticsService:
    def test_workout_frequency_no_sessions(self, user):
        freq = statistics_service.workout_frequency(user)
        assert freq['completed'] == 0
        assert freq['total'] == 0

    def test_current_streak_zero_without_sessions(self, user):
        assert statistics_service.current_streak(user) == 0

    def test_build_dashboard_summary_keys(self, user):
        summary = statistics_service.build_dashboard_summary(user)
        expected_keys = {
            'workout_frequency', 'streak', 'avg_duration', 'completion_rate',
            'goal_progress', 'weight_trend', 'calories_trend', 'hydration_trend', 'sleep_trend',
        }
        assert expected_keys.issubset(summary.keys())
