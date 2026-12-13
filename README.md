# Product Description Agent

    cp .env.example .env      # then add your OpenRouter key
    docker compose up --build

Docs: http://localhost:8000/docs

    curl -X POST http://localhost:8000/generate \
      -H "Content-Type: application/json" \
      -d '{"product_name": "Smart Water Bottle"}'

Stop: Ctrl+C, then `docker compose down`
