# LearnIQ: AI Adaptive Learning Platform

> **Instructions for the AI coding assistant (Kiro / Cursor / Antigravity / Qoder):**
> Read this entire file before writing any code. This is the single source of truth for the project.
> Build ONLY what the user asks for in each prompt. Do not modify unrelated modules. After every change, briefly explain what you changed and why. If something here is ambiguous, ask before guessing.

---

## 1. Project Overview

**Name:** LearnIQ
**Type:** Full-stack web application (final year B.Tech project)
**Tagline:** Learning that adapts to every student.

**Problem:** Traditional learning platforms give the same material to every student, regardless of their understanding or performance. Strong students get bored, weak students get lost.

**Solution:** LearnIQ continuously measures each student's performance per topic and dynamically adapts quiz difficulty, study plans, and recommended resources.

### What makes LearnIQ different from LeetCode / GeeksforGeeks

LeetCode and GFG are huge collections of problems and articles. Students often don't know *what to study first, what to skip, or whether they're ready for the next thing*, so they get lost. LearnIQ fixes this with:

1. **A structured, sequential learning path.** Every subject is a guided journey: topic by topic, lesson by lesson, in the right order. A topic unlocks only when its prerequisites are understood. The student always knows "what's next".
2. **Adaptive depth.** Within that path, quizzes, revision and practice adapt to the student's performance.
3. **Motivating analytics.** Students see visible progress (path completion, streaks, XP, badges, improvement over time) that keeps them coming back.

**Primary demo subject:** Data Structures & Algorithms (DSA). Topics include Arrays, Linked Lists, Stacks, Queues, Trees, Graphs, Sorting, Searching, Recursion, Dynamic Programming. The system must be designed so new subjects/topics can be added through data, not code changes.

**Target users:** College students (learners). An admin role exists only for managing questions and topics (keep it minimal).

**Deployment goal:** Must be deployable to the public internet so real users can sign up and use it.

---

## 2. Core Features (10 Modules)

| # | Module | Functionality |
|---|--------|---------------|
| 1 | Student Dashboard | Progress, scores, learning statistics |
| 2 | AI Skill Assessment | Initial knowledge assessment on signup |
| 3 | Adaptive Quiz Engine | Difficulty automatically adjusts per topic |
| 4 | Weak Topic Detection | Identifies weak subjects/topics |
| 5 | Personalized Roadmap | Generates an individual study plan |
| 6 | AI Doubt Solver | Students ask questions, LLM answers |
| 7 | Smart Recommendations | Relevant notes, videos and quizzes |
| 8 | Performance Analytics | Improvement and progress tracking |
| 9 | **Guided Learning Path** | Sequential topic-by-topic curriculum with lessons, prerequisites and unlocking |
| 10 | **Progress and Motivation** | Path completion %, streaks, XP, levels, badges, activity heatmap, milestones |

### Standout feature: Adaptive Learning Engine (Core Innovation)

Example the system must reproduce:

A student attempts a DSA quiz and gets:
- Arrays: 85% accuracy
- Linked Lists: 35% accuracy
- Stacks: 55% accuracy

The engine outputs an AI-generated learning recommendation:
- **Arrays:** Move to advanced questions
- **Linked Lists:** Revise concepts and practice beginner questions
- **Stacks:** Practice intermediate questions
- Then shows: "Personalized learning path generated!"

This screen (accuracy bars color-coded green / red / orange plus the recommendation list) should be a highlight of the UI.

---

## 3. Tech Stack (Do Not Change Without Asking)

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js (App Router) + TypeScript + Tailwind CSS |
| Backend | Python + FastAPI |
| Database | MySQL (use SQLAlchemy ORM + Alembic migrations) |
| Machine Learning | scikit-learn |
| AI / LLM | LLM API (provider configurable via env: Gemini / OpenAI / Anthropic) used for doubt solving, explanations and question generation |
| Auth | JWT (access token) with password hashing (bcrypt) |
| Deployment | Frontend on Vercel, backend on Render/Railway, MySQL on a managed cloud provider |

---

## 4. Repository Structure

