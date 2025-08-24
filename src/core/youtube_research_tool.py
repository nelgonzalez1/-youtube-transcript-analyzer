"""
YouTube Research Tool - Main Application Class
Enhanced version with modular architecture and multilanguage support
"""

import os
import json
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path

from ..services.transcript_service import TranscriptService
from ..services.openai_service import OpenAIService
from ..services.document_service import DocumentService
from ..utils.i18n import I18n


class YouTubeResearchTool:
    """
    Main application class for YouTube Research Automation Tool
    Enhanced with modular architecture and international support
    """
    
    def __init__(self, config_path: str = None):
        """
        Initialize the YouTube Research Tool
        
        Args:
            config_path: Path to configuration file
        """
        self.config_path = config_path or "config.json"
        self.config = self._load_config()
        
        # Initialize internationalization
        output_language = self.config.get('output', {}).get('language', 'en')
        self.i18n = I18n(language=output_language)
        
        # Initialize services
        self.transcript_service = TranscriptService()
        self.openai_service = None
        self.document_service = DocumentService(i18n=self.i18n)
        
        # Setup logging
        self._setup_logging()
        
        # Initialize services
        self._setup_services()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            logging.error(f"Configuration file not found: {self.config_path}")
            raise
        except json.JSONDecodeError:
            logging.error(f"Invalid JSON in configuration file: {self.config_path}")
            raise
    
    def _setup_logging(self):
        """Setup logging configuration"""
        log_level = logging.INFO
        log_format = '%(asctime)s - %(levelname)s - %(message)s'
        
        logging.basicConfig(
            level=log_level,
            format=log_format,
            handlers=[
                logging.FileHandler('youtube_research.log', encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        
        self.logger = logging.getLogger(__name__)
    
    def _setup_services(self):
        """Initialize and configure services"""
        # OpenAI Service (optional)
        openai_key = self.config.get('openai_api_key')
        if openai_key and openai_key != "your-openai-api-key-here":
            self.openai_service = OpenAIService(
                api_key=openai_key,
                model=self.config.get('openai_model', 'gpt-4o-mini'),
                i18n=self.i18n
            )
        else:
            self.logger.warning(self.i18n.t("config.openai_not_configured"))
    
    def process_videos(self, video_urls: List[str], 
                      transcript_only: bool = False) -> Dict[str, Any]:
        """
        Process multiple videos
        
        Args:
            video_urls: List of YouTube video URLs
            transcript_only: Only extract transcripts without AI analysis
            
        Returns:
            Processing results summary
        """
        self.logger.info(self.i18n.t("processing.batch_start", 
                                   current=1, total=1))
        
        results = {
            "timestamp": datetime.now().isoformat(),
            "total_processed": len(video_urls),
            "successful": 0,
            "failed": 0,
            "results": [],
            "config": self.config
        }
        
        for i, url in enumerate(video_urls, 1):
            self.logger.info(self.i18n.t("processing.video_start", url=url))
            
            try:
                result = self._process_single_video(url, transcript_only)
                results["results"].append(result)
                
                if result.get("status") == "success":
                    results["successful"] += 1
                    self.logger.info(self.i18n.t("processing.completed_successfully"))
                else:
                    results["failed"] += 1
                    self.logger.error(f"Failed: {result.get('error', 'Unknown error')}")
                    
            except Exception as e:
                error_result = {
                    "url": url,
                    "status": "failed",
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }
                results["results"].append(error_result)
                results["failed"] += 1
                self.logger.error(self.i18n.t("errors.unexpected_error", error=str(e)))
        
        # Create output directory and save results
        self._save_results(results)
        
        self.logger.info(self.i18n.t("processing.processing_completed"))
        self.logger.info(self.i18n.t("processing.successful_videos", 
                                   count=results["successful"]))
        self.logger.info(self.i18n.t("processing.failed_videos", 
                                   count=results["failed"]))
        
        return results
    
    def _process_single_video(self, video_url: str, 
                            transcript_only: bool = False) -> Dict[str, Any]:
        """Process a single video"""
        # Extract transcript
        self.logger.info(self.i18n.t("processing.getting_transcript"))
        transcript_data = self.transcript_service.get_transcript(
            video_url, 
            self.config.get('languages', ['en', 'es'])
        )
        
        if not transcript_data.get('success'):
            return {
                "url": video_url,
                "status": "failed",
                "error": transcript_data.get('error', 'Unknown transcript error'),
                "timestamp": datetime.now().isoformat()
            }
        
        result = {
            "url": video_url,
            "video_id": transcript_data['video_id'],
            "language": transcript_data['language'],
            "status": "success",
            "timestamp": datetime.now().isoformat()
        }
        
        # Analyze with AI if enabled and available
        analysis = None
        if not transcript_only and self.config.get('features', {}).get('generate_ai_summary', True):
            if self.openai_service and self.openai_service.is_available():
                self.logger.info(self.i18n.t("processing.generating_summary"))
                
                analysis = self.openai_service.analyze_content(
                    transcript_data['transcript'],
                    focus_topics=self.config.get('focus_topics', []),
                    output_language=self.config.get('output', {}).get('language', 'en')
                )
                
                if not analysis.get('error'):
                    result.update({
                        "summary": analysis.get('executive_summary', ''),
                        "relevance_score": analysis.get('relevance_score', 'N/A'),
                        "tags": analysis.get('tags', [])
                    })
        
        # Generate documentation
        self.logger.info(self.i18n.t("processing.creating_documentation"))
        
        output_dir = Path(self.config.get('output_directory', './research_output'))
        output_dir.mkdir(exist_ok=True)
        
        file_paths = self._create_output_files(transcript_data, analysis, output_dir)
        result.update(file_paths)
        
        return result
    
    def _create_output_files(self, transcript_data: Dict[str, Any],
                           analysis: Dict[str, Any],
                           output_dir: Path) -> Dict[str, str]:
        """Create output files with meaningful names based on video content"""
        file_paths = {}
        video_id = transcript_data['video_id']
        
        # Create meaningful filename from video title or analysis
        base_name = self._generate_meaningful_filename(transcript_data, analysis)
        
        # Main markdown document
        if 'markdown' in self.config.get('output', {}).get('formats', ['markdown']):
            include_full = self.config.get('features', {}).get('export_full_transcript', True)
            include_timestamps = self.config.get('features', {}).get('include_timestamp_transcript', True)
            
            markdown_content = self.document_service.create_markdown_document(
                transcript_data, analysis, include_full, include_timestamps
            )
            
            markdown_path = output_dir / f"{base_name}_analysis.md"
            with open(markdown_path, 'w', encoding='utf-8') as f:
                f.write(markdown_content)
            
            file_paths['local_path'] = str(markdown_path)
        
        # Separate transcript file
        if self.config.get('output', {}).get('separate_transcript_file', True):
            transcript_content = self.document_service.create_transcript_only_file(
                transcript_data,
                self.config.get('include_timestamps', True)
            )
            
            transcript_path = output_dir / f"{base_name}_transcript.txt"
            with open(transcript_path, 'w', encoding='utf-8') as f:
                f.write(transcript_content)
            
            file_paths['transcript_path'] = str(transcript_path)
        
        # JSON export
        if 'json' in self.config.get('output', {}).get('formats', ['markdown']):
            json_content = self.document_service.create_json_export(transcript_data, analysis)
            
            json_path = output_dir / f"{base_name}_data.json"
            with open(json_path, 'w', encoding='utf-8') as f:
                f.write(json_content)
            
            file_paths['json_path'] = str(json_path)
        
        return file_paths
    
    def _generate_meaningful_filename(self, transcript_data: Dict[str, Any], 
                                    analysis: Dict[str, Any] = None) -> str:
        """Generate meaningful filename based on content"""
        import re
        from datetime import datetime
        
        # Try to get title from video info or analysis
        video_info = transcript_data.get('video_info', {})
        title = video_info.get('title')
        
        if not title and analysis and not analysis.get('error'):
            # Try to extract meaningful name from analysis
            summary = analysis.get('executive_summary', '')
            if len(summary) > 20:
                # Take first meaningful part of summary
                title = summary.split('.')[0][:50]
        
        if title:
            # Clean title for filename
            clean_title = re.sub(r'[^\w\s-]', '', title)
            clean_title = re.sub(r'[-\s]+', '_', clean_title)
            clean_title = clean_title.strip('_')[:50]  # Max 50 chars
        else:
            # Fallback to date and video ID
            date_str = datetime.now().strftime("%Y%m%d")
            clean_title = f"video_{date_str}_{transcript_data['video_id'][:8]}"
        
        return clean_title
    
    def _save_results(self, results: Dict[str, Any]):
        """Save processing results and create index"""
        output_dir = Path(self.config.get('output_directory', './research_output'))
        output_dir.mkdir(exist_ok=True)
        
        # Save results JSON
        results_path = output_dir / 'results.json'
        with open(results_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        # Create master index
        self._create_master_index(results, output_dir)
    
    def _create_master_index(self, results: Dict[str, Any], output_dir: Path):
        """Create master index file"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        
        # Build index content
        index_content = f"# 📚 {self.i18n.t('index.title')}\n\n"
        index_content += f"**{self.i18n.t('index.last_updated')}:** {timestamp}  \n"
        index_content += f"**{self.i18n.t('index.total_processed')}:** {results['successful']}  \n"
        index_content += f"**{self.i18n.t('index.failed_videos')}:** {results['failed']}  \n\n"
        index_content += "---\n\n"
        
        # Successful videos table
        successful_videos = [r for r in results['results'] if r.get('status') == 'success']
        if successful_videos:
            index_content += f"## 🏆 {self.i18n.t('index.processed_videos')}\n\n"
            index_content += f"| {self.i18n.t('index.table_headers.title')} | "
            index_content += f"{self.i18n.t('index.table_headers.relevance')} | "
            index_content += f"{self.i18n.t('index.table_headers.tags')} | "
            index_content += f"{self.i18n.t('index.table_headers.summary')} | "
            index_content += f"{self.i18n.t('index.table_headers.local_file')} |\n"
            index_content += "|--------|------------|------|---------|---------------|\n"
            
            # Sort by relevance score
            successful_videos.sort(
                key=lambda x: int(x.get('relevance_score', 0)) if str(x.get('relevance_score', 0)).isdigit() else 0,
                reverse=True
            )
            
            for video in successful_videos:
                title = video.get('title', 'No title')[:50] + ("..." if len(video.get('title', '')) > 50 else "")
                relevance = f"{video.get('relevance_score', 'N/A')}/10"
                tags = ", ".join(video.get('tags', [])[:3])
                summary = video.get('summary', 'No summary')[:100] + ("..." if len(video.get('summary', '')) > 100 else "")
                local_file = f"`{Path(video.get('local_path', '')).name}`"
                
                index_content += f"| {title} | {relevance} | {tags} | {summary} | {local_file} |\n"
        
        # Failed videos
        failed_videos = [r for r in results['results'] if r.get('status') == 'failed']
        if failed_videos:
            index_content += f"\n---\n\n## ❌ {self.i18n.t('index.videos_with_errors', count=len(failed_videos))}\n\n"
            index_content += f"| {self.i18n.t('index.error_table_headers.url')} | "
            index_content += f"{self.i18n.t('index.error_table_headers.error')} | "
            index_content += f"{self.i18n.t('index.error_table_headers.timestamp')} |\n"
            index_content += "|-----|-------|-----------|n"
            
            for video in failed_videos:
                url = video['url']
                error = video.get('error', 'Unknown error')[:100] + ("..." if len(video.get('error', '')) > 100 else "")
                timestamp = video.get('timestamp', 'N/A')[:19]  # Remove microseconds
                
                index_content += f"| {url} | {error} | {timestamp} |\n"
        
        # Configuration summary
        index_content += f"\n---\n\n## 🛠️ {self.i18n.t('index.configuration_used')}\n\n"
        index_content += f"- **{self.i18n.t('index.focus_topics')}:** {', '.join(self.config.get('focus_topics', []))}\n"
        index_content += f"- **{self.i18n.t('index.languages')}:** {', '.join(self.config.get('languages', []))}\n"
        index_content += f"- **{self.i18n.t('index.output_directory')}:** `{self.config.get('output_directory', './research_output')}`\n"
        
        # Save index
        index_path = output_dir / 'INDEX.md'
        with open(index_path, 'w', encoding='utf-8') as f:
            f.write(index_content)
        
        self.logger.info(f"Master index created: {index_path}")
        self.logger.info(f"Results data saved: {output_dir / 'results.json'}")
    
    def extract_transcript_only(self, video_url: str) -> str:
        """
        Extract only the transcript for manual processing
        
        Args:
            video_url: YouTube video URL
            
        Returns:
            Plain text transcript
        """
        transcript_data = self.transcript_service.get_transcript(video_url)
        
        if not transcript_data.get('success'):
            return f"Error: {transcript_data.get('error', 'Unknown error')}"
        
        return self.transcript_service.export_transcript_only(
            transcript_data,
            self.config.get('include_timestamps', True)
        )