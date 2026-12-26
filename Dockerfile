FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN --mount=type=bind,source=.,target=/src,ro \
    --mount=type=secret,id=ca_bundle,required=false \
    set -eu; \
    if test -r /run/secrets/ca_bundle; then export PIP_CERT=/run/secrets/ca_bundle; fi; \
    python -m pip install --only-binary=:all: --require-hashes --no-cache-dir -r /src/requirements.txt; \
    python -m pip check; \
    mkdir -p /app /data; \
    cp -R /src/server.py /src/docs /src/scripts /src/story /src/studio /src/forge /src/harbor /src/designkit /src/tests /src/web /app/; \
    if test -f /src/README.md; then cp /src/README.md /app/; fi; \
    chmod -R a+rX,go-w /app; \
    chown 10001:10001 /data
USER 10001:10001
WORKDIR /app
EXPOSE 8126
CMD ["python","server.py","--container","--db","/data/lab.sqlite3"]
