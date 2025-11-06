#!/usr/bin/env python3

"""
Script: list-crashed-pods.py
Description: Lists all crashed or failing pods in a namespace
Usage: python list-crashed-pods.py [namespace]
"""

import sys
import json
import subprocess
import os

# Configuration
NAMESPACE =  "@option.NAMESPACE@" 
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


def get_crashed_pods(namespace):
    """Get list of crashed pods"""
    cmd = ['kubectl', 'get', 'pods', '-o', 'json']
    if namespace != '--all':
        cmd.extend(['-n', namespace])
    else:
        cmd.append('--all-namespaces')
    
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    pods_data = json.loads(result.stdout)
    crashed = []
    
    for pod in pods_data.get('items', []):
        for container in pod['status'].get('containerStatuses', []):
            state = container.get('state', {})
            if 'waiting' in state or ('terminated' in state and state['terminated'].get('exitCode', 0) != 0):
                # Get detailed message/cause
                if 'waiting' in state:
                    reason = state['waiting'].get('reason', 'Unknown')
                    message = state['waiting'].get('message', 'No details available')
                elif 'terminated' in state:
                    reason = state['terminated'].get('reason', 'Unknown')
                    message = state['terminated'].get('message', 'No details available')
                    exit_code = state['terminated'].get('exitCode', 'N/A')
                    if exit_code != 'N/A':
                        message = f"Exit Code: {exit_code} - {message}"
                else:
                    reason = 'Unknown'
                    message = 'No details available'
                
                crashed.append({
                    'namespace': pod['metadata']['namespace'],
                    'name': pod['metadata']['name'],
                    'container': container.get('name', 'Unknown'),
                    'phase': pod['status'].get('phase', 'Unknown'),
                    'reason': reason,
                    'message': message,
                    'restarts': container.get('restartCount', 0)
                })
                break
    
    return crashed


def main():
    load_aws_credentials()
    
    namespace = sys.argv[1] if len(sys.argv) > 1 else NAMESPACE
    print(f"Scanning namespace: {namespace}\n")
    
    try:
        crashed = get_crashed_pods(namespace)
        
        if not crashed:
            print("✓ No crashed pods found!")
            return
        
        print(f"Found {len(crashed)} crashed pod(s)\n")
        print("=" * 150)
        
        for pod in crashed:
            print(f"NAMESPACE:  {pod['namespace']}")
            print(f"POD:        {pod['name']}")
            print(f"CONTAINER:  {pod['container']}")
            print(f"PHASE:      {pod['phase']}")
            print(f"REASON:     {pod['reason']}")
            print(f"RESTARTS:   {pod['restarts']}")
            print(f"CAUSE:      {pod['message']}")
            print("-" * 150)
        
        print(f"\nTotal crashed pods: {len(crashed)}")
        
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
