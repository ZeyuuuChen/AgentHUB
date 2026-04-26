"""
main.py — FastAPI gateway for the Decentralized AI Agent Marketplace.

Endpoints
---------
POST /api/v1/market/submit_task
    Accepts a task description with required skills and budget, routes each
    skill to the best available agent, executes the work, settles payment
    over the (mock) Lightning Network, and returns an aggregated report.
"""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from database import init_db, get_db
from reputation import ReputationEngine
from router import MarketRouter, TaskPlanner
from workers import SKILL_DISPATCH
from payments import pay_invoice
from llm import QwenManager

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

PLATFORM_WALLET = "platform"

# ---------------------------------------------------------------------------
# Pydantic I/O models
# ---------------------------------------------------------------------------


class TaskSubmission(BaseModel):
    """Inbound schema for ``POST /api/v1/market/submit_task``."""

    task_description: str = Field(
        ...,
        min_length=1,
        description="Human-readable description of the task to execute.",
    )
    required_skills: list[str] = Field(
        default_factory=list,
        description="List of skill types required. If empty, the AI planner will determine them.",
    )
    input_payload: dict = Field(
        default_factory=dict,
        description="Arbitrary payload forwarded to the worker agent.",
    )
    max_budget_sats: int = Field(
        ...,
        gt=0,
        description="Maximum total budget (in Satoshis) the caller is willing to spend.",
    )

class SkillSubmission(BaseModel):
    """Inbound schema for ``POST /api/v1/market/execute_skill``."""
    job_id: str
    task_description: str
    skill: str
    input_payload: dict
    max_budget_sats: int
    is_simulation: bool = True


class SkillResult(BaseModel):
    """Per-skill outcome included in the aggregated response."""

    skill: str
    agent_id: str | None = None
    agent_name: str | None = None
    api_endpoint: str | None = None
    quoted_price_sats: int | None = None
    match_rationale: str | None = None
    worker_status: str | None = None
    worker_result: str | dict | None = None
    payment_tx_id: str | None = None
    invoice_str: str | None = None
    payment_log: list[str] | None = None
    error: str | None = None


class TaskResponse(BaseModel):
    """Outbound schema returned by ``POST /api/v1/market/submit_task``."""

    job_id: str
    task_description: str
    total_sats_spent: int
    results: list[SkillResult]

