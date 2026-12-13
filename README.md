# Product Description Agent

A FastAPI service that runs a LangGraph workflow to write product descriptions, with optional LangSmith tracing.

## Workflow

1. Write a basic description
2. In parallel: features and benefits, target audience, SEO keywords
3. Combine them into a marketing message
4. Polish the final description
5. Score it, and improve it while the score is below 6 (maximum 3 times by default)

The quality score is simulated with a random number (3 to 7).

## Project structure

    app/
      main.py      FastAPI app and endpoints
      graph.py     LangGraph workflow
      nodes.py     Workflow steps and prompts
      state.py     Workflow state
      schemas.py   Request and response models
      llm.py       Model setup (OpenRouter)
      config.py    Settings from environment variables

## Run locally

Requires Conda (or any Python 3.12) and an OpenRouter API key.

    git clone https://github.com/murugavel07/Langsmith_Observability.git
    cd Langsmith_Observability
    conda create -n product-agent python=3.12 -y
    conda activate product-agent
    python -m pip install -r requirements.txt
    cp .env.example .env

Add your `OPENROUTER_API_KEY` to `.env`, then start the server:

    python -m uvicorn app.main:app --env-file .env --reload

Open http://127.0.0.1:8000/docs to try the API.

## API

| Method | Path        | Purpose                        |
|--------|-------------|--------------------------------|
| GET    | `/health`   | Health check                   |
| POST   | `/generate` | Generate a product description |

    curl -X POST http://127.0.0.1:8000/generate \
      -H "Content-Type: application/json" \
      -d '{"product_name": "Smart Water Bottle"}'

## LangSmith tracing (optional)

Set these in `.env` and restart the server:

    LANGSMITH_TRACING=true
    LANGSMITH_API_KEY=your-langsmith-key
    LANGSMITH_PROJECT=langgraph-product-agent

For a non-US LangSmith account, also set `LANGSMITH_ENDPOINT` (for example `https://apac.api.smith.langchain.com`).

## Run with Docker (optional)

    docker compose up --build
