# Ryokai Web — Project Overview, Architecture & Roadmap

## 1. Executive Summary & Vision

**Ryokai** is an AI-powered esports decision-intelligence and coaching platform built for competitive gaming ecosystems (focusing initially on **League of Legends** and Riot Games titles).

Traditional esports stat trackers (OP.GG, Blitz, Mobalytics) are primarily **outcome-based**—highlighting end-game KDA, damage charts, CS/min, and item builds. Ryokai takes a different approach: **decision-based telemetry**. By evaluating moment-to-moment match timelines, objective rotations, combat engagements, and counterfactuals ("what-if" branching), Ryokai reveals:
- *Why* a team fight was won or lost.
- *Where* critical decision errors occurred (e.g., overextending without vision, bad wave resets, coinflip Baron calls).
- *Actionable, tailored coaching directives* designed to cultivate long-term player game sense and discipline.

---

## 2. Current Status & Work Completed

The project currently has a working end-to-end prototype encompassing core analytical pipelines, mock data simulation, background SSE streaming, and a multi-page web UI.

### Summary of Built Components

```
ryokai-web/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI application entry & route mounts
│   │   ├── config.py            # Environment configuration (Pydantic Settings)
│   │   ├── constants.py         # App-wide constants
│   │   ├── db.py                # Database engine & session setup (SQLAlchemy)
│   │   ├── models.py            # SQLite schema (User, Match, Decision, Job, MindCard)
│   │   ├── schemas.py           # Pydantic schemas for serialization
│   │   ├── routers/
│   │   │   ├── auth.py          # Session cookie auth & dev login
│   │   │   ├── stats.py         # Player profile and overview metrics
│   │   │   ├── analysis.py      # Trigger analysis jobs & SSE streaming
│   │   │   ├── card.py          # Dynamic Mind Card SVG generator
│   │   │   ├── events.py        # Telemetry and event logging
│   │   │   ├── ads.py           # Ad placement and impression tracking
│   │   │   └── admin.py         # Platform traction and business analytics
│   │   └── services/
│   │       ├── riot_base.py     # Base abstract client for Riot data
│   │       ├── mock_riot.py     # Deterministic mock match & timeline generator
│   │       ├── riot_live.py     # Live Riot API client stub
│   │       ├── ingest.py        # Ingestion pipeline for player matches
│   │       ├── jobs.py          # Asynchronous job manager
│   │       ├── analysis_tier1.py# Rapid match analysis & scoring
│   │       └── intel/           # Modular decision intelligence suite
│   │           ├── decisions.py     # Moment-to-moment decision extraction
│   │           ├── counterfactual.py# "What-if" alternative outcome simulator
│   │           ├── scoring.py       # Decision-quality index & formula engine
│   │           ├── patterns.py      # Recurring playstyle & tilt habit detection
│   │           ├── profile.py       # Behavioral archetype profiler
│   │           ├── coach.py         # Tailored tactical drills & takeaways
│   │           ├── training.py      # Structured practice regimens
│   │           └── language.py      # Natural language match report generation
│   └── tests/
│       ├── test_admin.py        # Admin endpoint tests
│       ├── test_analysis.py     # Analysis pipeline validation
│       ├── test_auth.py         # Authentication tests
│       └── test_intel.py        # Intelligence modules test suite
├── frontend/
│   ├── index.html               # Landing & dev-login portal
│   ├── dashboard.html           # Match list, player stats, and profile cards
│   ├── match.html               # Match analysis, timeline inspection & drills
│   ├── admin.html               # Traction, engagement, and ad analytics
│   ├── foundations.html         # Documentation and system foundations
│   ├── css/                     # Styling system
│   └── js/                      # Frontend API clients and UI handlers
└── content/
    └── foundations/             # Markdown docs for platform principles & vision
```

---

## 3. Architecture & How We Will Build It

### High-Level Architecture Flow

```mermaid
flowchart TD
    subgraph Data Layer
        A1[Riot Games API\nLive Match & Timeline] -->|HTTP/REST| B[Data Ingestion Service]
        A2[Mock Riot Generator\nDeterministic Fixtures] -->|Fallback| B
    end

    subgraph Analytical Core
        B --> C[Match Event Parsing]
        C --> D1[Decision Extraction\nObjective Fights, Trades, Resets]
        C --> D2[Counterfactual Simulation\nWhat-If Branching]
        C --> D3[Pattern & Tilt Detection]
        D1 & D2 & D3 --> E[Decision Scoring Engine]
        E --> F[AI Coaching & Language Synthesis\nLLM / Rules Engine]
    end

    subgraph API & Distribution
        F --> G[(Database: SQLite / PostgreSQL)]
        G --> H[FastAPI Asynchronous Gateway]
        H -->|REST & SSE Events| I[Frontend Client App]
        H -->|Dynamic SVG Stream| J[Social Mind Card]
    end
```

