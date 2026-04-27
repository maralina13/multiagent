FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV LLM_MODE=mock

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY skills ./skills
COPY memory ./memory
COPY evals ./evals
COPY prompts ./prompts
COPY schemas ./schemas
COPY scripts ./scripts
COPY docs ./docs
COPY examples ./examples
COPY README.md .

RUN mkdir -p logs reports evals/results artifacts

CMD ["python", "-m", "app.main"]
