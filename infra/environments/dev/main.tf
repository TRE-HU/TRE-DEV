resource "random_password" "minio" {
  length  = 24
  special = false
}

resource "random_password" "postgres" {
  length  = 24
  special = false
}

resource "random_password" "jwt_secret" {
  length  = 48
  special = false
}

module "network" {
  source             = "../../modules/network"
  project            = var.project
  environment        = "dev"
  vpc_cidr           = var.vpc_cidr
  public_subnet_cidr = var.public_subnet_cidr
}

module "registry" {
  source      = "../../modules/registry"
  project     = var.project
  environment = "dev"
}

module "compute" {
  source             = "../../modules/compute"
  project            = var.project
  environment        = "dev"
  subnet_id          = module.network.public_subnet_id
  security_group_id  = module.network.app_security_group_id
  instance_type      = var.instance_type
  ecr_repository_url = module.registry.repository_url
  minio_password     = random_password.minio.result
  postgres_password  = random_password.postgres.result
  jwt_secret         = random_password.jwt_secret.result
}

module "database" {
  source      = "../../modules/database"
  project     = var.project
  environment = "dev"
}

module "objectstore" {
  source      = "../../modules/objectstore"
  project     = var.project
  environment = "dev"
}

module "oidc" {
  source      = "../../modules/oidc"
  project     = var.project
  environment = "dev"
  github_org  = var.github_org
  github_repo = var.github_repo
}

resource "aws_budgets_budget" "dev" {
  name         = "${var.project}-dev-monthly"
  budget_type  = "COST"
  limit_amount = "1"
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 50
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = var.budget_emails
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 90
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = var.budget_emails
  }
}
