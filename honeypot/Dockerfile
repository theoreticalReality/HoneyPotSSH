FROM python:3.12-slim
WORKDIR /app
COPY python_libs.txt ./
RUN pip install --no-cache-dir -r python_libs.txt
COPY honeypot/server.py honeypot/logger.py honeypot/shell.py honeypot/host_rsa ./
EXPOSE 6023
CMD ["python", "-u", "server.py"]