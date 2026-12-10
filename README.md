# Scalable Web Application with ALB and Auto Scaling

**AWS Solutions Architect – Associate · Graduation Project 1 · EC2-based architecture**

A highly available web application on AWS. EC2 instances run in **private subnets across two Availability Zones** behind an **Application Load Balancer** protected by **AWS WAF**, scale with an **Auto Scaling group**, cache static content at the edge with **Amazon CloudFront**, and store data in a **Multi-AZ Amazon RDS for MySQL** database.

## Architecture

![Solution architecture](docs/architecture.png)

**Request flow:** Route 53 → CloudFront (edge cache for `/static/*`) → ALB + WAF → EC2 Auto Scaling group in private subnets → RDS MySQL Multi-AZ.

## AWS services

| Service | Role |
|---|---|
| Amazon VPC | 2 AZs, public / private-app / private-DB subnets, one NAT Gateway per AZ |
| EC2 + Auto Scaling | Amazon Linux 2023, 2–6 instances, target tracking (CPU 50%) + step scaling on request spikes |
| Application Load Balancer | HTTPS, Layer 7 listener rules, `/health` target group health checks |
| AWS WAF | OWASP Top 10 managed rules + per-IP rate limiting |
| Amazon CloudFront | Edge caching for static assets, HTTPS for viewers |
| Amazon RDS | MySQL 8.0 Multi-AZ, encrypted, automated backups |
| Route 53 + ACM | DNS, health checks and TLS certificates |
| Systems Manager | Session Manager shell access (no SSH, no bastion) |
| CloudWatch + SNS | Dashboard, alarms and email alerts |
| IAM + Secrets Manager | Least-privilege instance role, no hard-coded credentials |

## Key design points

- **High availability:** every tier spans two AZs; failed instances are replaced automatically and RDS fails over to its standby.
- **Scalability:** target tracking handles steady load, step scaling reacts to sudden traffic bursts, and CloudFront offloads static content.
- **Security:** defense in depth with WAF, ALB rules, chained security groups, NACLs and private subnets; encryption at rest and in transit; IMDSv2.
- **Operations:** CloudWatch dashboard, alarms with SNS notifications and centralized logs.

## Author

Mark Maher Nosihy – AWS Solutions Architect – Associate graduation project.
