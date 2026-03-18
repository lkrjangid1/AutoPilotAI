import logging
from .database import Database

logger = logging.getLogger(__name__)

MIGRATIONS = [
    # Migration 1: Initial schema
    """
    CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        company TEXT NOT NULL,
        location TEXT,
        url TEXT UNIQUE NOT NULL,
        platform TEXT NOT NULL,
        description TEXT,
        required_skills TEXT DEFAULT '[]',
        salary_min INTEGER,
        salary_max INTEGER,
        is_remote INTEGER DEFAULT 0,
        posted_date TEXT,
        apply_url TEXT,
        scraped_at TEXT NOT NULL,
        score REAL,
        score_reasoning TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS applications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        job_id TEXT NOT NULL,
        platform TEXT NOT NULL,
        status TEXT DEFAULT 'pending',
        flow_state TEXT DEFAULT 'init',
        current_step INTEGER DEFAULT 0,
        steps_completed TEXT DEFAULT '[]',
        error_log TEXT DEFAULT '[]',
        retry_count INTEGER DEFAULT 0,
        resume_path TEXT,
        notes TEXT DEFAULT '',
        started_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        completed_at TEXT,
        FOREIGN KEY (job_id) REFERENCES jobs(id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS answers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question_hash TEXT UNIQUE NOT NULL,
        normalized_question TEXT NOT NULL,
        answer TEXT NOT NULL,
        embedding TEXT DEFAULT '[]',
        success_score REAL DEFAULT 0.5,
        usage_count INTEGER DEFAULT 0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS patterns (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        domain TEXT NOT NULL,
        page_type TEXT NOT NULL,
        element_purpose TEXT NOT NULL,
        selector TEXT NOT NULL,
        fallback_selectors TEXT DEFAULT '[]',
        success_count INTEGER DEFAULT 0,
        fail_count INTEGER DEFAULT 0,
        last_verified TEXT,
        version INTEGER DEFAULT 1,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL,
        UNIQUE(domain, page_type, element_purpose)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS workflows (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        domain TEXT UNIQUE NOT NULL,
        steps TEXT DEFAULT '[]',
        version INTEGER DEFAULT 1,
        last_success TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS profiles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        data TEXT NOT NULL,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS resume_variants (
        id TEXT PRIMARY KEY,
        job_id TEXT,
        company TEXT,
        job_title TEXT,
        file_path TEXT NOT NULL,
        created_at TEXT NOT NULL,
        success_count INTEGER DEFAULT 0,
        usage_count INTEGER DEFAULT 0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS analytics_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_type TEXT NOT NULL,
        data TEXT DEFAULT '{}',
        timestamp TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS llm_cache (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        prompt_hash TEXT UNIQUE NOT NULL,
        response TEXT NOT NULL,
        model TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """,
    # Indexes
    "CREATE INDEX IF NOT EXISTS idx_applications_job_id ON applications(job_id)",
    "CREATE INDEX IF NOT EXISTS idx_applications_status ON applications(status)",
    "CREATE INDEX IF NOT EXISTS idx_answers_hash ON answers(question_hash)",
    "CREATE INDEX IF NOT EXISTS idx_patterns_domain ON patterns(domain)",
    "CREATE INDEX IF NOT EXISTS idx_analytics_type ON analytics_events(event_type)",
    "CREATE INDEX IF NOT EXISTS idx_llm_cache_hash ON llm_cache(prompt_hash)",
]


async def run_migrations(db: Database) -> None:
    for i, migration in enumerate(MIGRATIONS):
        try:
            await db.conn.execute(migration)
        except Exception as e:
            logger.warning(f"Migration {i} warning: {e}")
    await db.conn.commit()
    logger.info("Database migrations completed")
