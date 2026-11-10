FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN pip install flask
EXPOSE 6023 5000
CMD ["python", "server.py"]