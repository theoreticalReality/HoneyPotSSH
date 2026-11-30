FROM python:3.12-slim
WORKDIR /app
COPY python_libs.txt .
RUN pip install --no-cache-dir -r python_libs.txt
COPY . .
EXPOSE 6023 5000
CMD ["python", "-u", "server.py"]