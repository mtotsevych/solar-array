# syntax=docker/dockerfile:1.7


# Stage 1: builder — build the wheel from source

FROM python:3.13-slim AS builder

WORKDIR /build

# `build` is the only build-time dependency we need; the project itself is
# pure Python.
RUN pip install --no-cache-dir --upgrade pip "build>=1.2"

# Copy only what is required to build the distribution. Tests and examples
# are intentionally excluded from the wheel.
COPY pyproject.toml README.md ./
COPY src ./src

RUN python -m build --wheel --outdir /wheels


# Stage 2: runtime — minimal image that runs the example by default

FROM python:3.13-slim AS runtime

# Run as a non-root user.
RUN groupadd --system app \
 && useradd  --system --gid app --create-home --shell /bin/bash app

WORKDIR /app

# Install only the wheel built in the previous stage. No source tree, no
# build tooling — the runtime image stays small.
COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir /wheels/*.whl \
 && rm -rf /wheels

# The example script is not part of the installed package, so it has to be
# copied in separately.
COPY --chown=app:app examples ./examples

USER app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

CMD ["python", "examples/run_example.py"]


# Stage 3: dev — extends runtime with test deps and the test suite

FROM runtime AS dev

USER root

RUN pip install --no-cache-dir "pytest>=8.0" "pytest-cov>=5.0" "flake8>=7.0"

COPY --chown=app:app pyproject.toml ./pyproject.toml
COPY --chown=app:app .flake8 ./.flake8
COPY --chown=app:app tests ./tests
COPY --chown=app:app src ./src

USER app

CMD ["pytest"]
