"""
Management command: py manage.py seed_data

Populates the database with realistic demo data covering users/profiles,
goals, exercises, workout plans/sessions, progress, nutrition, hydration,
habits, challenges, achievements and AI examples, so dashboards,
recommendations and analytics are immediately useful after a fresh setup.
"""
import random
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from fitness.models import (
    Achievement, AIInteraction, BodyMeasurement, Challenge, ChatMessage,
    ChatSession, Exercise, FitnessGoal, FoodItem, HabitLog, HydrationLog,
    Meal, NutritionLog, ProgressRecord, UserProfile, WorkoutExercise,
    WorkoutLog, WorkoutPlan, WorkoutSession,
)
from fitness.services.sentiment import sentiment_label

EXERCISES = [
    ('Push-Up', 'strength', 'chest', 'none', 'beginner', 8, 3, 15, 45, 6.0),
    ('Bench Press', 'strength', 'chest', 'barbell', 'intermediate', 10, 4, 10, 90, 7.0),
    ('Dumbbell Fly', 'strength', 'chest', 'dumbbell', 'intermediate', 8, 3, 12, 60, 6.5),
    ('Pull-Up', 'strength', 'back', 'none', 'intermediate', 8, 3, 8, 60, 8.0),
    ('Bent-Over Row', 'strength', 'back', 'barbell', 'intermediate', 10, 4, 10, 75, 7.0),
    ('Lat Pulldown', 'strength', 'back', 'machine', 'beginner', 10, 3, 12, 60, 6.0),
    ('Squat', 'strength', 'legs', 'barbell', 'intermediate', 12, 4, 10, 90, 8.5),
    ('Lunges', 'strength', 'legs', 'none', 'beginner', 10, 3, 12, 45, 7.0),
    ('Leg Press', 'strength', 'legs', 'machine', 'beginner', 10, 3, 12, 60, 7.0),
    ('Overhead Press', 'strength', 'shoulders', 'dumbbell', 'intermediate', 8, 3, 10, 60, 6.5),
    ('Lateral Raise', 'strength', 'shoulders', 'dumbbell', 'beginner', 8, 3, 15, 45, 5.5),
    ('Bicep Curl', 'strength', 'arms', 'dumbbell', 'beginner', 8, 3, 12, 45, 5.0),
    ('Tricep Dip', 'strength', 'arms', 'none', 'intermediate', 8, 3, 12, 45, 6.5),
    ('Plank', 'strength', 'core', 'none', 'beginner', 5, 3, 1, 30, 4.0),
    ('Russian Twist', 'strength', 'core', 'none', 'beginner', 6, 3, 20, 30, 5.0),
    ('Burpee', 'hiit', 'full_body', 'none', 'advanced', 8, 4, 15, 30, 10.0),
    ('Mountain Climber', 'hiit', 'core', 'none', 'intermediate', 6, 3, 20, 30, 8.5),
    ('Jumping Jacks', 'cardio', 'cardio', 'none', 'beginner', 6, 3, 30, 20, 7.5),
    ('Running (Treadmill)', 'cardio', 'cardio', 'machine', 'beginner', 20, 1, None, 0, 9.0),
    ('Cycling', 'cardio', 'cardio', 'machine', 'beginner', 25, 1, None, 0, 8.0),
    ('Jump Rope', 'cardio', 'cardio', 'none', 'intermediate', 10, 3, 60, 30, 11.0),
    ('Kettlebell Swing', 'hiit', 'full_body', 'kettlebell', 'intermediate', 10, 4, 15, 45, 9.5),
    ('Yoga Flow', 'flexibility', 'full_body', 'none', 'beginner', 20, 1, None, 0, 3.5),
    ('Hamstring Stretch', 'flexibility', 'legs', 'none', 'beginner', 5, 2, None, 15, 2.0),
    ('Shoulder Stretch', 'flexibility', 'shoulders', 'none', 'beginner', 5, 2, None, 15, 2.0),
    ('Single-Leg Balance', 'balance', 'legs', 'none', 'beginner', 5, 3, None, 20, 2.5),
    ('Resistance Band Row', 'strength', 'back', 'resistance_band', 'beginner', 8, 3, 15, 45, 5.5),
    ('Resistance Band Squat', 'strength', 'legs', 'resistance_band', 'beginner', 8, 3, 15, 45, 6.0),
    ('Deadlift', 'strength', 'back', 'barbell', 'advanced', 10, 4, 8, 90, 8.5),
    ('Farmer Carry', 'strength', 'full_body', 'kettlebell', 'intermediate', 6, 3, 1, 60, 7.5),
]

