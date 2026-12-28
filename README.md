# Epoch services monorepo

Two small REST services that work together:

| Service | Language | Port | Endpoint | What it does |
| --- | --- | --- | --- | --- |
| [`epoch-service`](services/epoch-service) | Python, FastAPI | 8081 | `POST /epoch` | Converts a date to Unix epoch seconds |
| [`now-time-service`](services/now-time-service) | Java, Spring Boot | 8080 | `GET /now` | Asks `epoch-service` for the current epoch |

```
client ── GET /now ──> now-time-service ── POST /epoch {"date": "..."} ──> epoch-service
```

## Quick start

You need **Docker** (with Compose) and **make**. Python and Java are not needed.

```bash
make up                          # build, start, and wait until healthy
curl http://localhost:8080/now   # {"message":"now is 1781517600"}
make down                        # stop
```

If a port is already in use: `EPOCH_PORT=9081 NOW_PORT=9080 make up`.

Run `make` to list all commands.

## Epoch service API

```bash
curl -X POST http://localhost:8081/epoch \
  -H 'Content-Type: application/json' \
  -d '{"date": "2026-06-15T10:00:00Z"}'
# {"epoch":1781517600}
```

`date` is an ISO 8601 string. A date without a timezone is read as UTC. Fractions of a second are
rounded down.

Failures always return `{"error": "<message>"}`:

| Status | When |
| --- | --- |
| 400 | The body is not a JSON object, or `date` is missing or invalid |
| 404 | Unknown path |
| 405 | Wrong HTTP method |
| 500 | Unexpected error (details are logged, not returned) |

`GET /health` returns `{"status":"ok"}`.

### Configuration

[`services/epoch-service/config.yaml`](services/epoch-service/config.yaml) controls the host, port,
endpoint paths and log level. The file is validated at startup, so a typo or an invalid value stops
the service with an explanation. Set `CONFIG_FILE` to use a different file.

Compose mounts this file, so after editing it run `docker compose restart epoch-service`.
If you change the port, `/epoch` or `/health`, also update what depends on it: `docker-compose.yml`
uses the port and `/health`, and `now-time-service` always calls `/epoch`.

### Running it without Docker

With [uv](https://docs.astral.sh/uv/) installed:

```bash
cd services/epoch-service
uv run python -m app.main
```

To run `now-time-service` without Docker, use `./gradlew bootRun` in its directory
(see [its README](services/now-time-service/README.md)).

## Tests

```bash
make lint               # verify formatting
make format             # fix formatting
make test               # unit tests
make integration-test   # start both services in containers and test them together
```

Add `SERVICES=epoch-service` to `lint`, `test`, `build` or `publish` to run it for one service.

The integration test calls `GET /now` on the real `now-time-service` container and checks that the
answer is the current epoch. `now-time-service` never calculates an epoch itself, so a correct answer
proves that it reached `epoch-service`. The test uses its own Compose project and random host ports,
so it can run while `make up` is running.

## CI pipeline

Defined in [`.github/workflows/ci.yml`](.github/workflows/ci.yml):

| Job | Pull request | Push to main |
| --- | --- | --- |
| Find affected services | yes | yes |
| Check: formatting, unit tests, image build (per affected service) | yes | yes |
| Integration test (if any service is affected) | yes | yes |
| Publish: build, tag and push images (per affected service) | no | yes |

**Affected services** are found by [`scripts/affected-services.sh`](scripts/affected-services.sh).
A change in `services/<name>/` affects that service. A change in Markdown files elsewhere affects
nothing. Any other change (CI, Makefile, Compose, integration tests) affects every service.
A pull request is compared with its target branch. A push to main is compared with the last commit
that passed CI on main, so if a run fails, the next one builds its changes again.

**Image tags** are `sha-<short commit>`, which identifies the exact source, and `latest`.

**Publishing is simulated** by [`scripts/publish.sh`](scripts/publish.sh). It starts a temporary
registry container, really pushes the images to it, lists the tags it received, and removes it.

### Running it locally

CI only calls make targets, so the same commands work on your machine:

```bash
make ci        # everything a pull request runs, for all services
make publish   # the additional step on main
```

To run the workflow file itself, use [act](https://github.com/nektos/act):

```bash
act pull_request --bind
```

## Repository structure

```
.
├── .github/workflows/ci.yml    CI pipeline
├── docker-compose.yml          local environment
├── Makefile                    all commands, used by developers and CI
├── scripts/
│   ├── affected-services.sh    finds which services changed
│   └── publish.sh              simulates publishing to a registry
├── services/
│   ├── epoch-service/          Part 1
│   │   ├── app/                source code
│   │   ├── tests/              unit tests
│   │   ├── config.yaml         service configuration
│   │   └── Dockerfile
│   └── now-time-service/       the provided service
└── tests/integration/          tests of the services running together
```

To add a service, create `services/<name>/` with a Dockerfile that has `lint`, `test` and `runtime`
stages. Make and CI pick it up automatically. Add it to `docker-compose.yml` to run it locally.

## Design decisions and assumptions

- **Everything runs in Docker.** Checks behave the same on every machine and in CI, and no language
  tools need to be installed.
- **Every service has the same Dockerfile stages.** CI does not need to know which language a service
  uses.
- **`now-time-service` is kept as provided**, with only these changes: a Dockerfile, the Gradle
  wrapper, a formatter (Spotless, which reformatted the Java code without changing its behavior),
  Spring Actuator for the container health check, and two fixes in `scripts/run-local.sh`: it now
  stops its mock server on exit, and never kills another program that uses port 8081.
- **`GET /now` returns 500 when `epoch-service` is unavailable.** This is the documented behavior of
  the provided service, so I did not change it.
- **Images** are multi-stage and run as a non-root user. Python and Java dependency versions are
  fixed, by `uv.lock` and the Spring Boot BOM.
- **Possible next steps:** cache Docker layers between CI runs, scan images for vulnerabilities, and
  push to a real registry with version tags.
