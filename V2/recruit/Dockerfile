FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV DB_PATH=/data/portal.db UPLOAD_DIR=/data/uploads DATA_DIR=/data BEHIND_PROXY=1 COOKIE_SECURE=1
VOLUME /data
EXPOSE 8000
CMD ["gunicorn", "-b", "0.0.0.0:8000", "-w", "3", "--threads", "2", "wsgi:app"]
