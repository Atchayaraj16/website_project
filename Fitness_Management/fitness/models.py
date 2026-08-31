"""
Database models for the AI Fitness Hub platform.

Models are grouped by domain: identity & profile, goals, exercises &
workout plans, sessions & logs, body measurements, nutrition, hydration
& habits, progress, gamification (challenges/achievements) and the AI
subsystem (chat + interaction + recommendation logging).
"""
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone


class TimeStampedModel(models.Model):
    """Abstract base class providing self-updating created/updated fields."""
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------
class UserProfile(TimeStampedModel):
    FITNESS_LEVEL_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
    ]
    WORKOUT_TYPE_CHOICES = [
        ('strength', 'Strength Training'),
        ('cardio', 'Cardio'),
        ('hiit', 'HIIT'),
        ('yoga', 'Yoga / Flexibility'),
        ('mixed', 'Mixed'),
    ]
    DIET_CHOICES = [
        ('balanced', 'Balanced'),
        ('vegetarian', 'Vegetarian'),
        ('vegan', 'Vegan'),
        ('keto', 'Keto'),
        ('paleo', 'Paleo'),
        ('other', 'Other'),
    ]
    ACTIVITY_LEVEL_CHOICES = [
        ('sedentary', 'Sedentary'),
        ('light', 'Lightly Active'),
        ('moderate', 'Moderately Active'),
        ('active', 'Active'),
        ('very_active', 'Very Active'),
    ]

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    age = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MinValueValidator(10), MaxValueValidator(100)])
    height_cm = models.FloatField(null=True, blank=True, validators=[MinValueValidator(50), MaxValueValidator(260)])
    weight_kg = models.FloatField(null=True, blank=True, validators=[MinValueValidator(20), MaxValueValidator(400)])
    fitness_level = models.CharField(max_length=20, choices=FITNESS_LEVEL_CHOICES, default='beginner')
    preferred_workout_type = models.CharField(max_length=20, choices=WORKOUT_TYPE_CHOICES, default='mixed')
    available_days_per_week = models.PositiveSmallIntegerField(default=3, validators=[MinValueValidator(1), MaxValueValidator(7)])
    workout_duration_preference = models.PositiveSmallIntegerField(default=30, help_text='Preferred workout duration in minutes.')
    diet_preference = models.CharField(max_length=20, choices=DIET_CHOICES, default='balanced')
    activity_level = models.CharField(max_length=20, choices=ACTIVITY_LEVEL_CHOICES, default='moderate')
    limitations = models.TextField(blank=True, help_text='Injuries, limitations or preferences to consider.')
    bio = models.TextField(blank=True)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    is_private = models.BooleanField(default=False, help_text='When enabled, hides this profile from other users.')

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['fitness_level'])]

    def __str__(self):
        return f"Profile: {self.user.username}"

    @property
    def bmi(self):
        if self.height_cm and self.weight_kg:
            height_m = self.height_cm / 100
            return round(self.weight_kg / (height_m ** 2), 1)
        return None


# ---------------------------------------------------------------------------
# Fitness goals
# ---------------------------------------------------------------------------
class FitnessGoal(TimeStampedModel):
    GOAL_TYPE_CHOICES = [
        ('weight_loss', 'Weight Loss'),
        ('weight_gain', 'Weight Gain'),
        ('muscle_building', 'Muscle Building'),
        ('strength', 'Strength Improvement'),
        ('endurance', 'Endurance Improvement'),
        ('flexibility', 'Flexibility'),
        ('general_fitness', 'General Fitness'),
        ('habit_consistency', 'Habit Consistency'),
    ]
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('abandoned', 'Abandoned'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='goals')
    goal_type = models.CharField(max_length=30, choices=GOAL_TYPE_CHOICES)
    title = models.CharField(max_length=150, blank=True)
    description = models.TextField(blank=True)
    start_value = models.FloatField(null=True, blank=True)
    target_value = models.FloatField(null=True, blank=True)
    current_value = models.FloatField(null=True, blank=True)
    unit = models.CharField(max_length=20, blank=True, help_text='e.g. kg, reps, minutes')
    target_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='active')

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['user', 'status'])]

    def __str__(self):
        return self.title or f"{self.get_goal_type_display()} ({self.user.username})"

    @property
    def progress_percentage(self):
        if self.start_value is None or self.target_value is None or self.current_value is None:
            return 0
        span = self.target_value - self.start_value
        if span == 0:
            return 100 if self.current_value >= self.target_value else 0
        pct = ((self.current_value - self.start_value) / span) * 100
        return max(0, min(100, round(pct, 1)))


