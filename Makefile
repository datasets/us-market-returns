.PHONY: data validate

all: data

data:
	python3 scripts/process.py

validate:
	python3 -m pip install --quiet frictionless
	python3 -m frictionless validate datapackage.json