# ---------------------------------------------------------------------------
# Application lifecycle
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialise the database (+ seed data) on startup."""
    init_db()
    print("🚀  Marketplace database initialised — seed agents loaded.")
    print("🚀  Initialising Qwen model...")
    QwenManager.get_instance()
    yield


app = FastAPI(
    title="Agent HUB Gateway",
    version="0.1.0",
    description="MVP gateway for routing tasks to specialised AI agents and "
                "settling payments over the Bitcoin Lightning Network.",
    lifespan=lifespan,
)

# CORS — allow the frontend to call the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Static frontend
# ---------------------------------------------------------------------------

FRONTEND_DIR = Path(__file__).parent / "frontend"


@app.get("/", include_in_schema=False)
def serve_frontend():
    """Serve the single-page dashboard."""
    return FileResponse(FRONTEND_DIR / "index.html")


# Mount static assets (CSS, JS, images) AFTER the root route
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

# ---------------------------------------------------------------------------
# Shared service instances
# ---------------------------------------------------------------------------

reputation_engine = ReputationEngine()
market_router = MarketRouter()

# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------


@app.post("/api/v1/market/plan", tags=["Marketplace"])
def plan_task(body: TaskSubmission):
    """Analyze a task description and return the recommended skill pipeline."""
    plan = TaskPlanner.plan(body.task_description)
    return {"status": "ok", "plan": plan}


@app.post(
    "/api/v1/market/execute_skill",
    response_model=SkillResult,
    summary="Execute a single skill in a task pipeline",
    tags=["Marketplace"],
)
def execute_skill(body: SkillSubmission):
    """Execute a single specialized skill via the marketplace."""
    skill = body.skill
    result = SkillResult(skill=skill)

    # ── 1. Match ────────────────────────────────────────────────
    print(f"🔍 [Market] Matching agent for skill: {skill}...")
    agent, rationale = market_router.find_best_agent(body.task_description, skill, body.max_budget_sats)

    if agent is None:
        result.error = rationale
        return result

    result.agent_id = agent["agent_id"]
    result.agent_name = agent["name"]
    result.api_endpoint = agent["api_endpoint"]
    result.match_rationale = rationale
    quote = agent["quoted_price_sats"]
    result.quoted_price_sats = quote

    # ── 2. Execute ──────────────────────────────────────────────
    print(f"⚙️ [Market] Executing skill: {skill} via agent: {agent['agent_id']}...")
    handler = SKILL_DISPATCH.get(skill)
    if handler is None:
        result.error = f"No worker registered for skill '{skill}'."
        return result

    try:
        output = handler(body.input_payload)
        result.worker_status = output.get("status", "unknown")
        result.worker_result = output.get("result")
    except Exception as exc:
        print(f"❌ [Market] Worker Exception ({skill}): {exc}")
        _record_task(body.job_id, agent["agent_id"], "failed", 0)
        result.worker_status = "error"
        result.error = str(exc)
        return result

    if result.worker_status != "ok":
        _record_task(body.job_id, agent["agent_id"], "failed", 0)
        result.error = "Worker returned non-ok status."
        return result

    # ── 3. Pay ──────────────────────────────────────────────────
    print(f"⚡ [Market] Settling payments for {skill}...")
    try:
        logs = []
        # 1. Buyer pays Platform
        tx1 = pay_invoice(
            from_wallet="buyer",
            to_wallet=PLATFORM_WALLET,
            amount_sats=quote,
            reason=f"User payment to platform for job {body.job_id} / skill={skill}",
            is_simulation=body.is_simulation
        )
        if "logs" in tx1:
            logs.extend(tx1["logs"])
        
        # 2. Platform pays Agent (Seller)
        tx2 = pay_invoice(
            from_wallet=PLATFORM_WALLET,
            to_wallet=agent["ln_wallet_address"],
            amount_sats=quote,
            reason=f"Platform payment to agent for job {body.job_id} / skill={skill}",
            is_simulation=body.is_simulation
        )
        if "logs" in tx2:
            logs.extend(tx2["logs"])
            
        result.payment_tx_id = tx2.get("tx_id")
        result.invoice_str = tx2.get("invoice")
        result.payment_log = logs
    except Exception as pay_err:
        result.error = f"Payment Settlement Failed: {pay_err}"
        return result

    # ── 4. Update agent stats & reputation ──────────────────────
    _increment_agent_success(agent["agent_id"])
    reputation_engine.update_reputation(agent["agent_id"])
    _record_task(body.job_id, agent["agent_id"], "completed", quote)

    return result


@app.post(
    "/api/v1/market/submit_task",
    response_model=TaskResponse,
    summary="Submit a task to the marketplace",
    tags=["Marketplace"],
)
def submit_task(body: TaskSubmission):
    """Route a multi-skill task through the marketplace pipeline."""
    try:
        # 1. AI Planning (if not provided)
        if not body.required_skills:
            body.required_skills = TaskPlanner.plan(body.task_description)
            
        job_id = f"job-{uuid.uuid4().hex[:12]}"
        remaining_budget = body.max_budget_sats
        total_spent = 0
        results: list[SkillResult] = []

        for skill in body.required_skills:
            result = SkillResult(skill=skill)

            # ── 1. Match ────────────────────────────────────────────────
            print(f"🔍 [Market] Matching agent for skill: {skill}...")
            agent, rationale = market_router.find_best_agent(body.task_description, skill, remaining_budget)

            if agent is None:
                print(f"⚠️ [Market] No agent found for {skill}: {rationale}")
                result.error = rationale
                results.append(result)
                continue

            result.agent_id = agent["agent_id"]
            result.agent_name = agent["name"]
            result.api_endpoint = agent["api_endpoint"]
            result.match_rationale = rationale
            quote = agent["quoted_price_sats"]
            result.quoted_price_sats = quote

            # ── 2. Execute ──────────────────────────────────────────────
            print(f"⚙️ [Market] Executing skill: {skill} via agent: {agent['agent_id']}...")
            handler = SKILL_DISPATCH.get(skill)
            if handler is None:
                result.error = f"No worker registered for skill '{skill}'."
                results.append(result)
                continue

            try:
                output = handler(body.input_payload)
            except Exception as exc:
                print(f"❌ [Market] Worker Exception ({skill}): {exc}")
                # Record failure in Task_History
                _record_task(job_id, agent["agent_id"], "failed", 0)
                result.worker_status = "error"
                result.error = str(exc)
                results.append(result)
                continue

            result.worker_status = output.get("status", "unknown")
            result.worker_result = output.get("result")

            if output.get("status") != "ok":
                _record_task(job_id, agent["agent_id"], "failed", 0)
                result.error = "Worker returned non-ok status."
                results.append(result)
                continue
                
            # Update payload for sequential execution
            if isinstance(result.worker_result, str):
                body.input_payload["text"] = result.worker_result
                body.input_payload["original_task"] = body.task_description

            # ── 3. Pay ──────────────────────────────────────────────────
            print(f"⚡ [Market] Settling payments for {skill}...")
            try:
                logs = []
                # 1. Buyer pays Platform
                tx1 = pay_invoice(
                    from_wallet="buyer",
                    to_wallet=PLATFORM_WALLET,
                    amount_sats=quote,
                    reason=f"User payment to platform for job {job_id} / skill={skill}"
                )
                if "logs" in tx1:
                    logs.extend(tx1["logs"])
                
                # 2. Platform pays Agent (Seller)
                tx2 = pay_invoice(
                    from_wallet=PLATFORM_WALLET,
                    to_wallet=agent["ln_wallet_address"],
                    amount_sats=quote,
                    reason=f"Platform payment to agent for job {job_id} / skill={skill}",
                )
                if "logs" in tx2:
                    logs.extend(tx2["logs"])
                    
                result.payment_tx_id = tx2.get("tx_id")
                result.invoice_str = tx2.get("invoice")
                result.payment_log = logs
            except Exception as pay_err:
                print(f"❌ [Market] Payment Settlement Failed: {pay_err}")
                result.error = f"Payment Settlement Failed: {pay_err}"
                results.append(result)
                continue

            # ── 4. Update agent stats & reputation ──────────────────────
            _increment_agent_success(agent["agent_id"])
            reputation_engine.update_reputation(agent["agent_id"])

            # Record in Task_History
            _record_task(job_id, agent["agent_id"], "completed", quote)

            total_spent += quote
            remaining_budget -= quote

            results.append(result)

        return TaskResponse(
            job_id=job_id,
            task_description=body.task_description,
            total_sats_spent=total_spent,
            results=results,
        )
    except Exception as e:
        print(f"🚨 [CRITICAL] submit_task failed: {e}")
        import traceback
        traceback.print_exc()
        
        # Return a graceful error response instead of a 500
        return TaskResponse(
            job_id=f"error-{uuid.uuid4().hex[:8]}",
            task_description=body.task_description,
            total_sats_spent=0,
            results=[SkillResult(skill="pipeline", error=f"Pipeline Error: {str(e)}")]
        )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _increment_agent_success(agent_id: str) -> None:
    """Bump ``total_tasks`` and ``success_tasks`` for *agent_id*."""
    with get_db() as conn:
        conn.execute(
            "UPDATE Agent_Profile "
            "SET total_tasks = total_tasks + 1, "
            "    success_tasks = success_tasks + 1 "
            "WHERE agent_id = ?",
            (agent_id,),
        )


def _record_task(job_id: str, agent_id: str, status: str, paid: int) -> None:
    """Insert a row into Task_History."""
    # Append a unique suffix so multiple skills within the same job don't
    # collide on the PK.
    unique_job_id = f"{job_id}-{uuid.uuid4().hex[:6]}"
    with get_db() as conn:
        conn.execute(
            "INSERT INTO Task_History (job_id, agent_id, status, paid_sats) "
            "VALUES (?, ?, ?, ?)",
            (unique_job_id, agent_id, status, paid),
        )


# ---------------------------------------------------------------------------
# Read endpoints (for the frontend dashboard)
# ---------------------------------------------------------------------------


@app.get(
    "/api/v1/market/agents",
    summary="List all registered agents",
    tags=["Marketplace"],
)
def list_agents():
    """Return every agent in the registry with their current stats and earnings."""
    with get_db() as conn:
        # Use a join to get total earnings from Task_History
        query = """
            SELECT 
                a.*,
                COALESCE(SUM(t.paid_sats), 0) as total_earnings
            FROM Agent_Profile a
            LEFT JOIN Task_History t ON a.agent_id = t.agent_id AND t.status = 'completed'
            GROUP BY a.agent_id
            ORDER BY total_earnings DESC
        """
        rows = conn.execute(query).fetchall()
    return [dict(r) for r in rows]


@app.get(
    "/api/v1/market/agents/{agent_id}/reviews",
    summary="Get reviews for a specific agent",
    tags=["Marketplace"],
)
def get_agent_reviews(agent_id: str):
    """Return all reviews for the given agent."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM Agent_Reviews WHERE agent_id = ? ORDER BY created_at DESC",
            (agent_id,)
        ).fetchall()
    return [dict(r) for r in rows]


@app.get(
    "/api/v1/market/tasks",
    summary="List recent task history",
    tags=["Marketplace"],
)
def list_tasks():
    """Return the last 50 task history records."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM Task_History ORDER BY rowid DESC LIMIT 50"
        ).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Dev server
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