# ---------------------------------------------------------------------------
# Exercises
# ---------------------------------------------------------------------------
class Exercise(TimeStampedModel):
    CATEGORY_CHOICES = [
        ('strength', 'Strength'),
        ('cardio', 'Cardio'),
        ('flexibility', 'Flexibility'),
        ('balance', 'Balance'),
        ('hiit', 'HIIT'),
    ]
    MUSCLE_GROUP_CHOICES = [
        ('chest', 'Chest'),
        ('back', 'Back'),
        ('legs', 'Legs'),
        ('shoulders', 'Shoulders'),
        ('arms', 'Arms'),
        ('core', 'Core'),
        ('full_body', 'Full Body'),
        ('cardio', 'Cardiovascular'),
    ]
    EQUIPMENT_CHOICES = [
        ('none', 'No Equipment / Bodyweight'),
        ('dumbbell', 'Dumbbell'),
        ('barbell', 'Barbell'),
        ('resistance_band', 'Resistance Band'),
        ('machine', 'Machine'),
        ('kettlebell', 'Kettlebell'),
    ]
    DIFFICULTY_CHOICES = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'),
    ]

    name = models.CharField(max_length=150)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    muscle_group = models.CharField(max_length=20, choices=MUSCLE_GROUP_CHOICES)
    equipment = models.CharField(max_length=20, choices=EQUIPMENT_CHOICES, default='none')
    difficulty = models.CharField(max_length=15, choices=DIFFICULTY_CHOICES, default='beginner')
    instructions = models.TextField()
    duration_minutes = models.PositiveSmallIntegerField(default=10, help_text='Typical duration for a full set of this exercise.')
    default_sets = models.PositiveSmallIntegerField(default=3)
    default_reps = models.PositiveSmallIntegerField(default=12, null=True, blank=True)
    rest_seconds = models.PositiveSmallIntegerField(default=60)
    calories_per_minute = models.FloatField(default=6.0, validators=[MinValueValidator(0)])
    image_url = models.URLField(blank=True)
    video_url = models.URLField(blank=True)
    safety_notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    popularity_score = models.PositiveIntegerField(default=0, help_text='Incremented whenever the exercise is logged or recommended.')

    class Meta:
        ordering = ['name']
        indexes = [
            models.Index(fields=['category']),
            models.Index(fields=['muscle_group']),
            models.Index(fields=['difficulty']),
        ]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('exercise_detail', args=[self.pk])

    @property
    def estimated_calories(self):
        return round(self.calories_per_minute * self.duration_minutes, 1)


# ---------------------------------------------------------------------------
# Workout plans
# ---------------------------------------------------------------------------
class WorkoutPlan(TimeStampedModel):
    DIFFICULTY_CHOICES = Exercise.DIFFICULTY_CHOICES
    PLAN_TYPE_CHOICES = [
        ('manual', 'Manually Created'),
        ('ai_generated', 'AI Generated'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='workout_plans')
    goal = models.ForeignKey(FitnessGoal, on_delete=models.SET_NULL, null=True, blank=True, related_name='workout_plans')
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    difficulty = models.CharField(max_length=15, choices=DIFFICULTY_CHOICES, default='beginner')
    plan_type = models.CharField(max_length=15, choices=PLAN_TYPE_CHOICES, default='manual')
    days_per_week = models.PositiveSmallIntegerField(default=3, validators=[MinValueValidator(1), MaxValueValidator(7)])
    duration_weeks = models.PositiveSmallIntegerField(default=4)
    ai_explanation = models.TextField(blank=True, help_text='Why this plan fits the user, when AI generated.')
    is_active = models.BooleanField(default=True)
    exercises = models.ManyToManyField(Exercise, through='WorkoutExercise', related_name='workout_plans')

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['user', 'is_active'])]

    def __str__(self):
        return f"{self.name} ({self.user.username})"

    def get_absolute_url(self):
        return reverse('workout_detail', args=[self.pk])

    @property
    def total_exercise_count(self):
        return self.workout_exercises.count()


