# Shared variables for multi-cloud SRE infrastructure

variable "common_tags" {
  type = map(string)
  default = {
    project    = "kbc-sre"
    managed_by = "terraform"
    team       = "sre"
  }
}

variable "monitoring_enabled" {
  type    = bool
  default = true
}

variable "cost_alerts_threshold_monthly" {
  type    = number
  default = 5000
  description = "Monthly cost alert threshold in GBP"
}

variable "slo_availability_target" {
  type    = number
  default = 0.9995
  description = "Global SLO availability target (99.95%)"
}
