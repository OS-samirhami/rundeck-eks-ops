#!/usr/bin/env python3

"""
Script: troubleshoot-pod.py
Description: Deep troubleshooting for a Kubernetes pod
Usage: python troubleshoot-pod.py <pod-name> [namespace]
"""

import sys
import json
import subprocess
import os
from datetime import datetime

# Configuration
POD_NAME = "@option.POD_NAME@"
NAMESPACE = "@option.NAMESPACE@" if "@option.NAMESPACE@" else "default"
AWS_CREDS_FILE = "/var/lib/rundeck/aws_creds.sh"


def load_aws_credentials():
    """Load AWS credentials from bash script"""
    if os.path.exists(AWS_CREDS_FILE):
        try:
            result = subprocess.run(f'source {AWS_CREDS_FILE} && env',
                                  shell=True, executable='/bin/bash',
                                  capture_output=True, text=True, check=True)
            for line in result.stdout.split('\n'):
                if '=' in line and line.split('=')[0].startswith('AWS_'):
                    key, value = line.split('=', 1)
                    os.environ[key] = value
            print("✓ AWS credentials loaded\n")
        except Exception:
            pass


def run_command(cmd, capture=True):
    """Run kubectl command and return output"""
    try:
        if capture:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return result.stdout
        else:
            subprocess.run(cmd, check=True)
            return None
    except subprocess.CalledProcessError as e:
        return f"Error: {e.stderr if capture else str(e)}"


def print_section(title):
    """Print formatted section header"""
    print("\n" + "=" * 100)
    print(f"  {title}")
    print("=" * 100)


def get_pod_details(pod_name, namespace):
    """Get detailed pod information"""
    print_section("POD DETAILS")
    
    cmd = ['kubectl', 'get', 'pod', pod_name, '-n', namespace, '-o', 'json']
    output = run_command(cmd)
    
    if output.startswith("Error"):
        print(output)
        return None
    
    pod_data = json.loads(output)
    
    # Basic info
    print(f"Name:           {pod_data['metadata']['name']}")
    print(f"Namespace:      {pod_data['metadata']['namespace']}")
    print(f"Created:        {pod_data['metadata']['creationTimestamp']}")
    print(f"Status:         {pod_data['status'].get('phase', 'Unknown')}")
    print(f"Node:           {pod_data['spec'].get('nodeName', 'Not assigned')}")
    print(f"IP:             {pod_data['status'].get('podIP', 'N/A')}")
    print(f"Host IP:        {pod_data['status'].get('hostIP', 'N/A')}")
    
    # Labels
    labels = pod_data['metadata'].get('labels', {})
    if labels:
        print("\nLabels:")
        for key, value in labels.items():
            print(f"  {key}: {value}")
    
    # Annotations
    annotations = pod_data['metadata'].get('annotations', {})
    if annotations:
        print("\nKey Annotations:")
        for key, value in annotations.items():
            if not key.startswith('kubectl.kubernetes.io'):
                print(f"  {key}: {value[:80]}...")
    
    return pod_data


def analyze_container_status(pod_data):
    """Analyze container statuses"""
    print_section("CONTAINER STATUS")
    
    containers = pod_data['status'].get('containerStatuses', [])
    
    if not containers:
        print("No container status information available")
        return
    
    for container in containers:
        print(f"\nContainer: {container['name']}")
        print(f"  Image:       {container['image']}")
        print(f"  Ready:       {container['ready']}")
        print(f"  Restarts:    {container.get('restartCount', 0)}")
        
        # Current state
        state = container.get('state', {})
        if 'running' in state:
            print(f"  State:       Running since {state['running'].get('startedAt', 'Unknown')}")
        elif 'waiting' in state:
            print(f"  State:       Waiting")
            print(f"  Reason:      {state['waiting'].get('reason', 'Unknown')}")
            print(f"  Message:     {state['waiting'].get('message', 'No details')}")
        elif 'terminated' in state:
            print(f"  State:       Terminated")
            print(f"  Reason:      {state['terminated'].get('reason', 'Unknown')}")
            print(f"  Exit Code:   {state['terminated'].get('exitCode', 'N/A')}")
            print(f"  Message:     {state['terminated'].get('message', 'No details')}")
            print(f"  Started:     {state['terminated'].get('startedAt', 'Unknown')}")
            print(f"  Finished:    {state['terminated'].get('finishedAt', 'Unknown')}")
        
        # Last terminated state
        last_state = container.get('lastState', {})
        if 'terminated' in last_state:
            print(f"\n  Last Termination:")
            print(f"    Reason:    {last_state['terminated'].get('reason', 'Unknown')}")
            print(f"    Exit Code: {last_state['terminated'].get('exitCode', 'N/A')}")
            print(f"    Message:   {last_state['terminated'].get('message', 'No details')}")


def get_pod_events(pod_name, namespace):
    """Get recent events for the pod"""
    print_section("RECENT EVENTS")
    
    cmd = ['kubectl', 'get', 'events', '-n', namespace,
           '--field-selector', f'involvedObject.name={pod_name}',
           '--sort-by', '.lastTimestamp']
    
    output = run_command(cmd, capture=False)
    if isinstance(output, str) and output.startswith("Error"):
        print(output)


def get_pod_logs(pod_name, namespace, container=None):
    """Get pod logs"""
    print_section(f"CURRENT LOGS{' - ' + container if container else ''}")
    
    cmd = ['kubectl', 'logs', pod_name, '-n', namespace, '--tail=50']
    if container:
        cmd.extend(['-c', container])
    
    output = run_command(cmd)
    if output.startswith("Error"):
        print(output)
    else:
        print(output)


