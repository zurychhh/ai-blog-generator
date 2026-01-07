# AI Blog Generator - Dokumentacja Projektowa

> **Wersja:** 1.0
> **Data:** Styczeń 2025
> **Autor:** Development Team

---

## Spis treści

1. [Kontekst biznesowy](#1-kontekst-biznesowy)
2. [Opis funkcjonalny](#2-opis-funkcjonalny)
3. [Architektura techniczna](#3-architektura-techniczna)
4. [Model danych](#4-model-danych)
5. [API Reference](#5-api-reference)
6. [Kluczowe algorytmy](#6-kluczowe-algorytmy)
7. [Deployment i infrastruktura](#7-deployment-i-infrastruktura)
8. [Rozwój projektu](#8-rozwój-projektu)

---

## 1. Kontekst biznesowy

### 1.1 Problem

Firmy i twórcy treści potrzebują regularnie publikować wysokiej jakości artykuły blogowe dla SEO i content marketingu. Proces ten jest:

- **Czasochłonny** - napisanie artykułu zajmuje 2-4 godziny
- **Kosztowny** - copywriterzy pobierają 200-500 PLN za artykuł
- **Nieregularny** - trudno utrzymać stały harmonogram publikacji
- **Niespójny** - jakość SEO zależy od wiedzy autora

### 1.2 Rozwiązanie

**AI Blog Generator** to platforma SaaS automatyzująca generowanie i publikację artykułów blogowych z wykorzystaniem AI (Claude/OpenAI).

```
┌─────────────────────────────────────────────────────────────────┐
│                         PROBLEM                                  │
│  "Potrzebuję 4 artykułów miesięcznie, ale nie mam czasu/budżetu" │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                       ROZWIĄZANIE                                │
│  Skonfiguruj raz → System generuje automatycznie → SEO sprawdza │
│  jakość → Publikuje lub zapisuje do review                       │
└─────────────────────────────────────────────────────────────────┘
```

### 1.3 Unique Value Propositions (RTB)

| RTB | Nazwa | Opis |
|-----|-------|------|
| **RTB #1** | Autoscheduler | System działa autonomicznie 24/7 bez interwencji człowieka. GitHub Actions uruchamia pipeline co godzinę. |
| **RTB #2** | SEO Quality Gate | Algorytm scoringu (0-100 pkt) decyduje czy post nadaje się do publikacji. Niskiej jakości treści trafiają do drafts. |

### 1.4 Model biznesowy

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   FREE TIER     │     │   STARTER       │     │   ENTERPRISE    │
│                 │     │                 │     │                 │
│ • 10 postów/msc │     │ • 100 postów/ms │     │ • Unlimited     │
│ • 1 schedule    │     │ • 5 schedules   │     │ • API access    │
│ • Claude only   │     │ • Claude+OpenAI │     │ • Custom models │
│                 │     │                 │     │ • Webhooks      │
│     $0/msc      │     │    $49/msc      │     │   $199/msc      │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

### 1.5 Grupa docelowa

| Segment | Opis | Use Case |
|---------|------|----------|
| **Agencje SEO** | Zarządzają blogami wielu klientów | Multi-tenant, bulk generation |
| **SaaS Founders** | Potrzebują content marketingu | Regularny blog firmowy |
| **Niche Sites** | Budują authority sites | Duża ilość contentu |
| **E-commerce** | Opisy produktów, poradniki | Category pages, buying guides |

---

## 2. Opis funkcjonalny

### 2.1 Główne funkcjonalności

```
┌────────────────────────────────────────────────────────────────────┐
│                        AI BLOG GENERATOR                            │
├────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌────────────┐ │
│  │   TENANT    │  │  SCHEDULE   │  │    POST     │  │   USAGE    │ │
│  │  Management │  │  Management │  │  Management │  │  Tracking  │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └────────────┘ │
│                                                                     │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌────────────┐ │
│  │     AI      │  │     SEO     │  │    AUTO     │  │  WEBHOOK   │ │
│  │ Generation  │  │   Scoring   │  │   Publish   │  │ Integration│ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └────────────┘ │
│                                                                     │
└────────────────────────────────────────────────────────────────────┘
```

### 2.2 User Stories

#### Jako Administrator Systemu:
- Mogę utworzyć nowego tenanta (klienta) z własnymi limitami
- Mogę monitorować zużycie tokenów i kosztów per tenant
- Mogę aktywować/dezaktywować tenantów

#### Jako Użytkownik (Tenant):
- Mogę skonfigurować harmonogram publikacji (dzienny/tygodniowy/miesięczny)
- Mogę zdefiniować tematy i słowa kluczowe dla mojego bloga
- Mogę ustawić minimalny próg SEO score dla auto-publikacji
- Mogę przeglądać wygenerowane posty i edytować je przed publikacją
- Mogę integrować system z moim CMS przez webhook

#### Jako System (Autoscheduler):
- Automatycznie sprawdzam harmonogramy co godzinę
- Generuję posty dla harmonogramów, które są "due"
- Oceniam jakość SEO każdego posta
- Publikuję lub zapisuję jako draft w zależności od score
- Loguję zużycie tokenów i koszty

### 2.3 Flow użytkownika

```
┌──────────────────────────────────────────────────────────────────────────┐
│                           ONBOARDING FLOW                                 │
└──────────────────────────────────────────────────────────────────────────┘

  ┌─────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
  │ Create  │────▶│  Configure  │────▶│   Create    │────▶│    Wait     │
  │ Tenant  │     │  AI Keys    │     │  Schedule   │     │  for Cron   │
  └─────────┘     └─────────────┘     └─────────────┘     └─────────────┘
       │                                     │                    │
       │                                     │                    │
       ▼                                     ▼                    ▼
  "Mój Blog"              Topics: ["AI", "Cloud"]        System generates
  ai_provider: claude     Keywords: ["tutorial"]         posts automatically
  monthly_limit: 100      interval: weekly               every hour check


┌──────────────────────────────────────────────────────────────────────────┐
│                         AUTO-PUBLISH FLOW                                 │
└──────────────────────────────────────────────────────────────────────────┘

  GitHub Actions (hourly)
         │
         ▼
  ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
  │  Trigger    │────▶│   Find Due  │────▶│  For Each   │
  │  /trigger-  │     │  Schedules  │     │  Schedule:  │
  │    due      │     │             │     │  Run Pipeline│
  └─────────────┘     └─────────────┘     └─────────────┘
                                                │
                      ┌─────────────────────────┘
                      ▼
         ┌────────────────────────┐
         │   5-PHASE PIPELINE    │
         ├────────────────────────┤
         │ 1. Discovery (topic)  │
         │ 2. Research (context) │
         │ 3. Generation (AI)    │
         │ 4. Validation (SEO)   │
         │ 5. Publish/Draft      │
         └────────────────────────┘
                      │
         ┌────────────┴────────────┐
         ▼                         ▼
  ┌─────────────┐          ┌─────────────┐
  │  SEO ≥ 30   │          │  SEO < 30   │
  │  PUBLISHED  │          │    DRAFT    │
  └─────────────┘          └─────────────┘
```

### 2.4 Konfiguracja harmonogramu

| Parametr | Typ | Domyślnie | Opis |
|----------|-----|-----------|------|
| `interval` | enum | `weekly` | `daily`, `weekly`, `biweekly`, `monthly`, `custom` |
| `custom_cron` | string | null | Wyrażenie cron (np. `0 10 * * 1,3,5`) |
| `publish_hour` | int | 10 | Godzina publikacji (0-23) |
| `timezone` | string | `UTC` | Strefa czasowa (IANA) |
| `topics` | array | [] | Lista tematów do rotacji |
| `target_keywords` | array | [] | Słowa kluczowe SEO |
| `exclude_keywords` | array | [] | Słowa do unikania |
| `post_length` | enum | `long` | `short` (500w), `medium` (1000w), `long` (1500w) |
| `language` | string | `en` | Język artykułu (ISO code) |
| `tone` | string | `professional` | Styl pisania |
| `auto_publish` | bool | true | Czy auto-publikować przy dobrym SEO |
| `min_seo_score` | int | 30 | Próg SEO dla auto-publish |

---

## 3. Architektura techniczna

### 3.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              EXTERNAL                                    │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐ │
│  │   GitHub    │  │  Anthropic  │  │   OpenAI    │  │  Client CMS     │ │
│  │   Actions   │  │   Claude    │  │    GPT-4    │  │  (via Webhook)  │ │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └────────▲────────┘ │
└─────────┼────────────────┼────────────────┼───────────────────┼─────────┘
          │                │                │                   │
          │ cron trigger   │ AI generation  │ AI generation     │ webhook
          │                │                │                   │
┌─────────▼────────────────▼────────────────▼───────────────────┼─────────┐
│                         API LAYER (FastAPI)                             │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │  /health  │  /api/v1/tenants  │  /api/v1/schedules  │  /api/v1/posts │
│  └─────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                        SERVICE LAYER                                     │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐ │
│  │  SEOService │  │PostGenerator│  │ AutoPublish │  │   AI Clients    │ │
│  │             │  │             │  │   Pipeline  │  │ (Claude/OpenAI) │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                         DATA LAYER                                       │
│  ┌─────────────────────────────────────────────────────────────────┐   │
│  │                    PostgreSQL (AsyncPG)                          │   │
│  │  ┌─────────┐  ┌──────────┐  ┌────────┐  ┌───────────┐           │   │
│  │  │ tenants │  │ schedules│  │ posts  │  │usage_logs │           │   │
│  │  └─────────┘  └──────────┘  └────────┘  └───────────┘           │   │
│  └─────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────┘
```

### 3.2 Tech Stack

| Warstwa | Technologia | Wersja | Uzasadnienie |
|---------|-------------|--------|--------------|
| **Framework** | FastAPI | ≥0.109 | Async, auto-docs, type hints |
| **ORM** | SQLAlchemy 2.0 | ≥2.0.25 | Async support, mature ecosystem |
| **Database** | PostgreSQL | 15+ | JSONB, arrays, reliability |
| **AI - Primary** | Anthropic Claude | claude-sonnet-4-20250514 | Best quality/cost ratio |
| **AI - Secondary** | OpenAI GPT-4 | gpt-4o | Alternative, wider availability |
| **Migrations** | Alembic | ≥1.13 | SQLAlchemy native |
| **Validation** | Pydantic v2 | ≥2.5 | Fast, type-safe |
| **Scheduler** | GitHub Actions | - | Free, reliable, no infra |
| **Container** | Docker | - | Portability |

### 3.3 Struktura katalogów

```
backend/
├── app/
│   ├── __init__.py
│   ├── config.py              # Pydantic Settings (env vars)
│   ├── database.py            # SQLAlchemy async engine
│   ├── main.py                # FastAPI app factory
│   │
│   ├── ai/                    # AI Provider Abstraction
│   │   ├── __init__.py
│   │   ├── base_client.py     # Abstract base class (AIClient)
│   │   ├── claude_client.py   # Anthropic implementation
│   │   ├── openai_client.py   # OpenAI implementation
│   │   └── prompts.py         # Prompt templates
│   │
│   ├── api/                   # REST Endpoints
│   │   ├── __init__.py
│   │   ├── health.py          # /health, /health/ready
│   │   ├── tenants.py         # CRUD /api/v1/tenants
│   │   ├── schedules.py       # CRUD + /trigger-due
│   │   └── posts.py           # CRUD + /json export
│   │
│   ├── models/                # SQLAlchemy Models
│   │   ├── __init__.py
│   │   ├── tenant.py          # Multi-tenant root entity
│   │   ├── schedule.py        # Content calendar
│   │   ├── post.py            # Generated content
│   │   └── usage.py           # Token/cost tracking
│   │
│   ├── schemas/               # Pydantic Schemas
│   │   ├── __init__.py
│   │   ├── tenant.py
│   │   ├── schedule.py
│   │   └── post.py
│   │
│   ├── services/              # Business Logic
│   │   ├── __init__.py
│   │   ├── seo_service.py     # SEO scoring algorithm (RTB #2)
│   │   └── post_generator.py  # Content generation orchestrator
│   │
│   └── tasks/                 # Background Tasks
│       ├── __init__.py
│       └── auto_publish.py    # 5-phase pipeline (RTB #1)
│
├── alembic/                   # Database Migrations
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 2025_01_01_0001_initial_schema.py
│
├── tests/                     # Test Suite
│   ├── conftest.py            # Fixtures
│   ├── test_seo_service.py    # SEO algorithm tests
│   ├── test_api.py            # API endpoint tests
│   └── test_auto_publish.py   # Pipeline tests
│
├── alembic.ini
├── Dockerfile
├── pytest.ini
└── requirements.txt
```

### 3.4 Wzorce projektowe

| Wzorzec | Gdzie używany | Cel |
|---------|---------------|-----|
| **Abstract Factory** | `ai/base_client.py` | Wymienność providerów AI |
| **Repository Pattern** | `api/*.py` | Abstrakcja dostępu do danych |
| **Pipeline** | `tasks/auto_publish.py` | 5-fazowy workflow |
| **Strategy** | `services/seo_service.py` | Różne algorytmy scoringu |
| **Dependency Injection** | FastAPI `Depends()` | Testability, loose coupling |

---

## 4. Model danych

### 4.1 Entity Relationship Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                              TENANTS                                     │
│  Multi-tenant root entity - represents a customer/organization          │
├─────────────────────────────────────────────────────────────────────────┤
│  id              UUID (PK)                                               │
│  name            VARCHAR(255)     "Acme Corp Blog"                       │
│  slug            VARCHAR(100)     "acme-corp" (unique)                   │
│  email           VARCHAR(255)                                            │
│  ai_provider     VARCHAR(50)      "claude" | "openai"                    │
│  ai_api_key_enc  TEXT             Encrypted API key (optional)           │
│  ai_model        VARCHAR(100)     Model override                         │
│  monthly_token_limit  INT         Token quota                            │
│  monthly_post_limit   INT         Post quota                             │
│  tokens_used_this_month INT       Current usage                          │
│  posts_generated_this_month INT   Current usage                          │
│  default_language VARCHAR(10)     "en", "pl"                             │
│  default_tone    VARCHAR(50)      "professional"                         │
│  is_active       BOOLEAN                                                 │
│  webhook_url     TEXT             For CMS integration                    │
│  webhook_secret  VARCHAR(255)                                            │
│  created_at      TIMESTAMP                                               │
│  updated_at      TIMESTAMP                                               │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 │ 1:N
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                             SCHEDULES                                    │
│  Content calendar - defines when and what to generate                   │
├─────────────────────────────────────────────────────────────────────────┤
│  id              UUID (PK)                                               │
│  tenant_id       UUID (FK → tenants.id)                                  │
│  name            VARCHAR(255)     "Weekly Tech Blog"                     │
│  description     TEXT                                                    │
│  interval        VARCHAR(50)      "daily" | "weekly" | "monthly"         │
│  publish_hour    INT              0-23                                   │
│  timezone        VARCHAR(50)      "Europe/Warsaw"                        │
│  custom_cron     VARCHAR(100)     "0 10 * * 1,3,5"                       │
│  topics          TEXT[]           ["AI", "Cloud", "DevOps"]              │
│  target_keywords TEXT[]           ["tutorial", "guide"]                  │
│  exclude_keywords TEXT[]                                                 │
│  post_length     VARCHAR(50)      "short" | "medium" | "long"            │
│  language        VARCHAR(10)                                             │
│  tone            VARCHAR(50)                                             │
│  auto_publish    BOOLEAN          Auto-publish if SEO passes             │
│  min_seo_score   INT              Threshold (default: 30)                │
│  additional_context TEXT          Extra instructions for AI              │
│  output_config   JSONB            Custom output format                   │
│  is_active       BOOLEAN                                                 │
│  last_run_at     TIMESTAMP                                               │
│  next_run_at     TIMESTAMP        When to run next                       │
│  total_posts_generated INT                                               │
│  successful_posts INT                                                    │
│  failed_posts    INT                                                     │
│  created_at      TIMESTAMP                                               │
│  updated_at      TIMESTAMP                                               │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 │ 1:N
                                 ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                               POSTS                                      │
│  Generated blog content with SEO metadata                               │
├─────────────────────────────────────────────────────────────────────────┤
│  id              UUID (PK)                                               │
│  tenant_id       UUID (FK → tenants.id)                                  │
│  schedule_id     UUID (FK → schedules.id, nullable)                      │
│  title           VARCHAR(500)                                            │
│  slug            VARCHAR(500)                                            │
│  content         TEXT             HTML content                           │
│  excerpt         TEXT             Short summary                          │
│  meta_title      VARCHAR(70)      SEO title                              │
│  meta_description VARCHAR(160)    SEO description                        │
│  keywords        JSONB            ["AI", "development"]                  │
│  canonical_url   TEXT                                                    │
│  seo_score       INT              0-100 (RTB #2)                         │
│  readability_score FLOAT          Flesch-Kincaid                         │
│  keyword_density JSONB            {"AI": 2.5, "dev": 1.2}                │
│  word_count      INT                                                     │
│  status          VARCHAR(50)      "draft" | "published" | "failed"       │
│  scheduled_at    TIMESTAMP                                               │
│  published_at    TIMESTAMP                                               │
│  published_url   TEXT             Final URL after publish                │
│  source_urls     JSONB            Research sources                       │
│  tokens_used     INT                                                     │
│  ai_model        VARCHAR(100)                                            │
│  generation_cost FLOAT            USD                                    │
│  generation_prompt TEXT           For debugging                          │
│  topic_source    VARCHAR(255)     Which topic was used                   │
│  created_at      TIMESTAMP                                               │
│  updated_at      TIMESTAMP                                               │
└─────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│                            USAGE_LOGS                                    │
│  Token and cost tracking per action                                     │
├─────────────────────────────────────────────────────────────────────────┤
│  id              UUID (PK)                                               │
│  tenant_id       UUID (FK → tenants.id)                                  │
│  action_type     VARCHAR(100)     "post_generation" | "research"         │
│  input_tokens    INT                                                     │
│  output_tokens   INT                                                     │
│  total_tokens    INT                                                     │
│  estimated_cost  FLOAT            USD                                    │
│  ai_provider     VARCHAR(50)                                             │
│  ai_model        VARCHAR(100)                                            │
│  schedule_id     UUID (FK, nullable)                                     │
│  post_id         UUID (FK, nullable)                                     │
│  metadata        JSONB            Additional context                     │
│  created_at      TIMESTAMP                                               │
└─────────────────────────────────────────────────────────────────────────┘
```

### 4.2 Indeksy

```sql
-- Tenants
CREATE UNIQUE INDEX ix_tenants_slug ON tenants(slug);

-- Schedules
CREATE INDEX ix_schedules_tenant_id ON schedules(tenant_id);
CREATE INDEX ix_schedules_next_run_at ON schedules(next_run_at)
    WHERE is_active = true;

-- Posts
CREATE INDEX ix_posts_tenant_id ON posts(tenant_id);
CREATE INDEX ix_posts_schedule_id ON posts(schedule_id);
CREATE INDEX ix_posts_status ON posts(status);
CREATE INDEX ix_posts_slug ON posts(slug);
CREATE INDEX ix_posts_created_at ON posts(created_at DESC);

-- Usage Logs
CREATE INDEX ix_usage_logs_tenant_id ON usage_logs(tenant_id);
CREATE INDEX ix_usage_logs_created_at ON usage_logs(created_at DESC);
```

---

## 5. API Reference

### 5.1 Endpoints Overview

| Method | Endpoint | Opis | Auth |
|--------|----------|------|------|
| GET | `/health` | Health check | - |
| GET | `/health/ready` | Readiness check | - |
| GET | `/docs` | Swagger UI | - |
| GET | `/openapi.json` | OpenAPI schema | - |
| | | | |
| POST | `/api/v1/tenants` | Create tenant | API Key |
| GET | `/api/v1/tenants` | List tenants | API Key |
| GET | `/api/v1/tenants/{id}` | Get tenant | API Key |
| PATCH | `/api/v1/tenants/{id}` | Update tenant | API Key |
| DELETE | `/api/v1/tenants/{id}` | Delete tenant | API Key |
| | | | |
| POST | `/api/v1/schedules` | Create schedule | API Key |
| GET | `/api/v1/schedules` | List schedules | API Key |
| GET | `/api/v1/schedules/{id}` | Get schedule | API Key |
| PATCH | `/api/v1/schedules/{id}` | Update schedule | API Key |
| DELETE | `/api/v1/schedules/{id}` | Delete schedule | API Key |
| POST | `/api/v1/schedules/{id}/run` | Manual trigger | Cron Secret |
| POST | `/api/v1/schedules/trigger-due` | Trigger all due | Cron Secret |
| | | | |
| GET | `/api/v1/posts` | List posts | API Key |
| GET | `/api/v1/posts/{id}` | Get post | API Key |
| GET | `/api/v1/posts/{id}/json` | Export for CMS | API Key |
| PATCH | `/api/v1/posts/{id}` | Update post | API Key |
| DELETE | `/api/v1/posts/{id}` | Delete post | API Key |

### 5.2 Authentication

**Cron Secret (dla /trigger-due):**
```http
POST /api/v1/schedules/trigger-due
X-Cron-Secret: your-secret-here
```

**API Key (przyszła implementacja):**
```http
GET /api/v1/tenants
Authorization: Bearer your-api-key
```

### 5.3 Przykłady Request/Response

#### Create Schedule
```http
POST /api/v1/schedules
Content-Type: application/json

{
  "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Weekly AI Blog",
  "interval": "weekly",
  "publish_hour": 10,
  "timezone": "Europe/Warsaw",
  "topics": ["Artificial Intelligence", "Machine Learning"],
  "target_keywords": ["AI", "ML", "tutorial"],
  "post_length": "long",
  "language": "en",
  "tone": "professional",
  "auto_publish": true,
  "min_seo_score": 40
}
```

**Response (201 Created):**
```json
{
  "id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
  "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "Weekly AI Blog",
  "interval": "weekly",
  "next_run_at": "2025-01-13T10:00:00Z",
  "is_active": true,
  "created_at": "2025-01-07T12:00:00Z"
}
```

#### Trigger Due Schedules
```http
POST /api/v1/schedules/trigger-due
X-Cron-Secret: your-cron-secret
```

**Response (202 Accepted):**
```json
{
  "message": "Triggered 3 schedules",
  "schedule_ids": [
    "7c9e6679-7425-40de-944b-e07fc1f90ae7",
    "8d0f7780-8536-51ef-055c-f18fd2g01bf8",
    "9e1g8891-9647-62fg-166d-g29ge3h12cg9"
  ]
}
```

#### Get Post as JSON (CMS Export)
```http
GET /api/v1/posts/123e4567-e89b-12d3-a456-426614174000/json
```

**Response:**
```json
{
  "id": "123e4567-e89b-12d3-a456-426614174000",
  "title": "10 Best Practices for AI Development",
  "slug": "10-best-practices-ai-development",
  "content": "<h2>Introduction</h2><p>AI development has evolved...</p>",
  "excerpt": "Learn the essential best practices for AI development.",
  "meta_title": "AI Development Best Practices | Your Blog",
  "meta_description": "Discover 10 essential best practices for AI development.",
  "keywords": ["AI", "development", "best practices"],
  "seo_score": 78,
  "readability_score": 65.4,
  "word_count": 1523,
  "status": "published",
  "published_at": "2025-01-07T10:00:00Z"
}
```

---

## 6. Kluczowe algorytmy

### 6.1 SEO Scoring Algorithm (RTB #2)

**Lokalizacja:** `app/services/seo_service.py`

**Cel:** Obiektywna ocena jakości SEO artykułu (0-100 pkt)

```python
def calculate_seo_score(
    content: str,
    title: str,
    meta_description: str,
    keyword: str,
    readability_score: float,
    keyword_density: float
) -> int:
    """
    Calculate overall SEO score.

    This is THE QUALITY GATE that determines if a post
    gets auto-published or saved as draft.
    """
    score = 0

    # 1. Title optimization (20 points)
    #    - Length: 50-60 chars optimal
    #    - Contains primary keyword

    # 2. Meta description (15 points)
    #    - Length: 120-160 chars optimal
    #    - Contains primary keyword

    # 3. Content length (15 points)
    #    - Short: < 500 words → 5 pts
    #    - Medium: 500-1000 words → 10 pts
    #    - Long: > 1000 words → 15 pts

    # 4. Keyword usage (20 points)
    #    - Density: 1-3% optimal
    #    - Present in headings

    # 5. Readability (15 points)
    #    - Flesch-Kincaid Grade Level
    #    - Lower is better (8-12 optimal)

    # 6. Structure (15 points)
    #    - Has H2 headings
    #    - Has lists (ul/ol)
    #    - Proper paragraph length

    return min(score, 100)
```

**Scoring Breakdown:**

| Czynnik | Max pkt | Kryteria |
|---------|---------|----------|
| Title | 20 | Długość 50-60 znaków (+10), zawiera keyword (+10) |
| Meta Description | 15 | Długość 120-160 znaków (+10), zawiera keyword (+5) |
| Content Length | 15 | >1000 słów (+15), 500-1000 (+10), <500 (+5) |
| Keyword Usage | 20 | Density 1-3% (+10), w nagłówkach (+10) |
| Readability | 15 | Flesch-Kincaid 8-12 (+15), 12-15 (+10), >15 (+5) |
| Structure | 15 | H2 headings (+5), listy (+5), paragraphs (+5) |
| **TOTAL** | **100** | |

**Próg auto-publish:** domyślnie 30 pkt (konfigurowalny per schedule)

### 6.2 Auto-Publish Pipeline (RTB #1)

**Lokalizacja:** `app/tasks/auto_publish.py`

**5-Phase Workflow:**

```
┌─────────────────────────────────────────────────────────────────┐
│                    PHASE 0: SETUP                                │
│  Load schedule from DB, verify tenant is active, check limits   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  PHASE 1: DISCOVERY                              │
│  Select topic from schedule.topics (rotation based on count)    │
│  Input: schedule.topics, schedule.total_posts_generated         │
│  Output: topic string (e.g., "AI Development Best Practices")   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                   PHASE 2: RESEARCH                              │
│  (Optional) Gather context from web sources                     │
│  Input: topic, target_keywords                                  │
│  Output: research_context (sources, facts, data)                │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  PHASE 3: GENERATION                             │
│  Call AI to generate full blog post                             │
│  Input: topic, keywords, tone, length, research_context         │
│  Output: {title, content, meta_title, meta_desc, excerpt}       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                  PHASE 4: VALIDATION                             │
│  Calculate SEO score, readability, keyword density              │
│  Input: generated content                                       │
│  Output: seo_score (0-100), validation_passed (bool)            │
└─────────────────────────────────────────────────────────────────┘
                              │
              ┌───────────────┴───────────────┐
              │                               │
              ▼                               ▼
┌─────────────────────────┐     ┌─────────────────────────┐
│  seo_score >= threshold │     │  seo_score < threshold  │
│                         │     │                         │
│  PHASE 5A: PUBLISH      │     │  PHASE 5B: DRAFT        │
│  - status = "published" │     │  - status = "draft"     │
│  - published_at = now() │     │  - Add recommendations  │
│  - Trigger webhook      │     │  - Notify for review    │
└─────────────────────────┘     └─────────────────────────┘
              │                               │
              └───────────────┬───────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      CLEANUP                                     │
│  - Update schedule.last_run_at, next_run_at                     │
│  - Increment schedule.total_posts_generated                     │
│  - Log usage (tokens, cost) to usage_logs                       │
│  - Update tenant.tokens_used_this_month                         │
└─────────────────────────────────────────────────────────────────┘
```

### 6.3 Topic Rotation

```python
def select_topic(schedule: Schedule) -> str:
    """
    Select next topic using round-robin rotation.

    Ensures even distribution across all configured topics.
    """
    if not schedule.topics:
        # Fallback: generate generic topic from keywords
        return f"Complete Guide to {schedule.target_keywords[0]}"

    # Rotate based on total posts generated
    index = schedule.total_posts_generated % len(schedule.topics)
    return schedule.topics[index]
```

### 6.4 Next Run Calculation

```python
def calculate_next_run(schedule: Schedule) -> datetime:
    """
    Calculate next run time based on interval.

    Supports: daily, weekly, biweekly, monthly, custom (cron)
    """
    now = datetime.utcnow()

    if schedule.custom_cron:
        # Parse cron expression
        cron = croniter(schedule.custom_cron, now)
        return cron.get_next(datetime)

    intervals = {
        "daily": timedelta(days=1),
        "weekly": timedelta(weeks=1),
        "biweekly": timedelta(weeks=2),
        "monthly": timedelta(days=30),
    }

    next_run = now + intervals.get(schedule.interval, timedelta(weeks=1))

    # Set to configured publish hour
    next_run = next_run.replace(
        hour=schedule.publish_hour,
        minute=0,
        second=0
    )

    return next_run
```

---

## 7. Deployment i infrastruktura

### 7.1 Docker Compose (Development)

```yaml
version: '3.8'

services:
  api:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://bloggen:bloggen@db:5432/bloggen
      - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
      - CRON_SECRET=${CRON_SECRET}
    depends_on:
      db:
        condition: service_healthy

  db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_USER=bloggen
      - POSTGRES_PASSWORD=bloggen
      - POSTGRES_DB=bloggen
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U bloggen"]
      interval: 5s
      timeout: 5s
      retries: 5

volumes:
  pgdata:
```

### 7.2 GitHub Actions (Scheduler)

```yaml
# .github/workflows/blog-scheduler.yml
name: Blog Scheduler

on:
  schedule:
    - cron: '5 * * * *'  # Every hour at minute 5
  workflow_dispatch:      # Manual trigger

jobs:
  trigger-posts:
    runs-on: ubuntu-latest
    steps:
      - name: Trigger due schedules
        run: |
          curl -X POST "${{ secrets.API_BASE_URL }}/api/v1/schedules/trigger-due" \
            -H "X-Cron-Secret: ${{ secrets.CRON_SECRET }}" \
            -H "Content-Type: application/json"
```

### 7.3 Production Deployment Options

| Platforma | Zalety | Wady |
|-----------|--------|------|
| **Railway** | Prosty deploy, PostgreSQL included | Koszty skalowania |
| **Render** | Free tier, managed Postgres | Cold starts |
| **Fly.io** | Edge deployment, scale to zero | Konfiguracja |
| **AWS ECS** | Enterprise-ready, full control | Complexity |
| **DigitalOcean Apps** | Simple, predictable pricing | Limited regions |

### 7.4 Environment Variables

| Variable | Required | Example | Opis |
|----------|----------|---------|------|
| `DATABASE_URL` | ✅ | `postgresql+asyncpg://...` | Connection string |
| `JWT_SECRET` | ✅ | `your-32-char-secret` | Token signing |
| `CRON_SECRET` | ✅ | `cron-auth-secret` | Scheduler auth |
| `ANTHROPIC_API_KEY` | ⚠️ | `sk-ant-...` | Required if Claude |
| `OPENAI_API_KEY` | ⚠️ | `sk-...` | Required if OpenAI |
| `DEFAULT_AI_PROVIDER` | ❌ | `claude` | Default: claude |
| `DEFAULT_MIN_SEO_SCORE` | ❌ | `30` | Default: 30 |
| `LOG_LEVEL` | ❌ | `INFO` | Default: INFO |

---

## 8. Rozwój projektu

### 8.1 Roadmap

| Faza | Funkcjonalność | Status |
|------|----------------|--------|
| **v1.0** | Core pipeline, SEO scoring, API | ✅ Done |
| **v1.1** | Web research phase (Perplexity/Tavily) | 🔜 Planned |
| **v1.2** | Image generation (DALL-E/Midjourney) | 🔜 Planned |
| **v1.3** | Multi-language support | 🔜 Planned |
| **v2.0** | Admin dashboard (SvelteKit) | 📋 Backlog |
| **v2.1** | A/B testing for titles | 📋 Backlog |
| **v2.2** | Analytics integration | 📋 Backlog |

### 8.2 Dodawanie nowego AI providera

1. Utwórz nowy plik w `app/ai/`:

```python
# app/ai/gemini_client.py
from app.ai.base_client import AIClient, AIResponse

class GeminiClient(AIClient):
    def __init__(self, api_key: str, model: str = "gemini-pro"):
        self.api_key = api_key
        self.model = model

    async def generate_text(self, prompt, system_prompt, max_tokens, temperature) -> AIResponse:
        # Implement Gemini API call
        pass

    async def generate_structured(self, prompt, schema, system_prompt, max_tokens):
        # Implement structured output
        pass

    def estimate_cost(self, input_tokens, output_tokens) -> float:
        # Gemini pricing
        return (input_tokens * 0.00025 + output_tokens * 0.0005) / 1000
```

2. Zarejestruj w factory (`app/ai/__init__.py`):

```python
def get_ai_client(provider: str, api_key: str, model: str = None) -> AIClient:
    if provider == "gemini":
        return GeminiClient(api_key, model or "gemini-pro")
    # ... existing providers
```

### 8.3 Testowanie

```bash
cd backend

# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_seo_service.py -v

# Run tests matching pattern
pytest -k "test_seo" -v
```

### 8.4 Code Style

```bash
# Format code
black app/ tests/

# Lint
ruff check app/ tests/

# Type check
mypy app/
```

### 8.5 Debugging Pipeline

```python
# Enable debug logging
LOG_LEVEL=DEBUG uvicorn app.main:app --reload

# Manual pipeline trigger
curl -X POST "http://localhost:8000/api/v1/schedules/{id}/run" \
  -H "X-Cron-Secret: your-secret"

# Check generated post
curl "http://localhost:8000/api/v1/posts?tenant_id={id}&status=draft"
```

---

## Appendix A: Glossary

| Term | Definition |
|------|------------|
| **Tenant** | Customer/organization using the platform |
| **Schedule** | Content calendar configuration |
| **Post** | Generated blog article |
| **SEO Score** | Quality metric (0-100) |
| **Auto-publish** | Automatic publication when SEO passes |
| **Quality Gate** | SEO threshold for auto-publish |
| **Pipeline** | 5-phase content generation workflow |
| **RTB** | Reason To Believe (key differentiator) |

---

## Appendix B: Related Documentation

- [README.md](./README.md) - Quick start guide
- [API Docs](http://localhost:8000/docs) - Interactive Swagger UI
- [Alembic Docs](https://alembic.sqlalchemy.org/) - Database migrations
- [FastAPI Docs](https://fastapi.tiangolo.com/) - Framework documentation
- [Anthropic Docs](https://docs.anthropic.com/) - Claude API
- [OpenAI Docs](https://platform.openai.com/docs/) - GPT API

---

*Ostatnia aktualizacja: Styczeń 2025*
