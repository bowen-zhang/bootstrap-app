include shared/common.mk

.PHONY: build

all: build

########################
# SETUP
#
# Mac:
#   - Install Homebrew: /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
#   - Install Docker Desktop: https://www.docker.com/products/docker-desktop/
#
setup-submodules:
	git submodule update --init --recursive

prep-mac:
	brew install awscli -y
	brew install protobuf -y
	brew install python@3.14 -y
	brew install node -y
	brew install nginx -y
	brew install yq -y
	brew install mkcert nss -y
	brew install python-tk@3.14 -y
	brew install localstack/tap/lstk -y

prep-linux:
	sudo apt install -y python3.14-venv
	sudo apt install -y mkcert
	sudo apt install -y protobuf-compiler
	sudo apt install -y nginx
	sudo snap install yq 					# mikefarah/yq instead of python yq

setup-python:
	rm -rf .venv
	python3.14 -m venv .venv
	$(ACTIVATE_VENV) && \
		python3 -m pip install --upgrade pip && \
		pip install -r requirements.txt -r requirements-dev.txt

setup-settings:
	mkdir -p runtime/config
	if [ ! -e runtime/config/settings.dev.yaml ]; then \
		cp settings-template.yaml runtime/config/settings.dev.yaml && \
		yq -i ".env=\"ENVIRONMENT_DEV\" | .api_service_settings.jwt_settings.secret=\"$$(openssl rand -hex 32)\"" runtime/config/settings.dev.yaml; \
	fi
	if [ ! -e runtime/config/settings.staging.yaml ]; then \
		cp settings-template.yaml runtime/config/settings.staging.yaml && \
		yq -i ".env=\"ENVIRONMENT_DEV\" | .api_service_settings.jwt_settings.secret=\"$$(openssl rand -hex 32)\"" runtime/config/settings.staging.yaml; \
	fi
	if [ ! -e runtime/config/settings.prod.yaml ]; then \
		cp settings-template.yaml runtime/config/settings.prod.yaml && \
		yq -i ".env=\"ENVIRONMENT_PROD\" | .api_service_settings.jwt_settings.secret=\"$$(openssl rand -hex 32)\"" runtime/config/settings.prod.yaml; \
	fi

setup-components:
	make -C protos setup
	make -C nginx setup-dev
	make -C web setup

setup-mac: prep-mac setup-submodules setup-python setup-settings setup-components

setup-linux: prep-linux setup-submodules setup-python setup-settings setup-components

sync:
	git pull
	git submodule update --remote --recursive

# BUILD

build-protos:
	make -C protos

build: build-protos
	make -C web
	make -C nginx
	make -C deploy

# RUN (dev)

run-python: build-protos
	PYTHONPATH=.:./protos python3

run-web:
	make -C web run

run-nginx:
	make -C nginx run
	
run-api:
	SETTINGS_FILE=settings.dev.yaml make -C services/api run

run-storage:
	SETTINGS_FILE=settings.dev.yaml make -C services/storage run

run-localstack:
	docker run -d --name localstack \
		-p 4566:4566 \
		-p 4510-4559:4510-4559 \
		-e LOCALSTACK_AUTH_TOKEN=$$(yq '.test_settings.localstack_auth_token' runtime/config/settings.dev.yaml) \
		localstack/localstack
