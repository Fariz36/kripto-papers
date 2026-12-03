SHELL := /bin/bash
PY := python3
BUILD := build
P1 := 01-browser-password-at-rest
P2 := 02-group-key-latency
P3 := 03-private-fraud-lookup

.PHONY: all p1 p2 p3 lint refs check clean tools

all: p1 p2 p3

p1:
	@mkdir -p $(BUILD)
	cd papers/$(P1) && tectonic -X compile main.tex
	cp papers/$(P1)/main.pdf $(BUILD)/p1.pdf
	@echo "built $(BUILD)/p1.pdf"

p2:
	@mkdir -p $(BUILD)
	cd papers/$(P2) && tectonic -X compile main.tex
	cp papers/$(P2)/main.pdf $(BUILD)/p2.pdf
	@echo "built $(BUILD)/p2.pdf"

p3:
	@mkdir -p $(BUILD)
	cd papers/$(P3) && tectonic -X compile main.tex
	cp papers/$(P3)/main.pdf $(BUILD)/p3.pdf
	@echo "built $(BUILD)/p3.pdf"

lint:
	$(PY) shared/tools/prose_lint.py --all

refs:
	$(PY) shared/tools/check_refs.py --all

check: p1 p2 p3
	$(PY) shared/tools/check_paper.py papers/$(P1)/main.tex --pdf $(BUILD)/p1.pdf
	$(PY) shared/tools/check_paper.py papers/$(P2)/main.tex --pdf $(BUILD)/p2.pdf
	$(PY) shared/tools/check_paper.py papers/$(P3)/main.tex --pdf $(BUILD)/p3.pdf
	$(PY) shared/tools/prose_lint.py --all
	$(PY) shared/tools/check_refs.py --all

tools:
	@if [ ! -d shared/tools/unslop ]; then \
		git clone --depth 1 https://github.com/theclaymethod/unslop.git shared/tools/unslop; \
	fi
	@echo "unslop ready at shared/tools/unslop"
	@echo "run: $(PY) shared/tools/prose_lint.py --all --unslop shared/tools/unslop"

clean:
	rm -rf $(BUILD)
	rm -f papers/*/main.pdf papers/*/main.aux papers/*/main.bbl papers/*/main.blg papers/*/main.log papers/*/main.out
