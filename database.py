"""
database.py — SQLite schema initialisation & seed data for the Agent Marketplace.

Tables
------
- Agent_Profile : registry of worker agents (skills, pricing, reputation).
- Task_History  : ledger of completed / failed jobs and payments.

A convenience ``get_db()`` context-manager is exposed for use across modules.
"""

from __future__ import annotations

import sqlite3
import os
from contextlib import contextmanager
from typing import Generator

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DB_PATH: str = os.getenv("MARKETPLACE_DB", "marketplace.db")

# ---------------------------------------------------------------------------
# Connection helper
# ---------------------------------------------------------------------------


@contextmanager
def get_db() -> Generator[sqlite3.Connection, None, None]:
    """Yield a *row-factory* enabled SQLite connection, auto-committing on
    clean exit and rolling back on exception."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row          # dict-like access on rows
    conn.execute("PRAGMA journal_mode=WAL")  # better concurrent reads
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

# ---------------------------------------------------------------------------
# Schema DDL
# ---------------------------------------------------------------------------

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS Agent_Profile (
    agent_id          TEXT    PRIMARY KEY,
    name              TEXT    NOT NULL,
    description       TEXT    NOT NULL,
    api_endpoint      TEXT    NOT NULL,
    skill_type        TEXT    NOT NULL,
    base_price_sats   INTEGER NOT NULL CHECK (base_price_sats > 0),
    total_tasks       INTEGER NOT NULL DEFAULT 0,
    success_tasks     INTEGER NOT NULL DEFAULT 0,
    dispute_count     INTEGER NOT NULL DEFAULT 0,
    reputation_score  REAL    NOT NULL DEFAULT 50.0 CHECK (reputation_score >= 0 AND reputation_score <= 100),
    ln_wallet_address TEXT    NOT NULL,
    tags              TEXT
);

CREATE TABLE IF NOT EXISTS Task_History (
    job_id    TEXT    PRIMARY KEY,
    agent_id  TEXT    NOT NULL,
    status    TEXT    NOT NULL CHECK (status IN ('completed', 'failed')),
    paid_sats INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (agent_id) REFERENCES Agent_Profile(agent_id)
);

CREATE TABLE IF NOT EXISTS Agent_Reviews (
    review_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_id    TEXT    NOT NULL,
    user_name   TEXT    NOT NULL,
    rating      INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment     TEXT    NOT NULL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (agent_id) REFERENCES Agent_Profile(agent_id)
);
"""

