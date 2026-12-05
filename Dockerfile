# The same checks run locally and in Jenkins:  docker build --target check .
FROM ghcr.io/home-assistant/hassfest AS hassfest
COPY . /github/workspace
RUN /usr/src/homeassistant/script/hassfest/docker/entrypoint.sh

FROM python:3.14-alpine AS check
RUN pip install --no-cache-dir ruff==0.15.0
WORKDIR /app
# Copying from the hassfest stage makes the build run it.
COPY --from=hassfest /github/workspace .
RUN ruff check --no-cache . \
 && ruff format --no-cache --check . \
 && python scripts/validate.py \
 && python -m unittest discover -s scripts

FROM check AS release
USER nobody
CMD ["python", "scripts/release.py"]
