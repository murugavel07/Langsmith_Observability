import logging

from fastapi import FastAPI, HTTPException

from app import config
from app.graph import build_workflow
from app.schemas import ProductRequest, ProductResponse

logger = logging.getLogger("uvicorn.error")
app = FastAPI(title="Product Description Agent")
workflow = build_workflow()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/generate", response_model=ProductResponse)
def generate(request: ProductRequest):
    if not config.OPENROUTER_API_KEY:
        raise HTTPException(500, "OPENROUTER_API_KEY is not set")
    try:
        return workflow.invoke({"product_name": request.product_name, "improvements": 0})
    except Exception:
        logger.exception("Workflow failed")
        raise HTTPException(502, "Workflow failed. Check the server logs.")
