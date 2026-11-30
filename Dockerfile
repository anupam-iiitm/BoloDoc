FROM python:3.12-slim
WORKDIR /srv
COPY app/ /srv/
ENV PORT=8080 PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["python", "server.py"]
