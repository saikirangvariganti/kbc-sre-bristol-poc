# AWS EKS Cluster Module

variable "region" { type = string }
variable "environment" { type = string }
variable "cluster_name" { type = string }
variable "node_count" { type = number, default = 3 }
variable "instance_type" { type = string, default = "t3.xlarge" }

data "aws_caller_identity" "current" {}

resource "aws_eks_cluster" "primary" {
  name     = var.cluster_name
  role_arn = aws_iam_role.eks_cluster.arn

  vpc_config {
    subnet_ids              = aws_subnet.eks[*].id
    endpoint_private_access = true
    endpoint_public_access  = true
  }

  enabled_cluster_log_types = ["api", "audit", "authenticator", "controllerManager", "scheduler"]

  tags = {
    Environment = var.environment
    ManagedBy   = "terraform"
    Team        = "sre"
  }
}

resource "aws_eks_node_group" "primary" {
  cluster_name    = aws_eks_cluster.primary.name
  node_group_name = "${var.cluster_name}-ng"
  node_role_arn   = aws_iam_role.eks_node.arn
  subnet_ids      = aws_subnet.eks[*].id
  instance_types  = [var.instance_type]

  scaling_config {
    desired_size = var.node_count
    max_size     = var.node_count * 2
    min_size     = var.node_count
  }

  tags = { Environment = var.environment }
}

resource "aws_vpc" "eks" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  tags                 = { Name = "${var.cluster_name}-vpc" }
}

resource "aws_subnet" "eks" {
  count             = 3
  vpc_id            = aws_vpc.eks.id
  cidr_block        = "10.0.${count.index}.0/24"
  availability_zone = "${var.region}${["a","b","c"][count.index]}"
  tags              = { Name = "${var.cluster_name}-subnet-${count.index}" }
}

resource "aws_iam_role" "eks_cluster" {
  name = "${var.cluster_name}-cluster-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "eks.amazonaws.com" }, Action = "sts:AssumeRole" }]
  })
}

resource "aws_iam_role" "eks_node" {
  name = "${var.cluster_name}-node-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ Effect = "Allow", Principal = { Service = "ec2.amazonaws.com" }, Action = "sts:AssumeRole" }]
  })
}

output "cluster_endpoint" { value = aws_eks_cluster.primary.endpoint }
output "cluster_name" { value = aws_eks_cluster.primary.name }