```
learniq/
├── PROJECT_BRIEF.md
├── README.md
├── frontend/                 # Next.js app
│   ├── app/
│   │   ├── (auth)/login, signup
│   │   ├── dashboard/
│   │   ├── learn/                 # learning path map
│   │   │   └── [topicSlug]/[lessonSlug]/
│   │   ├── achievements/
│   │   ├── assessment/
│   │   ├── quiz/[topicId]/
│   │   ├── roadmap/
│   │   ├── doubt-solver/
│   │   ├── recommendations/
│   │   └── analytics/
│   ├── components/
│   ├── lib/                  # API client, auth helpers
│   └── .env.local.example
└── backend/                  # FastAPI app
    ├── app/
    │   ├── main.py
    │   ├── config.py         # reads env vars
    │   ├── database.py
    │   ├── models/           # SQLAlchemy models
    │   ├── schemas/          # Pydantic schemas
    │   ├── routers/          # auth, quiz, dashboard, roadmap, doubt, recs, analytics
    │   ├── services/
    │   │   ├── adaptive_engine.py
    │   │   ├── weak_topic.py
    │   │   ├── roadmap.py
    │   │   ├── learning_path.py   # unlock logic, next lesson, completion
    │   │   ├── gamification.py    # XP, levels, streaks, badges
    │   │   ├── llm_client.py
    │   │   └── recommender.py
    │   └── ml/               # scikit-learn training + model files
    ├── alembic/
    ├── seed/                 # seed scripts (topics, questions, demo data)
    ├── requirements.txt
    └── .env.example
```

Keep frontend and backend fully separate. They communicate only through the REST API.

---

## 5. Database Schema (MySQL)

**users**
- id (PK), name, email (unique), password_hash, role (`student` | `admin`), has_completed_assessment (bool), created_at

**subjects**
- id (PK), name (e.g. "DSA"), description

**topics**
- id (PK), subject_id (FK), name (e.g. "Linked Lists"), slug, description, order_index, estimated_hours, icon

**topic_prerequisites**
- topic_id (FK), prerequisite_topic_id (FK). Example: Linked Lists requires Arrays; Stacks requires Linked Lists; Trees requires Recursion and Linked Lists.

**lessons** (the guided curriculum inside each topic, in order)
- id (PK), topic_id (FK), title, slug, order_index, lesson_type (`concept` | `example` | `practice` | `checkpoint`), content_markdown (explanation with code samples), estimated_minutes, xp_reward
- Each topic follows a fixed flow: Intro, Core concepts, Operations and code, Common mistakes, Practice questions, Checkpoint quiz.

**lesson_progress**
- id (PK), user_id (FK), lesson_id (FK), status (`not_started` | `in_progress` | `completed`), completed_at, time_spent_seconds
- Unique constraint on (user_id, lesson_id)

**topic_progress**
- id (PK), user_id (FK), topic_id (FK), status (`locked` | `unlocked` | `in_progress` | `completed` | `mastered`), lessons_completed, completion_percent, started_at, completed_at
- Unique constraint on (user_id, topic_id)

**user_stats**
- user_id (PK/FK), total_xp, level, current_streak_days, longest_streak_days, last_active_date

**daily_activity**
- id (PK), user_id (FK), activity_date, minutes_spent, lessons_completed, questions_attempted, xp_earned
- Unique constraint on (user_id, activity_date). Feeds the activity heatmap and streaks.

**achievements** (badge definitions)
- id (PK), code (e.g. `first_lesson`, `streak_7`, `topic_master_arrays`), title, description, icon, xp_reward

**user_achievements**
- id (PK), user_id (FK), achievement_id (FK), earned_at

**questions**
- id (PK), topic_id (FK), difficulty (`beginner` | `intermediate` | `advanced`), question_text, option_a, option_b, option_c, option_d, correct_option (`a`|`b`|`c`|`d`), explanation

**attempts** (one row per answered question)
- id (PK), user_id (FK), question_id (FK), topic_id (FK), selected_option, is_correct (bool), time_taken_seconds, difficulty_at_attempt, created_at

**topic_scores** (cached aggregate per user and topic, updated after each attempt)
- id (PK), user_id (FK), topic_id (FK), total_attempts, correct_attempts, accuracy (float 0-100), current_difficulty, status (`weak` | `average` | `strong`), updated_at
- Unique constraint on (user_id, topic_id)