### Detailed Building Strategy

1. **Dual Ingestion (Live + Mock)**:
   - Development and CI run deterministically using `mock_riot.py`.
   - Production connects through `riot_live.py` utilizing the official Riot API with rate-limit backoff.

2. **Analysis Pipeline (Job-Based SSE)**:
   - Heavy timeline parsing executes as background asynchronous tasks.
   - Progress is streamed live to the client using **Server-Sent Events (SSE)**, providing instant feedback as analysis stages complete.

3. **Multi-Stage Intelligence Engine**:
   - **Stage 1 (Feature Extraction)**: Parses raw timeline frames (kills, deaths, warding, dragon/baron posture, position deltas).
   - **Stage 2 (Counterfactual Evaluation)**: Evaluates alternative paths and calculates lost gold/objective equity.
   - **Stage 3 (Synthesis & Coaching)**: Synthesizes findings into human-readable narratives, key takeaways, and practice drills.

---

## 4. Technology Stack & Tools

| Component | Technology | Rationale |
| :--- | :--- | :--- |
| **Backend Web Framework** | **FastAPI (Python 3.10+)** | High throughput, native async support, automated OpenAPI docs, and clean SSE streaming. |
| **ASGI Server** | **Uvicorn** | Lightweight and performant production-grade server. |
| **ORM & Database** | **SQLAlchemy 2.0** + **SQLite** *(Dev)* / **PostgreSQL** *(Prod)* | Robust schema definitions, relational integrity for complex match graphs. |
| **Data Validation** | **Pydantic v2** & **pydantic-settings** | Strict type safety and environment variable parsing. |
| **AI / Narrative Generation**| **Gemini Flash / Pro API** | Cost-effective, high-speed context processing for timeline narratives and personalized coaching advice. |
| **External Game API** | **Riot Games Developer API** | Match-v5 and Timeline-v5 for real match telemetry. |
| **Frontend** | **HTML5, Modern CSS, Vanilla JS (ES Modules)** | Fast, zero-overhead bundle size, easily maintainable and reactive. |
| **Visual Assets** | **SVG / Canvas** | Clean vector rendering for the dynamic "Mind Card" and interactive timeline visualizations. |
| **Testing** | **pytest, pytest-asyncio, HTTPX** | Reliable test coverage for endpoints and intelligence services. |

---

## 5. Development Roadmap

### Phase 1: Live Riot API Integration & Pipeline Hardening
- Complete `backend/app/services/riot_live.py`.
- Implement endpoints for:
  - Account-v1 (Riot ID lookups: `gameName#tagLine` to `puuid`).
  - Summoner-v4 (Rank, Tier, Summoner Level).
  - Match-v5 (Match History & Timelines).
- Add robust rate-limiting controls (20 requests/sec, 100 requests/2 min standard Riot limits).

### Phase 2: LLM Coaching & Counterfactual Enhancement
- Integrate Gemini LLM into `coach.py` and `language.py` to produce context-aware coaching summaries.
- Enhance counterfactual formulas:
  - Factor in vision scores, bounty states, and dragon soul conditions.
  - Expand behavioral profiling (e.g., tilt detection following deaths on repeated lane ganks).

### Phase 3: UI/UX & Interactive Timeline Scrubber
- Upgrade `match.html` with an interactive timeline scrubber and minimap radar replay.
- Implement polished dark mode aesthetics, micro-animations, and visual decision cards (Mistake, Missed Opportunity, Good Play).
- Dynamic SVG "Mind Card" export for social sharing (Discord, Reddit, X).

### Phase 4: Production Deployment & Monetization
- Transition authentication to official **Riot Sign-On (RSO)** OAuth2.
- Switch database from SQLite to managed PostgreSQL with Alembic migrations.
- Set up Docker containerization and automated CI/CD deployment.

---

## 6. Prerequisites & Configuration Requirements

To run and build on Ryokai Web, the following requirements are needed:

1. **System & Runtime**:
   - Python 3.10 or higher.
   - Node.js (optional, only if bundling or UI build tools are introduced).
2. **Environment Configuration (`.env`)**:
   ```ini
   SECRET_KEY=your_generated_secret_key
   ENVIRONMENT=development
   RIOT_MODE=mock  # Set to 'live' when using real Riot credentials
   RIOT_API_KEY=RGAPI-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
   GEMINI_API_KEY=your_gemini_api_key_here
   DATABASE_URL=sqlite:///./ryokai.db
   ```
3. **API Keys**:
   - [Riot Developer Portal API Key](https://developer.riotgames.com/) for live data.
   - Google AI Studio (Gemini) API Key for automated coaching narratives.
