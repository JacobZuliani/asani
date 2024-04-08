
.ONESHELL:
.SILENT:


test:
	poetry run pytest -s --disable-warnings

service:
	poetry run uvicorn asani_backend:application --host 0.0.0.0 --port 5004 --reload

deploy-test:
	set -e; \
	IMAGE_TAG=$$( \
		gcloud artifacts tags list \
			--package=asani \
			--location=us \
			--repository=asani-backend \
			2>&1 | grep -Eo '^[0-9]+' | sort -n | tail -n 1 \
	); \
	IMAGE_NAME=$$( echo \
		us-docker.pkg.dev/asani-help-test/asani-backend/asani:$${IMAGE_TAG} \
	); \
	gcloud run deploy asani \
	--image=$${IMAGE_NAME} \
	--project asani-help-test \
	--region=us-central1 \
	--set-env-vars IN_PRODUCTION=False \
	--min-instances 0 \
	--max-instances 5 \
	--memory 2Gi \
	--cpu 1 \
	--timeout 30 \
	--allow-unauthenticated

deploy-prod:
	set -e; \
	IMAGE_TAG=$$( \
		gcloud artifacts tags list \
			--package=asani \
			--location=us \
			--repository=asani-backend \
			2>&1 | grep -Eo '^[0-9]+' | sort -n | tail -n 1 \
	); \
	NEW_IMAGE_TAG=$$(($${IMAGE_TAG} + 1)); \
	IMAGE_NAME=$$( echo \
		us-docker.pkg.dev/asani-help-test/asani-backend/asani:$${NEW_IMAGE_TAG} \
	); \
	gcloud builds submit --tag $${IMAGE_NAME}; \
	echo "Successfully built Docker Image:"; \
	echo "$${IMAGE_NAME}"; \
	echo "";
	IMAGE_TAG=$$( \
		gcloud artifacts tags list \
			--package=asani \
			--location=us \
			--repository=asani-backend \
			2>&1 | grep -Eo '^[0-9]+' | sort -n | tail -n 1 \
	); \
	IMAGE_NAME=$$( echo \
		us-docker.pkg.dev/asani-help-prod/asani-backend/asani:$${IMAGE_TAG} \
	); \
	gcloud run deploy asani \
	--image=$${IMAGE_NAME} \
	--project asani-help-prod \
	--region=us-central1 \
	--min-instances 1 \
	--max-instances 5 \
	--memory 2Gi \
	--cpu 1 \
	--timeout 30 \
	--allow-unauthenticated

image:
	set -e; \
	IMAGE_TAG=$$( \
		gcloud artifacts tags list \
			--package=asani \
			--location=us \
			--repository=asani-backend \
			2>&1 | grep -Eo '^[0-9]+' | sort -n | tail -n 1 \
	); \
	NEW_IMAGE_TAG=$$(($${IMAGE_TAG} + 1)); \
	IMAGE_NAME=$$( echo \
		us-docker.pkg.dev/asani-help-test/asani-backend/asani:$${NEW_IMAGE_TAG} \
	); \
	gcloud builds submit --tag $${IMAGE_NAME}; \
	echo "Successfully built Docker Image:"; \
	echo "$${IMAGE_NAME}"; \
	echo "";

container:
	set -e; \
	IMAGE_TAG=$$( \
		gcloud artifacts tags list \
			--package=asani \
			--location=us \
			--repository=asani-backend \
			2>&1 | grep -Eo '^[0-9]+' | sort -n | tail -n 1 \
	); \
	IMAGE_NAME=$$( echo \
		us-docker.pkg.dev/asani-help-test/asani-backend/asani:$${IMAGE_TAG} \
	); \
	docker run --rm -it \
		-v $(PWD):/home/pkg_dev/app \
		-v ~/.gitconfig:/home/pkg_dev/.gitconfig \
		-v ~/.ssh/id_rsa:/home/pkg_dev/.ssh/id_rsa \
		-v ~/.config/gcloud:/home/pkg_dev/.config/gcloud \
		-e GOOGLE_CLOUD_PROJECT=asani-help-test \
		-e IN_DEV=True \
		-e IN_PRODUCTION=False \
		-p 5004:5004 \
		--entrypoint poetry $${IMAGE_NAME} run bash
