# CSE477 Cloud Computing - University Notice Board

Student: Md. Abu Abdulla Samrat
Student ID: 2022200000054

## Application
A three-tier University Notice Board with file uploads.

- Frontend: HTML, CSS, JavaScript and Nginx
- Backend: Python Flask REST API
- Database: PostgreSQL
- Object storage: MinIO (S3-compatible)

## Container Images
- samrat112/cse477-web:v2
- samrat112/cse477-api:v2

## Project Structure
- web/ - Frontend source and Dockerfile
- api/ - API source, dependencies and Dockerfile
- k8s/ - Kubernetes manifests
- k8s/secret.example.yaml - Placeholder Secret template

## Deployment
Namespace: cse477-2022200000054

Create the actual Kubernetes Secrets using your own credentials, then apply:

- postgres.yaml
- api.yaml
- web.yaml
- minio.yaml
- minio-client.yaml
- ingress.yaml

## Access
Web: http://192.168.56.30
API health: http://192.168.56.30/api/health

## Security
Never commit real passwords, credentials or kubeconfig files.
