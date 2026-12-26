# Project Structure

This project consists of the following components:
  - Interface
  - Web app
  - Nginx
  - API service
  - Storage service

Nginx is used to expose port 80, manage SSL cert, and redirect traffic to web app (port 3000) and API service (port 50001). Refer to nginx/nginx.dev.conf for configuration details.

## Interface

### Overview

- Path: protos/
- Framework: Google Protobuf

### Guidance

All interfaces between services and apps, and global data structures shall be defined
under protos/ as a protobuf file.

### Testing

To build protobuf, run `make build-protos` from root directory, or `make` from protos/ directory. It will generate files for python (under protos/) and typescript (under web/src/libs).

## Web App

### Overview

- Path: web/
- Framework: Vue 3.5 + Vuetify + VueRouter
- Node modules: web/node_modules

### Guidance

Full page content should be created under web/src/views as a *View.vue.
Reusable components should be created under web/src/components as a *.vue.
When adding new view, also update web/src/router/index.ts.
For any *.vue, keep html template at top, followed by scripts, followed by CSS styles.

To install any node packages, run "npm install" under web/ directory.

To call API service, use libs/api.ts to get service RPC client, and refer to protos/api.proto for API details.

### Testing

- `make run-web` from root directory to run it on localhost:3000.

## Nginx

### Guidance

Access the app at https://localhost.

Nginx will redirect:
  - web app requests to Vue app at localhost:3000.
  - API requests (urls with "/api/" prefix) to API service at localhost:50001.

### Testing

To run Nginx:
  1. `make run-nginx` from root directory

If port has been taken, it is likely by orphan process from past runs. Use
`ps ax | grep nginx` to find the processes and run `kill -9 [process id]` to kill 
them before starting.

## API Service

### Development

- Path: services/api
- Language: Python
- Framework: Hypercorn + ConnectRPC

API service is the only place to expose user-facing APIs for web and mobile apps
to use. To add new API, use protos/api.proto.

APIs shall be grouped into RPC services, such as AccountService, etc. Each service
shall be implemented in a separate .py file and register in main.py.

There are 3 types of APIs:
  - non-user API: such as Login, Logout. These APIs are called before user logs in.
  - user API: each request shall have access token in cookie.
  - user API with API key: each request shall have API key in header.

### Testing

  `make run-api` from root directory.

## Storage Service

### Overview

- Path: services/api
- Language: Python
- Framework: Hypercorn + ConnectRPC
- Database: MongoDB | Sqlite

### Guidance

Storage service encapsulate physical storage implementation for the entire project.
Each type of object to be stored is a subject and is stored in a corresponding table.
Each storable subject must have "id" and "user_id" fields.

To add a new subject:
  1. Define message corresponding protobuf file in protos/
  2. Update protos/storage.proto to:
    1. Include the protobuf file
    2. Add subject type enum
    3. Include new subject in InsertRequest, GetResponse, ListResponse, UpdateRequest.
  3. Build proto.
  4. Update services/storage/sqlite_storage_service.py to:
     1. Handle new subject in Insert(), Get(), List(), Update().

### Testing

`make run-storage` from root directory.

## Settings

### Overview

- Path: runtime/config/settings.*.yaml

### Guidance

Project settings are stored in settings yaml file, one per environment.
  - dev: for running locally during development.
  - staging: for running locally as a docker container to test before deployment.
  - prod: for running in production.

Settings is defined in protos/settings.proto.

To add new settings:
  1. Add new field in protos/settings.proto
  1. Build proto.
  1. Update settings-template.yaml with default value.
  1. Update runtime/config/settings.*.yaml with environment-specific settings.

# Project Rules

## Python

- Sort imports.
- Keep "import ..." before "from ... import" as separate group.

To run any python code or project:
1. activate virtual environment: `source .venv/bin/activate`
2. set PYTHONPATH to root directory as well as protos/

To install new python packages:
1. activate virtual environment: `source .venv/bin/activate`
2. `pip install [package name]`
3. Add package name to requirements.txt

## Typescript / Javascript

- Use ";" at end of line.

# MISC

## Install New Python Package

- Install in virtual environment
- Add new package to requirements.txt if the package is needed for running the project in production.
- Add new package to requirements-dev.txt if the package is needed for building the project on dev machine only.

## Install New Systsme Package

- Install the package using `brew install` on Mac, or `apt install` on Linux.
- Update setup-mac and setup-linux rules in Makefile.

