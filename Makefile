# "make" builds build/whitepaper.pdf in Docker. Nothing but Docker and make is needed on the host.
IMAGE := ptp-whitepaper-build
RUN   := docker run --rm --network none --user $(shell id -u):$(shell id -g) -v "$(CURDIR)":/work $(IMAGE)
.PHONY: pdf image inside analysis clean
pdf: image
	$(RUN)
image:
	docker build -q -t $(IMAGE) - < Dockerfile
analysis: image                      # only numbers and figures
	$(RUN) make build/numbers.tex
clean:
	rm -rf build
# ---- runs inside the container
inside: build/whitepaper.pdf
build/numbers.tex: analysis/analyse.py $(wildcard data/* data/recorded/*)
	mkdir -p build
	python3 analysis/analyse.py data build
build/whitepaper.pdf: whitepaper.tex code-version.tex references.bib $(wildcard sections/*.tex) build/numbers.tex
	latexmk -pdf -interaction=nonstopmode -halt-on-error -outdir=build whitepaper.tex
