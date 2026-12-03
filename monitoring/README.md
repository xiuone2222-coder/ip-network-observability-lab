# Windows Monitoring Extensions

The Grafana and Alertmanager checks use the same local Python exporter and Prometheus rule as the baseline. Each uses an isolated loopback endpoint and a temporary runtime directory.

The [Grafana verifier](../scripts/verify_grafana.py) provisions the [two-panel dashboard](grafana-dashboard.json), queries the real Prometheus data source through Grafana, and checks both healthy samples. See the [API verification record](../evidence/grafana-verification.json).

The [Alertmanager verifier](../scripts/verify_alert_delivery.py) stops and restarts the exporter, and observes the local webhook receiver acknowledge both firing and resolved notifications. See the [notification record](../evidence/alert-delivery.json).

Run either script with `--help` to see the paths required for the native binaries.

## Linux Docker monitoring

Dockprom ran on Ubuntu with Prometheus, cAdvisor, Node Exporter, Pushgateway, Grafana, Alertmanager and Caddy on an internal Docker bridge. Prometheus scraped four healthy targets. The Grafana dashboard displayed cAdvisor scrape status and the sample container's memory and CPU metrics. [Run configuration](dockprom/README.md) · [Verification record](../evidence/dockprom-verification.json) · [Live Grafana screenshot](../evidence/screenshots/dockprom-grafana.png)
