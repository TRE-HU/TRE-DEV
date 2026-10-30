output "instance_id" {
  value = aws_instance.app.id
}

output "public_ip" {
  value = aws_eip.app.public_ip
}

output "hello_world_url" {
  value = "http://${aws_eip.app.public_ip}/"
}
