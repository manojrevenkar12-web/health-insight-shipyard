data "aws_caller_identity" "me" {}

data "aws_eks_cluster" "this" {
  name = var.eks_cluster_name
}

resource "aws_ecr_repository" "api" {
  name                 = "health-insight-shipyard"
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration {
    scan_on_push = true
  }
  encryption_configuration {
    encryption_type = "KMS"
  }
}

# Pushes that passed the checks wait here for the sender; failures go to a dead-letter queue.
resource "aws_sqs_queue" "push_dlq" {
  name                      = "shipyard-push-dlq"
  message_retention_seconds = 1209600
  sqs_managed_sse_enabled   = true
}

resource "aws_sqs_queue" "push" {
  name                       = "shipyard-push"
  visibility_timeout_seconds = 60
  sqs_managed_sse_enabled    = true
  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.push_dlq.arn
    maxReceiveCount     = 5
  })
}

resource "aws_secretsmanager_secret" "databricks_token" {
  name = "shipyard/databricks-serving-token"
}

resource "aws_secretsmanager_secret" "fcm" {
  name = "shipyard/fcm-service-account"
}

# IRSA: the service account in the cluster assumes this role; no keys in pods.
locals {
  oidc = replace(data.aws_eks_cluster.this.identity[0].oidc[0].issuer, "https://", "")
}

data "aws_iam_policy_document" "assume" {
  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = ["arn:aws:iam::${data.aws_caller_identity.me.account_id}:oidc-provider/${local.oidc}"]
    }
    condition {
      test     = "StringEquals"
      variable = "${local.oidc}:sub"
      values   = ["system:serviceaccount:${var.namespace}:shipyard"]
    }
  }
}

resource "aws_iam_role" "shipyard" {
  name               = "shipyard-service"
  assume_role_policy = data.aws_iam_policy_document.assume.json
}

data "aws_iam_policy_document" "shipyard" {
  statement {
    actions   = ["sqs:SendMessage", "sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"]
    resources = [aws_sqs_queue.push.arn]
  }
  statement {
    actions   = ["secretsmanager:GetSecretValue"]
    resources = [aws_secretsmanager_secret.databricks_token.arn, aws_secretsmanager_secret.fcm.arn]
  }
}

resource "aws_iam_role_policy" "shipyard" {
  role   = aws_iam_role.shipyard.id
  policy = data.aws_iam_policy_document.shipyard.json
}

resource "aws_cloudwatch_metric_alarm" "dlq" {
  alarm_name          = "shipyard-push-dlq-not-empty"
  namespace           = "AWS/SQS"
  metric_name         = "ApproximateNumberOfMessagesVisible"
  dimensions          = { QueueName = aws_sqs_queue.push_dlq.name }
  statistic           = "Maximum"
  period              = 300
  evaluation_periods  = 1
  threshold           = 0
  comparison_operator = "GreaterThanThreshold"
}