CHALLENGES = [
    ('7-Day Streak Challenge', 'streak', 7, 'Complete a workout every day for 7 days straight.'),
    ('Monthly 20-Workout Goal', 'weekly_activity', 20, 'Complete 20 workouts within the month.'),
    ('50 Workouts Completion Badge', 'completion', 50, 'Complete 50 total workout sessions.'),
]

FEEDBACK_SAMPLES = [
    "Felt great today, really strong session!",
    "That was tough, my legs are so sore.",
    "Pretty average workout, nothing special.",
    "I'm exhausted but proud I finished it.",
    "Loved this one, super energized afterward.",
    "Struggled a lot today, felt tired the whole time.",
]


class Command(BaseCommand):
    help = "Seed the database with realistic demo data for AI Fitness Hub."

    def add_arguments(self, parser):
        parser.add_argument('--flush', action='store_true', help='Delete existing demo data before seeding.')

    @transaction.atomic
    def handle(self, *args, **options):
        random.seed(42)
        self.stdout.write("Seeding AI Fitness Hub demo data...")

        exercises = self._seed_exercises()
        users = self._seed_users()
        for user in users:
            goal = self._seed_goal(user)
            plan = self._seed_workout_plan(user, goal, exercises)
            self._seed_sessions_and_logs(user, plan, exercises)
            self._seed_measurements(user)
            self._seed_nutrition(user)
            self._seed_hydration(user)
            self._seed_habits(user)
            self._seed_progress_records(user, goal)
            self._seed_chat(user)

        challenges = self._seed_challenges()
        self._seed_achievements(users, challenges)

        self.stdout.write(self.style.SUCCESS(
            f"Done. Seeded {len(exercises)} exercises, {len(users)} demo users, "
            f"{len(challenges)} challenges and related workout/nutrition/progress data."
        ))

    def _seed_exercises(self):
        created = []
        for name, category, muscle, equipment, difficulty, duration, sets, reps, rest, cal in EXERCISES:
            exercise, _ = Exercise.objects.update_or_create(
                name=name,
                defaults=dict(
                    category=category, muscle_group=muscle, equipment=equipment,
                    difficulty=difficulty, duration_minutes=duration, default_sets=sets,
                    default_reps=reps, rest_seconds=rest, calories_per_minute=cal,
                    instructions=f"Perform {name} with controlled form, focusing on {muscle.replace('_', ' ')}.",
                    safety_notes="Stop if you feel sharp pain; maintain proper form throughout.",
                    popularity_score=random.randint(0, 25),
                ),
            )
            created.append(exercise)
        return created

    def _seed_users(self):
        demo_users = [
            ('alex_trainer', 'alex@example.com', 'beginner', 'strength', 3, 'weight_loss'),
            ('jordan_fit', 'jordan@example.com', 'intermediate', 'mixed', 4, 'muscle_building'),
            ('sam_runner', 'sam@example.com', 'advanced', 'cardio', 5, 'endurance'),
        ]
        users = []
        for username, email, level, workout_type, days, goal_type in demo_users:
            user, created = User.objects.get_or_create(username=username, defaults={'email': email})
            if created:
                user.set_password('DemoPass123!')
                user.save()
            UserProfile.objects.update_or_create(
                user=user,
                defaults=dict(
                    age=random.randint(20, 45), height_cm=random.uniform(160, 190),
                    weight_kg=random.uniform(60, 95), fitness_level=level,
                    preferred_workout_type=workout_type, available_days_per_week=days,
                    workout_duration_preference=random.choice([20, 30, 45, 60]),
                    diet_preference=random.choice(['balanced', 'vegetarian', 'keto']),
                    activity_level=random.choice(['light', 'moderate', 'active']),
                ),
            )
            user._demo_goal_type = goal_type
            users.append(user)
        return users

    def _seed_goal(self, user):
        goal_type = getattr(user, '_demo_goal_type', 'general_fitness')
        goal, _ = FitnessGoal.objects.get_or_create(
            user=user, goal_type=goal_type,
            defaults=dict(
                title=f"{goal_type.replace('_', ' ').title()} Goal",
                description="Demo goal seeded for testing and demonstration purposes.",
                start_value=80.0, target_value=72.0, current_value=76.5,
                unit='kg', target_date=timezone.localdate() + timedelta(days=60),
                status='active',
            ),
        )
        return goal

    def _seed_workout_plan(self, user, goal, exercises):
        plan, created = WorkoutPlan.objects.get_or_create(
            user=user, name='Demo Weekly Plan',
            defaults=dict(
                description='Seeded weekly plan mixing strength and cardio.',
                goal=goal, difficulty=user.profile.fitness_level, plan_type='manual',
                days_per_week=user.profile.available_days_per_week, duration_weeks=4,
            ),
        )
        if created:
            pool = random.sample(exercises, min(10, len(exercises)))
            for day in range(1, plan.days_per_week + 1):
                day_exercises = random.sample(pool, min(4, len(pool)))
                for order, exercise in enumerate(day_exercises, start=1):
                    WorkoutExercise.objects.get_or_create(
                        workout_plan=plan, exercise=exercise, day_of_week=day, order=order,
                        defaults=dict(sets=exercise.default_sets, reps=exercise.default_reps, rest_seconds=exercise.rest_seconds),
                    )
        return plan

    def _seed_sessions_and_logs(self, user, plan, exercises):
        today = timezone.localdate()
        for i in range(14, -1, -1):
            date = today - timedelta(days=i)
            status = random.choices(['completed', 'skipped', 'planned'], weights=[70, 15, 15])[0]
            session, created = WorkoutSession.objects.get_or_create(
                user=user, workout_plan=plan, scheduled_date=date,
                defaults=dict(
                    status=status,
                    total_duration_minutes=random.randint(20, 60) if status == 'completed' else None,
                    calories_burned=round(random.uniform(150, 500), 1) if status == 'completed' else None,
                    mood=random.choice(['great', 'good', 'okay', 'tired']) if status == 'completed' else '',
                    energy_level=random.randint(4, 10) if status == 'completed' else None,
                    difficulty_rating=random.randint(3, 9) if status == 'completed' else None,
                    completed_at=timezone.now() if status == 'completed' else None,
                ),
            )
            if created and status == 'completed':
                for exercise in random.sample(exercises, 3):
                    feedback = random.choice(FEEDBACK_SAMPLES)
                    WorkoutLog.objects.create(
                        session=session, exercise=exercise,
                        sets_completed=exercise.default_sets,
                        reps_completed=exercise.default_reps,
                        duration_seconds=exercise.duration_minutes * 60,
                        calories_burned=round(exercise.estimated_calories, 1),
                        feedback_text=feedback, sentiment=sentiment_label(feedback),
                    )

    def _seed_measurements(self, user):
        today = timezone.localdate()
        base_weight = user.profile.weight_kg or 80
        for i in range(30, -1, -5):
            date = today - timedelta(days=i)
            BodyMeasurement.objects.get_or_create(
                user=user, date=date,
                defaults=dict(
                    weight_kg=round(base_weight - (30 - i) * 0.05, 1),
                    body_fat_percentage=round(random.uniform(15, 28), 1),
                    chest_cm=round(random.uniform(90, 110), 1),
                    waist_cm=round(random.uniform(75, 100), 1),
                    hip_cm=round(random.uniform(90, 110), 1),
                    arm_cm=round(random.uniform(28, 38), 1),
                    thigh_cm=round(random.uniform(50, 65), 1),
                ),
            )

    def _seed_nutrition(self, user):
        today = timezone.localdate()
        for i in range(7, -1, -1):
            date = today - timedelta(days=i)
            meal, created = Meal.objects.get_or_create(
                user=user, name=f"Meal {date}", meal_type=random.choice(['breakfast', 'lunch', 'dinner']), date=date,
            )
            if created:
                FoodItem.objects.create(
                    meal=meal, name='Grilled Chicken & Rice', quantity='1 plate',
                    calories=random.uniform(400, 700), protein_g=random.uniform(25, 45),
                    carbs_g=random.uniform(40, 80), fat_g=random.uniform(10, 25),
                )
            items = meal.food_items.all()
            NutritionLog.objects.update_or_create(
                user=user, date=date,
                defaults=dict(
                    total_calories=sum(f.calories for f in items),
                    total_protein_g=sum(f.protein_g for f in items),
                    total_carbs_g=sum(f.carbs_g for f in items),
                    total_fat_g=sum(f.fat_g for f in items),
                ),
            )

    def _seed_hydration(self, user):
        today = timezone.localdate()
        for i in range(7, -1, -1):
            date = today - timedelta(days=i)
            HydrationLog.objects.get_or_create(
                user=user, date=date, logged_at=timezone.now() - timedelta(days=i),
                defaults=dict(amount_ml=random.randint(1200, 2800)),
            )

    def _seed_habits(self, user):
        today = timezone.localdate()
        for i in range(7, -1, -1):
            date = today - timedelta(days=i)
            HabitLog.objects.get_or_create(
                user=user, date=date,
                defaults=dict(
                    sleep_hours=round(random.uniform(5.5, 8.5), 1),
                    sleep_quality=random.choice(['excellent', 'good', 'fair', 'poor']),
                    steps=random.randint(3000, 12000),
                    mood=random.choice(['energetic', 'calm', 'stressed', 'happy']),
                ),
            )

    def _seed_progress_records(self, user, goal):
        today = timezone.localdate()
        base = goal.start_value or 80
        for i in range(30, -1, -3):
            date = today - timedelta(days=i)
            ProgressRecord.objects.get_or_create(
                user=user, goal=goal, date=date, metric_name='weight_kg',
                defaults=dict(metric_value=round(base - (30 - i) * 0.08, 1)),
            )

    def _seed_chat(self, user):
        session, created = ChatSession.objects.get_or_create(user=user, is_active=True)
        if created:
            ChatMessage.objects.create(
                session=session, role='assistant',
                content="👋 Welcome to AI Fitness Hub! I'm your AI Fitness Assistant. How can I help you with your fitness journey today?",
            )
            sample_question = "Create a 3-day workout plan for muscle building."
            ChatMessage.objects.create(session=session, role='user', content=sample_question)
            ChatMessage.objects.create(
                session=session, role='assistant', intent='WORKOUT_PLAN_GENERATION',
                content="Here's a personalized 3-day plan targeting muscle building at your current level.",
            )
            AIInteraction.objects.create(
                user=user, question=sample_question, intent='WORKOUT_PLAN_GENERATION',
                answer="Sample AI-generated workout plan response.", persona='personal_trainer', level='intermediate',
            )

    def _seed_challenges(self):
        today = timezone.localdate()
        created = []
        for name, ctype, target, description in CHALLENGES:
            challenge, _ = Challenge.objects.get_or_create(
                name=name,
                defaults=dict(
                    description=description, challenge_type=ctype, target_value=target,
                    start_date=today - timedelta(days=10), end_date=today + timedelta(days=20),
                ),
            )
            created.append(challenge)
        return created

    def _seed_achievements(self, users, challenges):
        for user in users:
            Achievement.objects.get_or_create(
                user=user, name='First Workout Completed',
                defaults=dict(description='Completed your first logged workout session.', badge_icon='🎉', challenge=challenges[0] if challenges else None),
            )
