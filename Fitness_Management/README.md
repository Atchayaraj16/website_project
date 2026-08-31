# AI Fitness Hub

An intelligent, production-style Django web application for fitness management: workout planning, nutrition guidance, progress tracking, and wellness analytics — powered by a local, rule-based AI assistant that requires no external API key.

## 1. Project Overview

AI Fitness Hub combines user and workout management with a content-based recommendation engine, statistical progress prediction, a natural-language AI fitness assistant, nutrition/hydration/habit tracking, and gamification (challenges & achievements). The AI subsystem is service-oriented (`fitness/services/`) so it works fully offline in "local mode" and can later be extended with an external LLM provider without changing the frontend or API contract.

## 2. Features

- Dashboard with goal progress, streaks, charts and an AI daily insight
- User registration, authentication and detailed fitness profiles
- Fitness goals with progress percentage tracking
- Exercise library with search/filtering by muscle group, equipment, difficulty
- Manual and AI-generated workout plans with day-by-day exercise scheduling
- Workout session logging with mood, energy, soreness and free-text feedback
- Local NLP sentiment analysis on workout feedback (positive/neutral/negative)
- Body measurement tracking (weight, body fat %, circumferences)
- Nutrition & meal tracking with per-meal food items and daily aggregates
- Hydration and sleep/habit tracking
- Fitness statistics with Chart.js visualizations (frequency, streaks, distributions, trends)
- Content-based recommendation engine (goal, level, equipment, variety, popularity)
- Progress prediction service (linear-trend projections, goal risk indicator)
- AI Fitness Assistant chatbot with 6 modes, 6 personas and 4 explanation levels
- Global search across exercises, workout plans, goals and meals
- Challenges and achievement badges
- Full REST API (Django REST Framework) with pagination, filtering and permissions
- Django Admin configured for every model
- Pytest test suite covering models, services, API and frontend views

## 3. Technology Stack

- Python 3 / Django 4.2
- Django REST Framework + django-filter
- SQLite (default, no server required)
- HTML5, CSS3, vanilla JavaScript, Chart.js (via CDN)
- pytest / pytest-django

## 4. Project Structure

```
ai_fitness_hub/
├── manage.py
├── requirements.txt
├── pytest.ini
├── .env.example
├── .gitignore
├── README.md
├── config/                  # Django project (settings, urls, wsgi, asgi)
├── fitness/                 # Main application
│   ├── models.py            # 20 models (profiles, goals, exercises, workouts, nutrition, AI...)
│   ├── serializers.py
│   ├── views.py             # Template-based frontend views
│   ├── api_views.py         # DRF viewsets & API views
│   ├── urls.py / api_urls.py
│   ├── admin.py
│   ├── forms.py
│   ├── exceptions.py        # Custom DRF exception handler (no leaked stack traces)
│   ├── services/            # Business logic layer
│   │   ├── ai.py                # Orchestrator: intent detection, plan generation, response text
│   │   ├── recommendations.py   # Content-based recommendation engine
│   │   ├── progress.py          # Progress prediction (linear trend projections)
│   │   ├── nutrition.py         # Nutrition aggregation & wellness insights
│   │   ├── sentiment.py         # Local lexicon-based sentiment analysis
│   │   ├── statistics.py        # Fitness analytics aggregation
│   │   └── search.py            # Global search
│   ├── management/commands/seed_data.py
│   ├── tests/                   # pytest test suite
│   └── migrations/
├── templates/                # Django templates (base + per-feature pages)
├── static/{css,js,images}/
└── media/
```

## 5. Installation

The application runs on the system Python installation — a virtual environment is not required.

```
cd ai_fitness_hub
py --version
py -m pip install -r requirements.txt
```

## 6. Environment Setup

Copy the example environment file and adjust values as needed:

```
copy .env.example .env
```

Key variables (`.env`):

```
DJANGO_SECRET_KEY=change-this-to-a-long-random-secret-key
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
AI_API_KEY=
AI_PROVIDER=local
```

Leave `AI_API_KEY` empty to run entirely in local AI mode — the assistant remains fully functional using rule-based intent detection and the local recommendation/progress/nutrition services. Never commit your real `.env` file.

## 7. Database Migration

```
py manage.py makemigrations
py manage.py migrate
```

## 8. Demo Data

Populate realistic demo data (users, profiles, goals, ~30 exercises, workout plans, sessions, measurements, nutrition logs, challenges, achievements, and AI chat examples):

```
py manage.py seed_data
```

Demo users created: `alex_trainer`, `jordan_fit`, `sam_runner` (password: `DemoPass123!`).

## 9. Running Tests

```
py -m pytest
```

The suite covers models, the recommendation engine, sentiment analysis, statistics, AI intent detection & plan generation, REST API endpoints/permissions, and frontend page rendering.

## 10. Admin Setup

```
py manage.py createsuperuser
```

Then visit `http://127.0.0.1:8000/admin/` to manage users, exercises, workout plans, sessions, goals, nutrition records, progress records, challenges, achievements, recommendation logs and AI interactions.

## 11. Running the Server

```
py manage.py runserver
```

- Application: http://127.0.0.1:8000/
- Admin: http://127.0.0.1:8000/admin/

If port 8000 is already in use: `py manage.py runserver 8001`.

## 12. REST API Documentation

All endpoints are mounted under `/api/` and require session authentication unless noted. Responses use DRF pagination (`page`, `page_size` query params) and support filtering via `django-filter` and search/ordering query params where applicable.

