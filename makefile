
.ONESHELL:
.SILENT:


test:
	poetry run pytest -s --disable-warnings

service:
	poetry run uvicorn darma_backend:application --host 0.0.0.0 --port 5004 --reload

deploy-prod:
	set -e; \
	IMAGE_TAG=$$( \
		gcloud artifacts tags list \
			--package=darma \
			--location=us \
			--repository=darma-backend \
			2>&1 | grep -Eo '^[0-9]+' | sort -n | tail -n 1 \
	); \
	IMAGE_NAME=$$( echo \
		us-docker.pkg.dev/darma-prod/darma-backend/darma:$${IMAGE_TAG} \
	); \
	gcloud run deploy darma \
	--image=$${IMAGE_NAME} \
	--project darma-prod \
	--region=us-central1 \
	--min-instances 1 \
	--max-instances 5 \
	--memory 2Gi \
	--cpu 1 \
	--timeout 30 \
	--concurrency 5 \
	--allow-unauthenticated

image:
	set -e; \
	IMAGE_TAG=$$( \
		gcloud artifacts tags list \
			--package=darma \
			--location=us \
			--repository=darma-backend \
			2>&1 | grep -Eo '^[0-9]+' | sort -n | tail -n 1 \
	); \
	NEW_IMAGE_TAG=$$(($${IMAGE_TAG} + 1)); \
	IMAGE_NAME=$$( echo \
		us-docker.pkg.dev/darma-prod/darma-backend/darma:$${NEW_IMAGE_TAG} \
	); \
	gcloud builds submit --tag $${IMAGE_NAME}; \
	echo "Successfully built Docker Image:"; \
	echo "$${IMAGE_NAME}"; \
	echo "";

container:
	set -e; \
	IMAGE_TAG=$$( \
		gcloud artifacts tags list \
			--package=darma \
			--location=us \
			--repository=darma-backend \
			2>&1 | grep -Eo '^[0-9]+' | sort -n | tail -n 1 \
	); \
	IMAGE_NAME=$$( echo \
		us-docker.pkg.dev/darma-prod/darma-backend/darma:$${IMAGE_TAG} \
	); \
	docker run --rm -it \
		-v $(PWD):/home/pkg_dev/app \
		-v ~/.gitconfig:/home/pkg_dev/.gitconfig \
		-v ~/.ssh/id_rsa:/home/pkg_dev/.ssh/id_rsa \
		-v ~/.config/gcloud:/home/pkg_dev/.config/gcloud \
		-e GOOGLE_CLOUD_PROJECT=darma-prod \
		-e IN_DEV=True \
		-e IN_PRODUCTION=False \
		-p 5004:5004 \
		--entrypoint poetry $${IMAGE_NAME} run bash
