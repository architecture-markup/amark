IMAGE_NAME=amark
PYTHON?=python3

.PHONY: build test scan validate verify clean binary release

# Same checks as CI, using source directly and the current Python environment.
verify:
	PYTHONPATH=src $(PYTHON) -m unittest discover -s tests
	$(PYTHON) scripts/check_release.py
	PYTHONPATH=src $(PYTHON) -m amark.cli validate --strict . -q
	PYTHONPATH=src $(PYTHON) -m amark.cli validate --strict samples -q

build:
	docker build -t $(IMAGE_NAME) .

# Standalone executable (no Python needed to run it). Output: dist/amark[.exe].
binary:
	$(PYTHON) scripts/build_binary.py

# Check release metadata, then create and push the tag; CI builds and publishes.
# Usage: make release TAG=v0.1.0
release:
	@test -n "$(TAG)" || { echo "usage: make release TAG=vX.Y.Z" >&2; exit 2; }
	$(PYTHON) scripts/release.py $(TAG)

scan:
	docker run --rm --entrypoint sh -v "$(CURDIR):/app" $(IMAGE_NAME) -c "cd /app && PYTHONPATH=src python -m amark.cli scan ."

validate:
	docker run --rm --entrypoint sh -v "$(CURDIR):/app" $(IMAGE_NAME) -c "cd /app && PYTHONPATH=src python -m amark.cli validate --strict ."

test:
	docker run --rm --entrypoint sh -v "$(CURDIR):/app" $(IMAGE_NAME) -c "cd /app && PYTHONPATH=src python -m unittest discover -s tests -v"

clean:
	rm -rf __pycache__ build dist *.egg-info
