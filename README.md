# AI Blog Generator

**Autonomous AI-powered blog content generation SaaS platform.**

A standalone, reusable blog generation system with:
- **Autonomous operation** via GitHub Actions cron (RTB #1: Autoscheduler)
- **SEO quality gate** with 0-100 scoring algorithm (RTB #2: SEO Scoring)
- **Multi-tenant architecture** - one deployment, multiple clients
- **Platform agnostic** - pure JSON/API output, not tied to any CMS
- **AI provider abstraction** - supports Claude and OpenAI

## Features

### 5-Phase Auto-Publish Pipeline

1. **Discovery** - Select topic from schedule configuration
2. **Research** - Optional web research for context (future)
3. **Generation** - AI creates SEO-optimized blog post
4. **Validation** - SEO quality gate determines publish/draft status
5. **Publish** - Save post and optionally trigger webhooks

### SEO Scoring Algorithm (0-100 points)

| Factor | Points | Criteria |
|--------|--------|----------|
| Title optimization | 20 | Length, keyword inclusion |
| Meta description | 15 | Length (120-160 chars), keyword presence |
| Content length | 15 | Word count thresholds |
| Keyword usage | 20 | Density, heading inclusion |
| Readability | 15 | Flesch-Kincaid score |
| Structure | 15 | Headings, paragraphs, lists |

Posts scoring above the threshold (default: 30) are auto-published; others saved as draft.

## Tech Stack

- **Framework:** FastAPI (async)
- **Database:** PostgreSQL with SQLAlchemy 2.0 (async)
- **AI Providers:** Anthropic Claude, OpenAI GPT
- **Migrations:** Alembic
- **Scheduler:** GitHub Actions cron
- **Container:** Docker / Docker Compose

## Quick Start

### Prerequisites

- Docker & Docker Compose
- GitHub account (for Actions scheduler)
- API key for Claude (Anthropic) or OpenAI

### 1. Clone the Repository

```bash
git clone https://github.com/your-org/ai-blog-generator.git
cd ai-blog-generator
```

### 2. Configure Environment Variables

```bash
# Copy example env file
cp .env.example .env

# Edit with your values
nano .env
```

Required environment variables:

```env
# Database
DATABASE_URL=postgresql+asyncpg://bloggen:bloggen@db:5432/bloggen

# Security
JWT_SECRET=your-secure-jwt-secret-min-32-chars
CRON_SECRET=your-cron-secret-for-github-actions

# AI Provider (choose one or both)
DEFAULT_AI_PROVIDER=claude
ANTHROPIC_API_KEY=sk-ant-xxxxx
OPENAI_API_KEY=sk-xxxxx

# Optional
LOG_LEVEL=INFO
DEFAULT_MIN_SEO_SCORE=30
```

### 3. Start with Docker Compose

```bash
# Start all services (API + PostgreSQL)
docker-compose up -d

# Run database migrations
docker-compose exec api alembic upgrade head

# Check logs
docker-compose logs -f api
```

The API will be available at `http://localhost:8000`.

### 4. Verify Installation

```bash
# Health check
curl http://localhost:8000/health

# API documentation
open http://localhost:8000/docs
```

## GitHub Actions Setup (Automated Scheduling)

### 1. Fork/Clone to Your Repository

Push the code to your GitHub repository.

### 2. Configure Repository Secrets

Go to **Settings > Secrets and variables > Actions** and add:

| Secret | Description |
|--------|-------------|
| `CRON_SECRET` | Secret token for authenticating cron requests |
| `API_BASE_URL` | Your deployed API URL (e.g., `https://api.yourdomain.com`) |
| `ANTHROPIC_API_KEY` | (Optional) Anthropic API key |
| `OPENAI_API_KEY` | (Optional) OpenAI API key |

### 3. Enable GitHub Actions

The workflow runs hourly at minute 5 (`5 * * * *`). You can also trigger manually:

1. Go to **Actions** tab
2. Select **Blog Scheduler** workflow
3. Click **Run workflow**

## API Reference

### Tenants (Multi-tenant Management)

```bash
# Create a tenant
curl -X POST http://localhost:8000/api/v1/tenants \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My Company Blog",
    "slug": "my-company",
    "email": "blog@mycompany.com",
    "ai_provider": "claude",
    "monthly_post_limit": 100
  }'

# List tenants
curl http://localhost:8000/api/v1/tenants

# Get tenant by ID
curl http://localhost:8000/api/v1/tenants/{tenant_id}
```

### Schedules (Content Calendar)

```bash
# Create a schedule
curl -X POST http://localhost:8000/api/v1/schedules \
  -H "Content-Type: application/json" \
  -d '{
    "tenant_id": "uuid-here",
    "name": "Weekly Tech Blog",
    "description": "Technology news and tutorials",
    "interval": "weekly",
    "publish_hour": 10,
    "timezone": "Europe/Warsaw",
    "topics": ["AI", "Cloud", "DevOps"],
    "target_keywords": ["tutorial", "guide", "best practices"],
    "post_length": "long",
    "language": "en",
    "tone": "professional",
    "auto_publish": true,
    "min_seo_score": 40
  }'

# List schedules for tenant
curl "http://localhost:8000/api/v1/schedules?tenant_id={tenant_id}"

# Trigger due schedules (called by cron)
curl -X POST http://localhost:8000/api/v1/schedules/trigger-due \
  -H "X-Cron-Secret: your-cron-secret"
```

### Posts (Generated Content)

```bash
# List posts for tenant
curl "http://localhost:8000/api/v1/posts?tenant_id={tenant_id}"

# Get post by ID
curl http://localhost:8000/api/v1/posts/{post_id}

# Update post status
curl -X PATCH http://localhost:8000/api/v1/posts/{post_id} \
  -H "Content-Type: application/json" \
  -d '{"status": "published"}'

# Get post as JSON (for CMS integration)
curl http://localhost:8000/api/v1/posts/{post_id}/json
```

## Creating Your First Tenant and Schedule

### Step 1: Create a Tenant

```bash
curl -X POST http://localhost:8000/api/v1/tenants \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Demo Blog",
    "slug": "demo",
    "email": "demo@example.com",
    "ai_provider": "claude",
    "monthly_post_limit": 50,
    "default_language": "en",
    "default_tone": "professional"
  }'
```

Save the returned `id` (UUID).

### Step 2: Create a Schedule

```bash
curl -X POST http://localhost:8000/api/v1/schedules \
  -H "Content-Type: application/json" \
  -d '{
    "tenant_id": "YOUR_TENANT_UUID",
    "name": "Daily AI News",
    "interval": "daily",
    "publish_hour": 9,
    "timezone": "UTC",
    "topics": [
      "Artificial Intelligence",
      "Machine Learning",
      "Large Language Models"
    ],
    "target_keywords": ["AI", "ML", "LLM", "GPT", "Claude"],
    "post_length": "long",
    "language": "en",
    "tone": "informative",
    "auto_publish": true,
    "min_seo_score": 35,
    "is_active": true
  }'
```

### Step 3: Manually Trigger Generation (Optional)

```bash
# Trigger a specific schedule
curl -X POST "http://localhost:8000/api/v1/schedules/{schedule_id}/run" \
  -H "X-Cron-Secret: your-cron-secret"
```

### Step 4: Check Generated Posts

```bash
curl "http://localhost:8000/api/v1/posts?tenant_id=YOUR_TENANT_UUID"
```

## Schedule Configuration Options

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `interval` | string | `weekly` | `daily`, `weekly`, `biweekly`, `monthly`, or `custom` |
| `custom_cron` | string | null | Custom cron expression (e.g., `0 10 * * 1,3,5`) |
| `publish_hour` | int | 10 | Hour of day to publish (0-23) |
| `timezone` | string | `UTC` | IANA timezone (e.g., `Europe/Warsaw`) |
| `topics` | array | [] | List of topics to rotate through |
| `target_keywords` | array | [] | SEO keywords to include |
| `exclude_keywords` | array | [] | Keywords to avoid |
| `post_length` | string | `long` | `short` (500w), `medium` (1000w), `long` (1500w) |
| `language` | string | `en` | ISO language code |
| `tone` | string | `professional` | Writing style |
| `auto_publish` | bool | true | Auto-publish if SEO score passes |
| `min_seo_score` | int | 30 | Minimum score for auto-publish |
| `additional_context` | string | null | Extra instructions for AI |

## CMS Integration

The API returns posts in a platform-agnostic JSON format:

```json
{
  "id": "uuid",
  "title": "10 Best Practices for AI Development",
  "slug": "10-best-practices-ai-development",
  "content": "<h2>Introduction</h2><p>...</p>",
  "excerpt": "Learn the essential best practices...",
  "meta_title": "AI Development Best Practices | Your Blog",
  "meta_description": "Discover 10 essential best practices...",
  "keywords": ["AI", "development", "best practices"],
  "seo_score": 78,
  "readability_score": 65.4,
  "word_count": 1523,
  "status": "published",
  "published_at": "2025-01-07T10:00:00Z"
}
```

### Webhook Integration

Configure `webhook_url` on your tenant to receive notifications:

```json
{
  "event": "post.published",
  "post_id": "uuid",
  "tenant_id": "uuid",
  "title": "Post Title",
  "slug": "post-slug",
  "published_at": "2025-01-07T10:00:00Z"
}
```

## Development

### Local Development (without Docker)

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/bloggen
export ANTHROPIC_API_KEY=sk-ant-xxxxx

# Run migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Running Tests

```bash
cd backend

# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html
```

### Creating Migrations

```bash
cd backend

# Auto-generate migration from model changes
alembic revision --autogenerate -m "Add new field"

# Apply migrations
alembic upgrade head

# Rollback last migration
alembic downgrade -1
```

## Project Structure

```
ai-blog-generator/
├── backend/
│   ├── app/
│   │   ├── ai/                 # AI client abstraction
│   │   │   ├── base_client.py  # Abstract interface
│   │   │   ├── claude_client.py
│   │   │   ├── openai_client.py
│   │   │   └── prompts.py
│   │   ├── api/                # API endpoints
│   │   │   ├── health.py
│   │   │   ├── schedules.py    # Includes /trigger-due
│   │   │   ├── posts.py
│   │   │   └── tenants.py
│   │   ├── models/             # SQLAlchemy models
│   │   │   ├── tenant.py
│   │   │   ├── schedule.py
│   │   │   ├── post.py
│   │   │   └── usage.py
│   │   ├── schemas/            # Pydantic schemas
│   │   ├── services/           # Business logic
│   │   │   ├── seo_service.py  # SEO scoring algorithm
│   │   │   └── post_generator.py
│   │   ├── tasks/              # Background tasks
│   │   │   └── auto_publish.py # 5-phase pipeline
│   │   ├── config.py
│   │   ├── database.py
│   │   └── main.py
│   ├── alembic/                # Database migrations
│   ├── tests/                  # Test suite
│   ├── Dockerfile
│   ├── requirements.txt
│   └── alembic.ini
├── .github/
│   └── workflows/
│       └── blog-scheduler.yml  # Cron workflow
├── docker-compose.yml
└── README.md
```

## Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | Yes | - | PostgreSQL connection string |
| `JWT_SECRET` | Yes | - | Secret for JWT token signing |
| `CRON_SECRET` | Yes | - | Secret for authenticating cron requests |
| `DEFAULT_AI_PROVIDER` | No | `claude` | Default AI provider (`claude` or `openai`) |
| `ANTHROPIC_API_KEY` | Conditional | - | Required if using Claude |
| `OPENAI_API_KEY` | Conditional | - | Required if using OpenAI |
| `DEFAULT_MIN_SEO_SCORE` | No | `30` | Default minimum SEO score |
| `LOG_LEVEL` | No | `INFO` | Logging level |
| `APP_ENV` | No | `production` | Environment name |
| `DEBUG` | No | `false` | Enable debug mode |

## License

MIT License - see LICENSE file for details.

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Support

- **Issues:** [GitHub Issues](https://github.com/your-org/ai-blog-generator/issues)
- **Documentation:** [API Docs](http://localhost:8000/docs)
