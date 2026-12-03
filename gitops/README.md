# K3s, Helm and GitOps acceptance

The recorded run used K3s v1.37.2+k3s1 in a dedicated k3d cluster, Helm 4.3.2 and Argo CD 3.6.4 in core mode. Helm deployed the sample service, upgraded its configured response and rolled it back. Argo CD automated a separate deployment from two successive commits of the same chart. Each revision reached `Synced` and `Healthy` and returned its own value over HTTP. Robot Framework verified the second response and the 404 response for a missing resource. [Machine-readable evidence](../evidence/gitops-verification.json) · [Screenshot](../evidence/screenshots/k3s-gitops-robot.png)

The [chart](chart) uses one BusyBox container and a ClusterIP service. [The Git HTTP helper](git_http.py) serves a read-only repository in the lab's Docker bridge. The Argo CD `AppProject` allows only that repository and the `gitops-demo` namespace. The Robot suite tests the service through a loopback-only `kubectl port-forward`.

```bash
helm lint gitops/chart
helm upgrade --install integration-web gitops/chart --namespace helm-test --create-namespace --wait
kubectl -n helm-test port-forward --address 127.0.0.1 service/integration-web 19086:80
```

Run the recorded [Robot test](acceptance.robot) against the Helm baseline in a separate terminal. For the second Git revision, change the Helm value `message` to `integration-gitops-v2`, commit it, and wait for Argo CD to sync that exact commit before checking the GitOps service.

```bash
python3 -m robot --variable EXPECTED:integration-gitops-v1 gitops/acceptance.robot
```
