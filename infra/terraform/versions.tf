terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.70"
    }
    databricks = {
      source  = "databricks/databricks"
      version = "~> 1.60"
    }
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = { app = "health-insight-shipyard", managed-by = "terraform" }
  }
}

provider "databricks" {
  host = var.databricks_host
}
