"""Frontend (template-based) URL routing for the fitness app."""
from django.contrib.auth import views as auth_views
from django.urls import path

from fitness import views

urlpatterns = [
    path('', views.home, name='home'),
    path('dashboard/', views.dashboard, name='dashboard'),

    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    path('profile/', views.profile_view, name='profile'),

    path('goals/', views.goal_list, name='goals'),
    path('goals/<int:pk>/delete/', views.goal_delete, name='goal_delete'),

    path('exercises/', views.exercise_list, name='exercises'),
    path('exercises/<int:pk>/', views.exercise_detail, name='exercise_detail'),

    path('workouts/', views.workout_list, name='workouts'),
    path('workouts/generate-ai/', views.generate_ai_workout, name='generate_ai_workout'),
    path('workouts/<int:pk>/', views.workout_detail, name='workout_detail'),
    path('workouts/<int:pk>/delete/', views.workout_delete, name='workout_delete'),

    path('workout-session/', views.workout_session_view, name='workout_session'),
    path('workout-session/<int:session_id>/feedback/', views.log_exercise_feedback, name='log_exercise_feedback'),

    path('progress/', views.progress_view, name='progress'),
    path('measurements/', views.measurements_view, name='measurements'),

    path('nutrition/', views.nutrition_view, name='nutrition'),
    path('nutrition/<int:meal_id>/add-food/', views.add_food_item, name='add_food_item'),
    path('hydration/', views.hydration_view, name='hydration'),
    path('habits/', views.habits_view, name='habits'),

    path('statistics/', views.statistics_view, name='statistics'),
    path('recommendations/', views.recommendations_view, name='recommendations'),

    path('challenges/', views.challenges_view, name='challenges'),
    path('achievements/', views.achievements_view, name='achievements'),

    path('ai/', views.ai_assistant_view, name='ai_assistant'),
    path('search/', views.global_search_view, name='search'),
]
