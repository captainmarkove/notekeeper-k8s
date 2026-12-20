# NoteKeeper on Kubernetes (CSC418 Assignment 4)

A Flask notes application with a PostgreSQL database deployed to Minikube.

| Path | Content |
|---|---|
| `app/` | application code, requirements and Dockerfile (image `b0g3y/notes-app:1.0`) |
| `k8s/postgres-pv-pvc.yaml` | PersistentVolume and PersistentVolumeClaim for the database |
| `k8s/postgres-deployment.yaml`, `k8s/postgres-service.yaml` | database Deployment (1 replica) and Service |
| `k8s/web-deployment.yaml`, `k8s/web-service.yaml` | web Deployment and NodePort Service (30080) |
| `k8s/web-hpa.yaml` | HPA, memory based, 1 to 7 replicas |
| `scripts/memory_load.sh` | gradually increasing memory load |
| `Jenkinsfile` | builds and pushes the image |

The database password is not stored in the repository; it is created as a Secret at deploy time:

    kubectl create secret generic postgres-secret --from-literal=password="$(openssl rand -hex 16)"
