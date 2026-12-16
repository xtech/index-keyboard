PYTHON ?= python3
NODE ?= node

.PHONY: check check-design check-audio check-preview check-hardware

# These checks run offline using the files in a fresh checkout.
check: check-design check-audio check-preview

check-design:
	$(PYTHON) keyboard/tools/test_bom.py
	$(PYTHON) keyboard/tools/check.py --no-kicad

check-audio:
	mkdir -p build/audio
	$(CC) -std=c11 -O2 -Wall -Wextra -Werror firmware/audio/audio.c firmware/audio/test.c -lm -o build/audio/test
	build/audio/test

check-preview:
	$(NODE) preview/check.cjs

# Requires KiCad 10 and the Python packages in requirements.txt.
check-hardware:
	$(PYTHON) keyboard/tools/check.py
	$(PYTHON) case/verify_fit.py
	$(PYTHON) case/mockup/check.py
