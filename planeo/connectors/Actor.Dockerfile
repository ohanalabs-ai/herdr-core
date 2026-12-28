FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
COPY --chmod=0444 actor.py legacy.py gateway.py /app/
USER 65532:65532
ENTRYPOINT ["/usr/local/bin/python3", "-EsB", "/app/actor.py", "serve"]
