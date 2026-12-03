# Local Network & Service Uptime Monitor

A beginner-friendly Python project for checking whether network services are reachable, recording the results, and learning the foundations of Docker and CI with GitHub Actions.

## What It Does

The first version (MVP) can:

- Check HTTP/HTTPS URLs and TCP host/port pairs.
- Repeat checks at a configurable interval.
- Print each result to the application log and append it to a CSV history file.
- Run directly with Python or as a Docker Compose service.
- Run automated unit tests on pushes and pull requests with GitHub Actions.

The checks measure whether a configured endpoint responds; they do not prove that every part of an application is healthy. The monitor runs on your computer, so it can reach devices on your local network. GitHub Actions is used for testing the code, not for monitoring your private network.

## Project Layout

```text
.
├── .github/workflows/ci.yml  # Automated tests on GitHub
├── config/targets.json       # Services and devices to check
├── src/monitor.py            # Check loop and CSV writer
├── tests/test_monitor.py     # Offline unit tests
├── Dockerfile                # Builds the monitor image
├── compose.yaml              # Runs the monitor and keeps its CSV data
└── README.md
```

## Run It With Python

Requires Python 3.10 or newer. The monitor uses only the Python standard library.

1. Review `config/targets.json`. It has example checks for `example.com`; replace or add targets for services you can reach. For example, a router with a web interface might be `{"name": "router", "type": "http", "url": "http://192.168.1.1"}`. Your router address and open ports may differ.
2. Run the tests:

	```sh
	python3 -m unittest discover -s tests -v
	```

3. Start monitoring:

	```sh
	python3 src/monitor.py
	```

Results are printed in the terminal and written to `data/uptime.csv`. Stop the monitor with `Ctrl+C`. Optional environment variables are `MONITOR_INTERVAL_SECONDS` (default `30`), `MONITOR_TIMEOUT_SECONDS` (default `3`), `TARGETS_FILE`, and `DATA_FILE`.

## Run It With Docker Compose

Install and start Docker Desktop first. From the repository directory:

```sh
docker compose up --build -d
docker compose logs -f monitor
```

Compose keeps the CSV in a named Docker volume, so it survives container restarts. Stop the service with `docker compose down`. To also delete its saved history, use `docker compose down --volumes`.

On macOS, Docker Desktop runs containers inside a lightweight VM. A container can usually reach devices by their LAN IP, but network/VPN/firewall settings can affect that. `host.docker.internal` refers to your Mac itself, not your router.

## GitHub Actions

`.github/workflows/ci.yml` runs when code is pushed to `main` or a pull request targets `main`. It installs Python, runs the unit tests, and checks that the Python files compile. These checks do not contact your router or other configured targets; CI should remain repeatable and independent of your home network.

For future work, use a small branch and pull request:

```sh
git switch -c feat/add-target-validation
# make and test a change
git add .
git commit -m "Validate monitor targets"
git push -u origin feat/add-target-validation
```

Then open a pull request on GitHub and confirm the CI check passes before merging. Never commit passwords, tokens, private keys, or `.env` files. This project does not need any secrets yet.

## Learning Milestones

1. **MVP (this version):** understand the check loop, HTTP and TCP probes, CSV output, tests, Docker image, Compose service, and CI workflow.
2. **Make it yours:** configure your router and one service; learn IP addresses, ports, DNS names, timeouts, and why a failed probe can have several causes.
3. **Improve reliability:** add retry/threshold logic, clearer error categories, and summary statistics. Test failure cases without depending on the real network.
4. **Add a backend:** store check history in SQLite, expose a small API, and build a status page that reads from that API.
5. **Operate it:** add alerting and documented configuration, then decide where it should run. A monitor hosted outside your home network can’t directly check private LAN addresses; use a machine inside the network or a secure connection to it.

## Good First Tasks

- Change one example target to your router or a service you control, then run the monitor locally.
- Add a test for a new failure case before changing its behavior.
- Add a target type or a summary command as a small pull request.
- Read the workflow and explain what each CI step checks.