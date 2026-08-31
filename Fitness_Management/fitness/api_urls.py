"""REST API URL routing, mounted at /api/ by config.urls."""
from rest_framework.routers import DefaultRouter

from fitness import api_views

router = DefaultRouter()
router.register('users', api_views.UserViewSet, basename='api-user')
router.register('profiles', api_views.UserProfileViewSet, basename='api-profile')
router.register('goals', api_views.FitnessGoalViewSet, basename='api-goal')
router.register('exercises', api_views.ExerciseViewSet, basename='api-exercise')
router.register('workouts', api_views.WorkoutPlanViewSet, basename='api-workout')
router.register('workout-exercises', api_views.WorkoutExerciseViewSet, basename='api-workout-exercise')
router.register('workout-sessions', api_views.WorkoutSessionViewSet, basename='api-workout-session')
router.register('workout-logs', api_views.WorkoutLogViewSet, basename='api-workout-log')
router.register('measurements', api_views.BodyMeasurementViewSet, basename='api-measurement')
router.register('meals', api_views.MealViewSet, basename='api-meal')
router.register('nutrition', api_views.NutritionLogViewSet, basename='api-nutrition')
router.register('hydration', api_views.HydrationLogViewSet, basename='api-hydration')
router.register('habits', api_views.HabitLogViewSet, basename='api-habit')
router.register('progress', api_views.ProgressRecordViewSet, basename='api-progress')
router.register('challenges', api_views.ChallengeViewSet, basename='api-challenge')
router.register('achievements', api_views.AchievementViewSet, basename='api-achievement')
router.register('chat-sessions', api_views.ChatSessionViewSet, basename='api-chat-session')
router.register('recommendation-logs', api_views.RecommendationLogViewSet, basename='api-recommendation-log')

from django.urls import path  # noqa: E402

urlpatterns = router.urls + [
    path('statistics/', api_views.StatisticsView.as_view(), name='api-statistics'),
    path('recommendations/', api_views.RecommendationsView.as_view(), name='api-recommendations'),
    path('ai/ask/', api_views.AIAskView.as_view(), name='api-ai-ask'),
    path('search/', api_views.GlobalSearchView.as_view(), name='api-search'),
]
