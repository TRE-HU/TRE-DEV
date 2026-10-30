variable "project" {
  type        = string
  description = "Startup/project slug used in names and tags."
}

variable "environment" {
  type        = string
  description = "Environment name: dev, qa, or prod."
}

variable "vpc_cidr" {
  type        = string
  description = "CIDR for the TRE VPC."
}

variable "public_subnet_cidr" {
  type        = string
  description = "CIDR for the single public subnet (free-tier, one AZ)."
}
