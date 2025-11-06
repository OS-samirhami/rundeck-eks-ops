# Kubernetes Troubleshooting Scripts

This directory contains Python scripts for troubleshooting Kubernetes pods in your EKS cluster.

## Scripts

### 1. `list-crashed-pods.py`

Lists all crashed or failing pods in a namespace with detailed cause information.

**Usage:**
```bash
# Using command line
python list-crashed-pods.py [namespace]

# Examples
python list-crashed-pods.py default
python list-crashed-pods.py --all  # All namespaces

# Using Rundeck options
# Set @option.NAMESPACE@ in Rundeck job
```

**Output:**
- Namespace, pod name, container name
- Phase, reason, and restart count
- Detailed crash cause with exit codes

---

### 2. `troubleshoot-pod.py`

Deep troubleshooting for a specific Kubernetes pod.

**Usage:**
```bash
# Using command line
python troubleshoot-pod.py <pod-name> [namespace]

# Examples
python troubleshoot-pod.py my-app-abc123 default
python troubleshoot-pod.py crashy-xyz789 production

# Using Rundeck options
# Set @option.POD_NAME@ and @option.NAMESPACE@ in Rundeck job
```

**Features:**

#### Pod Details
- Basic information (name, namespace, status, node, IPs)
- Labels and annotations
- Creation timestamp

#### Container Analysis
- Current state (running/waiting/terminated)
- Restart counts
- Exit codes and error messages
- Last termination details

#### Logs
- Current container logs (last 50 lines)
- Previous container logs (if restarted)
- Logs for each container in multi-container pods

#### Events
- Recent Kubernetes events related to the pod
- Chronologically sorted

#### Resource Usage
- CPU and memory consumption (requires metrics-server)

#### Volume Analysis
- Configured volumes
- Volume mounts per container
- Mount paths

#### Network Configuration
- Pod and Host IPs
- DNS policy
- Exposed ports per container
- Port mappings

#### Health Checks
- Liveness probe configuration
- Readiness probe configuration
- Probe types (HTTP, TCP, Exec)

#### Full Description
- Complete `kubectl describe pod` output

---

## Prerequisites

- Python 3.6+
- `kubectl` configured and authenticated
- AWS credentials loaded (for EKS access)

## Integration with Rundeck

Both scripts support Rundeck job options:

**Common Options:**
- `@option.NAMESPACE@` - Kubernetes namespace (default: "default")

**list-crashed-pods.py:**
- No additional options required

**troubleshoot-pod.py:**
- `@option.POD_NAME@` - Name of the pod to troubleshoot

**AWS Credentials:**
Both scripts automatically load AWS credentials from:
```bash
/var/lib/rundeck/aws_creds.sh
```

## Example Workflows

### 1. Find and Troubleshoot Crashed Pods

```bash
# Step 1: List crashed pods
python list-crashed-pods.py production

# Step 2: Troubleshoot specific pod
python troubleshoot-pod.py my-app-abc123 production
```

### 2. Automated Monitoring

Create a Rundeck job that:
1. Runs `list-crashed-pods.py` every 5 minutes
2. Sends notifications if crashed pods are found
3. Automatically triggers `troubleshoot-pod.py` for investigation

### 3. On-Demand Diagnostics

Create a Rundeck job for developers:
- Input: Pod name and namespace
- Runs: `troubleshoot-pod.py` with provided inputs
- Output: Complete diagnostic report

## Sample Output

### list-crashed-pods.py
```
Scanning namespace: default

Found 2 crashed pod(s)

======================================================================================
NAMESPACE:  default
POD:        crashy-abc123
CONTAINER:  nginx
PHASE:      Running
REASON:     CrashLoopBackOff
RESTARTS:   5
CAUSE:      Exit Code: 1 - container failed with non-zero exit code
--------------------------------------------------------------------------------------

Total crashed pods: 2
```

### troubleshoot-pod.py
```
🔍 Troubleshooting Pod: my-app-abc123 in namespace: default
Timestamp: 2025-10-31 12:30:45

====================================================================================================
  POD DETAILS
====================================================================================================
Name:           my-app-abc123
Namespace:      default
Created:        2025-10-31T10:15:30Z
Status:         Running
Node:           ip-172-31-128-50.ap-south-1.compute.internal
IP:             10.100.1.42
...

[Continues with detailed analysis]
```

## Troubleshooting the Scripts

### kubectl not found
```bash
# Install kubectl or ensure it's in PATH
which kubectl
```

### Permission denied
```bash
# Make scripts executable
chmod +x list-crashed-pods.py troubleshoot-pod.py
```

### AWS credentials not loading
```bash
# Verify AWS credentials file exists
ls -la /var/lib/rundeck/aws_creds.sh

# Check kubectl access
kubectl get nodes
```

### Metrics not available
```bash
# Install metrics-server for resource usage
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
```

## Contributing

To add new troubleshooting features:
1. Add a new function to the script
2. Call it from `main()`
3. Use `print_section()` for consistent formatting
4. Update this README
