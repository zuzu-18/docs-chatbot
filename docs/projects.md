# Projects

## High-availability PostgreSQL

PostgreSQL on Kubernetes with CloudNativePG. An automated test kills the primary database on a real cluster. In the first test, failover took 5.1 seconds between confirmed writes and no confirmed write was lost. Code: github.com/zuzu-18/HA-Postgres

## Autoscaling app

A Kubernetes app that scales with traffic. New versions go to a few pods first. If a bad release causes errors, it is stopped and rolled back automatically. It uses Argo Rollouts, Prometheus, Grafana and k6. Code: github.com/zuzu-18/k8s-autoscaling-app

## Serverless resume

A resume site on Firebase Hosting with a visitor counter in a Cloud Run function and Firestore, built with Terraform. Code: github.com/zuzu-18/serverless-resume

## Status page

Shows the uptime of his websites and the latest test result of his projects. GitHub Actions runs the checks. Code: github.com/zuzu-18/status-page
