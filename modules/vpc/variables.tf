variable "existing_vpc_id" {
  type        = string
  description = "ID of an existing VPC to use for deployment."
}

variable "vpc_name" {
  type        = string
  description = "Name for the VPC"
  default     = "sre-team-vpc"
}

variable "public_subnets" {
  type        = list(string)
  description = "List of public subnet CIDRs. Must be within the VPC's CIDR (172.31.0.0/16)."
  default     = ["172.31.128.0/24", "172.31.129.0/24"]
}

variable "private_subnets" {
  type        = list(string)
  description = "List of private subnet CIDRs. Must be within the VPC's CIDR (172.31.0.0/16)."
  default     = ["172.31.130.0/24", "172.31.131.0/24"]
}

variable "azs" {
  type        = list(string)
  description = "List of availability zones for the subnets"
  default     = ["ap-south-1a", "ap-south-1b"]
}
