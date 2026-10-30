# AWS infrastructure (dev)

Terraform lives here. Cloud = AWS. Do not apply from a GitHub Pages workflow.

```
infra/
  bootstrap/              S3 state bucket (local state, once)
  modules/network|compute|database|objectstore|registry|oidc
  environments/dev/       root module + dev.tfvars
  environments/qa|prod/   empty accounts for later
```

State: `s3://ghtre-dev-tfstate/dev/terraform.tfstate` with `use_lockfile = true`.
