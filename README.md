# Global Health TRE — delivery platform

Cloud is **AWS**, not GitHub Pages. GitHub holds code and Actions; AWS holds the three environments.

## Team

| Name | Role |
|---|---|
| Anu Upadhyaya | Developer |
| Adeoluwa Adekanmbi | Scrum Master + Developer |
| Manushi Khatri | Developer |
| Jibek Gupta | Developer |

## Provider

**AWS.** Free-tier VPC, t3.micro, ECR, S3 state. Submitted Kubernetes is scaled down to Docker Compose on one EC2 (k3s/EKS would leave free tier). PostgreSQL and MinIO run as containers, not RDS/S3 for app data.

## Cloud environments (AWS isolation)

One **AWS Organizations member account** per environment. Organization ID `o-2zi4ymlkk`.

| Role | Account name | Account ID | Email |
|---|---|---|---|
| Management (no app deploy) | Jibek | `654654440764` | jibek.gupta@bison.howard.edu |
| DEV | tre-dev | `599095357594` | jibek.gupta+ghtre-dev@bison.howard.edu |
| QA | tre-qa | `658408809303` | jibek.gupta+ghtre-qa@bison.howard.edu |
| PROD | tre-prod | `385865445104` | jibek.gupta+ghtre-prod@bison.howard.edu |

Terraform and Hello World run only in **tre-dev**. QA and prod stay empty in this assignment.

Tags on every resource: `project=ghtre`, `environment=dev|qa|prod`.

### Instructor admin (Part 2)

In **IAM Identity Center**, create a user `eric@alchangroup.com` and assign **AdministratorAccess** on **tre-dev**, **tre-qa**, and **tre-prod**. Do not use the root user for daily work.

## Architecture → Terraform (Part 3)

Terraform lives in `infra/`: reusable `modules/` and `environments/dev/` (root + `dev.tfvars`). It is applied from the **infrastructure** branch. No resource in tre-dev is created by clicking in the console.

| Architecture (B2 / C) | Terraform | Dev sizing |
|---|---|---|
| User → TRE app (HTTP, no custom domain) | `modules/compute` `aws_instance` + `aws_eip`, SG port 80 | t3.micro, one AZ |
| TRE application (modular monolith) | `modules/compute` + `modules/registry` (`aws_ecr_repository`) | 1 container |
| Kubernetes Deployment/Service | Docker Compose on the VM (cost scale-down from k3s/EKS) | 1 node |
| PostgreSQL metadata + audit | `modules/database` (`terraform_data.postgres` + compose) → `postgres:16-alpine` on the VM | 1 container, volume, not public |
| Object storage / WORM vault | `modules/objectstore` (`terraform_data.minio` + compose) → MinIO on the VM | 1 container, volume, not public |
| Network / trust boundary | `modules/network` VPC + public subnet + SG | 10.0.0.0/16 |
| GitHub Actions → AWS | `modules/oidc` IAM OIDC provider + role (no access keys) | trust limited to `TRE-HU/TRE-DEV` |
| Terraform remote state | `infra/bootstrap` S3 + `use_lockfile` | `ghtre-dev-tfstate` |

## Pipelines (AWS)

```
TRE-HU/DEV
  infrastructure branch  --(Actions OIDC)-->  terraform apply  -->  AWS tre-dev (599095357594)
  main branch            --(Actions OIDC)-->  ECR + SSM deploy -->  EC2 Hello World
TRE-HU/QA, TRE-HU/PROD   created only; no deploy in this assignment
```

Hello World URL (live placeholder until the app pipeline deploys a SHA): **http://3.235.215.109/**

| Output | Value |
|---|---|
| `hello_world_url` | http://3.235.215.109/ |
| `instance_id` | `i-0ef47dd26bb86bec6` |
| `ecr_repository_url` | `599095357594.dkr.ecr.us-east-1.amazonaws.com/ghtre-dev-app` |
| `github_actions_role_arn` | `arn:aws:iam::599095357594:role/ghtre-dev-github` |

## Local terraform plan (Part 3)

Sign into the **tre-dev** account (`599095357594`), not the management account:

```bash
export AWS_PROFILE=tre-dev
aws sts get-caller-identity   # Account must be 599095357594

cd infra/bootstrap
terraform init
terraform apply               # creates ghtre-dev-tfstate (once)

cd ../environments/dev
terraform init
terraform fmt -check -recursive ../..
terraform validate
terraform plan -var-file=dev.tfvars
terraform apply -var-file=dev.tfvars
terraform plan -var-file=dev.tfvars   # must show no changes
```

Hello World URL is the output `hello_world_url` (`http://<elastic-ip>/`). No passwords, keys, or tokens are in `.tf` or `.tfvars`; MinIO’s password is a `random_password` kept in remote state.

## What this assignment is not

- GitHub Pages is not a cloud environment.
- Do not deploy real TRE features yet.
- Do not commit `*.tfstate` or cloud keys.