**roadmaps**
- id (PK), user_id (FK), generated_at, is_active (bool)

**roadmap_items**
- id (PK), roadmap_id (FK), topic_id (FK), action (`revise_concepts` | `practice_beginner` | `practice_intermediate` | `practice_advanced`), priority (int), is_completed (bool)

**resources** (notes, videos, articles)
- id (PK), topic_id (FK), type (`note` | `video` | `article`), title, url, difficulty

**doubts**
- id (PK), user_id (FK), topic_id (FK, nullable), question_text, answer_text, created_at

Add indexes on `attempts(user_id, topic_id)` and `topic_scores(user_id)`.

---

## 6. Adaptive Logic (Rule-Based First)

Implement in `backend/app/services/adaptive_engine.py`. Keep it simple, readable, and well commented, because it will be explained in the project viva.

**Accuracy is calculated per user per topic. Prefer the last 10 attempts in that topic once the user has 10 or more, otherwise all attempts.**

| Accuracy | Status | Next difficulty | Recommendation |
|----------|--------|-----------------|----------------|
| below 40% | weak | beginner | Revise concepts and practice beginner questions |
| 40% to 70% | average | intermediate | Practice intermediate questions |
| above 70% | strong | advanced | Move to advanced questions |

Additional rules:
- Minimum 5 attempts in a topic before a status is considered reliable. Before that, status is `unknown` and the difficulty stays at the current level.
- Avoid repeating a question the user already answered correctly within the last 30 days.
- Within a quiz, if a user answers 3 correct in a row, move up one difficulty. If they answer 3 wrong in a row, move down one difficulty.
- Every threshold above must live in a config constant (not hardcoded in several places).

### ML layer (add AFTER rule-based logic works)
- Use scikit-learn to train a simple classifier (e.g. Logistic Regression or Random Forest) that predicts whether a student will answer the next question correctly or which topic is likely to be weak.
- Features: topic accuracy, recent accuracy trend, average time taken, difficulty, number of attempts.
- Training data: synthetic data generated by a seed script (realistic distributions) plus real attempts when available.
- Save the trained model with joblib in `backend/app/ml/` and load it at startup.
- The ML output should enhance, not replace, the rule-based logic. If the model is unavailable, fall back to the rules.

---

## 7. Module Specifications

### 7.1 Authentication
- Signup (name, email, password), login, logout, "get current user".
- Passwords hashed with bcrypt. JWT access token with expiry.
- Protected routes on both backend (dependency) and frontend (redirect to login).

### 7.2 AI Skill Assessment
- Runs once after first signup (can be retaken later).
- 15 to 20 mixed questions across topics and difficulties.
- At the end, compute initial `topic_scores` and set the starting difficulty per topic.
- Mark `has_completed_assessment = true` and redirect to the dashboard.

### 7.3 Adaptive Quiz Engine
- User selects a topic (or "Smart Quiz" that targets weak topics).
- Backend serves one question at a time at the user's current difficulty for that topic.
- On answer: save attempt, update `topic_scores`, return correctness, explanation, and the next question's difficulty.
- Quiz summary screen at the end of a session (score, accuracy, difficulty changes).

### 7.4 Weak Topic Detection
- Based on `topic_scores.status`. Returns ordered list of weak topics (lowest accuracy first).
- Shown on the dashboard and used as input for the roadmap.

### 7.5 Personalized Roadmap
- Generated from current `topic_scores`: weak topics first, then average, then strong.
- Each item has an action (see `roadmap_items.action`) and priority.
- Regenerate automatically after each completed quiz session, or on button click.
- Display as an ordered checklist the student can tick off.
- Show the "Personalized learning path generated!" banner after generation.

### 7.6 AI Doubt Solver
- Chat-style UI. Student types a question (optionally selects a topic).
- Backend calls the LLM API with a system prompt: "You are a patient DSA tutor. Explain step by step with a simple example and keep answers concise."
- Save Q&A in `doubts` and show history.
- Rate limit: 10 requests per user per hour. Max input length: 1000 characters.
- Handle LLM errors gracefully (friendly message, no crashes).

