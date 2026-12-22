# Work results

## Slow search

Dashboards were timing out after a release. He traced it to one filter that forced a scan of the whole vector collection. Search time went from 6.6 seconds to 79 milliseconds.

## Database backups

He set up point-in-time recovery for a production PostgreSQL database with WAL-G. Hourly backup runs fell from 16 minutes 39 seconds to 3 minutes 9 seconds.

## Cloud costs

He replaced 14 load balancers with one NGINX ingress, saving about 22,500 rupees a month. He also cut the Kubernetes cluster from 6 nodes to 3 by correcting CPU requests and autoscaling, and moving non-core work to other servers.

## Deploy pipeline

He built a push-to-deploy pipeline used by more than 25 websites. It watches each new version and brings the previous one back if it fails.
