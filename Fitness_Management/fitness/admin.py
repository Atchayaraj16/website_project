"""Django Admin configuration for the AI Fitness Hub."""
from django.contrib import admin

from fitness.models import (
    Achievement, AIInteraction, BodyMeasurement, Challenge, ChatMessage,
    ChatSession, Exercise, FitnessGoal, FoodItem, HabitLog, HydrationLog,
    Meal, NutritionLog, ProgressRecord, RecommendationLog, UserProfile,
    WorkoutExercise, WorkoutLog, WorkoutPlan, WorkoutSession,
)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'fitness_level', 'activity_level', 'preferred_workout_type', 'is_private', 'created_at']
    list_filter = ['fitness_level', 'activity_level', 'diet_preference', 'is_private']
    search_fields = ['user__username', 'user__email']
    autocomplete_fields = ['user']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']


@admin.register(FitnessGoal)
class FitnessGoalAdmin(admin.ModelAdmin):
    list_display = ['user', 'goal_type', 'title', 'status', 'target_date', 'progress_percentage']
    list_filter = ['goal_type', 'status']
    search_fields = ['title', 'user__username']
    autocomplete_fields = ['user']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']


class WorkoutExerciseInline(admin.TabularInline):
    model = WorkoutExercise
    extra = 1
    autocomplete_fields = ['exercise']


@admin.register(Exercise)
class ExerciseAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'muscle_group', 'equipment', 'difficulty', 'is_active', 'popularity_score']
    list_filter = ['category', 'muscle_group', 'equipment', 'difficulty', 'is_active']
    search_fields = ['name', 'instructions']
    ordering = ['name']
    readonly_fields = ['created_at', 'updated_at']
    actions = ['mark_active', 'mark_inactive']
    search_help_text = 'Search by exercise name or instructions.'

    @admin.action(description='Mark selected exercises as active')
    def mark_active(self, request, queryset):
        queryset.update(is_active=True)

    @admin.action(description='Mark selected exercises as inactive')
    def mark_inactive(self, request, queryset):
        queryset.update(is_active=False)


@admin.register(WorkoutPlan)
class WorkoutPlanAdmin(admin.ModelAdmin):
    list_display = ['name', 'user', 'plan_type', 'difficulty', 'days_per_week', 'is_active', 'created_at']
    list_filter = ['plan_type', 'difficulty', 'is_active']
    search_fields = ['name', 'user__username']
    autocomplete_fields = ['user', 'goal']
    inlines = [WorkoutExerciseInline]
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']


class WorkoutLogInline(admin.TabularInline):
    model = WorkoutLog
    extra = 0
    autocomplete_fields = ['exercise']
    readonly_fields = ['created_at']


@admin.register(WorkoutSession)
class WorkoutSessionAdmin(admin.ModelAdmin):
    list_display = ['user', 'scheduled_date', 'status', 'total_duration_minutes', 'calories_burned', 'mood']
    list_filter = ['status', 'mood']
    search_fields = ['user__username']
    autocomplete_fields = ['user', 'workout_plan']
    inlines = [WorkoutLogInline]
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-scheduled_date']


@admin.register(BodyMeasurement)
class BodyMeasurementAdmin(admin.ModelAdmin):
    list_display = ['user', 'date', 'weight_kg', 'body_fat_percentage']
    list_filter = ['date']
    search_fields = ['user__username']
    autocomplete_fields = ['user']
    ordering = ['-date']


class FoodItemInline(admin.TabularInline):
    model = FoodItem
    extra = 1


@admin.register(Meal)
class MealAdmin(admin.ModelAdmin):
    list_display = ['name', 'user', 'meal_type', 'date', 'total_calories']
    list_filter = ['meal_type', 'date']
    search_fields = ['name', 'user__username']
    autocomplete_fields = ['user']
    inlines = [FoodItemInline]
    ordering = ['-date']


@admin.register(NutritionLog)
class NutritionLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'date', 'total_calories', 'total_protein_g', 'total_carbs_g', 'total_fat_g']
    list_filter = ['date']
    search_fields = ['user__username']
    autocomplete_fields = ['user']
    ordering = ['-date']


@admin.register(HydrationLog)
class HydrationLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'date', 'amount_ml', 'logged_at']
    list_filter = ['date']
    search_fields = ['user__username']
    autocomplete_fields = ['user']
    ordering = ['-date']


@admin.register(HabitLog)
class HabitLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'date', 'sleep_hours', 'sleep_quality', 'steps']
    list_filter = ['sleep_quality', 'date']
    search_fields = ['user__username']
    autocomplete_fields = ['user']
    ordering = ['-date']


@admin.register(ProgressRecord)
class ProgressRecordAdmin(admin.ModelAdmin):
    list_display = ['user', 'metric_name', 'metric_value', 'date']
    list_filter = ['metric_name', 'date']
    search_fields = ['user__username', 'metric_name']
    autocomplete_fields = ['user', 'goal']
    ordering = ['-date']


@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    list_display = ['name', 'challenge_type', 'target_value', 'start_date', 'end_date', 'is_active']
    list_filter = ['challenge_type', 'is_active']
    search_fields = ['name']
    ordering = ['-start_date']


@admin.register(Achievement)
class AchievementAdmin(admin.ModelAdmin):
    list_display = ['user', 'name', 'badge_icon', 'challenge', 'earned_at']
    list_filter = ['earned_at']
    search_fields = ['name', 'user__username']
    autocomplete_fields = ['user', 'challenge']
    ordering = ['-earned_at']


class ChatMessageInline(admin.TabularInline):
    model = ChatMessage
    extra = 0
    readonly_fields = ['created_at']


@admin.register(ChatSession)
class ChatSessionAdmin(admin.ModelAdmin):
    list_display = ['user', 'persona', 'level', 'is_active', 'started_at']
    list_filter = ['persona', 'level', 'is_active']
    search_fields = ['user__username']
    autocomplete_fields = ['user']
    inlines = [ChatMessageInline]
    ordering = ['-started_at']


@admin.register(RecommendationLog)
class RecommendationLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'recommended_type', 'object_id', 'score', 'created_at']
    list_filter = ['recommended_type']
    search_fields = ['user__username']
    autocomplete_fields = ['user']
    ordering = ['-created_at']


@admin.register(AIInteraction)
class AIInteractionAdmin(admin.ModelAdmin):
    list_display = ['user', 'intent', 'persona', 'level', 'source', 'created_at']
    list_filter = ['intent', 'persona', 'level', 'source']
    search_fields = ['question', 'answer', 'user__username']
    autocomplete_fields = ['user']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']
