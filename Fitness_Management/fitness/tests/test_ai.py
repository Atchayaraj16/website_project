"""Tests for the AI orchestrator: intent detection, entity extraction, handlers."""
import pytest

from fitness.services import ai as ai_service

pytestmark = pytest.mark.django_db


class TestIntentDetection:
    @pytest.mark.parametrize('question,expected_intent', [
        ("Create a 4-day workout plan for muscle building.", 'WORKOUT_PLAN_GENERATION'),
        ("Suggest a 30-minute home workout.", 'WORKOUT_RECOMMENDATION'),
        ("What exercises can target my legs?", 'EXERCISE_SEARCH'),
        ("Explain progressive overload in simple terms.", 'EXERCISE_INFO'),
        ("Analyze my workout progress this month.", 'PROGRESS_ANALYSIS'),
        ("What is my current statistics summary of my workouts?", 'STATISTICS'),
        ("asdkjaslkdj random text", 'UNKNOWN'),
        ("", 'UNKNOWN'),
    ])
    def test_detect_intent(self, question, expected_intent):
        assert ai_service.detect_intent(question) == expected_intent

    def test_general_fitness_fallback(self):
        assert ai_service.detect_intent("Tell me about the gym") == 'GENERAL_FITNESS'


class TestEntityExtraction:
    def test_extract_goal(self):
        entities = ai_service.extract_entities("Create a plan for muscle building")
        assert entities.get('goal') == 'muscle_building'

    def test_extract_duration(self):
        entities = ai_service.extract_entities("Suggest a 30-minute home workout")
        assert entities.get('duration') == 30

    def test_extract_days(self):
        entities = ai_service.extract_entities("Create a 4-day workout plan")
        assert entities.get('days') == 4

    def test_extract_muscle_group(self):
        entities = ai_service.extract_entities("What exercises target my legs?")
        assert entities.get('muscle_group') == 'legs'


class TestWorkoutPlanGeneration:
    def test_generate_workout_plan_structure(self, user, exercises):
        plan = ai_service.generate_workout_plan(user, goal_type='strength', days=3, duration=30)
        assert plan['days_per_week'] == 3
        assert len(plan['days']) == 3
        assert 'explanation' in plan
        for day in plan['days']:
            assert 'exercises' in day

    def test_generate_workout_plan_clamps_days(self, user, exercises):
        plan = ai_service.generate_workout_plan(user, days=10)
        assert plan['days_per_week'] == 7


class TestProcessQuestion:
    def test_process_question_empty(self, user):
        result = ai_service.process_question(user, '')
        assert result['success'] is False

    def test_process_question_workout_plan(self, user, exercises):
        result = ai_service.process_question(user, "Create a 3-day workout plan for muscle building.")
        assert result['success'] is True
        assert result['intent'] == 'WORKOUT_PLAN_GENERATION'
        assert 'answer' in result

    def test_process_question_exercise_search(self, user, exercises):
        result = ai_service.process_question(user, "What exercises can target my legs?")
        assert result['intent'] == 'EXERCISE_SEARCH'
        assert result['success'] is True

    def test_process_question_progress_analysis(self, user):
        result = ai_service.process_question(user, "Analyze my workout progress this month.")
        assert result['intent'] == 'PROGRESS_ANALYSIS'
        assert result['success'] is True

    def test_process_question_statistics(self, user):
        result = ai_service.process_question(user, "Give me statistics on my workouts.")
        assert result['intent'] == 'STATISTICS'

    def test_process_question_general_fitness(self, user):
        result = ai_service.process_question(user, "Tell me about training at the gym.")
        assert result['intent'] == 'GENERAL_FITNESS'

    def test_process_question_unknown(self, user):
        result = ai_service.process_question(user, "asdlkjaslkdj")
        assert result['intent'] == 'UNKNOWN'

    def test_process_question_safety_trigger(self, user):
        result = ai_service.process_question(user, "I'm having severe chest pain during my workout")
        assert result['data'].get('safety_flag') is True
        assert 'healthcare professional' in result['answer']

    def test_persona_and_level_affect_answer(self, user):
        result_beginner = ai_service.process_question(user, "Explain progressive overload", level='beginner')
        result_expert = ai_service.process_question(user, "Explain progressive overload", level='expert')
        assert result_beginner['answer'] != result_expert['answer']
