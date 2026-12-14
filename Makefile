# Atalhos para o fluxo de desenvolvimento em Docker.
.PHONY: up down logs build test lint seed shell migrate revision test-web lint-web gen-api shell-web

up:            ## Sobe banco + API + interface web em segundo plano
	docker compose up --build -d

down:          ## Derruba os serviços (mantém o volume do banco)
	docker compose down

logs:          ## Acompanha os logs da API
	docker compose logs -f api

build:         ## Reconstrói a imagem da API
	docker compose build api

test:          ## Executa a suíte de testes (não depende do banco)
	docker compose run --rm --no-deps api pytest -q

lint:          ## Verificação estática com ruff
	docker compose run --rm --no-deps api ruff check app tests

seed:          ## Popula/atualiza o catálogo (módulos, inversores, tarifas)
	docker compose run --rm api python -m app.cli seed

migrate:       ## Aplica as migrações pendentes
	docker compose run --rm api alembic upgrade head

revision:      ## Gera nova migração: make revision m="descricao"
	docker compose run --rm api alembic revision --autogenerate -m "$(m)"

shell:         ## Shell dentro do contêiner da API
	docker compose run --rm api sh

# --- Interface web -------------------------------------------------------------
test-web:      ## Testes do frontend (vitest)
	docker compose run --rm --no-deps web npm test

lint-web:      ## Lint + verificação de tipos do frontend
	docker compose run --rm --no-deps web sh -c "npm run lint && npm run typecheck"

gen-api:       ## Regenera os tipos TypeScript a partir do OpenAPI da API em execução
	docker compose run --rm -e API_URL=http://api:8000 web npm run gen:api

shell-web:     ## Shell dentro do contêiner do frontend
	docker compose run --rm --no-deps web sh
