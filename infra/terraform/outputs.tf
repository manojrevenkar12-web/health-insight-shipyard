output "push_writer_endpoint" {
  value = databricks_model_serving.push_writer.name
}

output "judges_endpoint" {
  value = databricks_model_serving.judges.name
}

output "push_queue_url" {
  value = aws_sqs_queue.push.url
}

output "service_role_arn" {
  value = aws_iam_role.shipyard.arn
}

output "ecr_repository_url" {
  value = aws_ecr_repository.api.repository_url
}
