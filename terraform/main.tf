terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project   = "Nebula Mission Control"
      ManagedBy = "Terraform"
    }
  }
}

variable "aws_region" {
  description = "AWS region containing the Nebula infrastructure."
  type        = string
  default     = "ap-southeast-2"
}

variable "instance_id" {
  description = "Existing Nebula DevOps EC2 instance ID."
  type        = string
  default     = "i-079f090b6c4e448c6"
}

variable "iam_role_name" {
  description = "Existing IAM role attached to the Nebula EC2 instance."
  type        = string
  default     = "Nebula-EC2-ECR-Role"
}

data "aws_instance" "nebula" {
  instance_id = var.instance_id
}

data "aws_security_group" "nebula" {
  id = tolist(data.aws_instance.nebula.vpc_security_group_ids)[0]
}

resource "aws_ecr_repository" "backend" {
  name                 = "nebula-backend"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = false
  }

  encryption_configuration {
    encryption_type = "AES256"
  }
}

resource "aws_ecr_repository" "frontend" {
  name                 = "nebula-frontend"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = false
  }

  encryption_configuration {
    encryption_type = "AES256"
  }
}

resource "aws_iam_role" "nebula_ec2_ecr" {
  name = var.iam_role_name

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Service = "ec2.amazonaws.com"
        }
        Action = "sts:AssumeRole"
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "ecr_power_user" {
  role       = aws_iam_role.nebula_ec2_ecr.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryPowerUser"
}

import {
  to = aws_ecr_repository.backend
  id = "nebula-backend"
}

import {
  to = aws_ecr_repository.frontend
  id = "nebula-frontend"
}

import {
  to = aws_iam_role.nebula_ec2_ecr
  id = var.iam_role_name
}

import {
  to = aws_iam_role_policy_attachment.ecr_power_user
  id = "${var.iam_role_name}/arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryPowerUser"
}

output "instance_id" {
  description = "Nebula EC2 instance ID."
  value       = data.aws_instance.nebula.id
}

output "instance_public_ip" {
  description = "Nebula EC2 public IPv4 address."
  value       = data.aws_instance.nebula.public_ip
}

output "instance_private_ip" {
  description = "Nebula EC2 private IPv4 address."
  value       = data.aws_instance.nebula.private_ip
}

output "security_group_id" {
  description = "Security group attached to the Nebula EC2 instance."
  value       = data.aws_security_group.nebula.id
}

output "backend_ecr_repository_url" {
  description = "Backend ECR repository URL."
  value       = aws_ecr_repository.backend.repository_url
}

output "frontend_ecr_repository_url" {
  description = "Frontend ECR repository URL."
  value       = aws_ecr_repository.frontend.repository_url
}

output "iam_role_arn" {
  description = "IAM role ARN used by the Nebula EC2 instance."
  value       = aws_iam_role.nebula_ec2_ecr.arn
}
