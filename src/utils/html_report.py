"""
HTML Report Generator Module

Converts version scan results into a beautiful HTML report.
"""

import json
import time
from typing import Dict, Any, Optional
from pathlib import Path
from datetime import datetime


class HTMLReportGenerator:
    """Generates HTML reports from version scan data."""
    
    @staticmethod
    def generate_version_report(scan_data: Dict[str, Any], analysis: Dict[str, Any] = None,
                               output_path: str = None) -> str:
        """
        Generate a styled HTML report from version scan data.
        
        Args:
            scan_data: Version scan results
            analysis: Version analysis results (optional)
            output_path: Optional path to save the HTML file
            
        Returns:
            HTML content as string
        """
        summary = scan_data.get('summary', {})
        version_audit = scan_data.get('version_audit', {})
        integrity_verification = scan_data.get('integrity_verification', {})
        
        current_version = summary.get('current_version', 'Unknown')
        latest_version = summary.get('latest_version', 'Unknown')
        is_outdated = summary.get('is_outdated', False)
        binaries_verified = summary.get('binaries_verified', 0)
        binaries_total = summary.get('binaries_total', 0)
        
        # Determine overall status
        integrity_status = summary.get('integrity_status', 'UNKNOWN')
        if integrity_status == 'VERIFIED' and not is_outdated:
            status = "HEALTHY"
            status_color = "#10b981"
        elif integrity_status == 'VERIFIED' and is_outdated:
            status = "OUTDATED"
            status_color = "#f59e0b"
        elif integrity_status != 'VERIFIED':
            status = "CRITICAL"
            status_color = "#ef4444"
        else:
            status = "WARNING"
            status_color = "#f59e0b"
        
        # Generate HTML
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Kubernetes Version & Integrity Report - {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            line-height: 1.6;
        }}
        
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 12px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }}
        
        .header h1 {{
            font-size: 2.5em;
            margin-bottom: 10px;
            font-weight: 700;
        }}
        
        .header .timestamp {{
            opacity: 0.9;
            font-size: 0.9em;
        }}
        
        .status-banner {{
            background: {status_color};
            color: white;
            padding: 30px;
            text-align: center;
            font-size: 1.8em;
            font-weight: bold;
            text-transform: uppercase;
            letter-spacing: 2px;
        }}
        
        .summary {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            padding: 40px;
            background: #f9fafb;
        }}
        
        .summary-card {{
            background: white;
            padding: 25px;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            text-align: center;
            transition: transform 0.2s;
        }}
        
        .summary-card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        }}
        
        .summary-card .number {{
            font-size: 3em;
            font-weight: bold;
            margin: 10px 0;
        }}
        
        .summary-card .label {{
            color: #6b7280;
            font-size: 0.9em;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}
        
        .current {{ color: #3b82f6; }}
        .latest {{ color: #10b981; }}
        .verified {{ color: #10b981; }}
        .outdated {{ color: #f59e0b; }}
        
        .content {{
            padding: 40px;
        }}
        
        .section {{
            margin-bottom: 40px;
        }}
        
        .section h2 {{
            color: #1f2937;
            font-size: 1.8em;
            margin-bottom: 20px;
            padding-bottom: 10px;
            border-bottom: 3px solid #667eea;
        }}
        
        .version-info {{
            background: white;
            border: 1px solid #e5e7eb;
            border-radius: 8px;
            padding: 25px;
            margin-bottom: 20px;
        }}
        
        .version-comparison {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-top: 20px;
        }}
        
        .version-box {{
            padding: 20px;
            border-radius: 8px;
            text-align: center;
        }}
        
        .version-box.current {{
            background: #eff6ff;
            border: 2px solid #3b82f6;
        }}
        
        .version-box.latest {{
            background: #f0fdf4;
            border: 2px solid #10b981;
        }}
        
        .version-box .version-number {{
            font-size: 2.5em;
            font-weight: bold;
            margin: 10px 0;
        }}
        
        .gap-info {{
            background: #fef3c7;
            padding: 15px;
            border-left: 4px solid #f59e0b;
            border-radius: 4px;
            margin-top: 20px;
        }}
        
        .integrity-item {{
            background: white;
            border: 1px solid #e5e7eb;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 15px;
        }}
        
        .integrity-status {{
            display: inline-block;
            padding: 5px 15px;
            border-radius: 20px;
            font-weight: 600;
            font-size: 0.9em;
            margin-left: 10px;
        }}
        
        .status-verified {{
            background: #d1fae5;
            color: #065f46;
        }}
        
        .status-mismatch {{
            background: #fee2e2;
            color: #991b1b;
        }}
        
        .status-unknown {{
            background: #f3f4f6;
            color: #4b5563;
        }}
        
        .hash-info {{
            font-family: 'Courier New', monospace;
            font-size: 0.9em;
            color: #4b5563;
            background: #f9fafb;
            padding: 10px;
            border-radius: 4px;
            margin-top: 10px;
            word-break: break-all;
        }}
        
        .missing-features {{
            background: #eff6ff;
            padding: 20px;
            border-left: 4px solid #3b82f6;
            border-radius: 4px;
            margin-top: 20px;
        }}
        
        .feature-item {{
            background: white;
            padding: 15px;
            margin: 10px 0;
            border-radius: 4px;
            border-left: 3px solid #3b82f6;
        }}
        
        .feature-item h4 {{
            color: #1f2937;
            margin-bottom: 5px;
        }}
        
        .feature-item .meta {{
            color: #6b7280;
            font-size: 0.9em;
            margin-top: 5px;
        }}
        
        .recommendations {{
            background: #f0fdf4;
            padding: 20px;
            border-left: 4px solid #10b981;
            border-radius: 4px;
            margin-top: 20px;
        }}
        
        .recommendation-item {{
            background: white;
            padding: 15px;
            margin: 10px 0;
            border-radius: 4px;
        }}
        
        .recommendation-item .priority {{
            display: inline-block;
            padding: 3px 10px;
            border-radius: 12px;
            font-size: 0.8em;
            font-weight: 600;
            margin-right: 10px;
        }}
        
        .priority-critical {{
            background: #fee2e2;
            color: #991b1b;
        }}
        
        .priority-high {{
            background: #fef3c7;
            color: #92400e;
        }}
        
        .priority-medium {{
            background: #dbeafe;
            color: #1e40af;
        }}
        
        .footer {{
            background: #f9fafb;
            padding: 30px;
            text-align: center;
            color: #6b7280;
            border-top: 1px solid #e5e7eb;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔍 Kubernetes Version & Integrity Report</h1>
            <div class="timestamp">{time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}</div>
        </div>
        
        <div class="status-banner">
            Status: {status}
        </div>
        
        <div class="summary">
            <div class="summary-card">
                <div class="label">Current Version</div>
                <div class="number current">{current_version}</div>
            </div>
            <div class="summary-card">
                <div class="label">Latest Version</div>
                <div class="number latest">{latest_version}</div>
            </div>
            <div class="summary-card">
                <div class="label">Binaries Verified</div>
                <div class="number verified">{binaries_verified}/{binaries_total}</div>
            </div>
            <div class="summary-card">
                <div class="label">Version Status</div>
                <div class="number {'outdated' if is_outdated else 'verified'}">{'Outdated' if is_outdated else 'Current'}</div>
            </div>
        </div>
        
        <div class="content">
            <div class="section">
                <h2>📊 Version Information</h2>
                <div class="version-info">
                    <div class="version-comparison">
                        <div class="version-box current">
                            <div class="label">Current Version</div>
                            <div class="version-number">{current_version}</div>
                        </div>
                        <div class="version-box latest">
                            <div class="label">Latest Stable</div>
                            <div class="version-number">{latest_version}</div>
                        </div>
                    </div>
                    {f'<div class="gap-info"><strong>⚠️ Version Gap:</strong> {summary.get("version_gap", "Unknown")}</div>' if is_outdated else ''}
                </div>
            </div>
            
            <div class="section">
                <h2>🔒 Binary Integrity Verification</h2>
                {HTMLReportGenerator._generate_integrity_section(integrity_verification)}
            </div>
            
            {HTMLReportGenerator._generate_missing_features_section(analysis) if analysis and analysis.get('missing_features') else ''}
            
            {HTMLReportGenerator._generate_recommendations_section(analysis) if analysis and analysis.get('recommendations') else ''}
        </div>
        
        <div class="footer">
            <p>Generated by Kubernetes Version Manager</p>
            <p>For security and compliance purposes</p>
        </div>
    </div>
</body>
</html>"""
        
        if output_path:
            with open(output_path, 'w') as f:
                f.write(html)
        
        return html
    
    @staticmethod
    def _generate_integrity_section(integrity_verification: Dict[str, Any]) -> str:
        """Generate HTML for integrity verification section."""
        html_parts = []
        
        for binary_name, result in integrity_verification.items():
            status = result.get('status', 'UNKNOWN')
            verified = result.get('verified', False)
            
            status_class = 'status-verified' if verified else ('status-mismatch' if status == 'MISMATCH' else 'status-unknown')
            status_text = 'VERIFIED' if verified else (status if status != 'UNKNOWN' else 'UNKNOWN')
            
            html_parts.append(f"""
                <div class="integrity-item">
                    <strong>{binary_name}</strong>
                    <span class="integrity-status {status_class}">{status_text}</span>
                    {f'<div class="hash-info"><strong>Calculated:</strong> {result.get("calculated_hash", "N/A")}</div>' if result.get("calculated_hash") else ''}
                    {f'<div class="hash-info"><strong>Official:</strong> {result.get("official_hash", "N/A")}</div>' if result.get("official_hash") else ''}
                    {f'<div style="color: #991b1b; margin-top: 10px;"><strong>⚠️ Error:</strong> {result.get("error")}</div>' if result.get("error") else ''}
                </div>
            """)
        
        return ''.join(html_parts)
    
    @staticmethod
    def _generate_missing_features_section(analysis: Dict[str, Any]) -> str:
        """Generate HTML for missing features section."""
        if not analysis or not analysis.get('missing_features'):
            return ''
        
        features = analysis['missing_features']
        html_parts = ['<div class="section"><h2>✨ Missing Features</h2><div class="missing-features">']
        
        for feature in features[:15]:  # Limit to top 15
            html_parts.append(f"""
                <div class="feature-item">
                    <h4>{feature.get('name', 'Unknown Feature')}</h4>
                    <p>{feature.get('description', 'No description available')}</p>
                    <div class="meta">
                        Version: {feature.get('version', 'Unknown')} | 
                        Impact: {feature.get('impact', 'unknown').upper()} | 
                        Category: {feature.get('category', 'feature')}
                    </div>
                </div>
            """)
        
        html_parts.append('</div></div>')
        return ''.join(html_parts)
    
    @staticmethod
    def _generate_recommendations_section(analysis: Dict[str, Any]) -> str:
        """Generate HTML for recommendations section."""
        if not analysis or not analysis.get('recommendations'):
            return ''
        
        recommendations = analysis['recommendations']
        html_parts = ['<div class="section"><h2>💡 Recommendations</h2><div class="recommendations">']
        
        for rec in recommendations:
            priority = rec.get('priority', 'medium')
            html_parts.append(f"""
                <div class="recommendation-item">
                    <span class="priority priority-{priority}">{priority.upper()}</span>
                    <strong>{rec.get('title', 'Recommendation')}</strong>
                    <p>{rec.get('description', '')}</p>
                    <p style="margin-top: 5px; color: #4b5563;"><strong>Action:</strong> {rec.get('action', '')}</p>
                </div>
            """)
        
        html_parts.append('</div></div>')
        return ''.join(html_parts)

