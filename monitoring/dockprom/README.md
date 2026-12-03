# Dockprom on the Linux lab VM

The recorded run used [Dockprom revision `e7788b4`](https://github.com/stefanprodan/dockprom/tree/e7788b4fa60b0ed7b666205fbebdf41ead3cdce9) and the [official cAdvisor image](https://github.com/google/cadvisor). The override keeps the stack on an internal Docker network, adds a labeled sample container and provisions a three-panel Grafana dashboard. Alertmanager uses an empty local receiver during this run.

From this directory on the lab VM, copy the override and provisioning files to a checkout of the pinned upstream revision.

```bash
git clone https://github.com/stefanprodan/dockprom.git dockprom-source
git -C dockprom-source checkout e7788b4fa60b0ed7b666205fbebdf41ead3cdce9
cp dockprom-lab.override.yml integration-alertmanager.yml integration-datasource.yml integration-containers.json dockprom-source/
cd dockprom-source
(umask 077; printf 'ADMIN_PASSWORD=%s\n' "$(openssl rand -hex 24)" > integration.env)
sudo docker compose --env-file integration.env -p integration-dockprom -f docker-compose.yml -f dockprom-lab.override.yml up -d
```

The Grafana dashboard UID is `integration-dockprom`. Access port 3000 through an SSH tunnel to the Grafana container's internal IP. Prometheus serves its Targets page on port 9090 of its internal IP. The evidence records four healthy scrape jobs and a successful query through the Grafana data source. [JSON evidence](../../evidence/dockprom-verification.json) · [Grafana screenshot](../../evidence/screenshots/dockprom-grafana.png)
