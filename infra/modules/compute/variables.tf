variable "project" {
  type = string
}

variable "environment" {
  type = string
}

variable "subnet_id" {
  type = string
}

variable "security_group_id" {
  type = string
}

variable "instance_type" {
  type        = string
  description = "Smallest compute that can run Docker Compose."
}

variable "ecr_repository_url" {
  type        = string
  description = "ECR repo that receives Hello World images tagged with the git SHA."
}

variable "minio_password" {
  type      = string
  sensitive = true
}
