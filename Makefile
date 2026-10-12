.PHONY: test migrate check-migrations up down freeze-check secret-scan help

help:
	@echo "BizCrew AI Automation Targets:"
	@echo "  make test             - Run complete verified test suite (one command)"
	@echo "  make migrate          - Apply all versioned database migrations (V001..V005)"
	@echo "  make check-migrations - Check if any database migrations are pending"
	@echo "  make freeze-check     - Verify all 16 benchmark and evaluation hashes against manifest"
	@echo "  make secret-scan      - Run secret scanner audit on tracked files"
	@echo "  make up               - Start PostgreSQL and Mailpit via docker compose"
	@echo "  make down             - Stop Docker containers"

test:
	python scripts/run_tests.py

migrate:
	python scripts/migrate.py

check-migrations:
	python scripts/migrate.py --check

freeze-check:
	python -c "import json, hashlib, pathlib, sys; manifest = json.loads(pathlib.Path('results/phase5c/dev_calibration/experiment_freeze_manifest.json').read_text()); mismatches = [p for p, h in manifest.items() if not pathlib.Path(p).exists() or hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest() != h]; sys.exit(1 if mismatches else 0)"

secret-scan:
	pytest tests/test_credentials_and_config.py

up:
	docker compose up -d

down:
	docker compose down
