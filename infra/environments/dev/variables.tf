variable "project" {
  type        = string
  description = "Startup slug."
}

variable "aws_region" {
  type        = string
  description = "AWS region for the dev account."
}

variable "vpc_cidr" {
  type = string
}

variable "public_subnet_cidr" {
  type = string
}

variable "instance_type" {
  type = string
}

variable "github_org" {
  type = string
}

variable "github_repo" {
  type = string
}

variable "budget_emails" {
  type        = list(string)
  description = "Team emails for 50% and 90% AWS budget alerts."
}
