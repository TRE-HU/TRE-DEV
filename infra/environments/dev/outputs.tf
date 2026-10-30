output "hello_world_url" {
  description = "Default AWS URL for the Hello World app. No custom domain."
  value       = module.compute.hello_world_url
}

output "instance_id" {
  value = module.compute.instance_id
}

output "ecr_repository_url" {
  value = module.registry.repository_url
}

output "github_actions_role_arn" {
  value = module.oidc.role_arn
}

output "postgres" {
  value = module.database.notes
}

output "object_storage" {
  value = module.objectstore.notes
}
