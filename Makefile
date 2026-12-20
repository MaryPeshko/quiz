.PHONY: help dev api web health stop

help:
	@echo 'Start the API and web development servers with: make -j2 dev'

dev: api web

api:
	PYTHONPATH=src python -m uvicorn birdquiz.api.app:app --host 127.0.0.1 --port 8000 --reload

web:
	cd web && npm run dev

health:
	@curl --fail --show-error http://127.0.0.1:8000/api/health

stop:
	-fuser -k 8000/tcp 2>/dev/null