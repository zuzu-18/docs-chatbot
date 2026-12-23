# Work results

## Slow search

Dashboards were timing out after a release. He traced it to one filter that forced a scan of the whole vector collection. Search time went from 6.6 seconds to 79 milliseconds.

## Database backups

He set up point-in-time recovery for a production PostgreSQL database with WAL-G. A test restore from the archive matched on all 12 checks. Hourly backup runs fell from 16 minutes 39 seconds to 3 minutes 9 seconds.

## Cloud costs

He replaced 14 load balancers with one NGINX ingress, saving about 22,500 rupees a month. He also cut the Kubernetes cluster from 6 nodes to 3 by correcting CPU requests and autoscaling, and moving non-core work to other servers.

## Deploy pipeline

He built a push-to-deploy pipeline used by more than 25 websites. It watches each new version and brings the previous one back if it fails. He moved 17 live sites onto it with 1 to 3 seconds of downtime each.

## Going live

He shipped to production about 20 times between July and December 2026. He has worked with rolling, blue/green and canary deployments. After going live he tests the site himself, emails everyone what changed, tags the code in Git and logs the image in a sheet.

## Self-hosted tools

He runs tools that others rent: Qdrant in place of a paid cloud plan, Harbor in place of Google Artifact Registry, and Vaultwarden as the password manager. PostgreSQL replaced Cloud SQL. Redmine was used in place of Jira until it was retired.

## Security

He cut critical findings from 124 to 4 across 40 website containers, and patched a critical Next.js flaw on 25 sites in one day. He moved secrets out of code into Kubernetes Secrets.

## Domains and access

He removed 190 unused DNS records in Cloudflare. He limits some apps to one network, one country or approved email addresses, and has moved domains and name servers without losing records.

## Monitoring

He set up Prometheus, Grafana, Loki and Alertmanager, with Discord alerts for uptime, disk space and backups.

## IT support

He administers Microsoft 365, Entra ID, Google Workspace and Zoho, and sets up developer machines with Ansible.
