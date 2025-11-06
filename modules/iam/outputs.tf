# modules/iam/outputs.tf


output "eks_cluster_role_arn" {
  value = aws_iam_role.eks_cluster_role.arn
}

output "eks_node_role_arn" {
  value = aws_iam_role.eks_node_role.arn
}

output "sre_team_role_arn" {
  value = aws_iam_role.sre_team_role.arn
}

output "monitoring_role_arn" {
  value = aws_iam_role.monitoring_role.arn
}