class WorkoutExercise(models.Model):
    """Through-model linking a WorkoutPlan to an Exercise with scheduling detail."""
    DAY_CHOICES = [
        (1, 'Monday'), (2, 'Tuesday'), (3, 'Wednesday'), (4, 'Thursday'),
        (5, 'Friday'), (6, 'Saturday'), (7, 'Sunday'),
    ]

    workout_plan = models.ForeignKey(WorkoutPlan, on_delete=models.CASCADE, related_name='workout_exercises')
    exercise = models.ForeignKey(Exercise, on_delete=models.CASCADE, related_name='plan_entries')
    day_of_week = models.PositiveSmallIntegerField(choices=DAY_CHOICES, default=1)
    order = models.PositiveSmallIntegerField(default=1)
    sets = models.PositiveSmallIntegerField(default=3)
    reps = models.PositiveSmallIntegerField(null=True, blank=True)
    duration_seconds = models.PositiveIntegerField(null=True, blank=True)
    rest_seconds = models.PositiveSmallIntegerField(default=60)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['day_of_week', 'order']
        constraints = [
            models.UniqueConstraint(
                fields=['workout_plan', 'exercise', 'day_of_week', 'order'],
                name='unique_plan_exercise_slot',
            )
        ]

    def __str__(self):
        return f"{self.exercise.name} - {self.get_day_of_week_display()}"


# ---------------------------------------------------------------------------
# Workout sessions & logs
# ---------------------------------------------------------------------------
class WorkoutSession(TimeStampedModel):
    STATUS_CHOICES = [
        ('planned', 'Planned'),
        ('completed', 'Completed'),
        ('skipped', 'Skipped'),
    ]
    MOOD_CHOICES = [
        ('great', 'Great'), ('good', 'Good'), ('okay', 'Okay'),
        ('tired', 'Tired'), ('poor', 'Poor'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='workout_sessions')
    workout_plan = models.ForeignKey(WorkoutPlan, on_delete=models.SET_NULL, null=True, blank=True, related_name='sessions')
    scheduled_date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='planned')
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    total_duration_minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    calories_burned = models.FloatField(null=True, blank=True)
    mood = models.CharField(max_length=10, choices=MOOD_CHOICES, blank=True)
    energy_level = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(10)])
    difficulty_rating = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(10)])
    soreness_level = models.PositiveSmallIntegerField(null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(10)])
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-scheduled_date']
        indexes = [models.Index(fields=['user', 'status']), models.Index(fields=['scheduled_date'])]

    def __str__(self):
        return f"Session {self.scheduled_date} - {self.user.username}"


class WorkoutLog(TimeStampedModel):
    session = models.ForeignKey(WorkoutSession, on_delete=models.CASCADE, related_name='logs')
    exercise = models.ForeignKey(Exercise, on_delete=models.CASCADE, related_name='logs')
    sets_completed = models.PositiveSmallIntegerField(default=0)
    reps_completed = models.PositiveSmallIntegerField(null=True, blank=True)
    weight_used_kg = models.FloatField(null=True, blank=True)
    duration_seconds = models.PositiveIntegerField(null=True, blank=True)
    calories_burned = models.FloatField(null=True, blank=True)
    feedback_text = models.TextField(blank=True)
    sentiment = models.CharField(max_length=10, blank=True, help_text='positive / neutral / negative, computed from feedback_text.')

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.exercise.name} log ({self.session_id})"