def get_previous_logs(pod_name, namespace, container=None):
    """Get previous container logs if available"""
    print_section(f"PREVIOUS LOGS{' - ' + container if container else ''}")
    
    cmd = ['kubectl', 'logs', pod_name, '-n', namespace, '--previous', '--tail=50']
    if container:
        cmd.extend(['-c', container])
    
    output = run_command(cmd)
    if not output.startswith("Error"):
        print(output)
    else:
        print("No previous logs available (container may not have restarted)")


def get_resource_usage(pod_name, namespace):
    """Get resource usage"""
    print_section("RESOURCE USAGE")
    
    cmd = ['kubectl', 'top', 'pod', pod_name, '-n', namespace]
    output = run_command(cmd, capture=False)
    if isinstance(output, str) and output.startswith("Error"):
        print("Metrics not available (metrics-server may not be installed)")


def describe_pod(pod_name, namespace):
    """Get full pod description"""
    print_section("FULL DESCRIPTION")
    
    cmd = ['kubectl', 'describe', 'pod', pod_name, '-n', namespace]
    run_command(cmd, capture=False)


def analyze_volumes(pod_data):
    """Analyze volume mounts"""
    print_section("VOLUMES & MOUNTS")
    
    volumes = pod_data['spec'].get('volumes', [])
    
    if not volumes:
        print("No volumes configured")
        return
    
    print("\nVolumes:")
    for vol in volumes:
        print(f"  - {vol['name']}")
        # Show volume type
        vol_type = [k for k in vol.keys() if k != 'name']
        if vol_type:
            print(f"    Type: {vol_type[0]}")
    
    # Show mounts per container
    print("\nVolume Mounts per Container:")
    for container in pod_data['spec'].get('containers', []):
        mounts = container.get('volumeMounts', [])
        if mounts:
            print(f"\n  {container['name']}:")
            for mount in mounts:
                print(f"    - {mount['name']} -> {mount['mountPath']}")


def analyze_network(pod_data):
    """Analyze network configuration"""
    print_section("NETWORK CONFIGURATION")
    
    print(f"Pod IP:         {pod_data['status'].get('podIP', 'N/A')}")
    print(f"Host IP:        {pod_data['status'].get('hostIP', 'N/A')}")
    print(f"DNS Policy:     {pod_data['spec'].get('dnsPolicy', 'Default')}")
    
    # Ports
    print("\nExposed Ports:")
    for container in pod_data['spec'].get('containers', []):
        ports = container.get('ports', [])
        if ports:
            print(f"  {container['name']}:")
            for port in ports:
                protocol = port.get('protocol', 'TCP')
                print(f"    - {port.get('containerPort', 'N/A')}/{protocol} ({port.get('name', 'unnamed')})")


def check_readiness_liveness(pod_data):
    """Check readiness and liveness probes"""
    print_section("HEALTH CHECKS")
    
    for container in pod_data['spec'].get('containers', []):
        print(f"\nContainer: {container['name']}")
        
        # Liveness probe
        liveness = container.get('livenessProbe')
        if liveness:
            print("  Liveness Probe: Configured")
            if 'httpGet' in liveness:
                print(f"    Type: HTTP GET {liveness['httpGet'].get('path', '/')}")
            elif 'tcpSocket' in liveness:
                print(f"    Type: TCP Socket on port {liveness['tcpSocket'].get('port')}")
            elif 'exec' in liveness:
                print(f"    Type: Command execution")
        else:
            print("  Liveness Probe: Not configured")
        
        # Readiness probe
        readiness = container.get('readinessProbe')
        if readiness:
            print("  Readiness Probe: Configured")
            if 'httpGet' in readiness:
                print(f"    Type: HTTP GET {readiness['httpGet'].get('path', '/')}")
            elif 'tcpSocket' in readiness:
                print(f"    Type: TCP Socket on port {readiness['tcpSocket'].get('port')}")
            elif 'exec' in readiness:
                print(f"    Type: Command execution")
        else:
            print("  Readiness Probe: Not configured")


def main():
    load_aws_credentials()
    
    # Get pod name and namespace from command line or options
    if len(sys.argv) > 1:
        pod_name = sys.argv[1]
        namespace = sys.argv[2] if len(sys.argv) > 2 else NAMESPACE
    else:
        pod_name = POD_NAME
        namespace = NAMESPACE
    
    print(f"🔍 Troubleshooting Pod: {pod_name} in namespace: {namespace}")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Get pod details
    pod_data = get_pod_details(pod_name, namespace)
    if not pod_data:
        print("\n❌ Failed to retrieve pod information")
        sys.exit(1)
    
    # Analyze containers
    analyze_container_status(pod_data)
    
    # Get events
    get_pod_events(pod_name, namespace)
    
    # Get logs for each container
    containers = pod_data['spec'].get('containers', [])
    for container in containers:
        container_name = container['name']
        get_pod_logs(pod_name, namespace, container_name)
        get_previous_logs(pod_name, namespace, container_name)
    
    # Resource usage
    get_resource_usage(pod_name, namespace)
    
    # Volume analysis
    analyze_volumes(pod_data)
    
    # Network analysis
    analyze_network(pod_data)
    
    # Health checks
    check_readiness_liveness(pod_data)
    
    # Full description at the end
    describe_pod(pod_name, namespace)
    
    print("\n" + "=" * 100)
    print("✓ Troubleshooting complete!")
    print("=" * 100)


if __name__ == '__main__':
    main()

