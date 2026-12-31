output "medallion_bucket_names" {
  description = "Map of medallion layer to provisioned SeaweedFS bucket name."
  value       = { for k, b in aws_s3_bucket.medallion : k => b.bucket }
}

output "seaweedfs_endpoint" {
  description = "Configured SeaweedFS S3-compatible endpoint."
  value       = var.seaweedfs_s3_endpoint
}
