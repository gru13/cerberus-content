# The digests keep both base images the same for each build.
FROM node:26-slim@sha256:a74d637856659a6f5bb7e8e815a0c9c0be1901711ae0d0279c1e8a53e8d0c27e AS web
COPY web/package.json web/package-lock.json /
RUN npm ci --no-audit --no-fund

FROM python:3.14-slim@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0

# Cerberus needs `patch` in the container. The base image has ls, grep, find, and cat.
# Node needs `libatomic1`.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends libatomic1 patch \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home runner

# Install packages here, because the container has no network later.
WORKDIR /workspace
COPY api/requirements.txt api/
RUN pip install --no-cache-dir --require-hashes --requirement api/requirements.txt

# The web packages stay outside /workspace, because Cerberus copies that folder for each run.
# Node also finds them there: it looks for node_modules in every folder above the file.
COPY --from=web /usr/local/bin/node /usr/local/bin/node
COPY --from=web /node_modules /node_modules
ENV PATH=/node_modules/.bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1

# The project runs as a normal user, not as root.
COPY --chown=runner . .
RUN chown runner /workspace /workspace/api
USER runner
