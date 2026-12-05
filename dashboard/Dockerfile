FROM python:3.12-slim
WORKDIR /app

COPY python_libs.txt ./
RUN pip install --no-cache-dir -r python_libs.txt

COPY dashboard/ ./dashboard
COPY honeypot/logger.py ./honeypot/
EXPOSE 5001
CMD ["flask", "--app", "dashboard.app", "run", "--host=0.0.0.0", "--port=5001"]