# ---------------------------------------------------------------------------
# Body measurements
# ---------------------------------------------------------------------------
class BodyMeasurement(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='measurements')
    date = models.DateField(default=timezone.localdate)
    weight_kg = models.FloatField(null=True, blank=True)
    body_fat_percentage = models.FloatField(null=True, blank=True)
    chest_cm = models.FloatField(null=True, blank=True)
    waist_cm = models.FloatField(null=True, blank=True)
    hip_cm = models.FloatField(null=True, blank=True)
    arm_cm = models.FloatField(null=True, blank=True)
    thigh_cm = models.FloatField(null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-date']
        constraints = [models.UniqueConstraint(fields=['user', 'date'], name='unique_measurement_per_day')]
        indexes = [models.Index(fields=['user', 'date'])]

    def __str__(self):
        return f"Measurement {self.date} - {self.user.username}"


# ---------------------------------------------------------------------------
# Nutrition
# ---------------------------------------------------------------------------
class Meal(TimeStampedModel):
    MEAL_TYPE_CHOICES = [
        ('breakfast', 'Breakfast'), ('lunch', 'Lunch'),
        ('dinner', 'Dinner'), ('snack', 'Snack'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='meals')
    name = models.CharField(max_length=150)
    meal_type = models.CharField(max_length=15, choices=MEAL_TYPE_CHOICES, default='breakfast')
    date = models.DateField(default=timezone.localdate)
    time = models.TimeField(null=True, blank=True)

    class Meta:
        ordering = ['-date', 'time']
        indexes = [models.Index(fields=['user', 'date'])]

    def __str__(self):
        return f"{self.name} ({self.get_meal_type_display()})"

    @property
    def total_calories(self):
        return sum(item.calories for item in self.food_items.all())


class FoodItem(models.Model):
    meal = models.ForeignKey(Meal, on_delete=models.CASCADE, related_name='food_items')
    name = models.CharField(max_length=150)
    quantity = models.CharField(max_length=50, blank=True, help_text='e.g. 1 cup, 200g')
    calories = models.FloatField(default=0, validators=[MinValueValidator(0)])
    protein_g = models.FloatField(default=0, validators=[MinValueValidator(0)])
    carbs_g = models.FloatField(default=0, validators=[MinValueValidator(0)])
    fat_g = models.FloatField(default=0, validators=[MinValueValidator(0)])

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.name


class NutritionLog(TimeStampedModel):
    """Daily aggregated nutrition summary for a user."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='nutrition_logs')
    date = models.DateField(default=timezone.localdate)
    total_calories = models.FloatField(default=0)
    total_protein_g = models.FloatField(default=0)
    total_carbs_g = models.FloatField(default=0)
    total_fat_g = models.FloatField(default=0)

    class Meta:
        ordering = ['-date']
        constraints = [models.UniqueConstraint(fields=['user', 'date'], name='unique_nutrition_log_per_day')]

    def __str__(self):
        return f"Nutrition {self.date} - {self.user.username}"


class HydrationLog(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='hydration_logs')
    date = models.DateField(default=timezone.localdate)
    amount_ml = models.PositiveIntegerField(default=0)
    logged_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-date', '-logged_at']
        indexes = [models.Index(fields=['user', 'date'])]

    def __str__(self):
        return f"{self.amount_ml}ml on {self.date} - {self.user.username}"


class HabitLog(TimeStampedModel):
    SLEEP_QUALITY_CHOICES = [
        ('excellent', 'Excellent'), ('good', 'Good'),
        ('fair', 'Fair'), ('poor', 'Poor'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='habit_logs')
    date = models.DateField(default=timezone.localdate)
    sleep_hours = models.FloatField(null=True, blank=True, validators=[MinValueValidator(0), MaxValueValidator(24)])
    sleep_quality = models.CharField(max_length=15, choices=SLEEP_QUALITY_CHOICES, blank=True)
    steps = models.PositiveIntegerField(null=True, blank=True)
    mood = models.CharField(max_length=20, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-date']
        constraints = [models.UniqueConstraint(fields=['user', 'date'], name='unique_habit_log_per_day')]

    def __str__(self):
        return f"Habit {self.date} - {self.user.username}"


# ---------------------------------------------------------------------------
# Progress
# ---------------------------------------------------------------------------
class ProgressRecord(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='progress_records')
    goal = models.ForeignKey(FitnessGoal, on_delete=models.SET_NULL, null=True, blank=True, related_name='progress_records')
    date = models.DateField(default=timezone.localdate)
    metric_name = models.CharField(max_length=100, help_text='e.g. weight_kg, bench_press_1rm, weekly_workouts')
    metric_value = models.FloatField()
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-date']
        indexes = [models.Index(fields=['user', 'metric_name', 'date'])]

    def __str__(self):
        return f"{self.metric_name}={self.metric_value} on {self.date}"


# ---------------------------------------------------------------------------
# Gamification
# ---------------------------------------------------------------------------
class Challenge(TimeStampedModel):
    CHALLENGE_TYPE_CHOICES = [
        ('streak', 'Workout Streak'),
        ('weekly_activity', 'Weekly Activity Goal'),
        ('completion', 'Workout Completion'),
    ]

    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    challenge_type = models.CharField(max_length=20, choices=CHALLENGE_TYPE_CHOICES)
    target_value = models.PositiveIntegerField(help_text='e.g. number of days/workouts required.')
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-start_date']

    def __str__(self):
        return self.name


class Achievement(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='achievements')
    challenge = models.ForeignKey(Challenge, on_delete=models.SET_NULL, null=True, blank=True, related_name='achievements')
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    badge_icon = models.CharField(max_length=50, default='🏅')
    earned_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-earned_at']
        indexes = [models.Index(fields=['user'])]

    def __str__(self):
        return f"{self.badge_icon} {self.name} - {self.user.username}"


# ---------------------------------------------------------------------------
# AI subsystem
# ---------------------------------------------------------------------------
class ChatSession(TimeStampedModel):
    PERSONA_CHOICES = [
        ('casual_coach', 'Casual Fitness Coach'),
        ('beginner', 'Beginner'),
        ('student', 'Student'),
        ('personal_trainer', 'Personal Trainer'),
        ('fitness_enthusiast', 'Fitness Enthusiast'),
        ('data_analyst', 'Data Analyst'),
    ]
    LEVEL_CHOICES = [
        ('beginner', 'Beginner'), ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced'), ('expert', 'Expert'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='chat_sessions')
    persona = models.CharField(max_length=25, choices=PERSONA_CHOICES, default='casual_coach')
    level = models.CharField(max_length=15, choices=LEVEL_CHOICES, default='beginner')
    started_at = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f"ChatSession {self.pk} - {self.user.username}"


class ChatMessage(models.Model):
    ROLE_CHOICES = [('user', 'User'), ('assistant', 'Assistant')]

    session = models.ForeignKey(ChatSession, on_delete=models.CASCADE, related_name='messages')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    content = models.TextField()
    intent = models.CharField(max_length=40, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        indexes = [models.Index(fields=['session', 'created_at'])]

    def __str__(self):
        return f"[{self.role}] {self.content[:40]}"


class RecommendationLog(TimeStampedModel):
    RECOMMENDED_TYPE_CHOICES = [('exercise', 'Exercise'), ('workout_plan', 'Workout Plan')]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='recommendation_logs')
    recommended_type = models.CharField(max_length=20, choices=RECOMMENDED_TYPE_CHOICES)
    object_id = models.PositiveIntegerField()
    reason = models.TextField(blank=True)
    score = models.FloatField(default=0)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['user', 'recommended_type'])]

    def __str__(self):
        return f"Recommended {self.recommended_type} #{self.object_id} to {self.user.username}"


class AIInteraction(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='ai_interactions')
    question = models.TextField()
    intent = models.CharField(max_length=40, blank=True)
    answer = models.TextField(blank=True)
    persona = models.CharField(max_length=25, blank=True)
    level = models.CharField(max_length=15, blank=True)
    source = models.CharField(max_length=50, default='local_ai_service')

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['intent'])]

    def __str__(self):
        return f"AIInteraction({self.intent}): {self.question[:40]}"
