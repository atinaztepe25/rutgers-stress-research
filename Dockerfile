FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PORT=8501 DATA_DIR=/data
EXPOSE 8501
VOLUME ["/data"]
CMD ["python", "server.py"]
