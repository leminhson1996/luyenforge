# Sandbox image for graded code exercises. No network at run time.
FROM python:3.12-slim
RUN pip install --no-cache-dir "numpy>=2.1,<3" "pytest>=8,<10" \
 && useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin runner
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 10001:10001
WORKDIR /work
