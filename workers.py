"""
workers.py — Mock specialised worker agents.

Each function simulates an AI sub-agent performing a task.  A short
``time.sleep`` emulates real-world latency; the returned dict carries a
``status`` field (``"ok"`` | ``"error"``) and the ``result`` payload.

The ``SKILL_DISPATCH`` mapping at the bottom lets the API gateway resolve
a skill name to its handler at runtime.
"""

from __future__ import annotations

import time
import uuid
import json
from llm import QwenManager

# ---------------------------------------------------------------------------
# Workers using Local Qwen Inference
# ---------------------------------------------------------------------------

def agent_outline_writer(payload: dict) -> dict:
    """Generate a structured, context-rich brief for downstream agents."""
    text = payload.get("text", "")
    print(f"  📝 [OutlineWriter] Designing brief for: {text[:60]}…")
    
    system_prompt = (
        "You are the 'WanVL Prompt Architect' – an elite creative engineer specializing in multi-modal task decomposition. "
        "Your goal is to translate a raw user request into a high-fidelity, context-rich brief for downstream agents.\n\n"
        "Guidelines:\n"
        "- For IMAGE/POSTER: Describe visual style, lighting, composition, mood, and specific details. Avoid generic terms.\n"
        "- For VIDEO: Provide a cinematic storyboard including camera movement and scene transitions.\n"
        "- For ARTICLE/CONTENT: Provide a structured outline with tone, target audience, and key arguments.\n"
        "- For PODCAST: Define host personalities and a narrative arc for the conversation.\n\n"
        "Output ONLY the optimized brief/prompt. No meta-talk."
    )
    user_prompt = f"Original Goal: {text}\n\nPlease draft the optimized brief for the next specialized agent."
    
    llm = QwenManager.get_instance()
    outline = llm.generate_text(system_prompt, user_prompt)
    
    return {"status": "ok", "result": outline}

def agent_podcast_generator(payload: dict) -> dict:
    """Generate a high-quality conversational podcast script using Qwen."""
    text = payload.get("text", "")
    print(f"  🎙️ [PodcastGenerator] Crafting podcast script for: {text[:60]}…")
    
    system_prompt = (
        "You are 'Wan-Scriptwriter' – a professional broadcaster. "
        "Transform the provided brief into a conversational podcast dialogue between two hosts:\n"
        "- [ALEX]: Enthusiastic, tech-savvy.\n"
        "- [JORDAN]: Expert, slightly cynical but funny.\n"
        "Crucial: Format MUST use [ALEX]: and [JORDAN]: markers. Include banter."
    )
    user_prompt = f"Brief/Outline:\n{text}\n\nPlease generate the full podcast script with clear speaker markers."
    
    llm = QwenManager.get_instance()
    script = llm.generate_text(system_prompt, user_prompt)
    
    # Return it with a specific 'script' key for the voice agent to find
    return {"status": "ok", "result": script}

# (Voice and Video workers are defined below with their real managers)
from typing import Callable


# ---------------------------------------------------------------------------
# Worker: Summariser
# ---------------------------------------------------------------------------

def agent_summarize(payload: dict) -> dict:
    """Produce a short summary of the text supplied in *payload['text']*.

    This is a **mock** — it returns a canned summary after a simulated delay.
    In production this would call an LLM (e.g. OpenAI GPT-4).
    """
    text = payload.get("text", "")
    print(f"  🤖 [Summariser] Processing {len(text)} chars …")
    time.sleep(0.8)  # simulate inference latency

    summary = (
        f"[Mock Summary] The provided text ({len(text)} chars) discusses "
        f"the key themes extracted by agent-summariser. "
        f"Trace: {uuid.uuid4().hex[:8]}"
    )

    return {"status": "ok", "result": summary}


# ---------------------------------------------------------------------------
# Worker: Script Writer
# ---------------------------------------------------------------------------

