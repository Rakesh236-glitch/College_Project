FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends g++ \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY run_web.py ./
COPY include/ ./include/
COPY src/ ./src/
COPY web/ ./web/
COPY data/routes.txt ./data/routes.txt

EXPOSE 10000

CMD ["python", "-u", "run_web.py"]
