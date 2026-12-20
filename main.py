"""Product Description Agent: LangGraph workflow + FastAPI API + Gradio UI in one file.

Run:  uvicorn main:app --reload
API docs: http://127.0.0.1:8000/docs      UI: http://127.0.0.1:8000/ui
"""
import os
import platform
import random

import gradio as gr
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field
from typing_extensions import TypedDict

load_dotenv()
MAX_IMPROVEMENTS = 3

llm = ChatOpenAI(
    model=os.getenv("MODEL_NAME", "openai/gpt-4o-mini"),
    temperature=0.4,
    max_tokens=800,
    api_key=os.getenv("OPENROUTER_API_KEY", ""),
    base_url="https://openrouter.ai/api/v1",
)


# ---------------- LangGraph workflow (from the notebook) ----------------
class State(TypedDict, total=False):
    product_name: str
    basic_description: str
    features_benefits: str
    target_audience: str
    seo_keywords: str
    marketing_message: str
    final_description: str
    quality_score: int
    improvements: int


def generate_basic_description(state: State):
    r = llm.invoke([SystemMessage(content="You generate short product descriptions."),
                    HumanMessage(content=f"Write a brief description of '{state['product_name']}'.")])
    return {"basic_description": r.content}


def add_features(state: State):
    return {"features_benefits": llm.invoke(
        f"List key features and benefits:\n{state['basic_description']}").content}


def identify_audience(state: State):
    return {"target_audience": llm.invoke(
        f"Who is the ideal target audience for this product?\n{state['basic_description']}").content}


def generate_seo_keywords(state: State):
    return {"seo_keywords": llm.invoke(
        f"Generate SEO keywords for this product:\n{state['basic_description']}").content}


def create_marketing_message(state: State):
    combined = (f"Features:\n{state['features_benefits']}\n\n"
                f"Audience:\n{state['target_audience']}\n\nSEO:\n{state['seo_keywords']}")
    return {"marketing_message": llm.invoke(
        f"Create a compelling marketing message using:\n{combined}").content}


def polish_final_description(state: State):
    return {"final_description": llm.invoke(
        f"Polish and finalize:\n{state['marketing_message']}").content}


def evaluate_quality(state: State):
    return {"quality_score": random.randint(3, 7)}  # simulated, as in the notebook


def improve_description(state: State):
    r = llm.invoke("Improve this product description to make it more persuasive:\n"
                   f"{state['final_description']}")
    return {"final_description": r.content, "improvements": state.get("improvements", 0) + 1}


def build_workflow():
    g = StateGraph(State)
    g.add_node("basic", generate_basic_description)
    g.add_node("features", add_features)
    g.add_node("audience", identify_audience)
    g.add_node("seo", generate_seo_keywords)
    g.add_node("marketing", create_marketing_message)
    g.add_node("final", polish_final_description)
    g.add_node("evaluate", evaluate_quality)
    g.add_node("improve", improve_description)
    g.add_edge(START, "basic")
    for n in ("features", "audience", "seo"):
        g.add_edge("basic", n)
    g.add_edge(["features", "audience", "seo"], "marketing")
    g.add_edge("marketing", "final")
    g.add_edge("final", "evaluate")
    g.add_conditional_edges(
        "evaluate",
        lambda s: "improve" if s["quality_score"] < 6 and s.get("improvements", 0) < MAX_IMPROVEMENTS else "end",
        {"improve": "improve", "end": END})
    g.add_edge("improve", "evaluate")
    return g.compile()


workflow = build_workflow()


def run_workflow(product_name: str) -> dict:
    if not os.getenv("OPENROUTER_API_KEY"):
        raise RuntimeError("OPENROUTER_API_KEY is not set")
    return workflow.invoke({"product_name": product_name, "improvements": 0})


# ---------------- FastAPI ----------------
class ProductRequest(BaseModel):
    product_name: str = Field(min_length=1, max_length=200, examples=["Smart Water Bottle"])


api = FastAPI(title="Product Description Agent")


@api.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/ui")


@api.get("/health")
def health():
    return {"status": "ok"}


@api.post("/generate")
def generate(request: ProductRequest):
    try:
        return run_workflow(request.product_name)
    except Exception as exc:
        raise HTTPException(502, f"Workflow failed: {exc}")


# ---------------- Gradio UI ----------------
STEPS = {
    "basic": "Drafting the basic description",
    "features": "Analyzing features, audience and SEO",
    "audience": "Analyzing features, audience and SEO",
    "seo": "Analyzing features, audience and SEO",
    "marketing": "Writing the marketing message",
    "final": "Polishing the final description",
    "evaluate": "Scoring quality",
    "improve": "Improving the description",
}
EMPTY_BADGES = ""


def badges(score, revisions) -> str:
    colour = ("#e6f6ec", "#15803d") if score >= 6 else ("#fff4e0", "#b45309")
    pill = ("display:inline-block;padding:10px 18px;border-radius:999px;"
            "font-weight:700;margin-right:10px;background:%s;color:%s")
    return (f"<div><span style=\"{pill % colour}\">Quality score: {score}</span>"
            f"<span style=\"{pill % ('#efe6ff', '#6d28d9')}\">Revisions: {revisions}</span></div>")


