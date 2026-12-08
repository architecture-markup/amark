IMAGE_NAME=architecture-catalog

.PHONY: build validate scan

build:
	docker build -t $(IMAGE_NAME) .

validate:
	docker run --rm -v "$(CURDIR):/work" $(IMAGE_NAME) validate .

scan:
	docker run --rm -v "$(CURDIR):/work" $(IMAGE_NAME) scan .
