LOCAL_DATABASE_URL := postgresql://gym:gym@127.0.0.1:5433/gym_tracker

USER_ID ?= demo

.PHONY: db-up db-down migrate backend-local temp-app
db-up:
	docker compose up -d --wait db
	cd backend && DATABASE_URL='$(LOCAL_DATABASE_URL)' DATABASE_URL_UNPOOLED='$(LOCAL_DATABASE_URL)' uv run alembic upgrade head

db-down:
	docker compose stop db

migrate:
	cd backend && uv run alembic upgrade head

backend-local:
	cd backend && DATABASE_URL='$(LOCAL_DATABASE_URL)' DATABASE_URL_UNPOOLED='$(LOCAL_DATABASE_URL)' uv run fastapi dev

# The whole app on a throwaway database, without Clerk. USER_ID=new starts before onboarding.
temp-app:
	cd backend && uv run python -m tests.temp_app --user $(USER_ID)
