# Global Health TRE — delivery platform

Cloud is **AWS**, not GitHub Pages. GitHub holds code and Actions; AWS holds the three environments.

This README is local until you choose to publish it. Nothing here was pushed.

## Team

| Name | Role |
|---|---|
| Anu Upadhyaya | Developer |
| Adeoluwa Adekanmbi | Scrum Master + Developer |
| Manushi Khatri | Developer |
| Jibek Gupta | Developer |

## Provider

**AWS** (account `654654440764` today). Free-tier VPC, t3.micro, ECR, S3 state. Submitted Kubernetes is scaled down to Docker Compose on one EC2 (k3s/EKS would leave free tier). PostgreSQL and MinIO run as containers, not RDS/S3 for app data.

## Cloud environments (AWS isolation)

Assignment unit: one **AWS Organizations member account** per environment.

| Environment | Intended account name | Status |
|---|---|---|
| dev | `ghtre-dev` | Terraform in `infra/environments/dev` |
| qa | `ghtre-qa` | Empty account (placeholder) |
| prod | `ghtre-prod` | Empty account (placeholder) |

Until Organizations member accounts exist, treat `654654440764` as the management/dev account. After you create the three accounts, put the account IDs here.

Tags on every resource: `project=ghtre`, `environment=dev|qa|prod`.

### Instructor admin (Part 2)

In **IAM Identity Center**, create a user `eric@alchangroup.com` and assign **AdministratorAccess** on `ghtre-dev`, `ghtre-qa`, and `ghtre-prod`. Do not use the root user for daily work.

## Architecture → Terraform

| Architecture (B2 / C) | Terraform | Dev sizing |
|---|---|---|
| User → TRE app (HTTPS) | `modules/compute` EC2 + EIP, SG port 80 | t3.micro, one AZ |
| TRE application (modular monolith) | `modules/compute` + `modules/registry` (ECR image) | 1 container |
| Kubernetes Deployment/Service | Docker Compose on the VM (cost scale-down) | 1 node |
| PostgreSQL metadata + audit | `modules/database` → `postgres:16-alpine` on the VM | 1 container, not public |
| Object storage / WORM vault | `modules/objectstore` → MinIO on the VM | 1 container, not public |
| Network / trust boundary | `modules/network` VPC + public subnet + SG | 10.0.0.0/16 |
| GitHub Actions → AWS | `modules/oidc` IAM role (no access keys) | trust limited to `jibekgupta/TRE-DEV` |
| Terraform remote state | `infra/bootstrap` S3 + lockfile | `ghtre-dev-tfstate` |

## Pipelines (AWS)

```
TRE-DEV
  infrastructure branch  --(Actions OIDC)-->  terraform apply  -->  AWS ghtre-dev
  main branch            --(Actions OIDC)-->  ECR + SSM deploy -->  EC2 Hello World
TRE-QA / TRE-PROD        created only; no deploy in this assignment
```

Hello World URL is the Terraform output `hello_world_url` (`http://<elastic-ip>/`). No custom domain.

## Local terraform plan (no apply required)

AWS SSO on this laptop is currently expired. After `aws sso login`:

```bash
cd infra/bootstrap
terraform init
terraform apply   # creates ghtre-dev-tfstate only

cd ../environments/dev
terraform init
terraform fmt -check -recursive ../..
terraform validate
terraform plan -var-file=dev.tfvars
```

A second plan after a successful apply should be empty.

## What this assignment is not

- GitHub Pages is not a cloud environment.
- Do not deploy real TRE features yet.
- Do not commit `*.tfstate` or cloud keys.
