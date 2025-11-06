# Root providers.tf

provider "aws" {
  region              = "ap-south-1"
  profile             = "621352866489_Administrator"   # Adjust this if you use a different AWS CLI profile
  allowed_account_ids = ["621352866489"]
}
