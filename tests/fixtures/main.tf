provider "aws" { region = "us-east-1" }
variable "size" { default = "t3.micro" }
resource "aws_instance" "web" { instance_type = var.size }
