# S3-compatible vault using MinIO on the TRE VM — not Amazon S3 for app data.
# Remote Terraform state still uses S3, as required by the assignment.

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
variable "minio_password" {
  type      = string
  sensitive = true
}

locals {
  engine = "minio/minio:latest"
  user   = "treminio"
  port   = 9000
}

resource "terraform_data" "minio" {
  input = {
    engine    = local.engine
    name      = "${var.project}-${var.environment}-minio"
    port      = local.port
    public    = false
    placement = "docker-compose on the TRE EC2 host (not Amazon S3 for app data)"
  }
}

output "engine" {
  value = local.engine
}

output "compose_service" {
  description = "Docker Compose service fragment rendered onto the compute instance."
  sensitive   = true
  value       = <<-YAML
  minio:
    image: ${local.engine}
    container_name: tre-minio
    command: server /data --console-address :9001
    environment:
      MINIO_ROOT_USER: ${local.user}
      MINIO_ROOT_PASSWORD: ${var.minio_password}
    volumes:
      - miniodata:/data
    expose:
      - "${local.port}"
    restart: unless-stopped
YAML
}

output "notes" {
  value = "Write-once vault analogue. Reachable only on the ${var.project}-${var.environment} docker network."
}
