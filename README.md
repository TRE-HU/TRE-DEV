# Global Health TRE — delivery platform

Cloud is **AWS**, not GitHub Pages. GitHub holds code and Actions. AWS Organizations member accounts hold the three environments.

**Dev repository:** https://github.com/TRE-HU/TRE-DEV  
**Hello World (live):** http://3.235.215.109/

## Team

| Name | Role |
|---|---|
| Anu Upadhyaya | Developer |
| Adeoluwa Adekanmbi | Scrum Master + Developer |
| Manushi Khatri | Developer |
| Jibek Gupta | Developer |

Instructor access: GitHub user [eawilli24](https://github.com/eawilli24) (`eric@alchangroup.com`) is invited as **Admin** on TRE-DEV, TRE-QA, and TRE-PROD. IAM Identity Center user `eric@alchangroup.com` is assigned **AdministratorAccess** on tre-dev, tre-qa, and tre-prod.

## Provider

**AWS.** The submitted architecture is Kubernetes; this assignment runs the same modules on free-tier sizing: one `t3.micro` EC2, Docker Compose, ECR, and S3 for Terraform state. k3s/EKS and RDS would leave the free tier. PostgreSQL runs as a container on the VM, not as RDS. Uploaded files are kept in the write-once vault on the VM's disk (`TRE_STORAGE_BACKEND=local`, mounted at `/opt/tre/vault`), not in S3. The app also supports an S3-compatible vault (`TRE_STORAGE_BACKEND=s3`, for example MinIO), but the deployed app does not use it. No custom domain.

## Cloud environments (AWS isolation)

One **AWS Organizations member account** per environment. Organization ID `o-2zi4ymlkk`. Identity Center start URL: https://d-9a6750d19b.awsapps.com/start (home region `us-east-2`). App resources are in `us-east-1`.

| Role | Account name | Account ID | Email |
|---|---|---|---|
| Management (no app deploy) | Jibek | `654654440764` | jibek.gupta@bison.howard.edu |
| DEV | tre-dev | `599095357594` | jibek.gupta+ghtre-dev@bison.howard.edu |
| QA | tre-qa | `658408809303` | jibek.gupta+ghtre-qa@bison.howard.edu |
| PROD | tre-prod | `385865445104` | jibek.gupta+ghtre-prod@bison.howard.edu |

Terraform and Hello World run only in **tre-dev**. QA and prod accounts exist and stay empty in this assignment.

Tags on every resource: `project=ghtre`, `environment=dev|qa|prod`. Monthly budget alert: `ghtre-dev-monthly`.

## Architecture → Terraform (Part 3)

Terraform lives in `infra/`: reusable `modules/` and `environments/dev/` (root + `dev.tfvars`). It is applied from the **infrastructure** branch. No resource in tre-dev is created by clicking in the console.

| Architecture (B2 / C) | Terraform | Dev sizing |
|---|---|---|
| User → TRE app (HTTP, no custom domain) | `modules/compute` `aws_instance` + `aws_eip`, SG port 80 | t3.micro, one AZ |
| TRE application (modular monolith) | `modules/compute` + `modules/registry` (`aws_ecr_repository`) | 1 container |
| Kubernetes Deployment/Service | Docker Compose on the VM (cost scale-down from k3s/EKS) | 1 node |
| PostgreSQL metadata + audit | `modules/database` → `postgres:16-alpine` on the VM | 1 container, volume, not public |
| Object storage / WORM vault | Local-disk vault on the VM, set by the `app.yml` deploy (`TRE_STORAGE_BACKEND=local`). `modules/objectstore` still provisions a MinIO container that the app is not configured to use; removing it is a known follow-up | `/opt/tre/vault`, not public |
| Network / trust boundary | `modules/network` VPC + public subnet + SG | 10.0.0.0/16 |
| GitHub Actions → AWS | `modules/oidc` IAM OIDC provider + role (no access keys) | trust limited to `TRE-HU/TRE-DEV` |
| Terraform remote state | `infra/bootstrap` S3 + `use_lockfile` | `ghtre-dev-tfstate` |

## Repositories, branches, pipelines, environments

```mermaid
flowchart LR
  subgraph github [GitHub org TRE-HU]
    DEV[TRE-DEV]
    QA[TRE-QA]
    PROD[TRE-PROD]
  end
  subgraph tredev [TRE-DEV branches]
    INFRA[infrastructure]
    MAIN[main]
  end
  subgraph awsorg [AWS Organizations]
    ADEV["tre-dev 599095357594"]
    AQA["tre-qa 658408809303"]
    APROD["tre-prod 385865445104"]
  end
  DEV --> INFRA
  DEV --> MAIN
  INFRA -->|"Actions infra.yml OIDC plan/apply"| ADEV
  MAIN -->|"Actions app.yml OIDC ECR+SSM"| ADEV
  QA -.->|"repo only, no deploy"| AQA
  PROD -.->|"repo only, no deploy"| APROD
```

```
TRE-HU/TRE-DEV
  pull request → infrastructure   terraform fmt, validate, plan
  merge → infrastructure          terraform apply  →  AWS tre-dev
  pull request → main             Hello World tests
  merge → main                    build image, push ECR, SSM deploy → EC2
TRE-HU/TRE-QA and TRE-HU/TRE-PROD exist; they are not wired to apply or deploy.
```

## Hello World

| | |
|---|---|
| URL | **http://3.235.215.109/** |
| Terraform output `hello_world_url` | http://3.235.215.109/ |
| `instance_id` | `i-0ef47dd26bb86bec6` |
| `ecr_repository_url` | `599095357594.dkr.ecr.us-east-1.amazonaws.com/ghtre-dev-app` |
| `github_actions_role_arn` | `arn:aws:iam::599095357594:role/ghtre-dev-github` |

The page shows **Hello World**, startup name **Global Health TRE**, environment **dev**, and the commit SHA it was built from. No custom domain.

## Local terraform plan (new team member)

Sign into the **tre-dev** account (`599095357594`), not the management account. Identity Center region is `us-east-2`; Terraform region is `us-east-1`.

```bash
# ~/.aws/config profile tre-dev → account 599095357594, AdministratorAccess, region us-east-1
aws sso login --profile tre-dev
export AWS_PROFILE=tre-dev
aws sts get-caller-identity   # Account must be 599095357594

cd infra/bootstrap
terraform init
terraform apply               # creates s3://ghtre-dev-tfstate (once)

cd ../environments/dev
terraform init
terraform fmt -check -recursive ../..
terraform validate
terraform plan -var-file=dev.tfvars
```

A second `terraform plan -var-file=dev.tfvars` after a successful apply should show **no changes**.

Do not apply `infra/environments/qa` or `infra/environments/prod`. No passwords, keys, or tokens are in `.tf` or `.tfvars`; MinIO’s password is a `random_password` kept in remote state. Do not commit `*.tfstate`.

## Evidence

| What | Link |
|---|---|
| Merged infrastructure PR (Terraform on `infrastructure`) | https://github.com/TRE-HU/TRE-DEV/pull/2 |
| Merged infrastructure PR with green plan + apply (OIDC trust) | https://github.com/TRE-HU/TRE-DEV/pull/3 |
| Plan on that PR | https://github.com/TRE-HU/TRE-DEV/actions/runs/41164685104 |
| Successful apply on merge to `infrastructure` | https://github.com/TRE-HU/TRE-DEV/actions/runs/41164694037 |
| App pipeline PR (deploy path on `main`) | https://github.com/TRE-HU/TRE-DEV/pull/4 |
| Successful app deploy of Hello World + SHA | https://github.com/TRE-HU/TRE-DEV/actions/runs/41165469094 |
| Greeting change on `main` (`Hello World from the TRE vault`) | https://github.com/TRE-HU/TRE-DEV/commit/666a9bd173514bc6a64075ac7c3c33200a22125b |
| Successful app deploy of the new greeting + new SHA | https://github.com/TRE-HU/TRE-DEV/actions/runs/41165846000 |
| Live URL after greeting change | http://3.235.215.109/ |

Instructor GitHub Admin invites (pending acceptance by `eawilli24`):

- https://github.com/TRE-HU/TRE-DEV/settings/access
- https://github.com/TRE-HU/TRE-QA/settings/access
- https://github.com/TRE-HU/TRE-PROD/settings/access

Instructor AWS admin (Identity Center user `eric` / `eric@alchangroup.com`, permission set **AdministratorAccess**):

![eric AWS accounts](docs/evidence/eric-accounts.png)

**DEV** (`599095357594`):

![eric admin tre-dev](docs/evidence/eric-admin-dev.png)

**QA** (`658408809303`):

![eric admin tre-qa](docs/evidence/eric-admin-qa.png)

**PROD** (`385865445104`):

![eric admin tre-prod](docs/evidence/eric-admin-prod.png)

## What this assignment is not

- GitHub Pages is not a cloud environment.
- Do not deploy real TRE features yet.
- Do not commit `*.tfstate` or cloud keys.