def ui_generate(product_name: str):
    if not product_name.strip():
        raise gr.Error("Enter a product name.")
    if not os.getenv("OPENROUTER_API_KEY"):
        raise gr.Error("OPENROUTER_API_KEY is not set")
    state: dict = {}
    yield ("*Working on it...*", EMPTY_BADGES, "", "", "", "", "Starting...")
    try:
        for update in workflow.stream({"product_name": product_name, "improvements": 0},
                                      stream_mode="updates"):
            for node, values in update.items():
                state.update(values or {})
                yield ("*Working on it...*", EMPTY_BADGES, "", "", "", "",
                       f"{STEPS.get(node, node)}...")
    except Exception as exc:
        raise gr.Error(str(exc))
    yield (state["final_description"], badges(state["quality_score"], state.get("improvements", 0)),
           state["features_benefits"], state["target_audience"], state["seo_keywords"],
           state["marketing_message"], "Done")


def clear_all():
    return "", "*Your description will appear here.*", EMPTY_BADGES, "", "", "", "", ""


THEME = gr.themes.Soft(
    primary_hue="purple", neutral_hue="slate",
    font=[gr.themes.GoogleFont("Montserrat"), "ui-sans-serif", "sans-serif"],
)
CSS = """
.gradio-container {max-width: 1150px !important; margin: auto;}
#hero {background: linear-gradient(135deg, #2a1065 0%, #6d3fc4 100%);
       border-radius: 24px; padding: 40px 48px; margin-bottom: 16px;}
#hero h1 {color: #fff; font-size: 2.6rem; font-weight: 800; margin: 0 0 8px;}
#hero p {color: #e9ddff; font-size: 1.05rem; margin: 0;}
#go {font-weight: 700; border: none;}
#go:focus, #go:focus-visible {outline: none !important;
                              box-shadow: 0 0 0 3px rgba(168, 85, 247, .35) !important;}
#result {border: 1px solid #e4d9f7; border-radius: 18px; padding: 8px 24px 20px;
         box-shadow: 0 6px 24px rgba(109, 63, 196, .10); background: #fff;}
#result h3.card-title {color: #6d28d9; margin: 14px 0 4px;}
#status {color: #6d28d9; font-weight: 600; min-height: 28px;}
"""

with gr.Blocks(title="Product Description Studio") as demo:
    gr.HTML("<div id='hero'><h1>Product Description Studio</h1>"
            "<p>Turn a product name into listing copy with features, audience "
            "insights, and SEO keywords.</p></div>")
    with gr.Row():
        with gr.Column(scale=2):
            name = gr.Textbox(label="Product name", placeholder="Smart Water Bottle")
            with gr.Row():
                btn = gr.Button("Generate description", variant="primary", size="lg",
                                elem_id="go", scale=3)
                clear = gr.Button("Clear", size="lg", scale=1)
            status = gr.Markdown(elem_id="status")
            gr.Examples(["Smart Water Bottle", "Noise-Cancelling Headphones",
                         "Ergonomic Standing Desk"], inputs=name, label="Try an example")
            badge_box = gr.HTML(EMPTY_BADGES)
        with gr.Column(scale=3, elem_id="result"):
            gr.HTML("<h3 class='card-title'>Final description</h3>")
            final = gr.Markdown(value="*Your description will appear here.*")
    with gr.Accordion("Workflow details", open=False):
        with gr.Tabs():
            with gr.Tab("Features"):
                features = gr.Markdown()
            with gr.Tab("Audience"):
                audience = gr.Markdown()
            with gr.Tab("SEO keywords"):
                seo = gr.Markdown()
            with gr.Tab("Marketing message"):
                marketing = gr.Markdown()
    outputs = [final, badge_box, features, audience, seo, marketing, status]
    btn.click(ui_generate, name, outputs)
    name.submit(ui_generate, name, outputs)
    clear.click(clear_all, None, [name, final, badge_box, features, audience, seo, marketing, status])

# One app serves both: /docs and /generate (API), /ui (Gradio). "/" redirects to /ui.
app = gr.mount_gradio_app(api, demo, path="/ui", theme=THEME, css=CSS)


def _log_public_url() -> None:
    """Log the EC2 public IPv4 URL so it's clickable in uvicorn logs."""
    import logging
    import urllib.request

    if platform.system() != "Linux":
        return

    logger = logging.getLogger("uvicorn.error")
    try:
        token_req = urllib.request.Request("http://169.254.169.254/latest/api/token")
        token_req.add_header("X-aws-ec2-metadata-token-ttl-seconds", "21600")
        with urllib.request.urlopen(token_req, timeout=1) as resp:
            token = resp.read().decode()
        ip_req = urllib.request.Request("http://169.254.169.254/latest/meta-data/public-ipv4")
        ip_req.add_header("X-aws-ec2-metadata-token", token)
        with urllib.request.urlopen(ip_req, timeout=1) as resp:
            public_ip = resp.read().decode()
        logger.info("Open the app at http://%s:8000/ui/", public_ip)
    except Exception:
        pass


_log_public_url()