### 7.7 Smart Recommendations
- For each weak or average topic, recommend resources (notes, videos, quizzes) from the `resources` table matching the student's difficulty level.
- Seed at least 3 resources per topic (use real, free, publicly available links).

### 7.8 Performance Analytics
- Charts: accuracy per topic (bar), accuracy over time (line), questions attempted per day, strong vs weak topic distribution.
- Summary stats: total questions attempted, overall accuracy, current streak, most improved topic.
- Use a charting library such as Recharts.

### 7.9 Guided Learning Path (KEY DIFFERENTIATOR)

The student must never wonder "what should I study next?".

- **Path map page (`/learn`):** a visual, ordered roadmap of all topics (like a skill tree or vertical journey). Each topic node shows status: locked, unlocked, in progress, completed, mastered, with completion percent and estimated time.
- **Prerequisites and unlocking:**
  - A topic is `locked` until all its prerequisite topics are `completed`.
  - A topic is `completed` when all its lessons are done AND its checkpoint quiz is passed (accuracy of 60% or more).
  - A topic is `mastered` when accuracy is above 80% over its last 10 attempts.
  - Locked topics show *why* they are locked ("Complete Arrays first") with a link to the missing prerequisite.
  - Allow an optional "Skip ahead" via a placement test: if the student passes a topic's test with 80% or more, mark it completed and unlock the next topics. This avoids boring strong students.
- **Topic page:** lists the topic's lessons in order with checkmarks, a progress bar, and a prominent "Continue where you left off" button.
- **Lesson page:** renders `content_markdown` (headings, code blocks with syntax highlighting, diagrams/images), then a "Mark as complete and continue" button that goes to the next lesson automatically. Show a small "Lesson 3 of 8" indicator and Previous/Next navigation.
- **Lesson flow inside each topic:** Intro, Core concepts, Operations and code, Common mistakes, Practice questions (adaptive quiz), Checkpoint quiz.
- **"Next up" card** on the dashboard always points to the exact next lesson or quiz.
- **Adaptive integration:** if the checkpoint quiz shows weak performance (below 40%), the roadmap inserts a "Revise" step (re-read specific lessons) before unlocking the next topic. This is where the guided path and the adaptive engine work together.
- **Initial placement:** after the skill assessment, the path is pre-filled. Topics the student already knows are marked completed, and the student starts at the first topic they are weak in.
- **Content authoring:** lessons are stored in the database (seeded from Markdown files in `backend/seed/lessons/`). Adding a lesson must not require code changes. A suggested content style: plain language, one concept at a time, real-world analogy first, then code, then a mini quiz.

### 7.10 Progress and Motivation (Analytics for Staying Motivated)

Analytics must make the student feel progress. Show positive, encouraging data, not just raw scores.

- **Path completion:** overall "% of DSA completed", topics completed vs total, estimated time remaining.
- **Streaks:** current and longest daily streak (a day counts if the student completes a lesson or quiz). Show a flame icon and a "Don't break your streak!" nudge.
- **XP and levels:** XP for completing lessons, quizzes and checkpoints (values from `xp_reward`). Level formula in `gamification.py` (e.g. level = floor(sqrt(total_xp / 100)) + 1). Show an XP progress bar to the next level.
- **Badges / achievements:** e.g. First Lesson, 7-Day Streak, 30-Day Streak, Topic Mastered, 100 Questions Solved, Comeback (improved a weak topic to strong). Show earned and locked badges, plus a toast/celebration when a badge is earned.
- **Activity heatmap:** GitHub-style calendar of daily activity from `daily_activity`.
- **Improvement view:** "Before vs now" per topic (e.g. Linked Lists: 35% to 72%, up 37 points). Highlight the "most improved topic" of the week.
- **Weekly summary card:** lessons completed, time spent, questions attempted, accuracy change vs last week.
- **Milestone celebrations:** when a topic is completed or mastered, show a congratulation screen with what was learned and the next topic unlocked.
- **Encouraging copy:** use positive framing ("You've completed 4 of 10 topics, keep going!") and never shame low scores.

