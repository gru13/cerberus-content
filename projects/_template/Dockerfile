# The digest keeps the base image the same for each build.
FROM python:3.14-slim@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0

# Cerberus needs `patch` in the container. The base image has ls, grep, find, and cat.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends patch \
    && rm -rf /var/lib/apt/lists/*

# Install packages here, because the container has no network later.
WORKDIR /workspace
COPY requirements.txt .
RUN pip install --no-cache-dir --require-hashes --requirement requirements.txt

# The project runs as a normal user, not as root.
RUN useradd --create-home runner && chown runner /workspace
COPY --chown=runner . .
USER runner
