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

variable "postgres_compose" {
  type        = string
  description = "Docker Compose fragment from modules/database."
}

variable "minio_compose" {
  type        = string
  description = "Docker Compose fragment from modules/objectstore."
  sensitive   = true
}
