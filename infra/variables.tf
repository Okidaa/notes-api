variable "image" {
  description = "The Docker image of my Notes API from GHCR, tagged with a full commit SHA"
  type        = string
  default     = "ghcr.io/okidaa/notes-api:66346a26b1c9aaef60b8cbef51fa17e8c115d23f"
}

variable "internal_port" {
  description = "The port my service listens on inside the container - the contract's PORT"
  type        = number
  default     = 8080
}

variable "host_port" {
  description = "The port on my laptop: http://localhost:<host_port>/healthz"
  type        = number
  default     = 8080
}

variable "restart_policy" {
  description = "What Docker does when my service exits: no, on-failure, always or unless-stopped"
  type        = string
  default     = "no"
}
