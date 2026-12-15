FROM python:3.12-slim
WORKDIR /app
COPY smarter_reborn/ smarter_reborn/
USER 10001:10001
ENTRYPOINT ["python", "-B", "-m", "smarter_reborn"]
CMD ["--loop"]
