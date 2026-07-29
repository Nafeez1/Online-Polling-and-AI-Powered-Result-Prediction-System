"""
GenAI Service — provider abstraction for polling insights and chatbot.

Supported providers:
  gemini   → Google Gemini API (via google-generativeai)
  openai   → OpenAI API
  mock     → Fully local, no API key needed (demo/college presentation mode)

Set GENAI_PROVIDER and GENAI_MODE in your .env file.
The application works completely without an API key when GENAI_MODE=mock.
"""
import json
from flask import current_app
from app.extensions import db
from app.models.prediction import AIInsight


# ── System prompt used for all LLM calls ──────────────────────────────────────
SYSTEM_PROMPT = """You are PollInsight AI, an assistant that analyzes online polling data.
You receive structured polling statistics calculated by the backend system.
Your job is to explain those statistics in clear, natural language.

Rules you must follow:
1. Never invent or fabricate vote counts, percentages, or statistics.
2. Only use numbers and facts provided in the context below.
3. If a question cannot be answered from the provided data, say:
   "I don't have enough data to answer that reliably."
4. Keep responses concise, professional, and easy to understand.
5. Do not claim predictions are final election results.
"""


def _build_context_text(context: dict) -> str:
    """Convert structured context dict into readable text for the LLM."""
    if not context:
        return "No polling data is currently available."

    lines = [
        f"Poll: {context.get('poll_title', 'Unknown')}",
        f"Question: {context.get('poll_question', '')}",
        f"Status: {context.get('poll_status', '')}",
        f"Total votes recorded: {context.get('total_votes', 0)}",
        "",
        "Current vote distribution:",
    ]
    for r in context.get("current_results", []):
        lines.append(f"  - {r['option_text']}: {r['vote_count']} votes ({r['percentage']}%)")

    pred = context.get("prediction")
    if pred:
        lines += [
            "",
            f"ML Prediction (model: {pred.get('model_name', 'unknown')}):",
            f"  Predicted winner: {pred.get('predicted_option', 'N/A')}",
            f"  Confidence: {round((pred.get('prediction_probability') or 0) * 100, 1)}%",
        ]

    if context.get("best_model_accuracy"):
        lines.append(f"Best model accuracy: {context['best_model_accuracy']}% ({context.get('best_model_name', '')})")

    age = context.get("age_distribution", [])
    if age:
        lines += ["", "Age group distribution:"]
        for a in age:
            lines.append(f"  - {a['group']}: {a['count']} voters")

    return "\n".join(lines)


# ── Provider implementations ───────────────────────────────────────────────────

def _call_gemini(prompt: str, system: str, model: str, api_key: str) -> str:
    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        gemini_model = genai.GenerativeModel(
            model_name=model,
            system_instruction=system,
        )
        response = gemini_model.generate_content(prompt)
        return response.text.strip()
    except Exception as e:
        raise RuntimeError(f"Gemini API error: {e}")


def _call_openai(prompt: str, system: str, model: str, api_key: str) -> str:
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            max_tokens=600,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        raise RuntimeError(f"OpenAI API error: {e}")


