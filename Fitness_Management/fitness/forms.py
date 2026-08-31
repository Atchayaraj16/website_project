"""Django forms for template-based frontend pages."""
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from fitness.models import (
    BodyMeasurement, FitnessGoal, FoodItem, HabitLog, HydrationLog, Meal,
    UserProfile, WorkoutPlan, WorkoutSession,
)


class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = [
            'age', 'height_cm', 'weight_kg', 'fitness_level', 'preferred_workout_type',
            'available_days_per_week', 'workout_duration_preference', 'diet_preference',
            'activity_level', 'limitations', 'bio', 'avatar', 'is_private',
        ]
        widgets = {'limitations': forms.Textarea(attrs={'rows': 3}), 'bio': forms.Textarea(attrs={'rows': 3})}


class FitnessGoalForm(forms.ModelForm):
    class Meta:
        model = FitnessGoal
        fields = ['goal_type', 'title', 'description', 'start_value', 'target_value', 'current_value', 'unit', 'target_date', 'status']
        widgets = {'target_date': forms.DateInput(attrs={'type': 'date'}), 'description': forms.Textarea(attrs={'rows': 3})}


class WorkoutPlanForm(forms.ModelForm):
    class Meta:
        model = WorkoutPlan
        fields = ['name', 'description', 'goal', 'difficulty', 'days_per_week', 'duration_weeks', 'is_active']
        widgets = {'description': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields['goal'].queryset = FitnessGoal.objects.filter(user=user)


class WorkoutSessionForm(forms.ModelForm):
    class Meta:
        model = WorkoutSession
        fields = [
            'workout_plan', 'scheduled_date', 'status', 'total_duration_minutes',
            'calories_burned', 'mood', 'energy_level', 'difficulty_rating',
            'soreness_level', 'notes',
        ]
        widgets = {'scheduled_date': forms.DateInput(attrs={'type': 'date'}), 'notes': forms.Textarea(attrs={'rows': 3})}

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields['workout_plan'].queryset = WorkoutPlan.objects.filter(user=user)


class BodyMeasurementForm(forms.ModelForm):
    class Meta:
        model = BodyMeasurement
        fields = ['date', 'weight_kg', 'body_fat_percentage', 'chest_cm', 'waist_cm', 'hip_cm', 'arm_cm', 'thigh_cm', 'notes']
        widgets = {'date': forms.DateInput(attrs={'type': 'date'})}


class MealForm(forms.ModelForm):
    class Meta:
        model = Meal
        fields = ['name', 'meal_type', 'date', 'time']
        widgets = {'date': forms.DateInput(attrs={'type': 'date'}), 'time': forms.TimeInput(attrs={'type': 'time'})}


class FoodItemForm(forms.ModelForm):
    class Meta:
        model = FoodItem
        fields = ['name', 'quantity', 'calories', 'protein_g', 'carbs_g', 'fat_g']


class HydrationLogForm(forms.ModelForm):
    class Meta:
        model = HydrationLog
        fields = ['date', 'amount_ml']
        widgets = {'date': forms.DateInput(attrs={'type': 'date'})}


class HabitLogForm(forms.ModelForm):
    class Meta:
        model = HabitLog
        fields = ['date', 'sleep_hours', 'sleep_quality', 'steps', 'mood', 'notes']
        widgets = {'date': forms.DateInput(attrs={'type': 'date'}), 'notes': forms.Textarea(attrs={'rows': 2})}
