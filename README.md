# Mini Shop: microservices DevOps project

Three Flask services (frontend, products, orders) with PostgreSQL, delivered by a Jenkins pipeline to Minikube and monitored with Prometheus and Grafana.

| Folder | Contents |
|---|---|
| `services/` | Application code, unit tests, Dockerfiles |
| `tests/functional/` | Selenium tests |
| `k8s/` | Deployments, Services, PV, PVC, HPA |
| `monitoring/` | Prometheus, kube-state-metrics, Grafana |
| `load/` | Locust load test |
| `Jenkinsfile` | Pipeline |
