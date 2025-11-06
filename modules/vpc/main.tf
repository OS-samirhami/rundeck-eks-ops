// modules/vpc/main.tf

locals {
  vpc_id = var.existing_vpc_id != "" ? var.existing_vpc_id : aws_vpc.this[0].id
  use_existing_vpc = var.existing_vpc_id != ""
}

// Create a new VPC if existing_vpc_id is empty
resource "aws_vpc" "this" {
  count      = local.use_existing_vpc ? 0 : 1
  cidr_block = "172.31.0.0/16"
  
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = {
    Name = var.vpc_name
  }
}

// Create Internet Gateway for new VPC
resource "aws_internet_gateway" "this" {
  count  = local.use_existing_vpc ? 0 : 1
  vpc_id = aws_vpc.this[0].id

  tags = {
    Name = "${var.vpc_name}-igw"
  }
}

// Lookup existing Internet Gateway if using existing VPC
data "aws_internet_gateway" "existing" {
  count = local.use_existing_vpc ? 1 : 0
  
  filter {
    name   = "attachment.vpc-id"
    values = [local.vpc_id]
  }
}

// Create public subnets
resource "aws_subnet" "public" {
  count                   = length(var.public_subnets)
  vpc_id                  = local.vpc_id
  cidr_block              = var.public_subnets[count.index]
  availability_zone       = element(var.azs, count.index)
  map_public_ip_on_launch = true

  tags = {
    Name = "${var.vpc_name}-public-${count.index}"
  }
}

// Create private subnets
resource "aws_subnet" "private" {
  count             = length(var.private_subnets)
  vpc_id            = local.vpc_id
  cidr_block        = var.private_subnets[count.index]
  availability_zone = element(var.azs, count.index)

  tags = {
    Name = "${var.vpc_name}-private-${count.index}"
  }
}

// Create a route table for public subnets
resource "aws_route_table" "public" {
  vpc_id = local.vpc_id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = local.use_existing_vpc ? data.aws_internet_gateway.existing[0].id : aws_internet_gateway.this[0].id
  }

  tags = {
    Name = "${var.vpc_name}-public-rt"
  }
}

// Associate the public subnets with the public route table
resource "aws_route_table_association" "public" {
  count          = length(aws_subnet.public)
  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public.id
}
