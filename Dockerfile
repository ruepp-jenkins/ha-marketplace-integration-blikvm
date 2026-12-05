# The same checks run locally and in Jenkins:  docker build --target check .
FROM ghcr.io/home-assistant/hassfest AS hassfest
COPY . /github/workspace
RUN /usr/src/homeassistant/script/hassfest/docker/entrypoint.sh

FROM python:3.14-slim AS check
# Pins Home Assistant as well.
RUN pip install --no-cache-dir pytest-homeassistant-custom-component==0.13.375 ruff==0.15.0
# The camera component needs its own requirements, in the versions Home Assistant pins.
RUN python -c "import json, pathlib, homeassistant as ha; \
    manifest = pathlib.Path(ha.__path__[0], 'components/camera/manifest.json'); \
    print(*json.loads(manifest.read_text())['requirements'], sep='\n')" > /tmp/camera.txt \
 && pip install --no-cache-dir -r /tmp/camera.txt
WORKDIR /app
# Copying from the hassfest stage makes the build run it.
COPY --from=hassfest /github/workspace .
RUN ruff check --no-cache . \
 && ruff format --no-cache --check . \
 && python scripts/validate.py \
 && python -m unittest discover -s scripts \
 && python -m pytest -q -p no:cacheprovider

FROM check AS release
USER nobody
CMD ["python", "scripts/release.py"]
