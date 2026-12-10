# Scalable Web Application with ALB and Auto Scaling

**AWS Solutions Architect – Associate · Graduation Project 1 · EC2-based architecture**

A highly available web application on AWS. EC2 instances run in **private subnets across two Availability Zones** behind an **Application Load Balancer** protected by **AWS WAF**, scale with an **Auto Scaling group**, cache static content at the edge with **Amazon CloudFront**, and store data in a **Multi-AZ Amazon RDS for MySQL** database. **Route 53** provides DNS and health checks, **Systems Manager Session Manager** replaces SSH and bastion hosts, and **CloudWatch + SNS** provide dashboards, alarms and email notifications.

## Architecture

![Solution architecture](docs/architecture.png)

## Request flow

1. **DNS** – Route 53 resolves the domain to CloudFront with an alias record.
2. **Edge** – CloudFront terminates HTTPS. `/static/*` is served from the edge cache; all other requests are forwarded to the origin with caching disabled and a secret `X-Origin-Verify` header.
3. **Protection** – AWS WAF inspects each request at the ALB (OWASP Top 10 managed rules + per-IP rate limiting).
4. **Routing** – ALB listener rules forward only requests carrying the correct origin header (plus `/health`); direct hits to the ALB get a `403`.
5. **Application** – A healthy EC2 instance in either AZ handles the request, reads DB credentials from Secrets Manager and queries RDS on port 3306.
6. **Outbound** – Instances reach the internet only through the NAT Gateway in their own AZ.

## AWS services

| Service | Role |
|---|---|
| Amazon VPC | 2 AZs, public / private-app / private-DB subnets, one NAT Gateway per AZ |
| EC2 + Auto Scaling | Amazon Linux 2023, t3.micro, IMDSv2, 2–6 instances, target tracking + step scaling |
| Application Load Balancer | HTTP→HTTPS redirect, TLS 1.3 policy, Layer 7 listener rules, `/health` checks every 15 s |
| AWS WAF | Common, known bad inputs, SQL injection and Linux rule sets + rate limit of 1,000 requests / 5 min per IP |
| Amazon CloudFront | Edge caching for static assets, HTTPS-only viewers, HTTP/2 + HTTP/3, compression |
| Amazon RDS | MySQL 8.0 Multi-AZ, encrypted gp3 storage with autoscaling, 7-day automated backups |
| Route 53 + ACM | DNS alias records, origin health check, TLS certificates |
| Systems Manager | Session Manager shell access (no SSH, no bastion), Run Command, Parameter Store for the AMI ID |
| CloudWatch + SNS | Dashboard, alarms, centralized logs and email alerts |
| IAM + Secrets Manager | Least-privilege instance role; RDS-managed master password, never hard-coded |

## Network design

| Subnet | CIDR | Contains | Internet access |
|---|---|---|---|
| Public A / B | 10.0.0.0/24, 10.0.1.0/24 | ALB nodes, NAT Gateways | Inbound + outbound |
| Private app A / B | 10.0.2.0/24, 10.0.3.0/24 | EC2 web instances | Outbound only (via NAT) |
| Private DB A / B | 10.0.4.0/24, 10.0.5.0/24 | RDS primary / standby | None |

Security groups are chained by reference:

| Security group | Inbound | Source |
|---|---|---|
| `alb-sg` | TCP 80, 443 | 0.0.0.0/0 |
| `app-sg` | TCP 8080 | `alb-sg` only |
| `db-sg` | TCP 3306 | `app-sg` only |

Network ACLs add a stateless, subnet-level layer on top of the security groups.

## Security

- No public IPs in the application or database tiers; only the ALB and NAT Gateways sit in public subnets.
- CloudFront can't be bypassed: the ALB only accepts requests carrying the secret origin header.
- Encryption in transit (HTTPS, TLS 1.3 on the ALB) and at rest (EBS, RDS, backups, Secrets Manager).
- No SSH keys or open port 22; shell access goes through Session Manager and is logged in CloudTrail.
- Instance role can read exactly one secret; IMDSv2 is required on every instance.

## High availability and scaling

| Event | What happens |
|---|---|
| Instance fails its health check | ALB stops routing to it within ~45 s; Auto Scaling replaces it |
| An entire AZ fails | The other AZ keeps serving; Auto Scaling launches replacements; RDS fails over to the standby |
| RDS primary fails | Multi-AZ failover in ~60–120 s with the same endpoint; the health check doesn't depend on the DB, so instances aren't cycled |
| Gradual traffic growth | Target tracking keeps average CPU near 50% (2–6 instances) |
| Sudden traffic spike | Step scaling adds +1 / +2 instances when requests per target pass 1,000 / 2,000 per minute |
| Static content load | Served from CloudFront, never reaching the instances |

## Monitoring and alerting

A CloudWatch dashboard tracks ALB requests, errors and latency, healthy hosts, Auto Scaling capacity, EC2 CPU and memory, RDS metrics and WAF allowed vs blocked requests.

Alarms send email through SNS for unhealthy hosts, target 5xx errors, high p95 latency, high fleet or RDS CPU, low RDS storage, WAF blocked-request spikes and a failing Route 53 health check. Auto Scaling launch and terminate events go to the same topic.

Application, access and boot logs are shipped to CloudWatch Logs by the CloudWatch agent, and RDS error and slow-query logs are exported there too.
