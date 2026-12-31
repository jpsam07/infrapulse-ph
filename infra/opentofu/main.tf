# OpenTofu (MPL-2.0) configuration for local Tier 2 SeaweedFS S3-compatible buckets and policies.
# Never hardcode credentials; supply access_key and secret_key via TF_VAR_* environment variables.

terraform {
  required_version = ">= 1.6.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region                      = var.s3_region
  access_key                  = var.seaweedfs_access_key
  secret_key                  = var.seaweedfs_secret_key
  skip_credentials_validation = true
  skip_metadata_api_check     = true
  skip_requesting_account_id  = true
  s3_use_path_style           = true

  endpoints {
    s3 = var.seaweedfs_s3_endpoint
  }
}

locals {
  medallion_buckets = toset([
    "bronze",
    "silver",
    "gold",
    "quarantine",
    "lakehouse",
  ])
}

resource "aws_s3_bucket" "medallion" {
  for_each = local.medallion_buckets
  bucket   = "${var.bucket_prefix}-${each.key}"

  tags = {
    Project     = "infrapulse-ph"
    Environment = var.environment
    Layer       = each.key
    ManagedBy   = "opentofu"
  }
}

resource "aws_s3_bucket_versioning" "medallion" {
  for_each = aws_s3_bucket.medallion
  bucket   = each.value.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "quarantine_retention" {
  bucket = aws_s3_bucket.medallion["quarantine"].id

  rule {
    id     = "expire-old-quarantine-versions"
    status = "Enabled"

    noncurrent_version_expiration {
      noncurrent_days = var.quarantine_retention_days
    }
  }
}

# Least-privilege read-only policy for public civic gold exports
resource "aws_s3_bucket_policy" "gold_public_readonly" {
  bucket = aws_s3_bucket.medallion["gold"].id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "AllowPublicViewerReadGold"
        Effect    = "Allow"
        Principal = { AWS = var.public_viewer_principal }
        Action    = ["s3:GetObject", "s3:ListBucket"]
        Resource = [
          aws_s3_bucket.medallion["gold"].arn,
          "${aws_s3_bucket.medallion["gold"].arn}/*",
        ]
      }
    ]
  })
}

# Least-privilege pipeline-writer policy restricted to medallion buckets
resource "aws_s3_bucket_policy" "lakehouse_pipeline_writer" {
  bucket = aws_s3_bucket.medallion["lakehouse"].id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "AllowPipelineWriterLakehouse"
        Effect    = "Allow"
        Principal = { AWS = var.pipeline_writer_principal }
        Action    = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject", "s3:ListBucket"]
        Resource = [
          aws_s3_bucket.medallion["lakehouse"].arn,
          "${aws_s3_bucket.medallion["lakehouse"].arn}/*",
        ]
      }
    ]
  })
}
