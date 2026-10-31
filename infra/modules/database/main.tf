# Open-source PostgreSQL as a container on the TRE VM — not RDS / Aurora.

terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.80"
    }
  }
}

variable "project" { type = string }
variable "environment" { type = string }

locals {
  engine  = "postgres:16-alpine"
  db_name = "tre"
  user    = "tre"
  port    = 5432
}

resource "terraform_data" "postgres" {
  input = {
    engine    = local.engine
    name      = "${var.project}-${var.environment}-postgres"
    port      = local.port
    public    = false
    placement = "docker-compose on the TRE EC2 host (not RDS)"
  }
}

output "engine" {
  value = local.engine
}

output "compose_service" {
  description = "Docker Compose service fragment rendered onto the compute instance."
  value       = <<-YAML
  postgres:
    image: ${local.engine}
    container_name: tre-postgres
    environment:
      POSTGRES_DB: ${local.db_name}
      POSTGRES_USER: ${local.user}
      POSTGRES_HOST_AUTH_METHOD: trust
    volumes:
      - pgdata:/var/lib/postgresql/data
    expose:
      - "${local.port}"
    restart: unless-stopped
YAML
}

output "notes" {
  value = "Runs on the ${var.project}-${var.environment} EC2 host. Port ${local.port} is not published to the internet."
}
