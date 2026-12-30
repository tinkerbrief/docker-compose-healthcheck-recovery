FROM python:3.12.12-slim-bookworm
WORKDIR /opt/experiment
COPY app/ app/
ENV PYTHONUNBUFFERED=1
USER 65532:65532
EXPOSE 8000
CMD ["python", "-m", "app.server"]
