# Pinned by digest for a reproducible, tamper-evident base (update deliberately).
FROM python:3.14-slim@sha256:cea0e6040540fb2b965b6e7fb5ffa00871e632eef63719f0ea54bca189ce14a6

# amark is not published to PyPI yet; install it straight from its repo.
# Pin to a tag or commit (e.g. @v0.1.0) once releases exist.
# git is required by pip to clone the source and is not in the slim image.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir "git+https://github.com/architecture-markup/amark.git"

WORKDIR /work

ENTRYPOINT ["amark"]
