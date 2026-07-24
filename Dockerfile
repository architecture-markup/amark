# Base pinned by digest for a reproducible, tamper-evident build (update deliberately).
# Stage 1 builds the wheel; the published image holds only Python, PyYAML and amark.
FROM python:3.14-slim@sha256:cea0e6040540fb2b965b6e7fb5ffa00871e632eef63719f0ea54bca189ce14a6 AS build

WORKDIR /src
COPY requirements-dist.txt pyproject.toml README.md LICENSE ./
COPY src src

# Pinned, hash-checked build toolchain (SC-5); --no-isolation keeps the build
# from fetching an unpinned backend.
RUN pip install --no-cache-dir --require-hashes -r requirements-dist.txt \
    && python -m build --wheel --no-isolation --outdir /dist

FROM python:3.14-slim@sha256:cea0e6040540fb2b965b6e7fb5ffa00871e632eef63719f0ea54bca189ce14a6

COPY requirements-pinned.txt /tmp/
COPY --from=build /dist /tmp/dist

# Install the pinned, hash-checked dependency set first (SC-5), then amark itself
# without letting pip resolve anything.
RUN pip install --no-cache-dir --require-hashes -r /tmp/requirements-pinned.txt \
    && pip install --no-cache-dir --no-deps --no-index /tmp/dist/*.whl \
    && rm -rf /tmp/requirements-pinned.txt /tmp/dist

# Drop privileges: the entrypoint only reads the (untrusted) repo mounted at /app,
# so it never needs root.
RUN useradd --create-home --uid 10001 amark
USER amark
WORKDIR /app

ENTRYPOINT ["python", "-m", "amark.cli"]
