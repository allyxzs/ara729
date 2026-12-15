resource "aws_security_group" "api" {
  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = { ambiente = "producao" }
}

resource "aws_s3_bucket" "assets" {
  bucket = "assets-prod"
  acl    = "public-read"
}

resource "aws_db_instance" "principal" {
  engine                  = "postgres"
  publicly_accessible     = true
  storage_encrypted       = false
  backup_retention_period = 0
  deletion_protection     = false
  password                = "senha-super-secreta-123"
  tags = { ambiente = "producao" }
}

resource "aws_iam_policy" "ampla" {
  policy = jsonencode({
    Statement = [{ Effect = "Allow", Action = "*", Resource = "*" }]
  })
}

resource "aws_instance" "api" {
  ami                         = "ami-0123456789"
  associate_public_ip_address = true
}
