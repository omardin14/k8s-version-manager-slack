"""
Version Scanner Module

Scans Kubernetes cluster for version information and binary integrity verification.
"""

import os
import json
import hashlib
import logging
import base64
import tempfile
import requests
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from datetime import datetime
from packaging import version

try:
    from kubernetes import client, config
    from kubernetes.stream import stream
    from kubernetes.client.rest import ApiException
    KUBERNETES_AVAILABLE = True
except ImportError:
    KUBERNETES_AVAILABLE = False
    logger = logging.getLogger(__name__)
    logger.warning("kubernetes library not available. Install with: pip install kubernetes")

logger = logging.getLogger(__name__)


class VersionScanner:
    """Scans Kubernetes cluster for version information and binary integrity."""
    
    # Kubernetes release URLs
    K8S_RELEASE_BASE = "https://dl.k8s.io/release"
    K8S_STABLE_URL = f"{K8S_RELEASE_BASE}/stable.txt"
    K8S_SHA256_URL = f"{K8S_RELEASE_BASE}/v{{version}}/bin/linux/amd64/{{binary}}.sha256"
    
    # Binaries to check
    BINARIES_TO_CHECK = ['kubelet', 'kube-apiserver']
    
    def __init__(self):
        """Initialize the version scanner."""
        if not KUBERNETES_AVAILABLE:
            raise ImportError("kubernetes library is required. Install with: pip install kubernetes")
        
        try:
            # Try to load in-cluster config first, then kubeconfig
            try:
                config.load_incluster_config()
                logger.info("Loaded in-cluster Kubernetes config")
            except:
                config.load_kube_config()
                logger.info("Loaded kubeconfig")
            
            self.core_v1 = client.CoreV1Api()
            self.apps_v1 = client.AppsV1Api()
            self.version_api = client.VersionApi()
        except Exception as e:
            logger.error(f"Failed to initialize Kubernetes client: {e}")
            raise
    
    def get_cluster_version(self) -> Dict[str, Any]:
        """
        Get the current Kubernetes cluster version.
        
        Returns:
            Dictionary with version information
        """
        try:
            version_info = self.version_api.get_code()
            
            return {
                'major': version_info.major,
                'minor': version_info.minor,
                'git_version': version_info.git_version,
                'git_commit': version_info.git_commit,
                'git_tree_state': version_info.git_tree_state,
                'build_date': version_info.build_date,
                'go_version': version_info.go_version,
                'compiler': version_info.compiler,
                'platform': version_info.platform,
                'version_string': f"{version_info.major}.{version_info.minor}",
                'full_version': version_info.git_version
            }
        except ApiException as e:
            logger.error(f"Failed to get cluster version: {e}")
            raise
    
    def get_latest_stable_version(self) -> str:
        """
        Fetch the latest stable Kubernetes version from dl.k8s.io.
        
        Returns:
            Latest stable version string (e.g., "v1.28.0")
        """
        try:
            response = requests.get(self.K8S_STABLE_URL, timeout=10)
            response.raise_for_status()
            latest_version = response.text.strip()
            logger.info(f"Latest stable Kubernetes version: {latest_version}")
            return latest_version
        except Exception as e:
            logger.error(f"Failed to fetch latest stable version: {e}")
            raise
    
    def compare_versions(self, current_version: str, latest_version: str) -> Dict[str, Any]:
        """
        Compare current version with latest version.
        
        Args:
            current_version: Current Kubernetes version (e.g., "1.27.0")
            latest_version: Latest stable version (e.g., "v1.28.0")
            
        Returns:
            Dictionary with comparison results
        """
        # Normalize versions (remove 'v' prefix if present)
        current_clean = current_version.lstrip('v')
        latest_clean = latest_version.lstrip('v')
        
        try:
            current_ver = version.parse(current_clean)
            latest_ver = version.parse(latest_clean)
            
            # Calculate version gap
            if current_ver < latest_ver:
                # Calculate minor version difference
                minor_diff = latest_ver.minor - current_ver.minor
                patch_diff = latest_ver.micro - current_ver.micro
                
                gap_description = ""
                if minor_diff > 0:
                    gap_description = f"{minor_diff} minor version{'s' if minor_diff > 1 else ''} behind"
                elif patch_diff > 0:
                    gap_description = f"{patch_diff} patch version{'s' if patch_diff > 1 else ''} behind"
                
                status = "OUTDATED"
            elif current_ver > latest_ver:
                status = "AHEAD"  # Development/pre-release version
                gap_description = "Running a pre-release or development version"
            else:
                status = "CURRENT"
                gap_description = "Up to date"
            
            return {
                'status': status,
                'current_version': current_clean,
                'latest_version': latest_clean,
                'gap_description': gap_description,
                'minor_diff': minor_diff if current_ver < latest_ver else 0,
                'patch_diff': patch_diff if current_ver < latest_ver else 0,
                'is_outdated': current_ver < latest_ver,
                'is_current': current_ver == latest_ver
            }
        except Exception as e:
            logger.error(f"Failed to compare versions: {e}")
            return {
                'status': 'ERROR',
                'error': str(e),
                'current_version': current_clean,
                'latest_version': latest_clean
            }
    
    def get_binary_from_pod(self, pod_name: str, namespace: str, binary_path: str) -> Optional[bytes]:
        """
        Extract binary from a pod without accessing the node.
        
        Args:
            pod_name: Name of the pod
            namespace: Namespace of the pod
            binary_path: Path to the binary in the pod
            
        Returns:
            Binary content as bytes, or None if not found
        """
        try:
            # Use Kubernetes Python client to exec into pod and get binary
            # First, check if binary exists
            exec_command = ['test', '-f', binary_path]
            stdout_data = []
            stderr_data = []
            
            resp = stream(
                self.core_v1.connect_get_namespaced_pod_exec,
                pod_name,
                namespace,
                command=exec_command,
                stderr=True,
                stdin=False,
                stdout=True,
                tty=False,
                _preload_content=False
            )
            
            # Read the response
            while resp.is_open():
                resp.update(timeout=1)
                if resp.peek_stdout():
                    stdout_data.append(resp.read_stdout())
                if resp.peek_stderr():
                    stderr_data.append(resp.read_stderr())
            
            resp.close()
            
            # Check if binary exists (test returns 0 if file exists)
            # Note: We can't easily get return code, so we'll try to read the binary anyway
            
            # Get binary content via base64 encoding
            stdout_data = []
            stderr_data = []
            
            resp = stream(
                self.core_v1.connect_get_namespaced_pod_exec,
                pod_name,
                namespace,
                command=['sh', '-c', f'cat {binary_path} 2>/dev/null | base64'],
                stderr=True,
                stdin=False,
                stdout=True,
                tty=False,
                _preload_content=False
            )
            
            # Read the response
            while resp.is_open():
                resp.update(timeout=1)
                if resp.peek_stdout():
                    stdout_data.append(resp.read_stdout())
                if resp.peek_stderr():
                    stderr_data.append(resp.read_stderr())
            
            resp.close()
            
            stdout_text = ''.join(stdout_data).strip()
            stderr_text = ''.join(stderr_data)
            
            if stdout_text:
                try:
                    return base64.b64decode(stdout_text)
                except Exception as e:
                    logger.error(f"Failed to decode base64: {e}")
                    return None
            else:
                logger.warning(f"Failed to get binary from pod {pod_name}: {stderr_text}")
                return None
        except ApiException as e:
            logger.error(f"API error getting binary from pod: {e}")
            return None
        except Exception as e:
            logger.error(f"Error getting binary from pod: {e}")
            return None
    
    def calculate_binary_sha256(self, binary_content: bytes) -> str:
        """
        Calculate SHA256 hash of binary content.
        
        Args:
            binary_content: Binary content as bytes
            
        Returns:
            SHA256 hash as hex string
        """
        return hashlib.sha256(binary_content).hexdigest()
    
    def get_official_sha256(self, version: str, binary_name: str) -> Optional[str]:
        """
        Fetch official SHA256 hash for a binary from Kubernetes release.
        
        Args:
            version: Kubernetes version (e.g., "v1.28.0")
            binary_name: Name of the binary (e.g., "kubelet")
            
        Returns:
            Official SHA256 hash, or None if not found
        """
        try:
            url = self.K8S_SHA256_URL.format(version=version, binary=binary_name)
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            # SHA256 file format: "hash  filename"
            sha256_line = response.text.strip().split()[0]
            return sha256_line
        except Exception as e:
            logger.warning(f"Failed to fetch official SHA256 for {binary_name} {version}: {e}")
            return None
    
    def find_binary_pods(self, binary_name: str) -> List[Dict[str, str]]:
        """
        Find pods that contain the specified binary.
        
        Args:
            binary_name: Name of the binary to find (e.g., "kubelet", "kube-apiserver")
            
        Returns:
            List of dictionaries with pod information
        """
        pods = []
        
        try:
            # Get all pods in all namespaces
            all_pods = self.core_v1.list_pod_for_all_namespaces()
            
            for pod in all_pods.items:
                # Check if pod is a static pod or system pod
                if pod.metadata.namespace in ['kube-system', 'default']:
                    # Try to find binary in common locations
                    binary_paths = [
                        f"/usr/local/bin/{binary_name}",
                        f"/usr/bin/{binary_name}",
                        f"/opt/bin/{binary_name}",
                        f"/var/lib/{binary_name}",
                    ]
                    
                    for binary_path in binary_paths:
                        # Check if binary exists in pod using Kubernetes API
                        try:
                            stdout_data = []
                            resp = stream(
                                self.core_v1.connect_get_namespaced_pod_exec,
                                pod.metadata.name,
                                pod.metadata.namespace,
                                command=['test', '-f', binary_path],
                                stderr=True,
                                stdin=False,
                                stdout=True,
                                tty=False,
                                _preload_content=False
                            )
                            
                            # Read response
                            while resp.is_open():
                                resp.update(timeout=1)
                                if resp.peek_stdout():
                                    stdout_data.append(resp.read_stdout())
                            
                            resp.close()
                            
                            # If we got here without exception, binary likely exists
                            # Try to actually read it to confirm
                            test_binary = self.get_binary_from_pod(
                                pod.metadata.name,
                                pod.metadata.namespace,
                                binary_path
                            )
                            
                            if test_binary:
                                pods.append({
                                    'name': pod.metadata.name,
                                    'namespace': pod.metadata.namespace,
                                    'binary_path': binary_path,
                                    'node': pod.spec.node_name if hasattr(pod.spec, 'node_name') else None
                                })
                                break
                        except:
                            continue
        except Exception as e:
            logger.error(f"Error finding binary pods: {e}")
        
        return pods
    
    def verify_binary_integrity(self, binary_name: str, cluster_version: str) -> Dict[str, Any]:
        """
        Verify binary integrity by comparing SHA256 hashes.
        
        Args:
            binary_name: Name of the binary to verify
            cluster_version: Current cluster version
            
        Returns:
            Dictionary with integrity verification results
        """
        result = {
            'binary_name': binary_name,
            'status': 'UNKNOWN',
            'cluster_version': cluster_version,
            'verified': False,
            'error': None
        }
        
        try:
            # Find pods containing the binary
            pods = self.find_binary_pods(binary_name)
            
            if not pods:
                result['status'] = 'NOT_FOUND'
                result['error'] = f"No pods found containing {binary_name}"
                return result
            
            # Use the first pod found
            pod = pods[0]
            logger.info(f"Found {binary_name} in pod {pod['name']} ({pod['namespace']})")
            
            # Get binary content
            binary_content = self.get_binary_from_pod(
                pod['name'],
                pod['namespace'],
                pod['binary_path']
            )
            
            if not binary_content:
                result['status'] = 'EXTRACTION_FAILED'
                result['error'] = f"Failed to extract binary from pod"
                return result
            
            # Calculate SHA256
            calculated_hash = self.calculate_binary_sha256(binary_content)
            
            # Get official SHA256
            version_with_v = f"v{cluster_version}" if not cluster_version.startswith('v') else cluster_version
            official_hash = self.get_official_sha256(version_with_v, binary_name)
            
            if not official_hash:
                result['status'] = 'OFFICIAL_HASH_UNAVAILABLE'
                result['error'] = f"Could not fetch official SHA256 for {binary_name}"
                result['calculated_hash'] = calculated_hash
                return result
            
            # Compare hashes
            if calculated_hash.lower() == official_hash.lower():
                result['status'] = 'VERIFIED'
                result['verified'] = True
            else:
                result['status'] = 'MISMATCH'
                result['verified'] = False
                result['error'] = "SHA256 hash mismatch - binary may be compromised or modified"
            
            result['calculated_hash'] = calculated_hash
            result['official_hash'] = official_hash
            result['pod_name'] = pod['name']
            result['pod_namespace'] = pod['namespace']
            
        except Exception as e:
            logger.error(f"Error verifying binary integrity: {e}")
            result['status'] = 'ERROR'
            result['error'] = str(e)
        
        return result
    
    def scan_cluster(self) -> Dict[str, Any]:
        """
        Perform a complete scan of the cluster for version and integrity information.
        
        Returns:
            Dictionary with complete scan results
        """
        logger.info("Starting Kubernetes version and integrity scan...")
        
        scan_results = {
            'timestamp': datetime.utcnow().isoformat(),
            'version_audit': {},
            'integrity_verification': {},
            'summary': {}
        }
        
        try:
            # Get cluster version
            cluster_version_info = self.get_cluster_version()
            scan_results['version_audit']['current_version'] = cluster_version_info
            
            # Get latest stable version
            latest_version = self.get_latest_stable_version()
            scan_results['version_audit']['latest_version'] = latest_version
            
            # Compare versions
            current_version_str = cluster_version_info['version_string']
            comparison = self.compare_versions(current_version_str, latest_version)
            scan_results['version_audit']['comparison'] = comparison
            
            # Verify binary integrity
            integrity_results = {}
            for binary in self.BINARIES_TO_CHECK:
                logger.info(f"Verifying integrity of {binary}...")
                integrity_result = self.verify_binary_integrity(
                    binary,
                    current_version_str
                )
                integrity_results[binary] = integrity_result
            
            scan_results['integrity_verification'] = integrity_results
            
            # Generate summary
            verified_count = sum(1 for r in integrity_results.values() if r.get('verified', False))
            total_binaries = len(integrity_results)
            
            scan_results['summary'] = {
                'current_version': current_version_str,
                'latest_version': latest_version.lstrip('v'),
                'is_outdated': comparison.get('is_outdated', False),
                'version_gap': comparison.get('gap_description', 'Unknown'),
                'binaries_verified': verified_count,
                'binaries_total': total_binaries,
                'all_binaries_verified': verified_count == total_binaries,
                'integrity_status': 'VERIFIED' if verified_count == total_binaries else 'ISSUES_FOUND'
            }
            
            logger.info("Version and integrity scan completed successfully")
            
        except Exception as e:
            logger.error(f"Error during cluster scan: {e}")
            scan_results['error'] = str(e)
        
        return scan_results

