import os
import sys
import urllib.request
from pathlib import Path
from unittest.mock import MagicMock

# Ensure the project root is on sys.path so `python app/ui.py` works
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Shim for distutils, removed from Python 3.12 stdlib but required by Gradio 3.x
if "distutils" not in sys.modules:
    _distutils = MagicMock()
    _distutils.version.StrictVersion = lambda v: v
    sys.modules["distutils"] = _distutils
    sys.modules["distutils.version"] = _distutils.version

import gradio as gr
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()


def detect_server_name():
    """Detect EC2 via metadata service; bind to local IPv4 on EC2, 127.0.0.1 locally.

    Returns the actual private IPv4 on EC2 (so Gradio knows localhost is accessible
    and external traffic via the public IP/security group still reaches the app),
    or 127.0.0.1 for local development.
    """
    try:
        local_ip = urllib.request.urlopen(
            "http://169.254.169.254/latest/meta-data/local-ipv4", timeout=2
        ).read().decode().strip()
        return local_ip
    except Exception:
        return "127.0.0.1"


from app.graph import build_workflow
from app import config

# Initialize workflow
workflow = build_workflow()

def generate_description(product_name):
    if not product_name:
        return "Please enter a product name.", "", "", ""

    # Show loading state while workflow runs
    generate_btn.interactive = False
    generate_btn.value = "Generating..."
    yield (
        "⏳ Generating description...",
        0,
        0,
        "### Features & Benefits\n_Processing..._\n\n### Target Audience\n_Processing..._\n\n### SEO Keywords\n_Processing..._\n\n### Marketing Message\n_Processing..._"
    )

    try:
        inputs = {"product_name": product_name, "improvements": 0}
        result = workflow.invoke(inputs)

        generate_btn.interactive = True
        generate_btn.value = "Generate description"

        return (
            result.get("final_description", ""),
            result.get("quality_score", 0),
            result.get("improvements", 0),
            # Workflow details for the accordion
            f"### Features & Benefits\n{result.get('features_benefits', '')}\n\n"
            f"### Target Audience\n{result.get('target_audience', '')}\n\n"
            f"### SEO Keywords\n{result.get('seo_keywords', '')}\n\n"
            f"### Marketing Message\n{result.get('marketing_message', '')}"
        )
    except Exception as e:
        generate_btn.interactive = True
        generate_btn.value = "Generate description"
        yield f"Error: {str(e)}", 0, 0, f"<div class='error-alert'>Error: {str(e)}</div>"

# Custom CSS for the "Product Description Studio" look with light purple accent & enhanced cards
custom_css = """
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@400;700&family=Inter:wght@300;400;600&display=swap');

* { box-sizing: border-font; }

.header { text-align: center; background: linear-gradient(90deg, #4a154b, #6f2275, #883997); color: #ffffff !important; padding: 40px; border-radius: 15px; margin-bottom: 30px; box-shadow: 0 4px 15px rgba(111, 34, 117, 0.2); animation: gradient 8s ease infinite; }
@keyframes gradient { 0% { background-position: 0% 50%; } 50% { background-position: 100% 50%; } 100% { background-position: 0% 50%; } }
.header h1 { font-family: 'Playfair Display', serif; font-size: 3em; margin-bottom: 0.2em; color: #ffffff !important; }
.header p { font-family: 'Inter', sans-serif; font-size: 1.2em; opacity: 0.95; color: #f3e8f4 !important; }
.generate-btn { background-color: #6f2275 !important; color: white !important; font-family: 'Inter', sans-serif; font-size: 1.2em !important; height: 50px; border-radius: 8px !important; border: none !important; cursor: pointer; transition: all 0.2s ease; }
.generate-btn:hover { transform: translateY(-2px) scale(1.02); box-shadow: 0 8px 25px rgba(111, 34, 117, 0.4); }
.generate-btn:active { transform: translateY(1px); }
.stat-box { text-align: center; border: 1px solid #dcd0e5; padding: 15px; border-radius: 10px; background: #fdfbff; margin-top: 15px; box-shadow: 0 2px 8px rgba(0,0,0,0.03); transition: all 0.2s ease; }
.stat-box:hover { transform: translateY(-2px); box-shadow: 0 4px 16px rgba(0,0,0,0.05); }
.output-card { border: 1px solid #dcd0e5; padding: 20px; border-radius: 12px; background: #ffffff; box-shadow: 0 4px 12px rgba(111, 34, 117, 0.05); font-family: 'Inter', sans-serif; transition: all 0.2s ease; }
.output-card:hover { box-shadow: 0 6px 20px rgba(111, 34, 117, 0.1); }
.label-tag { background: #f3e8f4; color: #6f2275; padding: 4px 12px; border-radius: 6px; font-weight: bold; font-family: 'Inter', sans-serif; font-size: 0.85em; display: inline-block; margin-bottom: 8px; }
.example-btn { background: #f3e8f4 !important; color: #6f2275 !important; font-family: 'Inter', sans-serif; border: 1px solid #dcd0e5 !important; font-size: 0.9em !important; padding: 4px 10px !important; border-radius: 6px !important; cursor: pointer; transition: all 0.2s ease; }
.example-btn:hover { background: #d8c0e8 !important; transform: translateY(-1px); }
.example-btn:active { transform: translateY(1px); }
.error-alert { background: #fee2e2; border: 1px solid #fca5a5; color: #991b1b; padding: 15px; border-radius: 8px; margin: 10px 0; font-family: 'Inter', sans-serif; }
.success-badge { background: #d1f0c7; border: 1px solid #a3e68d; color: #166534; padding: 8px 16px; border-radius: 20px; font-family: 'Inter', sans-serif; font-size: 0.85em; margin: 5px; display: inline-block; }
"""

