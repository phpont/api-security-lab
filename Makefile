.PHONY: up down reset logs ps test lint smoke

up:
	docker compose up -d --build

down:
	docker compose down

reset:
	docker compose down -v --remove-orphans

logs:
	docker compose logs -f

ps:
	docker compose ps

test:
	docker compose exec vendorbridge-api pytest -q

lint:
	docker compose exec vendorbridge-api ruff check .

smoke:
	bash scripts/smoke.sh