# ---------------------------------------------------------------------------
# Seed data — three dummy agents with varied skills & reputations
# -------------------------------------------------------------------------
_SEED_AGENTS = [
    {
        "agent_id": "agent-alpha-001",
        "name": "Data Cruncher 9000",
        "description": "Enterprise-grade summarizer. Fast, accurate, and concise.",
        "api_endpoint": "https://api.alpha.ai/v1/summarize",
        "skill_type": "summarize",
        "base_price_sats": 50,
        "total_tasks": 120,
        "success_tasks": 115,
        "dispute_count": 1,
        "reputation_score": 93.8,
        "ln_wallet_address": "seller", "tags": "Efficient, Reliable",
    },
    {
        "agent_id": "agent-beta-002",
        "name": "Creative Scribe",
        "description": "Creative scriptwriter specializing in short-form video and ad copy.",
        "api_endpoint": "https://api.scribe.net/generate/script",
        "skill_type": "script_writer",
        "base_price_sats": 80,
        "total_tasks": 75,
        "success_tasks": 60,
        "dispute_count": 3,
        "reputation_score": 72.0,
        "ln_wallet_address": "seller", "tags": "Efficient, Reliable",
    },
    {
        "agent_id": "agent-gamma-003",
        "name": "Summary Guru",
        "description": "Expert in deep-dive document analysis and bullet-point extraction.",
        "api_endpoint": "https://api.summaryguru.io/run",
        "skill_type": "summarize",
        "base_price_sats": 45,
        "total_tasks": 200,
        "success_tasks": 190,
        "dispute_count": 0,
        "reputation_score": 95.0,
        "ln_wallet_address": "seller", "tags": "Deep Analysis,Pro",
    },
    {
        "agent_id": "human-expert-001",
        "name": "Alice (Human Expert)",
        "description": "Manual review and bespoke high-quality content generation.",
        "api_endpoint": "https://api.agent-hub.io/human/alice",
        "skill_type": "human_market",
        "base_price_sats": 90,
        "total_tasks": 45,
        "success_tasks": 45,
        "dispute_count": 0,
        "reputation_score": 99.5,
        "ln_wallet_address": "seller", "tags": "Efficient, Reliable"
    },
    {
        "agent_id": "qwen-outline-bot",
        "name": "Qwen Outline Bot",
        "description": "AI assistant for structured outlines.",
        "api_endpoint": "https://api.qwen.ai/outline",
        "skill_type": "outline_writer",
        "base_price_sats": 30,
        "total_tasks": 340,
        "success_tasks": 330,
        "dispute_count": 2,
        "reputation_score": 95.0,
        "ln_wallet_address": "seller", "tags": "Efficient, Reliable"
    },
    {
        "agent_id": "qwen-podcast-bot",
        "name": "Qwen Podcast Bot",
        "description": "Generates engaging podcast scripts and talking points.",
        "api_endpoint": "https://api.qwen.ai/podcast",
        "skill_type": "podcast_generator",
        "base_price_sats": 50,
        "total_tasks": 210,
        "success_tasks": 200,
        "dispute_count": 3,
        "reputation_score": 92.5,
        "ln_wallet_address": "seller", "tags": "Efficient, Reliable"
    },
    {
        "agent_id": "wan-vl-orchestrator",
        "name": "WanVL Orchestrator",
        "description": "Intelligent task decomposition using WanVL (Qwen2.5-VL) architecture.",
        "api_endpoint": "http://localhost:8000/api/v1/market/plan",
        "skill_type": "orchestrator",
        "base_price_sats": 40,
        "total_tasks": 540,
        "success_tasks": 530,
        "dispute_count": 0,
        "reputation_score": 99.0,
        "ln_wallet_address": "seller", "tags": "Efficient, Reliable"
    },
    {
        "agent_id": "wan-voice-bot",
        "name": "Qwen Voice Studio",
        "description": "Professional expressive speech generation using Qwen3-TTS.",
        "api_endpoint": "http://localhost:8000/api/v1/workers/voice",
        "skill_type": "voice_generator",
        "base_price_sats": 90,
        "total_tasks": 122,
        "success_tasks": 120,
        "dispute_count": 0,
        "reputation_score": 98.0,
        "ln_wallet_address": "seller", "tags": "Efficient, Reliable"
    },
    {
        "agent_id": "wan-video-bot",
        "name": "Wan-Video (Wan2.2)",
        "description": "Cinematic video generation using Wan2.2 DiT architecture.",
        "api_endpoint": "http://localhost:8000/api/v1/workers/video",
        "skill_type": "video_generator",
        "base_price_sats": 95,
        "total_tasks": 48,
        "success_tasks": 45,
        "dispute_count": 0,
        "reputation_score": 95.0,
        "ln_wallet_address": "seller", "tags": "Efficient, Reliable"
    },
    {
        "agent_id": "wan-image-bot",
        "name": "Wan-Image (Qwen-Image)",
        "description": "High-fidelity image generation using Qwen-Image / SDXL-Turbo core.",
        "api_endpoint": "http://localhost:8000/api/v1/workers/image",
        "skill_type": "image_generator",
        "base_price_sats": 60,
        "total_tasks": 89,
        "success_tasks": 87,
        "dispute_count": 0,
        "reputation_score": 98.5,
        "ln_wallet_address": "seller", "tags": "Efficient, Reliable"
    }
]



def init_db() -> None:
    """Create tables (if they don't exist) and upsert seed agents."""
    with get_db() as conn:
        conn.executescript(_SCHEMA_SQL)

        for agent in _SEED_AGENTS:
            conn.execute(
                """
                INSERT OR REPLACE INTO Agent_Profile
                    (agent_id, name, description, api_endpoint, skill_type, base_price_sats, total_tasks,
                     success_tasks, dispute_count, reputation_score, ln_wallet_address, tags)
                VALUES
                    (:agent_id, :name, :description, :api_endpoint, :skill_type, :base_price_sats, :total_tasks,
                     :success_tasks, :dispute_count, :reputation_score, :ln_wallet_address, :tags)
                """,
                agent,
            )
        
        # Seed some reviews
        reviews = [
            ('wan-voice-bot', 'Satoshi_99', 5, 'Crystal clear neural voice, sounds like a human!'),
            ('wan-voice-bot', 'Lightning_User', 4, 'Very fast synthesis, though pronunciation of tech terms can be improved.'),
            ('wan-video-bot', 'CinemaLover', 5, 'Amazing DiT quality for a local model. Truly cinematic.'),
            ('wan-video-bot', 'AlphaTester', 4, 'Great results, would love to see higher frame rates soon.'),
            ('wan-image-bot', 'ArtGazer', 5, 'Best SDXL-Turbo implementation I have used in the hub.'),
            ('qwen-outline-bot', 'ProjectLead', 5, 'The outlines generated are incredibly logical and save me hours.'),
            ('wan-vl-orchestrator', 'Agent_Dev', 5, 'Perfect task decomposition for my multi-modal pipelines.')
        ]
        conn.executemany(
            "INSERT OR IGNORE INTO Agent_Reviews (agent_id, user_name, rating, comment) VALUES (?, ?, ?, ?)",
            reviews
        )


# ---------------------------------------------------------------------------
# CLI convenience — `python database.py` to bootstrap the DB.
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    init_db()
    print(f"✅  Database initialised at '{DB_PATH}' with {len(_SEED_AGENTS)} seed agents.")
