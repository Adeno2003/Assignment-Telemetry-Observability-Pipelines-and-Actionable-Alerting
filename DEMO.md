# Demo walkthrough

Record your screen and webcam together. Open the repository, terminal, browser DevTools Network tab, Prometheus Targets and Prometheus Alerts before starting. Bring up the stack and wait for the target to be UP.

| Time | Show on screen | What to say |
| --- | --- | --- |
| 0:00–1:30 | README diagram and the route mapping in `app.py` | “The Python app writes a JSON log for each demo request and exposes its metrics at /metrics. Prometheus reads those metrics every five seconds. Alertmanager gets the alert when it fires and sends it back to the demo webhook. One thing I checked was what happens with a random URL. Each random URL could create a new metric series if I used the raw path. I grouped unknown paths as unmatched and kept the unique request ID in the log.” |
| 1:30–3:00 | Call the fast and slow routes, show the logs, then show `/metrics` and Targets | “The fast and slow routes both return 200. The slow route takes about 800 milliseconds. I can use the response's X-Request-ID to find the same request in the logs. Prometheus uses the histogram buckets to estimate percentiles. The target is UP, so the scrape is working.” |
| 3:00–3:15 | Prometheus Alerts page | “HighErrorRate starts inactive. I’ll send repeated 500 responses to check the alert.” |
| 3:15–5:15 | Run `bash scripts/error-burst.sh 70` in a split terminal. Refresh Alerts every few seconds. Open the error endpoint in DevTools to show HTTP 500. | “Now requests are returning 500. The error percentage needs to exceed 5% with enough traffic to count. Pending means it crossed the threshold and is waiting out the 30-second hold. Firing means it stayed above the threshold. The app logs the Alertmanager notification when the webhook arrives. Here’s the ERROR record with the request ID and stack trace.” |
| 5:15–6:30 | Show the rule and wrap up | “This alert measures failed requests, which directly affect users. The minimum traffic and hold time help keep one isolated failure from creating an alert. The first step after an alert is to identify the failing route and use its request ID to find the error details.” |

During the burst, give each alert state time to appear on screen. Show the real state changes, terminal output, and logs as you talk through them.

## LMS submission text

```markdown
### Week 08 Hands-On Assignment Submission

- **Live Demo URL:** N/A - Local Docker Observability Stack
- **GitHub Repository:** https://github.com/Adeno2003/Assignment-Telemetry-Observability-Pipelines-and-Actionable-Alerting
- **Video Demonstration:** [Paste the link to your recording]

#### Video Timestamps

- 0:00 - Telemetry topology and audit
- 1:30 - Structured JSON logs and Prometheus scrape
- 3:15 - Synthetic error spike and live alert firing
- 5:15 - Conclusion and alert fatigue
```

Adjust the timestamps to match your recording.
