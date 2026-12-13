import logging
import random

from langchain_core.messages import HumanMessage, SystemMessage

from app.llm import get_llm
from app.state import State

logger = logging.getLogger("uvicorn.error")


def _ask(prompt) -> str:
    return get_llm().invoke(prompt).content


def generate_basic_description(state: State):
    return {"basic_description": _ask([
        SystemMessage(content="You generate short product descriptions."),
        HumanMessage(content=f"Write a brief description of '{state['product_name']}'."),
    ])}


def add_features(state: State):
    return {"features_benefits": _ask(
        f"List key features and benefits:\n{state['basic_description']}")}


def identify_audience(state: State):
    return {"target_audience": _ask(
        f"Who is the ideal target audience for this product?\n{state['basic_description']}")}


def generate_seo_keywords(state: State):
    return {"seo_keywords": _ask(
        f"Generate SEO keywords for this product:\n{state['basic_description']}")}


def create_marketing_message(state: State):
    combined = (
        f"Features:\n{state['features_benefits']}\n\n"
        f"Audience:\n{state['target_audience']}\n\n"
        f"SEO:\n{state['seo_keywords']}"
    )
    return {"marketing_message": _ask(f"Create a compelling marketing message using:\n{combined}")}


def polish_final_description(state: State):
    return {"final_description": _ask(f"Polish and finalize:\n{state['marketing_message']}")}


def evaluate_quality(state: State):
    """Simulated score, as in the notebook."""
    score = random.randint(3, 7)
    logger.info("Quality score: %s", score)
    return {"quality_score": score}


def improve_description(state: State):
    return {
        "final_description": _ask(
            "Improve this product description to make it more persuasive:\n"
            f"{state['final_description']}"),
        "improvements": state.get("improvements", 0) + 1,
    }