### 7.11 Student Dashboard (home page)
- Greeting, overall accuracy, total attempts, streak.
- Topic-wise accuracy bars color-coded: **green (strong)**, **orange (average)**, **red (weak)**.
- AI-generated learning recommendation card (the standout feature example in section 2).
- **"Continue learning" card** with the exact next lesson (from the guided path), plus path completion percent.
- Streak flame, XP and level bar, and latest badge earned.
- Quick links: Learning path, Take a quiz, Ask a doubt, View roadmap.

---

## 8. API Endpoints (REST, prefix `/api`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /auth/signup | Create account |
| POST | /auth/login | Returns JWT |
| GET | /auth/me | Current user |
| GET | /topics | List topics |
| GET | /assessment/questions | Questions for initial assessment |
| POST | /assessment/submit | Submit assessment, compute initial scores |
| GET | /quiz/next?topic_id= | Next adaptive question |
| POST | /quiz/attempt | Save answer, update scores, return result and next difficulty |
| GET | /quiz/summary/{session_id} | Session summary |
| GET | /dashboard | Dashboard data (stats, topic scores, recommendation) |
| GET | /weak-topics | Ordered weak topics |
| POST | /roadmap/generate | Generate new roadmap |
| GET | /roadmap | Active roadmap |
| PATCH | /roadmap/items/{id} | Mark item complete |
| POST | /doubts | Ask a doubt (calls LLM) |
| GET | /doubts | Doubt history |
| GET | /recommendations | Resources for weak/average topics |
| GET | /analytics | Data for charts |
| GET | /learn/path | Full learning path with per-topic status for the user |
| GET | /learn/topics/{slug} | Topic detail with ordered lessons and progress |
| GET | /learn/lessons/{slug} | Lesson content and prev/next links |
| POST | /learn/lessons/{id}/complete | Mark lesson complete, award XP, update streak, unlock next topic if applicable |
| GET | /learn/next | The next recommended lesson or quiz for the user |
| POST | /learn/topics/{id}/placement-test | Submit skip-ahead test |
| GET | /progress/summary | Path completion, XP, level, streak |
| GET | /progress/heatmap | Daily activity for the calendar heatmap |
| GET | /progress/achievements | Earned and locked badges |
| GET | /progress/weekly | Weekly summary and improvement |
| POST | /admin/questions | (Admin) add question |

All responses are JSON with consistent error format: `{ "detail": "message" }`. Use Pydantic schemas for request and response validation. Auto docs available at `/docs`.

---

## 9. Frontend Pages and UI Guidelines

**Pages:** Landing, Signup, Login, Assessment, Dashboard, Learning Path Map, Topic, Lesson, Achievements, Quiz, Quiz Summary, Roadmap, Doubt Solver, Recommendations, Analytics.

**UI guidelines:**
- Clean, modern, educational feel. Light theme by default, optional dark mode.
- Fully responsive (mobile first). Many students will open it on phones.
- Consistent color semantics: green = strong, orange = average, red = weak.
- Show loading states and error states for every API call.
- Reusable components: `Card`, `ProgressBar`, `TopicAccuracyBar`, `RecommendationCard`, `QuizQuestion`, `ChatBubble`, `StatCard`.
- Keep a single API client in `frontend/lib/api.ts`. No scattered `fetch` calls.
- The learning path map should feel like a journey: clear start, visible next step, locked topics greyed with a lock icon, completed topics with checkmarks.
- Lesson pages: comfortable reading width, syntax-highlighted code blocks, sticky "Mark complete and continue" button on mobile.
- Celebrate wins: confetti or toast on lesson completion, badge earned, topic completed.
- Accessible: semantic HTML, labels on inputs, sufficient contrast.

---

## 10. Seed Data Requirements

Create scripts in `backend/seed/`:
1. **Subjects and topics:** DSA with the 10 topics listed in section 1.
2. **Lessons (guided curriculum):** for each topic, 5 to 8 lessons following the flow in section 7.9, written as Markdown files in `backend/seed/lessons/<topic-slug>/NN-lesson-name.md`, with front matter (title, type, estimated_minutes, xp_reward). At minimum fully write the first 3 topics (Arrays, Linked Lists, Stacks) so the demo is complete; the rest can be shorter but must still follow the structure.
3. **Topic prerequisites** and **achievement definitions**.
4. **Question bank:** at least 15 questions per topic (5 beginner, 5 intermediate, 5 advanced), multiple choice with explanations. Generate with an LLM, then review for correctness.
5. **Resources:** at least 3 per topic.
6. **Demo user:** `demo@learniq.com` with pre-generated attempts showing a mix of weak, average and strong topics (so the dashboard looks meaningful in demos), with several completed lessons, a 12-day streak, some XP, badges and an activity heatmap with varied history.
7. **Synthetic training data** for the ML model.

