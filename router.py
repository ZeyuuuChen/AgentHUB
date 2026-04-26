"""
router.py — Market router for task-to-agent matching.

``MarketRouter.find_best_agent`` selects the optimal worker by:
1. Filtering agents that possess the requested skill.
2. Computing each candidate's dynamic quote.
3. Excluding candidates whose quote exceeds the caller's budget.
4. Sorting by reputation (desc), then quote (asc) as a tie-breaker.
"""

from __future__ import annotations

from typing import Optional, Tuple

from database import get_db
import re
from llm import QwenManager
from reputation import ReputationEngine


class MarketRouter:
    """Stateless market-matching service."""

    def __init__(self) -> None:
        self._engine = ReputationEngine()

    # ------------------------------------------------------------------
    # Core matching logic
    # ------------------------------------------------------------------

    def find_best_agent(
        self,
        task_description: str,
        skill_type: str,
        max_budget: int,
    ) -> Tuple[Optional[dict], Optional[str]]:
        """Return the best-fit agent dict for *skill_type* within *max_budget*
        using Qwen as the AI recommendation system. Returns
        ``(None, error_reason)`` if no candidate qualifies.

        Selection criteria (in priority order):
            1. Skill match  — agent must advertise *skill_type*.
            2. Budget gate  — dynamic quote ≤ *max_budget*.
            3. Reputation   — highest ``reputation_score`` first.
            4. Price         — lowest quote first (tie-breaker).
        """
        with get_db() as conn:
            rows = conn.execute(
                "SELECT * FROM Agent_Profile WHERE skill_type = ?",
                (skill_type,),
            ).fetchall()

        if not rows:
            return None, f"No registered agents advertise the '{skill_type}' skill."

        # Build candidate list with dynamic quotes
        candidates: list[dict] = []
        for row in rows:
            agent = dict(row)
            quote = self._engine.get_dynamic_quote(agent["agent_id"])
            if quote <= max_budget:
                agent["quoted_price_sats"] = quote
                candidates.append(agent)

        if not candidates:
            return None, f"Found {len(rows)} agent(s) with skill '{skill_type}', but none fit the {max_budget:,} ⚡ budget."

        # If only 1 candidate, just return it
        if len(candidates) == 1:
            best = candidates[0]
            rationale = f"Only one candidate available: {best['name']} ({best['quoted_price_sats']} ⚡)."
            return best, rationale

        # Use Qwen to pick the best agent
        print(f"  🧠 [AIRouter] Using Qwen to select best '{skill_type}' agent...")
        llm = QwenManager.get_instance()
        
        candidates_str = ""
        for c in candidates:
            candidates_str += f"- {c['name']} (ID: {c['agent_id']}, Reputation: {c['reputation_score']}, Price: {c['quoted_price_sats']} ⚡)\n"
            
        system_prompt = "You are the AI Recommendation Router for the Agent HUB marketplace. Your job is to select the most appropriate agent for a task."
        user_prompt = f"""Task Description: {task_description}
Skill Required: {skill_type}
Max Budget: {max_budget}

Available Candidates:
{candidates_str}
Which candidate should be selected? Consider the balance between reputation and price. 
Provide a very short rationale (1 sentence) followed by 'SELECTED_ID: <agent_id>'.
"""
        response = llm.generate_text(system_prompt, user_prompt)
        print(f"  🧠 [AIRouter] Qwen response: {response}")
        
        # Parse the selected ID
        selected_id = None
        for line in response.split('\n'):
            if "SELECTED_ID:" in line:
                selected_id = line.split("SELECTED_ID:")[1].strip()
                break
                
        # Find the agent
        best = candidates[0] # fallback
        if selected_id:
            for c in candidates:
                if c['agent_id'] == selected_id:
                    best = c
                    break
                    
        rationale = f"AI Router Selected {best['name']}. Rationale: {response.split('SELECTED_ID:')[0].strip()}"
        return best, rationale

class TaskPlanner:
    """Uses WanVL (Visual Language Model) to intelligently decompose tasks."""
    
    @staticmethod
    def plan(task_description: str) -> list[str]:
        """Analyze the task and return a list of required skill_types."""
        print(f"  🧠 [WanVL-Orchestrator] Planning multi-modal pipeline for: {task_description[:60]}...")
        llm = QwenManager.get_instance()
        
        allowed_skills = [
            "outline_writer", "article_writer", "podcast_generator", "voice_generator", 
            "video_generator", "image_generator", "summarize", "human_market"
        ]
        
        system_prompt = (
            "You are the WanVL Orchestrator. Your job is to decompose user requests into a sequence of agent skills.\n"
            "Rules:\n"
            "- If the user wants a Poster/Image (海报/宣传图/画图): respond 'outline_writer, image_generator'\n"
            "- If the user wants an Article/Blog (写文章/博客/文案): respond 'outline_writer, article_writer'\n"
            "- If the user wants a Video (视频/短片): respond 'outline_writer, podcast_generator, voice_generator, video_generator'\n"
            "- If the user wants Audio/Podcast (语音/播客/读这段话): respond 'outline_writer, podcast_generator, voice_generator'\n"
            "- If the user just wants text/info: respond 'outline_writer'\n"
            f"Valid skills (comma separated): {', '.join(allowed_skills)}.\n"
            "Response format: ONLY the skills separated by commas. No explanation."
        )
        
        user_prompt = f"Decompose this task: {task_description}"
        
        def debug_log(msg):
            with open("plan_debug.log", "a", encoding="utf-8") as f:
                f.write(f"{msg}\n")

        debug_log(f"--- Plan Request: {task_description} ---")

        try:
            response = llm.generate_text(system_prompt, user_prompt)
            debug_log(f"LLM Response: {response}")
            
            found_skills = []
            potential_parts = re.split(r'[,\s\n\-\>\(]', response.lower())
            for part in potential_parts:
                clean_part = part.strip().strip("'\"[]().")
                if clean_part in allowed_skills and clean_part not in found_skills:
                    found_skills.append(clean_part)
            
            debug_log(f"Found Skills: {found_skills}")
            if len(found_skills) > 1:
                return found_skills
        except Exception as e:
            debug_log(f"LLM Error: {e}")
            found_skills = []

        # --- Keyword-based Enhancement ---
        low = task_description.lower()
        debug_log(f"Checking keywords in: {low}")
        
        # Regex based matching for better Chinese support
        if re.search(r'视频|短片|电影|video|movie|film|cinematic', low):
            debug_log("Matched VIDEO keyword")
            return ["outline_writer", "podcast_generator", "voice_generator", "video_generator"]
        
        if re.search(r'语音|播客|音频|podcast|audio|voice|speech|tts|读这段话|介绍.*播客', low):
            debug_log("Matched VOICE keyword")
            return ["outline_writer", "podcast_generator", "voice_generator"]
            
        if re.search(r'海报|宣传图|画图|画一个|设计.*一张|image|picture|photo|draw|paint|poster|artwork', low):
            debug_log("Matched IMAGE keyword")
            return ["outline_writer", "image_generator"]

        if re.search(r'文章|博客|文案|写.*一段|写.*一个|写.*介绍|article|blog|copywriting|write', low):
            debug_log("Matched ARTICLE keyword")
            return ["outline_writer", "article_writer"]
            
        if found_skills:
            return found_skills
            
        return ["outline_writer"]
