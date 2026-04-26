"""
reputation.py — Reputation scoring & dynamic pricing engine.

Provides ``ReputationEngine`` with two core methods:
- ``update_reputation``  : recalculates an agent's score from task history.
- ``get_dynamic_quote``  : returns a price in Sats adjusted by reputation.
"""

from __future__ import annotations

import math
from database import get_db

# ---------------------------------------------------------------------------
# Tuning constants
# ---------------------------------------------------------------------------

DISPUTE_PENALTY_PER_UNIT: float = 2.0   # points deducted per dispute
PREMIUM_THRESHOLD: float = 80.0         # reputation above which premium applies
PREMIUM_MULTIPLIER: float = 1.20        # 20 % price uplift for top-tier agents


class ReputationEngine:
    """Stateless service — every call hits the DB directly (fine for MVP)."""

    # ------------------------------------------------------------------
    # Score calculation
    # ------------------------------------------------------------------

    @staticmethod
    def update_reputation(agent_id: str) -> float:
        """Recalculate and persist the reputation score for *agent_id*.

        Formula
        -------
        base  = (success_tasks / total_tasks) * 100       (if total_tasks > 0)
        score = max(0, base - dispute_count * PENALTY)

        Returns the updated score.
        """
        with get_db() as conn:
            row = conn.execute(
                "SELECT total_tasks, success_tasks, dispute_count "
                "FROM Agent_Profile WHERE agent_id = ?",
                (agent_id,),
            ).fetchone()

            if row is None:
                raise ValueError(f"Agent '{agent_id}' not found in registry.")

            total: int = row["total_tasks"]
            success: int = row["success_tasks"]
            disputes: int = row["dispute_count"]

            if total == 0:
                base_score = 50.0  # neutral starting score
            else:
                base_score = (success / total) * 100.0

            # Apply dispute penalty, floor at 0
            penalty = disputes * DISPUTE_PENALTY_PER_UNIT
            score = max(0.0, round(base_score - penalty, 2))

            # Clamp to [0, 100]
            score = min(score, 100.0)

            conn.execute(
                "UPDATE Agent_Profile SET reputation_score = ? WHERE agent_id = ?",
                (score, agent_id),
            )

        return score

    # ------------------------------------------------------------------
    # Dynamic pricing
    # ------------------------------------------------------------------

    @staticmethod
    def get_dynamic_quote(agent_id: str) -> int:
        """Return the current price (in Sats) for *agent_id*, adjusted for
        reputation.

        If ``reputation_score > 80``, a 20 % premium is applied on top of
        ``base_price_sats``.  The returned value is always rounded up to the
        nearest integer Sat.
        """
        with get_db() as conn:
            row = conn.execute(
                "SELECT base_price_sats, reputation_score "
                "FROM Agent_Profile WHERE agent_id = ?",
                (agent_id,),
            ).fetchone()

            if row is None:
                raise ValueError(f"Agent '{agent_id}' not found in registry.")

            base: int = row["base_price_sats"]
            rep: float = row["reputation_score"]

        if rep > PREMIUM_THRESHOLD:
            return math.ceil(base * PREMIUM_MULTIPLIER)

        return base