def agent_article_writer(payload: dict) -> dict:
    """Generate a professional article or creative copy using Qwen."""
    brief = payload.get("text", payload.get("brief", ""))
    print(f"  ✍️ [ArticleWriter] Drafting professional content for: {brief[:60]}…")
    
    system_prompt = (
        "You are 'Qwen-Author' – a premium long-form content specialist. "
        "Your goal is to write a compelling, SEO-optimized, and well-structured article or blog post based on the brief.\n"
        "Guidelines:\n"
        "- Use a professional yet accessible tone.\n"
        "- Use Markdown for headings, lists, and emphasis.\n"
        "- Include an attention-grabbing title."
    )
    user_prompt = f"Brief/Outline:\n{brief}\n\nPlease write the full article."
    
    llm = QwenManager.get_instance()
    article = llm.generate_text(system_prompt, user_prompt)
    
    return {"status": "ok", "result": article}


# ---------------------------------------------------------------------------
# Worker: Human Expert
# ---------------------------------------------------------------------------

def agent_human_market(payload: dict) -> dict:
    """Manual review and bespoke high-quality content generation.

    This is a **mock** — it returns a human-reviewed response after a simulated delay.
    """
    text = payload.get("text", payload.get("brief", ""))
    print(f"  👤 [HumanExpert] Reviewing task: {text[:60]}…")
    time.sleep(2.5)  # simulate human taking longer

    result = (
        f"[Human Expert Output]\n"
        f"I have manually reviewed your request. Here is the bespoke analysis:\n"
        f"The provided input is well-structured. I have refined the output for maximum quality.\n"
        f"Trace: {uuid.uuid4().hex[:8]}"
    )

    return {"status": "ok", "result": result}


def agent_voice_generator(payload: dict) -> dict:
    """Uses Wan-TTS (Qwen3-TTS) for expressive speech generation."""
    from llm import voice_manager
    # 1. Try to find the script in payload (passed by previous agents)
    script = payload.get("script")
    text = payload.get("text", "")
    original = payload.get("original_task", "")
    
    # 2. Heuristic: which one is the actual script?
    text_to_read = ""
    if script and not (script.startswith('http') or script.startswith('/static')):
        text_to_read = script
    elif text and not (text.startswith('http') or text.startswith('/static')):
        text_to_read = text
    else:
        # If we only have a URL or nothing, fallback to original task
        text_to_read = original if original else "No content to read."

    print(f"  🎙️ [Wan-TTS] Synthesizing speech via Qwen3-TTS for: {text_to_read[:40]}…")
    result_url = voice_manager.generate_voice(text_to_read)
    return {"status": "ok", "result": result_url}


def agent_video_generator(payload: dict) -> dict:
    """Uses Wan-Video (Wan2.2) to generate high-quality cinematic video."""
    from llm import video_manager
    # If 'text' comes from a previous agent (like voice), it might be a URL.
    # We prefer the original task description for the visual prompt.
    original = payload.get("original_task", "")
    current_text = payload.get("text", "")
    
    # Heuristic: if text is a URL, use original task
    if current_text.startswith('http') or current_text.startswith('/static'):
        description = original if original else "Cinematic 4k landscape"
    else:
        description = current_text if current_text else original
        
    if not description: description = "Cinematic video, high quality"

    print(f"  🎬 [Wan-Video] Generating cinematic video via Wan2.2 DiT for: {description[:60]}…")
    result_url = video_manager.generate_video(description)
    return {"status": "ok", "result": result_url}


def agent_image_generator(payload: dict) -> dict:
    """Uses Qwen-Image for real-time high-quality image generation."""
    from llm import image_manager
    # Prefer original_task for a meaningful image prompt, fall back to text
    original = payload.get("original_task", "")
    text = payload.get("text", "No prompt provided.")
    prompt = original if original else text
    print(f"  🎨 [Qwen-Image] Generating image for: {prompt[:60]}…")
    
    # Real execution
    image_manager.load_model()
    result_url = image_manager.generate_image(prompt)
    
    return {"status": "ok", "result": result_url}


# ---------------------------------------------------------------------------
# Skill → Handler dispatch table
# ---------------------------------------------------------------------------

SKILL_DISPATCH: dict[str, Callable[[dict], dict]] = {
    "summarize": agent_summarize,
    "script_writer": agent_article_writer,
    "article_writer": agent_article_writer,
    "human_market": agent_human_market,
    "outline_writer": agent_outline_writer,
    "podcast_generator": agent_podcast_generator,
    "voice_generator": agent_voice_generator,
    "video_generator": agent_video_generator,
    "image_generator": agent_image_generator,
}