with gr.Blocks(title="Product Description Studio") as demo:
    # Header
    gr.HTML("""
        <div class="header">
            <h1>Product Description Studio</h1>
            <p>Turn a product name into listing copy with features, audience insights, and SEO keywords.</p>
        </div>
    """)

    with gr.Row():
        # Left Column: Inputs, Example Chips & Stats
        with gr.Column(scale=1):
            gr.HTML('<span class="label-tag">✨ Product name</span>')
            product_input = gr.Textbox(placeholder="e.g. Smart Watch", show_label=False)

            # Example quick-select buttons
            gr.HTML('<div style="font-size: 0.85em; color: #666; margin-bottom: 5px;">Quick examples:</div>')
            with gr.Row():
                ex_btn1 = gr.Button("Smart Watch", elem_classes="example-btn")
                ex_btn2 = gr.Button("Wireless Earbuds", elem_classes="example-btn")
                ex_btn3 = gr.Button("Ergonomic Chair", elem_classes="example-btn")

            generate_btn = gr.Button("Generate description", elem_classes="generate-btn")

            # Quality Score and Revisions in the left column with icons
            with gr.Row():
                with gr.Column(elem_classes="stat-box"):
                    gr.HTML('<span class="label-tag">🎯 Quality Score</span>')
                    score_output = gr.Number(show_label=False, interactive=False)
                with gr.Column(elem_classes="stat-box"):
                    gr.HTML('<span class="label-tag">🔄 Revisions</span>')
                    revisions_output = gr.Number(show_label=False, interactive=False)

        # Right Column: Main Output Card
        with gr.Column(scale=2, elem_classes="output-card"):
            gr.HTML('<span class="label-tag">📝 Final Generated Description</span>')
            final_output = gr.Markdown(label="Final description", show_label=False)

    # Workflow details (Accordion)
    with gr.Accordion("🔍 Workflow details (LangGraph Agent Steps)", open=False):
        details_output = gr.Markdown()

    # Click actions
    generate_btn.click(
        fn=generate_description,
        inputs=[product_input],
        outputs=[final_output, score_output, revisions_output, details_output]
    )

    # Example button click handlers
    ex_btn1.click(lambda: "Smart Watch", outputs=[product_input])
    ex_btn2.click(lambda: "Wireless Earbuds", outputs=[product_input])
    ex_btn3.click(lambda: "Ergonomic Chair", outputs=[product_input])

if __name__ == "__main__":
    # Dynamic IP: 0.0.0.0 on EC2 (binds all interfaces), 127.0.0.1 locally
    server_name = detect_server_name()
    demo.launch(server_name=server_name, server_port=7860, css=custom_css, title="Product Description Studio")
