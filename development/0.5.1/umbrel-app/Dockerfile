FROM python:3.11-alpine

# Needed for real network probing (ping, ip neigh)
RUN apk add --no-cache iputils iproute2

WORKDIR /app

# App is stdlib-only (no pip deps)
COPY app/backend ./app/backend
COPY app/frontend ./app/frontend

ENV SMARTER_HOST=0.0.0.0
ARG RELEASE=development
ARG REVIEW_MARKER=""
ENV SMARTER_BUILD_ID=${RELEASE}
ENV SMARTER_PORT=8080
ENV SMARTER_REVIEW_MARKER=${REVIEW_MARKER}
ENV SMARTER_DB=/data/smarter-reborn.db
ENV SMARTER_POLL_SECONDS=30

EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=5s --start-period=10s CMD python -c "import os,urllib.request,json; assert json.load(urllib.request.urlopen('http://127.0.0.1:'+os.environ['SMARTER_PORT']+'/api/health',timeout=3))['ok']"

CMD ["python", "-u", "app/backend/main.py"]
