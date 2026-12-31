variable "environment" {
  description = "Deployment environment label (local-tier2, staging, etc.)."
  type        = string
  default     = "local-tier2"
}

variable "bucket_prefix" {
  description = "Prefix applied to all SeaweedFS medallion buckets."
  type        = string
  default     = "infrapulse"
}

variable "s3_region" {
  description = "S3-compatible region name for SeaweedFS."
  type        = string
  default     = "ap-southeast-1"
}

variable "seaweedfs_s3_endpoint" {
  description = "Local Tier 2 SeaweedFS S3 gateway URL."
  type        = string
  default     = "http://localhost:8333"
}

variable "seaweedfs_access_key" {
  description = "SeaweedFS S3 access key supplied via TF_VAR_seaweedfs_access_key."
  type        = string
  sensitive   = true
}

variable "seaweedfs_secret_key" {
  description = "SeaweedFS S3 secret key supplied via TF_VAR_seaweedfs_secret_key."
  type        = string
  sensitive   = true
}

variable "quarantine_retention_days" {
  description = "Days to retain noncurrent quarantine object versions."
  type        = number
  default     = 90
}

variable "public_viewer_principal" {
  description = "Principal identifier for read-only Gold access."
  type        = string
  default     = "arn:aws:iam::000000000000:role/infrapulse-public-viewer"
}

variable "pipeline_writer_principal" {
  description = "Principal identifier for medallion pipeline writes."
  type        = string
  default     = "arn:aws:iam::000000000000:role/infrapulse-pipeline-writer"
}
