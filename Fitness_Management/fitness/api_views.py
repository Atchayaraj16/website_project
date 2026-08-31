"""
DRF API views for the Fitness Hub REST API.

All user-scoped viewsets filter querysets to the requesting user (object-
level access control for private fitness data) and set the owner
automatically on create.
"""
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from fitness.models import (
    Achievement, AIInteraction, BodyMeasurement, Challenge, ChatMessage,
    ChatSession, Exercise, FitnessGoal, FoodItem, HabitLog, HydrationLog,
    Meal, NutritionLog, ProgressRecord, RecommendationLog, UserProfile,
    WorkoutExercise, WorkoutLog, WorkoutPlan, WorkoutSession,
)
from fitness.serializers import (
    AchievementSerializer, AIAskRequestSerializer, AIInteractionSerializer,
    BodyMeasurementSerializer, ChallengeSerializer, ChatMessageSerializer,
    ChatSessionSerializer, ExerciseSerializer, FitnessGoalSerializer,
    FoodItemSerializer, HabitLogSerializer, HydrationLogSerializer,
    MealSerializer, NutritionLogSerializer, ProgressRecordSerializer,
    RecommendationLogSerializer, UserProfileSerializer, UserSerializer,
    WorkoutExerciseSerializer, WorkoutLogSerializer, WorkoutPlanSerializer,
    WorkoutSessionSerializer,
)
from fitness.services import ai as ai_service
from fitness.services import recommendations as recommendation_service
from fitness.services import sentiment as sentiment_service


class IsOwnerOrReadOnly(permissions.BasePermission):
    """Allow read to any authenticated user, write only to the owner."""

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        owner = getattr(obj, 'user', None)
        return owner == request.user


class UserOwnedModelViewSet(viewsets.ModelViewSet):
    """Base viewset that scopes querysets to `request.user` and sets it on create."""
    permission_classes = [permissions.IsAuthenticated]
    owner_field = 'user'

    def get_queryset(self):
        qs = super().get_queryset()
        return qs.filter(**{self.owner_field: self.request.user})

    def perform_create(self, serializer):
        serializer.save(**{self.owner_field: self.request.user})


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return User.objects.filter(id=self.request.user.id)


class UserProfileViewSet(UserOwnedModelViewSet):
    queryset = UserProfile.objects.all()
    serializer_class = UserProfileSerializer
    filterset_fields = ['fitness_level', 'activity_level']
    search_fields = ['user__username']


class FitnessGoalViewSet(UserOwnedModelViewSet):
    queryset = FitnessGoal.objects.all()
    serializer_class = FitnessGoalSerializer
    filterset_fields = ['goal_type', 'status']
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'target_date']


class ExerciseViewSet(viewsets.ModelViewSet):
    """Public read access; only staff can create/update the exercise library."""
    queryset = Exercise.objects.filter(is_active=True)
    serializer_class = ExerciseSerializer
    permission_classes = [permissions.IsAdminUser | permissions.IsAuthenticatedOrReadOnly]
    filterset_fields = ['category', 'muscle_group', 'equipment', 'difficulty']
    search_fields = ['name', 'instructions']
    ordering_fields = ['name', 'difficulty', 'popularity_score']

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [permissions.AllowAny()]
        return [permissions.IsAdminUser()]


class WorkoutPlanViewSet(UserOwnedModelViewSet):
    queryset = WorkoutPlan.objects.all().prefetch_related('workout_exercises')
    serializer_class = WorkoutPlanSerializer
    filterset_fields = ['difficulty', 'plan_type', 'is_active']
    search_fields = ['name', 'description']

    @action(detail=True, methods=['post'])
    def add_exercise(self, request, pk=None):
        plan = self.get_object()
        serializer = WorkoutExerciseSerializer(data={**request.data, 'workout_plan': plan.id})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class WorkoutExerciseViewSet(viewsets.ModelViewSet):
    queryset = WorkoutExercise.objects.all()
    serializer_class = WorkoutExerciseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return WorkoutExercise.objects.filter(workout_plan__user=self.request.user)

    def perform_create(self, serializer):
        plan = serializer.validated_data.get('workout_plan')
        if plan is not None and plan.user_id != self.request.user.id:
            raise PermissionDenied("You do not own this workout plan.")
        serializer.save()


class WorkoutSessionViewSet(UserOwnedModelViewSet):
    queryset = WorkoutSession.objects.all().prefetch_related('logs')
    serializer_class = WorkoutSessionSerializer
    filterset_fields = ['status', 'scheduled_date']
    ordering_fields = ['scheduled_date', 'created_at']

    @action(detail=True, methods=['post'])
    def log_exercise(self, request, pk=None):
        session = self.get_object()
        data = {**request.data, 'session': session.id}
        serializer = WorkoutLogSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        feedback_text = serializer.validated_data.get('feedback_text', '')
        sentiment_label = sentiment_service.sentiment_label(feedback_text) if feedback_text else ''
        log = serializer.save(sentiment=sentiment_label)
        log.exercise.popularity_score += 1
        log.exercise.save(update_fields=['popularity_score'])
        return Response(WorkoutLogSerializer(log).data, status=status.HTTP_201_CREATED)


class WorkoutLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = WorkoutLog.objects.all()
    serializer_class = WorkoutLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return WorkoutLog.objects.filter(session__user=self.request.user)


class BodyMeasurementViewSet(UserOwnedModelViewSet):
    queryset = BodyMeasurement.objects.all()
    serializer_class = BodyMeasurementSerializer
    filterset_fields = ['date']
    ordering_fields = ['date']


class MealViewSet(UserOwnedModelViewSet):
    queryset = Meal.objects.all().prefetch_related('food_items')
    serializer_class = MealSerializer
    filterset_fields = ['meal_type', 'date']

    @action(detail=True, methods=['post'])
    def add_food_item(self, request, pk=None):
        from fitness.services.nutrition import recompute_daily_nutrition_log

        meal = self.get_object()
        serializer = FoodItemSerializer(data={**request.data, 'meal': meal.id})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        recompute_daily_nutrition_log(request.user, meal.date)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class NutritionLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = NutritionLog.objects.all()
    serializer_class = NutritionLogSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['date']

    def get_queryset(self):
        return NutritionLog.objects.filter(user=self.request.user)


class HydrationLogViewSet(UserOwnedModelViewSet):
    queryset = HydrationLog.objects.all()
    serializer_class = HydrationLogSerializer
    filterset_fields = ['date']


class HabitLogViewSet(UserOwnedModelViewSet):
    queryset = HabitLog.objects.all()
    serializer_class = HabitLogSerializer
    filterset_fields = ['date']


class ProgressRecordViewSet(UserOwnedModelViewSet):
    queryset = ProgressRecord.objects.all()
    serializer_class = ProgressRecordSerializer
    filterset_fields = ['metric_name', 'goal']


class ChallengeViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Challenge.objects.filter(is_active=True)
    serializer_class = ChallengeSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filterset_fields = ['challenge_type']


class AchievementViewSet(UserOwnedModelViewSet):
    queryset = Achievement.objects.all()
    serializer_class = AchievementSerializer
    http_method_names = ['get', 'head', 'options']


class ChatSessionViewSet(UserOwnedModelViewSet):
    queryset = ChatSession.objects.all().prefetch_related('messages')
    serializer_class = ChatSessionSerializer


class RecommendationLogViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = RecommendationLog.objects.all()
    serializer_class = RecommendationLogSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return RecommendationLog.objects.filter(user=self.request.user)


class StatisticsView(APIView):
    """GET /api/statistics/ - aggregated fitness analytics for the current user."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from fitness.services.statistics import build_full_statistics

        return Response({'success': True, 'data': build_full_statistics(request.user)})


class RecommendationsView(APIView):
    """GET /api/recommendations/ - ranked exercise recommendations for the current user."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        limit = int(request.query_params.get('limit', 10))
        category = request.query_params.get('category')
        recs = recommendation_service.recommend_exercises(request.user, limit=limit, category=category)
        data = [
            {'exercise': ExerciseSerializer(r['exercise']).data, 'score': r['score'], 'reason': r['reason']}
            for r in recs
        ]
        return Response({'success': True, 'count': len(data), 'results': data})


class AIAskView(APIView):
    """POST /api/ai/ask/ - main natural-language AI Fitness Assistant endpoint."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = AIAskRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {'success': False, 'error': serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        validated = serializer.validated_data
        result = ai_service.process_question(
            user=request.user,
            question=validated['question'],
            persona=validated.get('persona', 'casual_coach'),
            level=validated.get('level', 'beginner'),
        )

        AIInteraction.objects.create(
            user=request.user,
            question=validated['question'],
            intent=result.get('intent', 'UNKNOWN'),
            answer=result.get('answer', ''),
            persona=validated.get('persona', ''),
            level=validated.get('level', ''),
            source=result.get('source', 'local_ai_service'),
        )

        http_status = status.HTTP_200_OK if result.get('success') else status.HTTP_400_BAD_REQUEST
        return Response(result, status=http_status)


class GlobalSearchView(APIView):
    """GET /api/search/?q=... - global search across exercises, plans, goals and meals."""
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get(self, request):
        from fitness.services.search import global_search

        query = request.query_params.get('q', '')
        user = request.user if request.user.is_authenticated else None
        results = global_search(query, user=user)

        return Response({
            'success': True,
            'query': results['query'],
            'total': results['total'],
            'exercises': ExerciseSerializer(results['exercises'], many=True).data,
            'workout_plans': WorkoutPlanSerializer(results['workout_plans'], many=True).data,
            'goals': FitnessGoalSerializer(results['goals'], many=True).data,
            'meals': MealSerializer(results['meals'], many=True).data,
        })
