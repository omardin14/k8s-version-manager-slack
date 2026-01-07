"""
Slack Notifier Module

Handles sending version scan results to Slack with proper formatting.
"""

import os
import json
import time
import logging
from typing import Optional, Dict, Any
from pathlib import Path

from .client import SlackClient
from .formatter import SlackFormatter
from utils.html_report import HTMLReportGenerator

logger = logging.getLogger(__name__)


class SlackNotifier:
    """Handles sending version scan results to Slack."""
    
    def __init__(self, client: SlackClient):
        """
        Initialize the Slack notifier.
        
        Args:
            client: SlackClient instance for API interactions
        """
        self.client = client
        self.formatter = SlackFormatter()
    
    def send_version_report(self, scan_data: Dict[str, Any], analysis: Dict[str, Any] = None,
                           channel: Optional[str] = None) -> Dict[str, Any]:
        """
        Send a formatted version and integrity report to Slack.
        
        Args:
            scan_data: Version scan results
            analysis: Version analysis results (optional)
            channel: Channel to send to (defaults to DEFAULT_CHANNEL)
        
        Returns:
            Response from Slack API
        """
        # Extract summary information using formatter
        summary = self.formatter.parse_version_summary(scan_data)
        
        # Create blocks using formatter
        blocks = self.formatter.create_version_blocks(summary, analysis)
        
        # Create fallback text
        status_text = "CRITICAL" if summary.get('integrity_status') != 'VERIFIED' else ("OUTDATED" if summary.get('is_outdated') else "HEALTHY")
        fallback_text = f"🔍 Kubernetes Version Report - Current: {summary.get('current_version')}, Latest: {summary.get('latest_version')}, Status: {status_text}"
        
        try:
            response = self.client.send_rich_message(
                channel=channel,
                text=fallback_text,
                blocks=blocks
            )
            logger.info(f"Version report sent successfully to {channel or self.client.default_channel}")
            return response
            
        except Exception as e:
            logger.error(f"Error sending version report: {e}")
            raise
    
    def send_test_message(self, channel: Optional[str] = None) -> Dict[str, Any]:
        """Send a test message to verify Slack connection."""
        try:
            response = self.client.send_message(
                "🧪 Test message from Kubernetes version manager! 🔍",
                channel=channel
            )
            logger.info(f"Test message sent successfully to {channel or self.client.default_channel}")
            return response
        except Exception as e:
            logger.error(f"Error sending test message: {e}")
            raise
    
    def monitor_version_scan(self, output_dir: str, channel: Optional[str] = None, 
                            max_wait_time: int = 300) -> bool:
        """
        Monitor version scan output directory and send results when available.
        
        Args:
            output_dir: Directory to monitor for scan results
            channel: Channel to send to (defaults to DEFAULT_CHANNEL)
            max_wait_time: Maximum time to wait for results (seconds)
        
        Returns:
            True if report was sent successfully, False otherwise
        """
        output_path = Path(output_dir)
        
        logger.info(f"Monitoring version scan output directory: {output_dir}")
        
        start_time = time.time()
        last_file_found = None
        
        while time.time() - start_time < max_wait_time:
            json_files = list(output_path.glob("*.json"))
            
            if json_files:
                latest_file = max(json_files, key=lambda f: f.stat().st_mtime)
                
                if latest_file != last_file_found:
                    logger.info(f"Found version scan output file: {latest_file}")
                    last_file_found = latest_file
                
                try:
                    initial_size = latest_file.stat().st_size
                    if initial_size == 0:
                        time.sleep(2)
                        continue
                    
                    time.sleep(3)
                    final_size = latest_file.stat().st_size
                    
                    if initial_size == final_size:
                        logger.info("File appears complete, processing...")
                        
                        try:
                            with open(latest_file, 'r') as f:
                                scan_data = json.load(f)
                            
                            # Analyze results
                            from version_analyzer import VersionAnalyzer
                            from utils import Config
                            
                            config = Config()
                            if config.is_openai_enabled():
                                analyzer = VersionAnalyzer(
                                    openai_api_key=config.get_openai_api_key(),
                                    openai_model=config.get_openai_model()
                                )
                                logger.info("🤖 AI-powered version analysis enabled")
                            else:
                                analyzer = VersionAnalyzer()
                            
                            analysis = analyzer.analyze_results(scan_data)
                            
                            # Send the formatted report
                            self.send_version_report(scan_data, analysis, channel)
                            
                            # Generate HTML report
                            logger.info("📊 Generating HTML report...")
                            try:
                                timestamp = time.strftime('%Y%m%d-%H%M%S', time.gmtime())
                                html_path = output_path / f"version-report-{timestamp}.html"
                                
                                html_generator = HTMLReportGenerator()
                                html_generator.generate_version_report(scan_data, analysis, str(html_path))
                                
                                # Upload the HTML report
                                logger.info("📤 Uploading HTML report...")
                                self.client.upload_file(
                                    file_path=str(html_path),
                                    channel=channel,
                                    title=f"Version & Integrity Report - {timestamp}",
                                    initial_comment="🎨 Interactive HTML report with version details and missing features - Download and open in your browser!"
                                )
                                logger.info("✅ HTML report uploaded successfully!")
                            except Exception as e:
                                logger.warning(f"⚠️ Could not generate/upload HTML report: {e}")
                            
                            logger.info("✅ Version report sent successfully! Exiting...")
                            return True
                            
                        except json.JSONDecodeError as e:
                            logger.error(f"Invalid JSON in version scan output: {e}")
                            time.sleep(2)
                            continue
                        except Exception as e:
                            logger.error(f"Error processing version scan output: {e}")
                            self.client.send_message(f"❌ Error processing version scan results: {str(e)}", channel)
                            return False
                    else:
                        logger.debug(f"File still being written, waiting...")
                        
                except Exception as e:
                    logger.error(f"Error checking file: {e}")
                    time.sleep(2)
                    continue
            
            time.sleep(2)
        
        logger.warning(f"⚠️ No complete version scan output found after {max_wait_time} seconds")
        self.client.send_message("⚠️ Version scan timed out - no results found", channel)
        return False

