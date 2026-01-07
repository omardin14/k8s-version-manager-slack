"""
Slack Formatter Module

Handles formatting of version scan results into Slack message blocks.
"""

import json
import time
from typing import Dict, Any, List
from datetime import datetime


class SlackFormatter:
    """Formats version scan results into Slack message blocks."""
    
    @staticmethod
    def parse_version_summary(data: Dict[str, Any]) -> Dict[str, Any]:
        """Parse version scan data to extract summary information."""
        summary = data.get('summary', {})
        version_audit = data.get('version_audit', {})
        integrity_verification = data.get('integrity_verification', {})
        
        return {
            'current_version': summary.get('current_version', 'Unknown'),
            'latest_version': summary.get('latest_version', 'Unknown'),
            'is_outdated': summary.get('is_outdated', False),
            'version_gap': summary.get('version_gap', 'Unknown'),
            'binaries_verified': summary.get('binaries_verified', 0),
            'binaries_total': summary.get('binaries_total', 0),
            'all_binaries_verified': summary.get('all_binaries_verified', False),
            'integrity_status': summary.get('integrity_status', 'UNKNOWN'),
            'version_audit': version_audit,
            'integrity_verification': integrity_verification
        }
    
    @staticmethod
    def create_version_blocks(summary: Dict[str, Any], analysis: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Create Slack blocks for version report."""
        # Determine overall status
        if summary.get('integrity_status') != 'VERIFIED':
            status_emoji = "🔴"
            status_text = "CRITICAL"
            status_color = "#ff0000"
        elif summary.get('is_outdated'):
            status_emoji = "⚠️"
            status_text = "OUTDATED"
            status_color = "#ff9900"
        else:
            status_emoji = "✅"
            status_text = "HEALTHY"
            status_color = "#36a64f"
        
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"{status_emoji} Kubernetes Version & Integrity Report",
                    "emoji": True
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Current Version:*\n`{summary.get('current_version', 'Unknown')}`"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Latest Version:*\n`{summary.get('latest_version', 'Unknown')}`"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Binaries Verified:*\n✅ `{summary.get('binaries_verified', 0)}/{summary.get('binaries_total', 0)}`"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Status:*\n{status_text}"
                    }
                ]
            }
        ]
        
        # Add version gap info
        if summary.get('is_outdated'):
            blocks.append({"type": "divider"})
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*⚠️ Version Gap:* {summary.get('version_gap', 'Unknown')}"
                }
            })
        
        # Add integrity issues
        if analysis and analysis.get('critical_issues'):
            blocks.append({"type": "divider"})
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "*🔴 Critical Integrity Issues:*"
                }
            })
            for issue in analysis['critical_issues'][:3]:
                blocks.append({
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"• *{issue.get('binary', 'Unknown')}*: {issue.get('issue', '')}"
                    }
                })
        
        # Add missing features (if available)
        if analysis and analysis.get('missing_features'):
            blocks.append({"type": "divider"})
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*✨ Missing Features:* {len(analysis['missing_features'])} new features available in newer versions"
                }
            })
        
        # Add recommendations
        if analysis and analysis.get('recommendations'):
            blocks.append({"type": "divider"})
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "*💡 Recommendations:*"
                }
            })
            for rec in analysis['recommendations'][:3]:
                priority_emoji = "🔴" if rec.get('priority') == 'critical' else "⚠️" if rec.get('priority') == 'high' else "ℹ️"
                blocks.append({
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"{priority_emoji} *{rec.get('title', 'Recommendation')}*\n{rec.get('description', '')}"
                    }
                })
        
        return blocks
    
    @staticmethod
    def create_test_blocks() -> List[Dict[str, Any]]:
        """Create test blocks for Slack."""
        return [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": "🧪 Test Message from Kubernetes Version Manager",
                    "emoji": True
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": "This is a test message to verify Slack integration is working correctly."
                }
            }
        ]
    
    @staticmethod
    def format_json_data(data: Dict[str, Any], title: str = "Data Export") -> List[Dict[str, Any]]:
        """Format JSON data as Slack blocks."""
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": title,
                    "emoji": True
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"```\n{json.dumps(data, indent=2)}\n```"
                }
            }
        ]
        return blocks
