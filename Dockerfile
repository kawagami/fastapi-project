FROM python:3.9-slim

WORKDIR /api

COPY api/requirements.txt /api/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY api /api

CMD ["uvicorn", "main:api", "--host", "0.0.0.0", "--port", "8000", "--reload"]
