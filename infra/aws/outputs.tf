output "vpc_id" {
  value       = aws_vpc.main.id
  description = "VPC ID"
}

output "ec2_public_ip" {
  value       = aws_instance.web.public_ip
  description = "Public IP address of the EC2 instance"
}

output "ec2_public_dns" {
  value       = aws_instance.web.public_dns
  description = "Public DNS of the EC2 instance"
}

output "db_endpoint" {
  value       = aws_db_instance.postgres.endpoint
  description = "PostgreSQL DB instance endpoint"
}

output "redis_primary_endpoint" {
  value       = aws_elasticache_replication_group.redis.primary_endpoint_address
  description = "Redis replication group primary endpoint"
}

output "uploads_bucket" {
  value       = aws_s3_bucket.uploads.id
  description = "Uploads S3 bucket name"
}

output "documents_bucket" {
  value       = aws_s3_bucket.documents.id
  description = "Documents S3 bucket name"
}

output "backups_bucket" {
  value       = aws_s3_bucket.backups.id
  description = "Backups S3 bucket name"
}

output "secrets_manager_arn" {
  value       = aws_secretsmanager_secret.app_secrets.arn
  description = "Secrets Manager secret ARN"
}
