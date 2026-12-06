FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
RUN groupadd --system app && useradd --system --gid app app
COPY server.py ./
USER app
EXPOSE 8080
CMD ["python", "server.py"]
