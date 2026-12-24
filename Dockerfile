FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    QA_REPORT_DIR=/data/QAReports/api

WORKDIR /app

COPY Tools/requirements.txt /app/Tools/requirements.txt
RUN python -m pip install --no-cache-dir -r /app/Tools/requirements.txt

COPY Tools /app/Tools
COPY HtmlEditor/DT_GameDataTable /app/HtmlEditor/DT_GameDataTable

RUN mkdir -p /data/QAReports/api
VOLUME ["/data/QAReports"]

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"

CMD ["python", "-m", "uvicorn", "qa_service.app:app", "--app-dir", "/app/Tools", "--host", "0.0.0.0", "--port", "8000"]
