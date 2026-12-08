# Guide ADV-05 — Kubernetes: Deployment and Service manifests

Status: **DOCUMENTED** (guide). No Kubernetes cluster exists on this host. `kubectl`, kind, minikube and k3s are not installed, and installing system software needs owner approval. Nothing in this guide was run, and EXP-057 (Kubernetes deployment) stays NOT_STARTED. A local run, if one is ever authorized, belongs in the disposable VM (environment class C).

## 1. Concepts
- **Cluster.** A **control plane** (API server, etcd, scheduler, controller manager) plus **nodes** running the kubelet, a container runtime (containerd or CRI-O) and kube-proxy (or an eBPF data plane).
- **Pod.** The smallest schedulable unit: one or more containers sharing a network namespace and volumes. It is built from the same Linux namespaces and cgroups that LinuxForge's lab containers use.
- **Deployment.** Declares the desired number of identical Pods (a ReplicaSet). It performs rolling updates and rollbacks, and replaces failed Pods. This is *reconciliation*: controllers continuously drive the actual state toward the declared state.
- **Service.** A stable virtual IP and DNS name in front of a changing set of Pods selected by labels. Types:
  - `ClusterIP` (internal);
  - `NodePort` (a port on every node);
  - `LoadBalancer` (a provider load balancer).
- **Probes.** The kubelet uses **liveness** probes to restart a broken container and **readiness** probes to remove a Pod from Service endpoints until it is ready. This is the same distinction LinuxForge draws between "restarted" and "recovered" (REC-009): a restart is not recovery until a functional health check passes.

## 2. Manifests (equivalent of the LinuxForge lab web service)
The following manifest is illustrative. It was not applied anywhere.

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: lab-web
  labels: {app: lab-web, io.linuxforge.owned: "true"}
spec:
  replicas: 2
  selector:
    matchLabels: {app: lab-web}
  template:
    metadata:
      labels: {app: lab-web}
    spec:
      securityContext:
        runAsNonRoot: true
        seccompProfile: {type: RuntimeDefault}
      containers:
        - name: web
          image: registry.example.invalid/linuxforge/lab-web:1.0   # placeholder; build and push your own
          ports: [{containerPort: 8080}]
          resources:
            requests: {cpu: 100m, memory: 64Mi}
            limits: {cpu: 500m, memory: 128Mi}      # cgroup v2 cpu.max / memory.max on the node
          securityContext:
            allowPrivilegeEscalation: false
            readOnlyRootFilesystem: true
            capabilities: {drop: [ALL]}
          readinessProbe:
            httpGet: {path: /, port: 8080}
            periodSeconds: 5
          livenessProbe:
            httpGet: {path: /, port: 8080}
            initialDelaySeconds: 10
            periodSeconds: 10
---
apiVersion: v1
kind: Service
metadata:
  name: lab-web
spec:
  type: ClusterIP          # internal only, like the lab's backend network
  selector: {app: lab-web}
  ports:
    - port: 80
      targetPort: 8080
```

## 3. Guided walkthrough (for a cluster you are authorized to use)
1. `kubectl apply -f lab-web.yaml`, then `kubectl rollout status deploy/lab-web`.
2. `kubectl get pods -o wide`, then `kubectl get endpoints lab-web`. Only *ready* Pods appear as endpoints.
3. Fault and recovery: `kubectl delete pod <one-pod>`. The ReplicaSet creates a replacement; watch with `kubectl get pods -w`. This is FLT-02's idea (replace a terminated process) done by a controller.
4. Rolling update: `kubectl set image deploy/lab-web web=<new tag>`, then `kubectl rollout undo deploy/lab-web`.
5. Clean up: `kubectl delete -f lab-web.yaml`. Delete only what you created, which is the label rule LinuxForge follows.

## 4. Mapping to LinuxForge
| Kubernetes | LinuxForge equivalent |
|---|---|
| Deployment reconciliation | Recovery engine: detect, recover, verify (FLT-*) |
| Readiness probe | Health checks on the probe operation (REC-002/009) |
| `resources.limits` | `--memory`, `--pids-limit`, `--cpus` on Docker-backend experiment containers (EXP-054 tests memory and pids enforcement; the CPU quota is checked as configured, not measured as enforced) |
| `securityContext` | `cap_drop: ALL`, no-new-privileges, read-only rootfs |
| `ClusterIP` Service | Internal backend network; ports published only on 127.0.0.1 |

## 5. Review questions
1. What is the difference between a liveness and a readiness probe, and what goes wrong if you use only liveness?
2. How does a Service find its Pods, and what happens to traffic during a rolling update?
3. Which Linux kernel features implement `resources.limits`, and what does a container see when it exceeds its memory limit?
4. Why is deleting a Pod managed by a Deployment not a way to stop the application?
