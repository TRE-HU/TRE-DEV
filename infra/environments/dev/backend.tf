# Apply infra/bootstrap first, then fill in the bucket name.
# Locking uses the S3 native lockfile (no DynamoDB table).
terraform {
  backend "s3" {
    bucket       = "ghtre-dev-tfstate"
    key          = "dev/terraform.tfstate"
    region       = "us-east-1"
    encrypt      = true
    use_lockfile = true
  }
}
