# Model Serving for the fine-tuned push writer and the safety judges, with AI Gateway rate limits and
# inference tables so every request and response lands in Unity Catalog for audits and evals.

resource "databricks_model_serving" "push_writer" {
  name = "push-writer-small-ft"

  config {
    served_entities {
      name                       = "push-writer"
      entity_name                = var.push_writer_model
      entity_version             = var.push_writer_version
      min_provisioned_throughput = 0
      max_provisioned_throughput = 9500
      scale_to_zero_enabled      = false
    }
  }

  ai_gateway {
    usage_tracking_config {
      enabled = true
    }
    inference_table_config {
      enabled           = true
      catalog_name      = "ai_platform"
      schema_name       = "inference"
      table_name_prefix = "push_writer"
    }
    rate_limits {
      calls          = 6000
      key            = "endpoint"
      renewal_period = "minute"
    }
  }
}

resource "databricks_model_serving" "judges" {
  name = "safety-judges"

  config {
    served_entities {
      name                       = "judges"
      entity_name                = var.judge_model
      entity_version             = var.judge_version
      min_provisioned_throughput = 0
      max_provisioned_throughput = 9500
      scale_to_zero_enabled      = false
    }
  }

  ai_gateway {
    inference_table_config {
      enabled           = true
      catalog_name      = "ai_platform"
      schema_name       = "inference"
      table_name_prefix = "judges"
    }
  }
}

# Overnight: write tomorrow's pushes for every user, judge them, store them. In the morning the freshness
# check rewrites only the users who logged something since.
resource "databricks_job" "pregenerate" {
  name = "push-pregeneration"

  schedule {
    quartz_cron_expression = "0 0 1 * * ?"
    timezone_id            = "UTC"
  }

  job_cluster {
    job_cluster_key = "pregen"
    new_cluster {
      spark_version = "15.4.x-scala2.12"
      node_type_id  = "m6i.2xlarge"
      num_workers   = 4
      policy_id     = var.pregeneration_cluster_policy_id
    }
  }

  task {
    task_key        = "write_and_judge"
    job_cluster_key = "pregen"
    python_wheel_task {
      package_name = "health_insight_shipyard" # distribution name; entry point `pregenerate` -> shipyard.jobs.pregenerate:main
      entry_point  = "pregenerate"
    }
    library {
      whl = "/Volumes/ai_platform/artifacts/wheels/health_insight_shipyard-0.1.0-py3-none-any.whl"
    }
  }

  email_notifications {
    on_failure = ["ai-platform-oncall@example.com"]
  }
}
