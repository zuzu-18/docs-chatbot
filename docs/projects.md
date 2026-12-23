# Projects

## High-availability PostgreSQL

PostgreSQL on Kubernetes with CloudNativePG. An automated test kills the primary database on a real cluster. In the first test, failover took 5.1 seconds between confirmed writes and no confirmed write was lost. Code: github.com/zuzu-18/HA-Postgres

## Autoscaling app

A Kubernetes app that scales with traffic, from 2 to 8 pods in its test. New versions go to a few pods first. If a bad release causes errors, it is stopped and rolled back automatically. In the test that took 51 seconds. It uses Argo Rollouts, Prometheus, Grafana and k6. Code: github.com/zuzu-18/k8s-autoscaling-app

## Signed container images

A pipeline that scans and signs a container image, then proves that a Kubernetes cluster refuses unsigned ones. Code: github.com/zuzu-18/secure-image-pipeline

## PostgreSQL restore drill

An automated drill that destroys a database and restores it to the moment before the mistake. All 55,000 rows came back identical. Code: github.com/zuzu-18/postgres-restore-drill

## Blue/green on Kubernetes

A three-tier app. GitHub Actions deploys to the idle side, tests it, then switches the traffic. Code: github.com/zuzu-18/fluid-devops-challenge

## Serverless resume

His resume as a website, live at serverless-resume.vercel.app. It is static HTML on Vercel. The code also holds a Google Cloud version, tested but not deployed: Firebase Hosting, a Cloud Run function and Firestore, built with Terraform. Code: github.com/zuzu-18/serverless-resume

## Status page

Checks his websites and the latest test result of each project whenever the page is opened. Code: github.com/zuzu-18/status-page

## Docs chatbot

This assistant. It finds the right notes with PostgreSQL and pgvector, and Gemini writes the answer. It is live at docs-chatbot-woad.vercel.app, on Vercel with a Neon database. Code: github.com/zuzu-18/docs-chatbot
