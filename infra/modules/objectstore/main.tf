# S3-compatible vault using MinIO on the TRE VM — not Amazon S3 for app data.
# Remote Terraform state still uses S3, as required by the assignment.

variable "project" { type = string }
variable "environment" { type = string }

output "engine" {
  value = "minio/minio"
}

output "notes" {
  value = "Write-once vault analogue. Reachable only on the ${var.project}-${var.environment} docker network."
}
