terraform {
  backend "s3" {
    bucket = "sre-team-tf-backend-bucket-dev-621352866489"
    key    = "terraform.tfstate"
    region = "eu-west-1"  # S3 bucket location (not deployment region)
  }
}

# VPC Module
module "vpc" {
  source           = "../../modules/vpc"
  existing_vpc_id  = ""  # Will use default VPC in ap-south-1 or create new one
  vpc_name         = "sre-team-dev-vpc"
  public_subnets   = ["172.31.128.0/24", "172.31.129.0/24"]
  private_subnets  = ["172.31.130.0/24", "172.31.131.0/24"]
  azs              = ["ap-south-1a", "ap-south-1b"]
}

# IAM Module
module "iam" {
  source = "../../modules/iam"
  prefix = "sre-team-dev"
}

# EKS Module
module "eks" {
  source               = "../../modules/eks"
  cluster_name         = "sre-team-dev-eks"
  subnet_ids           = module.vpc.public_subnet_ids
  desired_capacity     = 2
  min_size             = 1
  max_size             = 3
  instance_types       = ["t3.medium"]
  ssh_key_name         = ""  # Specify your SSH key name or leave empty
  eks_cluster_role_arn = module.iam.eks_cluster_role_arn
  eks_node_role_arn    = module.iam.eks_node_role_arn
}

# ClusterRoleBinding for read-only access
resource "kubernetes_cluster_role_binding_v1" "dev_readonly_view" {
  metadata {
    name = "dev-readonly-view-binding"
    annotations = {
      description = "Binds the view ClusterRole to dev:readonly group for read-only access across the cluster"
    }
  }

  role_ref {
    api_group = "rbac.authorization.k8s.io"
    kind      = "ClusterRole"
    name      = "view"
  }

  subject {
    kind      = "Group"
    name      = "dev:readonly"
    api_group = "rbac.authorization.k8s.io"
  }

  depends_on = [module.eks]
}
