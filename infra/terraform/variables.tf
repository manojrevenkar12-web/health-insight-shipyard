variable "region" {
  type    = string
  default = "eu-west-2"
}

variable "databricks_host" {
  type        = string
  description = "Workspace URL, e.g. https://dbc-1234.cloud.databricks.com"
}

variable "eks_cluster_name" {
  type        = string
  description = "Existing EKS cluster the API and push workers run on"
}

variable "namespace" {
  type    = string
  default = "ai-platform"
}

variable "push_writer_model" {
  type        = string
  description = "Unity Catalog name of the fine-tuned push model"
  default     = "ai_platform.models.push_writer_small_ft"
}

variable "push_writer_version" {
  type    = string
  default = "1"
}

variable "judge_model" {
  type    = string
  default = "ai_platform.models.safety_judges"
}

variable "judge_version" {
  type    = string
  default = "1"
}

variable "pregeneration_cluster_policy_id" {
  type        = string
  description = "Cluster policy for the nightly pregeneration job"
}
