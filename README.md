# sre-team-eks - Simplified EKS Deployment

A simplified Terraform configuration to deploy an EKS cluster in AWS ap-south-1 region.

## Overview

This Terraform project deploys:
- **VPC**: Network infrastructure with public and private subnets
- **IAM**: Roles and policies for EKS cluster and node groups
- **EKS**: Kubernetes cluster with configurable node groups
- **EKS Access Entry**: Grants Rundeck role read-only access via `dev:readonly` group
- **ClusterRoleBinding**: Automatically deployed via Terraform for read-only RBAC

## Configuration

- **AWS Account**: 621352866489 (locked for safety)
- **Region**: ap-south-1 (Mumbai)
- **Instance Type**: t3.medium
- **Node Count**: Min 1, Desired 2, Max 3
- **Availability Zones**: ap-south-1a, ap-south-1b

## Prerequisites

1. AWS CLI configured with credentials for account **621352866489**
2. Terraform installed (v1.0+)
3. S3 bucket for state backend: `sre-team-tf-backend-bucket-dev` (must exist in account 621352866489)
4. IAM role `Rundeck_Access_ODC` must exist in account 621352866489
5. (Optional) EC2 SSH key pair in ap-south-1 region

## Deployment Steps

1. **Navigate to the environment directory**:
   ```bash
   cd environments/dev
   ```

2. **Initialize Terraform**:
   ```bash
   terraform init
   ```

3. **Review the plan**:
   ```bash
   terraform plan
   ```

4. **Apply the configuration**:
   ```bash
   terraform apply
   ```

   If you encounter dependency issues, target resources individually:
   ```bash
   terraform apply -target=module.vpc -target=module.iam -target=module.eks
   ```

5. **Configure kubectl**:
   ```bash
   aws eks update-kubeconfig --region ap-south-1 --name sre-team-dev-eks
   ```

6. **Verify RBAC Configuration** (automatically deployed):
   ```bash
   kubectl get clusterrolebinding dev-readonly-view-binding
   kubectl describe clusterrolebinding dev-readonly-view-binding
   ```

   The ClusterRoleBinding is now automatically deployed by Terraform and grants read-only access to the `dev:readonly` group.

7. **(Optional) Deploy Test Applications**:
   ```bash
   kubectl apply -f deployments/crashy-deployment.yaml
   ```

   This deploys a test application that intentionally crashes for testing monitoring and alerting.

## Project Structure

```
sre-team-stack/
├── modules/
│   ├── vpc/          # VPC and networking
│   ├── iam/          # IAM roles and policies
│   └── eks/          # EKS cluster and node groups
├── environments/
│   └── dev/
│       ├── main.tf
│       ├── providers.tf
│       └── variables.tf
├── rbac/             # Kubernetes RBAC manifests
│   └── readonly-clusterrolebinding.yaml
├── deployments/      # Test/demo application manifests
│   └── crashy-deployment.yaml
└── README.md
```

## Customization

To modify the configuration, edit `environments/dev/main.tf`:
- Change instance type in the `instance_types` parameter
- Adjust node counts in scaling configuration
- Update VPC settings (CIDR blocks, subnets)
- Specify SSH key name for node access

## EKS Access Management

### Pre-configured Access Entry

The Terraform configuration automatically creates an EKS Access Entry for:

- **IAM Role**: `arn:aws:iam::621352866489:role/Rundeck_Access_ODC`
- **Kubernetes Groups**: `dev:readonly`
- **Access Level**: Read-only via the ClusterRoleBinding (see `rbac/`)

This allows the Rundeck role to authenticate to the EKS cluster and be assigned to the `dev:readonly` group, which has read-only permissions cluster-wide.

### Adding Additional Access Entries

To grant access to additional IAM users or roles, add more `aws_eks_access_entry` resources in `environments/dev/main.tf`:

```hcl
resource "aws_eks_access_entry" "additional_user" {
  cluster_name      = module.eks.cluster_name
  principal_arn     = "arn:aws:iam::621352866489:user/your-user"
  kubernetes_groups = ["dev:readonly"]  # Or other groups
  type              = "STANDARD"
  
  depends_on = [module.eks]
}
```

### Verifying Access Entries

After deployment, verify the access entries:

```bash
aws eks list-access-entries --cluster-name sre-team-dev-eks --region eu-west-1
aws eks describe-access-entry --cluster-name sre-team-dev-eks --region ap-south-1 --principal-arn arn:aws:iam::621352866489:role/Rundeck_Access_ODC
```

### Testing Rundeck Access

To test access as the Rundeck role:

```bash
# Assume the Rundeck role
aws sts assume-role --role-arn arn:aws:iam::621352866489:role/Rundeck_Access_ODC --role-session-name rundeck-test

# Update kubeconfig
aws eks update-kubeconfig --region eu-west-1 --name sre-team-dev-eks

# Test read access (should work)
kubectl get pods --all-namespaces

# Test write access (should fail)
kubectl create deployment test --image=nginx
```

