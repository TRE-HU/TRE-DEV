# Open-source PostgreSQL as a container on the TRE VM — not RDS / Aurora.
# Compose service is rendered onto the compute instance (see modules/compute).

variable "project" { type = string }
variable "environment" { type = string }

output "engine" {
  value = "postgres:16-alpine"
}

output "notes" {
  value = "Runs on the ${var.project}-${var.environment} EC2 host. Port 5432 is not published to the internet."
}