---

## 11. Environment Variables

**backend/.env.example**
```
DATABASE_URL=mysql+pymysql://user:password@host:3306/learniq
JWT_SECRET=change-me
JWT_EXPIRE_MINUTES=1440
LLM_PROVIDER=gemini
LLM_API_KEY=your-key-here
LLM_MODEL=model-name
FRONTEND_ORIGIN=http://localhost:3000
```

**frontend/.env.local.example**
```
NEXT_PUBLIC_API_URL=http://localhost:8000/api
```

Never commit real `.env` files. Never put the LLM API key in the frontend.

---

## 12. Coding Rules for the AI Assistant

1. Use TypeScript on the frontend and type hints on the backend.
2. Keep functions small and single-purpose. Add comments explaining the adaptive logic and any non-obvious decisions.
3. No hardcoded secrets, URLs or thresholds. Use env vars and config constants.
4. Validate all input (Pydantic on the backend, basic checks on the frontend).
5. Handle errors explicitly. No silent failures.
6. Use database migrations (Alembic) for every schema change.
7. Configure CORS to allow only `FRONTEND_ORIGIN`.
8. Never put business logic in route handlers. Put it in `services/`.
9. Do not add new libraries or change the tech stack without asking.
10. Do not delete or rewrite working code outside the scope of the current task.
11. After each task, tell me: files changed, how to run/test it, and anything left incomplete.
12. Write at least basic tests for the adaptive engine (`pytest`), covering each threshold boundary.

---

## 13. Build Phases (Follow in Order)

1. **Setup:** repo structure, FastAPI and Next.js skeletons, MySQL connection, env config.
2. **Auth:** signup, login, JWT, protected routes.
3. **Data layer:** models, migrations, seed scripts (topics, prerequisites, lessons, questions, resources, achievements).
4. **Guided learning path:** path map, topic page, lesson page, mark-complete, prerequisite unlocking, "next up" logic.
5. **Quiz engine:** serve questions, record attempts, update `topic_scores`, checkpoint quizzes.
6. **Adaptive logic:** thresholds, difficulty selection, status calculation, tests.
7. **Skill assessment and placement:** initial assessment fills the path; skip-ahead tests.
8. **Weak topic detection and roadmap generation** (integrated with the path).
9. **Progress and motivation:** XP, levels, streaks, badges, heatmap, weekly summary, celebrations.
10. **Dashboard and analytics.**
11. **AI doubt solver** with rate limiting (can be opened from any lesson with the topic pre-selected).
12. **Smart recommendations.**
13. **ML layer** (scikit-learn) on top of the rules.
14. **Polish and deploy:** responsive fixes, loading and error states, README, deploy to Vercel, Render/Railway and managed MySQL.

Complete and test each phase before starting the next.

---

## 14. Definition of Done

- A new user can sign up, take the assessment, attempt adaptive quizzes, see weak topics, get a roadmap, ask doubts, view recommendations and see analytics.
- A student can follow the learning path from the first topic to the last in order, lesson by lesson, with locked topics unlocking as prerequisites are completed, and always see exactly what to do next.
- The student can see streak, XP, level, badges, activity heatmap and before/after improvement per topic.
- The Linked Lists 35% / Arrays 85% / Stacks 55% example produces the exact recommendations from section 2.
- The app is live on a public URL and works on mobile.
- No secrets in the repo. README includes setup steps, architecture diagram, screenshots and the live link.

---

## 15. Out of Scope (Do Not Build)

- Payments or subscriptions
- Video hosting or upload (link to external videos only)
- Real-time multiplayer or live classes
- Native mobile apps
- Social features (comments, followers, public leaderboards)
