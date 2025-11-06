# modules/eks/variables.tf

variable "cluster_name" {
  description = "Name of the EKS Cluster"
  type        = string
}

variable "subnet_ids" {
  description = "List of subnet IDs for the EKS cluster"
  type        = list(string)
}

variable "desired_capacity" {
  description = "Desired number of nodes in the node group"
  type        = number
  default     = 2
}

variable "min_size" {
  description = "Minimum number of nodes"
  type        = number
  default     = 1
}

variable "max_size" {
  description = "Maximum number of nodes"
  type        = number
  default     = 3
}

variable "instance_types" {
  description = "EC2 instance types for the nodes"
  type        = list(string)
  default     = ["t3.medium"]
}

variable "ssh_key_name" {
  description = "EC2 SSH key name for node group (optional)"
  type        = string
  default     = ""
}

variable "eks_cluster_role_arn" {
  description = "IAM role ARN for the EKS cluster"
  type        = string
}

variable "eks_node_role_arn" {
  description = "IAM role ARN for the EKS node group"
  type        = string
}