## RBAC Configuration

### Overview

This project uses **EKS Access Entries** (configured in Terraform) to grant IAM principals access to the cluster. The RBAC manifests are automatically deployed by Terraform using the Kubernetes provider.

**Pre-configured Access (Automatically Deployed)**:
- The Terraform configuration includes an EKS Access Entry for `Rundeck_Access_ODC` IAM role
- This role is automatically assigned to the `dev:readonly` Kubernetes group
- The ClusterRoleBinding is automatically created by Terraform and grants read-only permissions to that group
- **No manual kubectl apply is required!**

### ClusterRoleBinding Details

**Resource**: `kubernetes_cluster_role_binding_v1.dev_readonly_view`

Binds the built-in Kubernetes `view` ClusterRole to the `dev:readonly` group.

**Permissions Granted**:
- ✅ Read access to most resources (pods, services, deployments, etc.)
- ✅ Works across all namespaces
- ❌ No write/modify permissions
- ❌ No access to secrets
- ❌ No access to roles/rolebindings

### Verify the ClusterRoleBinding

```bash
kubectl get clusterrolebinding dev-readonly-view-binding
kubectl describe clusterrolebinding dev-readonly-view-binding
```

### IAM to Kubernetes Group Mapping Methods

**Method 1: EKS Access Entries (Recommended - Modern Approach)**

Already configured in Terraform! To add more:

```hcl
resource "aws_eks_access_entry" "additional_user" {
  cluster_name      = module.eks.cluster_name
  principal_arn     = "arn:aws:iam::621352866489:user/your-user"
  kubernetes_groups = ["dev:readonly"]
  type              = "STANDARD"
  
  depends_on = [module.eks]
}
```

**Benefits**:
- ✅ Managed via Terraform (Infrastructure as Code)
- ✅ No manual ConfigMap editing
- ✅ AWS-recommended modern approach
- ✅ Better audit trail

**Method 2: aws-auth ConfigMap (Legacy)**

⚠️ Use EKS Access Entries instead. If needed:

```bash
kubectl edit configmap aws-auth -n kube-system
```

Add IAM users/roles to mapUsers or mapRoles sections.

### Testing RBAC Access

```bash
# Should work (read access)
kubectl get pods --all-namespaces
kubectl get deployments
kubectl get services

# Should fail (write access)
kubectl create deployment test --image=nginx
kubectl delete pod test-pod
```

### Additional ClusterRoles

Create bindings for other access levels:
- `edit` - Read/write access (excluding RBAC)
- `admin` - Full access (including RBAC in namespace)
- `cluster-admin` - Full cluster access (use with caution)

## Test Applications

### Crashy Deployment

**File**: `deployments/crashy-deployment.yaml`

A test deployment that intentionally crashes to simulate pod failures.

**Purpose**:
- Testing monitoring and alerting systems
- Validating pod restart policies
- Testing error detection and logging
- Demonstrating Kubernetes self-healing capabilities

**Behavior**:
- Starts an nginx container
- Runs for 5 seconds
- Exits with error code 1
- Kubernetes automatically restarts the pod (CrashLoopBackOff)

### Deploying Crashy

```bash
# Deploy the application
kubectl apply -f deployments/crashy-deployment.yaml

# Check deployment status
kubectl get deployments
kubectl get pods

# Watch the pod restart cycle
kubectl get pods -w

# Check pod events and logs
kubectl describe pod <crashy-pod-name>
kubectl logs <crashy-pod-name>
```

### Expected Behavior

After deploying, you should see the pod enter a `CrashLoopBackOff` state:

```
NAME                      READY   STATUS             RESTARTS   AGE
crashy-5d7b9c8f6d-xyz12   0/1     CrashLoopBackOff   5          5m
```

The pod will continuously restart with increasing backoff delays.

### Cleanup Test Applications

```bash
# Remove the crashy deployment
kubectl delete -f deployments/crashy-deployment.yaml

# Or delete by name
kubectl delete deployment crashy
```

### Use Cases

The crashy deployment is particularly useful for:

1. **Testing Monitoring**: Verify that your monitoring system detects failing pods
2. **Alert Testing**: Ensure alerts are triggered for CrashLoopBackOff pods
3. **Log Aggregation**: Verify crash logs are properly collected
4. **Kubernetes Training**: Demonstrate pod restart behavior and debugging techniques
5. **CI/CD Testing**: Test deployment rollback mechanisms

## Clean Up

To destroy all resources:

```bash
cd environments/dev
terraform destroy
```

## Notes

- The deployment uses t3.medium instances
- SSH key is optional; leave empty if not needed
- State is stored remotely in S3 bucket
- **Account Lock**: Terraform is configured to only deploy to AWS account `621352866489`. If your CLI is configured with a different account, deployment will fail with an error message to prevent accidental deployments to the wrong account
- RBAC is configured using modern EKS Access Entries (no manual ConfigMap editing required)
- The crashy deployment helps test monitoring, alerting, and error handling