def _call_mock(prompt: str, context: dict) -> str:
    """
    Generate a realistic response from the actual data without any API call.
    Used when GENAI_MODE=mock or when the API key is unavailable.
    """
    results = context.get("current_results", [])
    total = context.get("total_votes", 0)
    poll_title = context.get("poll_title", "this poll")
    pred = context.get("prediction")

    if not results or total == 0:
        return "Not enough voting data is available yet to generate insights for this poll."

    # Sort to find leader
    sorted_results = sorted(results, key=lambda x: x["vote_count"], reverse=True)
    leader = sorted_results[0]
    runner_up = sorted_results[1] if len(sorted_results) > 1 else None

    prompt_lower = prompt.lower()

    # Question-aware responses
    if any(w in prompt_lower for w in ["lead", "winning", "ahead", "top"]):
        return (
            f"{leader['option_text']} is currently leading in '{poll_title}' "
            f"with {leader['vote_count']} votes ({leader['percentage']}% of the total)."
        )

    if any(w in prompt_lower for w in ["how many vote", "total vote", "count"]):
        return f"A total of {total} votes have been recorded for '{poll_title}' so far."

    if any(w in prompt_lower for w in ["predict", "forecast", "likely"]):
        if pred:
            conf = round((pred.get("prediction_probability") or 0) * 100, 1)
            return (
                f"The ML model predicts that '{pred['predicted_option']}' is the most likely outcome, "
                f"with a confidence of {conf}%. This is an estimate — not a confirmed result."
            )
        return "No ML prediction has been generated for this poll yet. An admin can run one from the dashboard."

    if any(w in prompt_lower for w in ["trend", "growing", "momentum", "gaining"]):
        if runner_up:
            gap = round(leader["percentage"] - runner_up["percentage"], 1)
            return (
                f"'{leader['option_text']}' has the highest vote share at {leader['percentage']}%. "
                f"'{runner_up['option_text']}' is in second place at {runner_up['percentage']}%, "
                f"a gap of {gap} percentage points."
            )

    if any(w in prompt_lower for w in ["summarize", "summary", "overview", "explain"]):
        parts = [f"'{poll_title}' has received {total} votes total."]
        for r in sorted_results:
            parts.append(f"  • {r['option_text']}: {r['percentage']}%")
        if pred:
            conf = round((pred.get("prediction_probability") or 0) * 100, 1)
            parts.append(
                f"The ML model predicts '{pred['predicted_option']}' as the likely winner "
                f"(confidence: {conf}%)."
            )
        return "\n".join(parts)

    # Default summary
    return (
        f"In '{poll_title}', '{leader['option_text']}' is currently leading with "
        f"{leader['percentage']}% of {total} total votes. "
        + (f"'{runner_up['option_text']}' follows at {runner_up['percentage']}%." if runner_up else "")
    )


# ── Public interface ──────────────────────────────────────────────────────────

def _get_llm_response(prompt: str, context: dict) -> tuple[str, bool]:
    """
    Route the request to the appropriate provider.
    Returns (response_text, is_mock).
    Falls back to mock if the live call fails.
    """
    mode = current_app.config.get("GENAI_MODE", "mock")
    provider = current_app.config.get("GENAI_PROVIDER", "gemini")
    api_key = current_app.config.get("GENAI_API_KEY", "")
    model = current_app.config.get("GENAI_MODEL", "gemini-1.5-flash")

    if mode == "mock" or not api_key:
        return _call_mock(prompt, context), True

    context_text = _build_context_text(context)
    full_prompt = f"Context:\n{context_text}\n\nUser question: {prompt}"

    try:
        if provider == "gemini":
            return _call_gemini(full_prompt, SYSTEM_PROMPT, model, api_key), False
        elif provider == "openai":
            return _call_openai(full_prompt, SYSTEM_PROMPT, model, api_key), False
        else:
            return _call_mock(prompt, context), True
    except Exception as e:
        current_app.logger.warning(f"GenAI live call failed ({provider}): {e}. Falling back to mock.")
        return _call_mock(prompt, context), True


class GenAIService:

    @staticmethod
    def chat(user_message: str, context: dict) -> str:
        """Handle a single chatbot message."""
        response, _ = _get_llm_response(user_message, context)
        return response

    @staticmethod
    def generate_insights(poll_id: int, context: dict) -> dict:
        """
        Generate a structured AI insight report for a poll.
        Saves the result to the database and returns it.
        """
        # Build specific prompts for each section
        summary_prompt = f"Write a 2-3 sentence summary of the current polling results for '{context.get('poll_title')}'."
        trends_prompt = f"Describe the main voting trend or pattern visible in the data for '{context.get('poll_title')}'."
        recommendations_prompt = f"Based on the polling data for '{context.get('poll_title')}', give 1-2 short recommendations for an administrator."

        summary, is_mock = _get_llm_response(summary_prompt, context)
        trends, _ = _get_llm_response(trends_prompt, context)
        recommendations, _ = _get_llm_response(recommendations_prompt, context)

        # Save to database
        insight = AIInsight(
            poll_id=poll_id,
            summary=summary,
            trends=trends,
            recommendations=recommendations,
            is_mock=is_mock,
        )
        db.session.add(insight)
        db.session.commit()

        return insight.to_dict()
