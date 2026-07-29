variable "aws_region" {
  type        = string
  default     = "ap-south-1"
  description = "Target AWS Region"
}

variable "project_name" {
  type        = string
  default     = "myschool"
  description = "Project name tag prefix"
}

variable "db_password" {
  type        = string
  default     = "SuperSecurePassword123!"
  description = "Database master password"
}

variable "redis_auth_token" {
  type        = string
  default     = "SuperSecureRedisPassword123!"
  description = "Redis AUTH token (minimum 16 characters)"
}
