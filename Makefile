.PHONY: help dev api web prod prod-api prod-web health stop

help:
	@echo 'Development:  make -j2 dev  (simulator LED adapter, Vite dev server)'
	@echo 'Production:   make prod     (Pi LED adapter, build + Vite preview server)'
	@echo 'Development:  make api      (Run api server in dev mode)'
	@echo '              make health   (check the API health endpoint)'

dev: api web

api:
	PYTHONPATH=src python -m uvicorn birdquiz.api.app:app --host 127.0.0.1 --port 8000 --reload

web:
	cd web && npm run dev

prod:
	$(MAKE) -j2 prod-api prod-web

prod-api:
	APP_ENV=production PYTHONPATH=src python -m uvicorn birdquiz.api.app:app --host 127.0.0.1 --port 8000

prod-web:
	cd web && npm run build && npm run preview -- --host 127.0.0.1 --port 4173

health:
	@curl --fail --show-error http://127.0.0.1:8000/api/health

stop:
	-fuser -k 8000/tcp 2>/dev/null