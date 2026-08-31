"""DRF serializers for all Fitness Hub API resources."""
from django.contrib.auth.models import User
from rest_framework import serializers

from fitness.models import (
    Achievement, AIInteraction, BodyMeasurement, Challenge, ChatMessage,
    ChatSession, Exercise, FitnessGoal, FoodItem, HabitLog, HydrationLog,
    Meal, NutritionLog, ProgressRecord, RecommendationLog, UserProfile,
    WorkoutExercise, WorkoutLog, WorkoutPlan, WorkoutSession,
)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'date_joined']
        read_only_fields = ['id', 'date_joined']


class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    bmi = serializers.ReadOnlyField()

    class Meta:
        model = UserProfile
        fields = [
            'id', 'user', 'username', 'age', 'height_cm', 'weight_kg', 'fitness_level',
            'preferred_workout_type', 'available_days_per_week', 'workout_duration_preference',
            'diet_preference', 'activity_level', 'limitations', 'bio', 'avatar',
            'is_private', 'bmi', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class FitnessGoalSerializer(serializers.ModelSerializer):
    progress_percentage = serializers.ReadOnlyField()

    class Meta:
        model = FitnessGoal
        fields = [
            'id', 'user', 'goal_type', 'title', 'description', 'start_value', 'target_value',
            'current_value', 'unit', 'target_date', 'status', 'progress_percentage',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class ExerciseSerializer(serializers.ModelSerializer):
    estimated_calories = serializers.ReadOnlyField()

    class Meta:
        model = Exercise
        fields = [
            'id', 'name', 'category', 'muscle_group', 'equipment', 'difficulty',
            'instructions', 'duration_minutes', 'default_sets', 'default_reps',
            'rest_seconds', 'calories_per_minute', 'estimated_calories', 'image_url',
            'video_url', 'safety_notes', 'is_active', 'popularity_score',
        ]
        read_only_fields = ['id', 'popularity_score']


class WorkoutExerciseSerializer(serializers.ModelSerializer):
    exercise_name = serializers.CharField(source='exercise.name', read_only=True)

    class Meta:
        model = WorkoutExercise
        fields = [
            'id', 'workout_plan', 'exercise', 'exercise_name', 'day_of_week', 'order',
            'sets', 'reps', 'duration_seconds', 'rest_seconds', 'notes',
        ]
        read_only_fields = ['id']


class WorkoutPlanSerializer(serializers.ModelSerializer):
    workout_exercises = WorkoutExerciseSerializer(many=True, read_only=True)
    total_exercise_count = serializers.ReadOnlyField()

    class Meta:
        model = WorkoutPlan
        fields = [
            'id', 'user', 'goal', 'name', 'description', 'difficulty', 'plan_type',
            'days_per_week', 'duration_weeks', 'ai_explanation', 'is_active',
            'workout_exercises', 'total_exercise_count', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class WorkoutLogSerializer(serializers.ModelSerializer):
    exercise_name = serializers.CharField(source='exercise.name', read_only=True)

    class Meta:
        model = WorkoutLog
        fields = [
            'id', 'session', 'exercise', 'exercise_name', 'sets_completed', 'reps_completed',
            'weight_used_kg', 'duration_seconds', 'calories_burned', 'feedback_text',
            'sentiment', 'created_at',
        ]
        read_only_fields = ['id', 'sentiment', 'created_at']


class WorkoutSessionSerializer(serializers.ModelSerializer):
    logs = WorkoutLogSerializer(many=True, read_only=True)

    class Meta:
        model = WorkoutSession
        fields = [
            'id', 'user', 'workout_plan', 'scheduled_date', 'status', 'started_at',
            'completed_at', 'total_duration_minutes', 'calories_burned', 'mood',
            'energy_level', 'difficulty_rating', 'soreness_level', 'notes', 'logs',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class BodyMeasurementSerializer(serializers.ModelSerializer):
    class Meta:
        model = BodyMeasurement
        fields = [
            'id', 'user', 'date', 'weight_kg', 'body_fat_percentage', 'chest_cm',
            'waist_cm', 'hip_cm', 'arm_cm', 'thigh_cm', 'notes', 'created_at',
        ]
        read_only_fields = ['id', 'user', 'created_at']


class FoodItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = FoodItem
        fields = ['id', 'meal', 'name', 'quantity', 'calories', 'protein_g', 'carbs_g', 'fat_g']
        read_only_fields = ['id']


class MealSerializer(serializers.ModelSerializer):
    food_items = FoodItemSerializer(many=True, read_only=True)
    total_calories = serializers.ReadOnlyField()

    class Meta:
        model = Meal
        fields = [
            'id', 'user', 'name', 'meal_type', 'date', 'time', 'food_items',
            'total_calories', 'created_at',
        ]
        read_only_fields = ['id', 'user', 'created_at']


class NutritionLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = NutritionLog
        fields = ['id', 'user', 'date', 'total_calories', 'total_protein_g', 'total_carbs_g', 'total_fat_g']
        read_only_fields = ['id', 'user']


class HydrationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = HydrationLog
        fields = ['id', 'user', 'date', 'amount_ml', 'logged_at']
        read_only_fields = ['id', 'user']


class HabitLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = HabitLog
        fields = ['id', 'user', 'date', 'sleep_hours', 'sleep_quality', 'steps', 'mood', 'notes']
        read_only_fields = ['id', 'user']


class ProgressRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProgressRecord
        fields = ['id', 'user', 'goal', 'date', 'metric_name', 'metric_value', 'notes']
        read_only_fields = ['id', 'user']


class ChallengeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Challenge
        fields = [
            'id', 'name', 'description', 'challenge_type', 'target_value',
            'start_date', 'end_date', 'is_active',
        ]
        read_only_fields = ['id']


class AchievementSerializer(serializers.ModelSerializer):
    class Meta:
        model = Achievement
        fields = ['id', 'user', 'challenge', 'name', 'description', 'badge_icon', 'earned_at']
        read_only_fields = ['id', 'user', 'earned_at']


class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChatMessage
        fields = ['id', 'session', 'role', 'content', 'intent', 'created_at']
        read_only_fields = ['id', 'created_at']


class ChatSessionSerializer(serializers.ModelSerializer):
    messages = ChatMessageSerializer(many=True, read_only=True)

    class Meta:
        model = ChatSession
        fields = ['id', 'user', 'persona', 'level', 'started_at', 'is_active', 'messages']
        read_only_fields = ['id', 'user', 'started_at']


class RecommendationLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = RecommendationLog
        fields = ['id', 'user', 'recommended_type', 'object_id', 'reason', 'score', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']


class AIInteractionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIInteraction
        fields = ['id', 'user', 'question', 'intent', 'answer', 'persona', 'level', 'source', 'created_at']
        read_only_fields = ['id', 'user', 'intent', 'answer', 'source', 'created_at']


class AIAskRequestSerializer(serializers.Serializer):
    question = serializers.CharField(max_length=2000, allow_blank=False)
    persona = serializers.ChoiceField(
        choices=ChatSession.PERSONA_CHOICES, required=False, default='casual_coach',
    )
    level = serializers.ChoiceField(
        choices=ChatSession.LEVEL_CHOICES, required=False, default='beginner',
    )

    def validate_question(self, value):
        if not value.strip():
            raise serializers.ValidationError("Question cannot be empty.")
        return value.strip()
