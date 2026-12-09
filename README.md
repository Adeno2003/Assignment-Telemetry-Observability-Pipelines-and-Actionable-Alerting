# Telemetry, Observability Pipelines, and Actionable Alerting

This project instruments a small Python web service with structured logs and the RED metrics (request rate, error rate, and duration). Prometheus scrapes the service every five seconds. When the 5xx rate stays high, Alertmanager sends a webhook and the service records the notification as JSON.

```mermaid
flowchart TD
    Client["Browser or curl"] --> App["Python web service"]
    App --> Logs["Docker Compose logs"]
    App --> Metrics["Prometheus client /metrics"]
    Prometheus -->|scrapes every 5s| Metrics
    Prometheus -->|firing alerts| Alertmanager
    Alertmanager -->|webhook| App
```

Docker captures the JSON log stream. Use `docker compose logs app` to search it. Match the response's `X-Request-ID` to the log's `correlationId`. The IDs stay in the logs and responses, where they help trace individual requests.

## Run locally

Install Docker with the Compose plugin. The demo commands use Bash and curl. On Windows, use Docker Desktop with a WSL terminal or Git Bash.

```bash
git clone https://github.com/Adeno2003/Assignment-Telemetry-Observability-Pipelines-and-Actionable-Alerting.git
cd Assignment-Telemetry-Observability-Pipelines-and-Actionable-Alerting
docker compose up -d --build
docker compose ps
```

| Open | What to check |
| --- | --- |
| [Fast endpoint](http://localhost:8000/api/fast) | HTTP 200 |
| [Slow endpoint](http://localhost:8000/api/slow) | HTTP 200 after about 800 ms |
| [Error endpoint](http://localhost:8000/api/error) | Synthetic HTTP 500 |
| [Metrics endpoint](http://localhost:8000/metrics) | HELP and TYPE declarations, counter, histogram, active gauge |
| [Prometheus Targets](http://localhost:9090/targets) | `telemetry-app` is UP |
| [Prometheus Alerts](http://localhost:9090/alerts) | `HighErrorRate` starts INACTIVE |
| [Alertmanager](http://localhost:9093) | Receives the alert after it fires |

```bash
curl -i http://localhost:8000/api/fast
curl -i http://localhost:8000/api/slow
curl -i http://localhost:8000/api/error
docker compose logs --no-log-prefix app
```

After the target is UP and the alert is inactive, leave the Prometheus Alerts page open and run this in a terminal. Refresh the alert page every few seconds during the burst.

```bash
bash scripts/error-burst.sh 70
```

The rule checks whether more than 5% of requests returned a 5xx over the last minute, with a minimum estimated volume of 10 requests in that window. After the condition stays true for 30 seconds, Prometheus changes the alert from PENDING to FIRING. After Alertmanager's five-second group wait, look for `"event": "alert_notification"` and `"status": "firing"` in the app logs. The alert returns to INACTIVE as traffic falls out of the window. The webhook runs inside the demo stack and logs the notification locally.

```bash
docker compose logs --no-log-prefix app | grep alert_notification
docker compose down
```

Run `docker compose down` after recording. Port mappings are limited to localhost because the slow and error routes intentionally simulate failures.

## RED queries

Run these in the [Prometheus query view](http://localhost:9090/query). Switch to Graph to see how traffic and latency change during the demo.

| Signal | PromQL |
| --- | --- |
| Requests per second | `sum(rate(http_requests_total{job="telemetry-app"}[1m]))` |
| Percentage of requests returning 5xx | `100 * sum(rate(http_requests_total{job="telemetry-app",status_code=~"5.."}[1m])) / sum(rate(http_requests_total{job="telemetry-app"}[1m]))` |
| p95 duration in seconds by route | `histogram_quantile(0.95, sum by (le, route) (rate(http_request_duration_seconds_bucket{job="telemetry-app"}[1m])))` |

Replace `0.95` with `0.50` or `0.99` for p50 and p99. At idle, allow traffic to accumulate before interpreting an error percentage or histogram percentile.

## QA summary

| Check | Result |
| --- | --- |
| HTTP and JSON logs | Verified 200 for fast and slow, 500 for error, and 404 for an unknown path. Each had a distinct request ID matching its JSON log entry. The 500 log included a Python stack trace. |
| Metrics and scrape | Verified HELP/TYPE output, the histogram and gauge, and the UP target. An arbitrary path was grouped under `unmatched`. |
| Alert and notification | Verified INACTIVE → PENDING → FIRING in a live run. Alertmanager delivered a firing webhook and the app logged it. |
| Browser DevTools | During the recording, keep the Network tab open and show the 200 and 500 responses. |

The runtime checks used Python, Prometheus 3.5.0, and Alertmanager 0.28.1 directly, with loopback addresses replacing Compose service names. Prometheus and Alertmanager config validation passed. The Docker build and browser recording are pending.

## AI disclosure and prompt appendix

**Tool used** — ChatGPT.

**Implementation prompt from the attached assignment brief**

> Act as a senior Site Reliability Engineer (SRE) and observability architect. I need to instrument a web application with structured logging, Prometheus metrics, and automated alerting.
>
> Provide the application code, logger middleware, Prometheus scrape config, alerting rule YAML, and docker-compose.yml setup.

These excerpts are from the brief submitted with the request. ChatGPT drafted the service, Compose configuration, and alert rule, then ran the verification checks.

| Audit item | Review and correction |
| --- | --- |
| Metric labels | Using the URL path as the route label would allow every unknown URL to create a new time series. The service instead uses three known route labels and one `unmatched` label. The test sent a random path and checked that it stayed out of `/metrics`. |
| Request logs | JSON includes timestamp, level, method, path, route, status and correlation ID. The test parsed each line as JSON and checked the 500 record for the full traceback. |
| Latency | A histogram preserves the distribution needed for p50, p95 and p99. The buckets cover both the fast route and the simulated 800 ms delay. |
| Alert noise | A rule based only on a 5% threshold could page on one failed request during low traffic. The final rule adds minimum request volume and requires the condition to stay true for 30 seconds. |
