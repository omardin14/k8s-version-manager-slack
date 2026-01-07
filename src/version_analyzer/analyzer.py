"""
Version Analyzer Module

Analyzes version scan results and provides insights with OpenAI integration.
"""

import logging
import os
import json
from typing import Dict, Any, List, Optional
from datetime import datetime

try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

logger = logging.getLogger(__name__)


class VersionAnalyzer:
    """Analyzes version scan results and provides insights."""
    
    def __init__(self, openai_api_key: Optional[str] = None, openai_model: str = "gpt-4"):
        """
        Initialize the version analyzer.
        
        Args:
            openai_api_key: OpenAI API key (optional, for AI-powered analysis)
            openai_model: OpenAI model to use (default: gpt-4)
        """
        self.openai_api_key = openai_api_key or os.getenv('OPENAI_API_KEY')
        self.openai_model = openai_model
        self.openai_enabled = self.openai_api_key is not None and OPENAI_AVAILABLE
        
        if self.openai_enabled:
            self.openai_client = OpenAI(api_key=self.openai_api_key)
            logger.info(f"✅ OpenAI integration enabled (model: {openai_model})")
        else:
            self.openai_client = None
            if not OPENAI_AVAILABLE:
                logger.warning("⚠️ OpenAI library not available. Install with: pip install openai")
            else:
                logger.info("ℹ️ OpenAI integration disabled (no API key provided)")
    
    def analyze_results(self, scan_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze version scan results and provide insights.
        
        Args:
            scan_results: Version scan results dictionary
            
        Returns:
            Analysis results with recommendations
        """
        logger.info("🔍 Analyzing version scan results...")
        
        analysis = {
            'overall_status': 'unknown',
            'critical_issues': [],
            'warnings': [],
            'recommendations': [],
            'missing_features': [],
            'version_gap_analysis': {},
            'integrity_analysis': {},
            'summary': scan_results.get('summary', {})
        }
        
        version_audit = scan_results.get('version_audit', {})
        integrity_verification = scan_results.get('integrity_verification', {})
        summary = scan_results.get('summary', {})
        
        # Analyze version status
        comparison = version_audit.get('comparison', {})
        if comparison.get('status') == 'OUTDATED':
            analysis['overall_status'] = 'warning'
            analysis['warnings'].append({
                'issue': f"Cluster is {comparison.get('gap_description', 'outdated')}",
                'current_version': comparison.get('current_version'),
                'latest_version': comparison.get('latest_version')
            })
        elif comparison.get('status') == 'CURRENT':
            analysis['overall_status'] = 'healthy'
        else:
            analysis['overall_status'] = 'info'
        
        # Analyze integrity verification
        integrity_issues = []
        for binary_name, integrity_result in integrity_verification.items():
            if integrity_result.get('status') == 'MISMATCH':
                analysis['overall_status'] = 'critical'
                integrity_issues.append({
                    'binary': binary_name,
                    'issue': 'SHA256 hash mismatch - binary may be compromised',
                    'calculated_hash': integrity_result.get('calculated_hash'),
                    'official_hash': integrity_result.get('official_hash')
                })
            elif integrity_result.get('status') == 'VERIFIED':
                # Good - no action needed
                pass
            else:
                analysis['warnings'].append({
                    'binary': binary_name,
                    'issue': f"Integrity check status: {integrity_result.get('status')}",
                    'error': integrity_result.get('error')
                })
        
        if integrity_issues:
            analysis['critical_issues'].extend(integrity_issues)
        
        analysis['integrity_analysis'] = {
            'total_binaries': len(integrity_verification),
            'verified': sum(1 for r in integrity_verification.values() if r.get('verified', False)),
            'issues': integrity_issues
        }
        
        # Version gap analysis
        if comparison.get('is_outdated'):
            analysis['version_gap_analysis'] = {
                'minor_versions_behind': comparison.get('minor_diff', 0),
                'patch_versions_behind': comparison.get('patch_diff', 0),
                'gap_description': comparison.get('gap_description', 'Unknown')
            }
            
            # Get missing features with OpenAI if enabled
            if self.openai_enabled:
                try:
                    missing_features = self._get_missing_features(
                        comparison.get('current_version'),
                        comparison.get('latest_version')
                    )
                    if missing_features:
                        analysis['missing_features'] = missing_features
                except Exception as e:
                    logger.warning(f"⚠️ Could not get missing features from OpenAI: {e}")
        
        # Generate recommendations
        analysis['recommendations'] = self._generate_recommendations(analysis, scan_results)
        
        # Add AI-powered insights if OpenAI is enabled
        if self.openai_enabled:
            try:
                ai_insights = self._get_ai_insights(scan_results, analysis)
                if ai_insights:
                    analysis['ai_insights'] = ai_insights
            except Exception as e:
                logger.warning(f"⚠️ Could not get AI insights: {e}")
        
        logger.info(f"✅ Analysis complete: {analysis['overall_status']}")
        
        return analysis
    
    def _get_missing_features(self, current_version: str, latest_version: str) -> Optional[List[Dict[str, Any]]]:
        """
        Get missing features between current and latest version using OpenAI.
        
        Args:
            current_version: Current Kubernetes version
            latest_version: Latest Kubernetes version
            
        Returns:
            List of missing features with descriptions
        """
        if not self.openai_enabled:
            return None
        
        try:
            prompt = f"""You are a Kubernetes expert. Compare Kubernetes version {current_version} with {latest_version} and identify:
1. New features introduced between these versions
2. Security improvements
3. API changes
4. Deprecations
5. Performance improvements

Provide a concise list of the most important missing features and improvements. Format as JSON with this structure:
{{
  "features": [
    {{
      "name": "Feature name",
      "version": "Version introduced (e.g., 1.28)",
      "description": "Brief description",
      "impact": "high|medium|low",
      "category": "security|api|performance|feature"
    }}
  ]
}}

Current version: {current_version}
Latest version: {latest_version}"""

            response = self.openai_client.chat.completions.create(
                model=self.openai_model,
                messages=[
                    {"role": "system", "content": "You are a Kubernetes expert providing technical analysis. Always respond with valid JSON only."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=2000
            )
            
            content = response.choices[0].message.content.strip()
            
            # Try to extract JSON from response
            if content.startswith('```'):
                # Remove markdown code blocks
                content = content.split('```')[1]
                if content.startswith('json'):
                    content = content[4:]
                content = content.strip()
            
            features_data = json.loads(content)
            return features_data.get('features', [])
            
        except Exception as e:
            logger.error(f"Error getting missing features from OpenAI: {e}")
            return None
    
    def _get_ai_insights(self, scan_results: Dict[str, Any], analysis: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Get AI-powered insights and recommendations.
        
        Args:
            scan_results: Original scan results
            analysis: Analysis results
            
        Returns:
            Dictionary with AI insights
        """
        if not self.openai_enabled:
            return None
        
        try:
            # Prepare summary for AI
            summary_text = f"""
Kubernetes Version Audit Results:
- Current Version: {scan_results.get('summary', {}).get('current_version', 'Unknown')}
- Latest Version: {scan_results.get('summary', {}).get('latest_version', 'Unknown')}
- Version Gap: {scan_results.get('summary', {}).get('version_gap', 'Unknown')}
- Binary Integrity: {scan_results.get('summary', {}).get('binaries_verified', 0)}/{scan_results.get('summary', {}).get('binaries_total', 0)} verified

Issues Found:
- Critical: {len(analysis.get('critical_issues', []))}
- Warnings: {len(analysis.get('warnings', []))}
"""

            prompt = f"""You are a Kubernetes security and operations expert. Analyze this version audit and provide:
1. Executive summary (2-3 sentences)
2. Risk assessment (security, stability, compatibility)
3. Prioritized action plan (what to do first, second, third)
4. Business impact (downtime risk, security exposure, feature limitations)

{summary_text}

Format as JSON:
{{
  "executive_summary": "Brief summary",
  "risk_assessment": {{
    "security": "high|medium|low",
    "stability": "high|medium|low",
    "compatibility": "high|medium|low",
    "details": "Explanation"
  }},
  "action_plan": [
    {{
      "priority": 1,
      "action": "What to do",
      "reason": "Why it's important",
      "estimated_time": "Time estimate"
    }}
  ],
  "business_impact": "Impact on operations, security, and features"
}}"""

            response = self.openai_client.chat.completions.create(
                model=self.openai_model,
                messages=[
                    {"role": "system", "content": "You are a Kubernetes expert providing actionable recommendations. Always respond with valid JSON only."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=2000
            )
            
            content = response.choices[0].message.content.strip()
            
            # Try to extract JSON from response
            if content.startswith('```'):
                content = content.split('```')[1]
                if content.startswith('json'):
                    content = content[4:]
                content = content.strip()
            
            insights = json.loads(content)
            return insights
            
        except Exception as e:
            logger.error(f"Error getting AI insights: {e}")
            return None
    
    def _generate_recommendations(self, analysis: Dict[str, Any], scan_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Generate recommendations based on analysis.
        
        Args:
            analysis: Analysis results
            scan_results: Original scan results
            
        Returns:
            List of recommendations
        """
        recommendations = []
        
        # Version update recommendations
        if analysis.get('version_gap_analysis', {}).get('minor_versions_behind', 0) > 0:
            recommendations.append({
                'priority': 'high',
                'category': 'version',
                'title': 'Update Kubernetes Version',
                'description': f"Cluster is {analysis['version_gap_analysis'].get('gap_description', 'outdated')}. Consider planning an upgrade.",
                'action': 'Review Kubernetes upgrade documentation and plan upgrade path'
            })
        
        # Integrity recommendations
        integrity_issues = analysis.get('integrity_analysis', {}).get('issues', [])
        if integrity_issues:
            recommendations.append({
                'priority': 'critical',
                'category': 'security',
                'title': 'Binary Integrity Issues Detected',
                'description': f"{len(integrity_issues)} binary(ies) failed integrity verification. This may indicate tampering or corruption.",
                'action': 'Immediately investigate and verify binary sources. Consider redeploying from official sources.'
            })
        
        # Missing features recommendation
        if analysis.get('missing_features'):
            recommendations.append({
                'priority': 'medium',
                'category': 'features',
                'title': 'Review Missing Features',
                'description': f"New features and improvements are available in newer versions.",
                'action': 'Review missing features list and evaluate if any are needed for your use case'
            })
        
        return recommendations
    
    def create_dummy_data(self) -> Dict[str, Any]:
        """
        Create dummy scan data for testing.
        
        Returns:
            Dummy scan results dictionary
        """
        return {
            'timestamp': datetime.utcnow().isoformat(),
            'version_audit': {
                'current_version': {
                    'version_string': '1.27.0',
                    'git_version': 'v1.27.0',
                    'major': '1',
                    'minor': '27'
                },
                'latest_version': 'v1.28.0',
                'comparison': {
                    'status': 'OUTDATED',
                    'current_version': '1.27.0',
                    'latest_version': '1.28.0',
                    'gap_description': '1 minor version behind',
                    'is_outdated': True
                }
            },
            'integrity_verification': {
                'kubelet': {
                    'status': 'VERIFIED',
                    'verified': True,
                    'binary_name': 'kubelet'
                },
                'kube-apiserver': {
                    'status': 'VERIFIED',
                    'verified': True,
                    'binary_name': 'kube-apiserver'
                }
            },
            'summary': {
                'current_version': '1.27.0',
                'latest_version': '1.28.0',
                'is_outdated': True,
                'version_gap': '1 minor version behind',
                'binaries_verified': 2,
                'binaries_total': 2,
                'all_binaries_verified': True,
                'integrity_status': 'VERIFIED'
            }
        }

