# modules/iam/variables.tf


variable "prefix" {
  description = "Prefix for naming IAM resources"
  type        = string
  default     = "sre-team"
}