| Endpoint | Methods | Notes |
|---|---|---|
| `/api/users/` | GET | Current user only |
| `/api/profiles/` | GET/POST/PUT/PATCH | Scoped to owner |
| `/api/goals/` | GET/POST/PUT/PATCH/DELETE | Filter: `goal_type`, `status` |
| `/api/exercises/` | GET (public), POST/PUT/DELETE (admin) | Filter: `category`, `muscle_group`, `equipment`, `difficulty` |
| `/api/workouts/` | GET/POST/PUT/PATCH/DELETE | `POST /api/workouts/{id}/add_exercise/` |
| `/api/workout-sessions/` | GET/POST/PUT/PATCH/DELETE | `POST /api/workout-sessions/{id}/log_exercise/` |
| `/api/measurements/` | GET/POST/PUT/PATCH/DELETE | |
| `/api/nutrition/` | GET | Daily aggregates, read-only |
| `/api/meals/` | GET/POST/PUT/PATCH/DELETE | `POST /api/meals/{id}/add_food_item/` |
| `/api/hydration/` | GET/POST/PUT/PATCH/DELETE | |
| `/api/habits/` | GET/POST/PUT/PATCH/DELETE | |
| `/api/progress/` | GET/POST/PUT/PATCH/DELETE | |
| `/api/statistics/` | GET | Full analytics bundle for current user |
| `/api/recommendations/` | GET | `?category=` and `?limit=` supported |
| `/api/challenges/` | GET | |
| `/api/achievements/` | GET | Read-only, scoped to owner |
| `/api/search/` | GET | `?q=` global search |
| `/api/ai/ask/` | POST | See below |

### AI Assistant API

```
POST /api/ai/ask/
{
  "question": "Create a 30-minute beginner home workout.",
  "persona": "beginner",
  "level": "beginner"
}
```

Response:

```
{
  "success": true,
  "intent": "WORKOUT_PLAN_GENERATION",
  "entities": {"duration": 30, "level": "beginner"},
  "answer": "...",
  "data": {...},
  "source": "database_and_fitness_service"
}
```

## 13. AI Architecture

```
Frontend
   ↓
Django REST API
   ↓
AI Service / Orchestrator (fitness/services/ai.py)
   ↓
Intent Detection  →  one of 14 intents (WORKOUT_RECOMMENDATION, WORKOUT_PLAN_GENERATION,
                      EXERCISE_SEARCH, EXERCISE_INFO, FITNESS_GOAL, PROGRESS_ANALYSIS,
                      PROGRESS_PREDICTION, NUTRITION_ANALYSIS, HYDRATION_ANALYSIS,
                      HABIT_ANALYSIS, STATISTICS, FITNESS_COMPARISON, GENERAL_FITNESS, UNKNOWN)
   ↓
Entity & Preference Extraction (goal, duration, days, muscle group, equipment, level)
   ↓
Database / Recommendation / Analytics Services (recommendations.py, progress.py,
                                                  nutrition.py, statistics.py, search.py)
   ↓
Response Generator  →  persona + explanation-level tone adaptation
   ↓
Frontend
```

AI logic is intentionally decoupled from templates and frontend JavaScript. The assistant runs entirely locally by default (`AI_API_KEY` empty); the same `process_question()` interface can be extended to call an external LLM provider without changing callers.

A lightweight safety guard checks for phrases suggesting a serious medical event (e.g. chest pain) and redirects the user to seek professional care instead of answering directly, per the platform's AI safety boundaries.

## 14. Recommendation Engine

`fitness/services/recommendations.py` implements a content-based scoring model using: goal-to-category matching, fitness-level-to-difficulty matching, preferred workout type, equipment availability, training variety (deprioritizing recently-trained muscle groups), and exercise popularity. Each recommendation includes a human-readable reason (e.g. "Recommended because it matches your strength goal, beginner level, and available equipment."). The interface (`recommend_exercises`, `recommend_workout_plans`) is designed so a collaborative-filtering model or external ML/embedding service could be substituted later without changing callers.

## 15. Progress Prediction

`fitness/services/progress.py` uses ordinary-least-squares linear trend fitting over logged `BodyMeasurement` and `ProgressRecord` history to project future values, estimate goal completion dates, classify goal risk (`on_track` / `moderate_risk` / `high_risk`), and forecast weekly consistency. All outputs are explicitly labeled as estimates, never medical or guaranteed outcomes.

## 16. Nutrition Analytics

`fitness/services/nutrition.py` aggregates `FoodItem` entries into daily `NutritionLog` rows, computes 7-day averages, and generates general wellness observations (e.g. low protein, low hydration) — explicitly framed as non-medical, general wellness observations.

## 17. Troubleshooting

- **Python not recognized**: run `py --version` to confirm your Python launcher is installed.
- **pip problem**: use `py -m pip install -r requirements.txt` rather than calling `pip` directly.
- **Migration problem**: run `py manage.py makemigrations` followed by `py manage.py migrate`.
- **Port already in use**: run `py manage.py runserver 8001`.
- **Test problem**: run `py -m pytest` from the project root (needs `pytest.ini` present).
- **Missing AI API key**: this is expected and fine — the app stays fully functional in local AI mode.
- **Missing media files**: verify `MEDIA_ROOT`/`MEDIA_URL` in `config/settings.py` and that `media/` exists.

## 18. Security Notes

CSRF protection is enabled by default (Django middleware); all secrets are read from environment variables via `.env` (never committed); the DRF exception handler prevents internal stack traces from reaching API clients; user-owned viewsets filter querysets by the authenticated user for object-level access control; and the ORM is used throughout (no raw SQL).

## 19. AI Safety & Product Boundaries

The AI assistant provides general fitness and wellness information and explicitly distinguishes estimates/educational suggestions from professional medical advice. It does not diagnose medical conditions or prescribe treatment, and redirects users presenting potentially serious health concerns to consult a qualified healthcare professional.
