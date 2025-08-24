"""
Document Generation Service
Creates structured documentation from video analysis results
"""

import json
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path
from ..utils.i18n import I18n


class DocumentService:
    """Service for generating structured documentation"""
    
    def __init__(self, i18n: I18n = None):
        """
        Initialize document service
        
        Args:
            i18n: Internationalization instance
        """
        self.i18n = i18n or I18n()
    
    def create_markdown_document(self, video_data: Dict[str, Any], 
                               analysis: Dict[str, Any] = None,
                               include_full_transcript: bool = True,
                               include_timestamped_transcript: bool = True) -> str:
        """
        Create comprehensive markdown document
        
        Args:
            video_data: Video and transcript data
            analysis: AI analysis results (optional)
            include_full_transcript: Include plain transcript section
            include_timestamped_transcript: Include timestamped transcript
            
        Returns:
            Formatted markdown document
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        video_info = video_data.get('video_info', {})
        
        # Start building document
        title = video_info.get('title', 'Video without title')
        doc = f"# 📹 {self.i18n.t('output.title_prefix')} {title}\n\n"
        
        # Basic metadata
        doc += f"**URL:** {video_data['url']}  \n"
        doc += f"**Channel:** {video_info.get('channel', 'N/A')}  \n"
        doc += f"**Duration:** {self._format_duration(video_data.get('total_duration'))}  \n"
        doc += f"**Language:** {video_data.get('language', 'N/A')}  \n"
        doc += f"**Analysis Date:** {timestamp}\n\n"
        doc += "---\n\n"
        
        # AI Analysis section (if available)
        if analysis and not analysis.get('error'):
            doc += self._add_analysis_section(analysis)
        
        # Full transcript section
        if include_full_transcript and video_data.get('transcript'):
            doc += f"## 📝 {self.i18n.t('output.full_transcript')}\n\n"
            doc += f"```\n{video_data['transcript']}\n```\n\n"
            doc += "---\n\n"
        
        # Timestamped transcript section  
        if include_timestamped_transcript and video_data.get('timestamped_transcript'):
            doc += f"## ⏱️ {self.i18n.t('output.transcript_with_timestamps')}\n\n"
            doc += f"```\n{video_data['timestamped_transcript']}\n```\n\n"
            doc += "---\n\n"
        
        # Video metadata
        doc += f"## 📊 {self.i18n.t('output.video_metadata')}\n\n"
        doc += f"- **{self.i18n.t('output.video_id')}:** {video_data['video_id']}\n"
        doc += f"- **{self.i18n.t('output.views')}:** {video_info.get('views', 'N/A')}\n"
        doc += f"- **{self.i18n.t('output.publish_date')}:** {video_info.get('publish_date', 'N/A')}\n"
        
        description = video_info.get('description', 'N/A')
        if len(description) > 200:
            description = description[:200] + "..."
        doc += f"- **{self.i18n.t('output.description')}:** {description}\n\n"
        
        doc += "---\n\n"
        doc += f"*{self.i18n.t('output.generated_by', timestamp=timestamp)}*\n"
        
        return doc
    
    def _add_analysis_section(self, analysis: Dict[str, Any]) -> str:
        """Add AI analysis section to document"""
        section = ""
        
        # Executive Summary
        if analysis.get('executive_summary'):
            section += f"## 🎯 {self.i18n.t('output.executive_summary')}\n"
            section += f"{analysis['executive_summary']}\n\n"
            
            # Additional metadata from analysis
            if analysis.get('difficulty_level'):
                section += f"**Difficulty Level:** {analysis['difficulty_level']}  \n"
            if analysis.get('implementation_time'):
                section += f"**Implementation Time:** {analysis['implementation_time']}  \n"
            if analysis.get('relevance_score'):
                section += f"**Relevance:** {analysis['relevance_score']}/10\n"
            
            section += "\n---\n\n"
        
        # Key Points
        if analysis.get('key_points'):
            section += f"## 🚀 {self.i18n.t('output.key_points')}\n"
            for point in analysis['key_points']:
                section += f"- {point}\n"
            section += "\n"
        
        # Tools Mentioned
        if analysis.get('tools_mentioned'):
            section += f"## 🛠️ {self.i18n.t('output.tools_mentioned')}\n"
            for tool in analysis['tools_mentioned']:
                section += f"- {tool}\n"
            section += "\n"
        
        # Technical Concepts
        if analysis.get('technical_concepts'):
            section += f"## 💡 {self.i18n.t('output.technical_concepts')}\n"
            for concept in analysis['technical_concepts']:
                section += f"- {concept}\n"
            section += "\n"
        
        # Best Practices
        if analysis.get('best_practices'):
            section += f"## ✅ {self.i18n.t('output.best_practices')}\n"
            for practice in analysis['best_practices']:
                section += f"- {practice}\n"
            section += "\n"
        
        # Code Examples
        if analysis.get('code_examples'):
            section += f"## 💻 {self.i18n.t('output.code_examples')}\n\n"
            for i, example in enumerate(analysis['code_examples'], 1):
                section += f"### Example {i}\n"
                section += f"```\n{example}\n```\n\n"
        
        # Resources and Links
        if analysis.get('resources'):
            section += f"## 🔗 {self.i18n.t('output.resources')}\n"
            for resource in analysis['resources']:
                if resource.startswith('http'):
                    section += f"- {resource}\n"
                else:
                    section += f"- {resource}\n"
            section += "\n"
        
        # Important Quotes
        if analysis.get('important_quotes'):
            section += f"## 💬 {self.i18n.t('output.important_quotes')}\n"
            for quote in analysis['important_quotes']:
                section += f"> \"{quote}\"\n\n"
        
        # Tags
        if analysis.get('tags'):
            section += f"## 🏷️ {self.i18n.t('output.tags')}\n"
            section += ", ".join(analysis['tags']) + "\n\n"
        
        section += "---\n\n"
        return section
    
    def create_transcript_only_file(self, video_data: Dict[str, Any],
                                   include_timestamps: bool = True) -> str:
        """
        Create a human-readable transcript file for manual processing
        
        Args:
            video_data: Video and transcript data
            include_timestamps: Include timestamps in output
            
        Returns:
            Human-readable formatted transcript
        """
        # Get video info for meaningful naming
        video_info = video_data.get('video_info', {})
        title = video_info.get('title', f"Video_{video_data['video_id']}")
        
        # Header with human-readable information
        output = f"# {title}\n\n"
        output += f"**Video URL:** {video_data['url']}\n"
        output += f"**Language:** {video_data.get('language', 'N/A')}\n"
        output += f"**Duration:** {self._format_duration(video_data.get('total_duration'))}\n"
        output += f"**Total Segments:** {video_data.get('entry_count', 0)}\n\n"
        output += "---\n\n"
        
        if include_timestamps and video_data.get('entries'):
            # Format with improved readability
            output += "## Transcript with Timestamps\n\n"
            
            current_minute = -1
            for entry in video_data.get('entries', []):
                minutes = int(entry['start']) // 60
                
                # Add minute markers for easier navigation
                if minutes != current_minute and minutes % 5 == 0:  # Every 5 minutes
                    output += f"\n### {minutes} minutes\n\n"
                    current_minute = minutes
                
                # Clean formatting with proper line breaks
                timestamp = entry['timestamp']
                text = entry['text'].strip()
                
                # Add natural paragraph breaks for readability
                output += f"{timestamp} {text}\n\n"
                
        elif video_data.get('transcript'):
            output += "## Plain Transcript\n\n"
            # Break into paragraphs for better readability
            sentences = video_data['transcript'].split('. ')
            paragraph_length = 0
            
            for sentence in sentences:
                if paragraph_length > 300:  # Start new paragraph after ~300 chars
                    output += "\n\n"
                    paragraph_length = 0
                
                output += sentence.strip()
                if not sentence.endswith('.'):
                    output += ". "
                else:
                    output += " "
                    
                paragraph_length += len(sentence)
        
        output += "\n\n---\n\n"
        output += f"*Transcript extracted on {self._get_current_date()}*\n"
        output += "*Perfect for copy-paste to ChatGPT, Claude, or other AI tools for analysis*\n"
        
        return output
    
    def _get_current_date(self) -> str:
        """Get current date for transcript footer"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M")
    
    def create_json_export(self, video_data: Dict[str, Any], 
                          analysis: Dict[str, Any] = None) -> str:
        """
        Create JSON export of all data
        
        Args:
            video_data: Video and transcript data
            analysis: AI analysis results
            
        Returns:
            JSON string with all data
        """
        export_data = {
            "video_data": video_data,
            "analysis": analysis,
            "export_timestamp": datetime.now().isoformat(),
            "tool_version": "2.0.0"
        }
        
        return json.dumps(export_data, indent=2, ensure_ascii=False)
    
    def _format_duration(self, seconds: Optional[float]) -> str:
        """Format duration in seconds to readable format"""
        if not seconds:
            return "N/A"
        
        minutes, secs = divmod(int(seconds), 60)
        hours, minutes = divmod(minutes, 60)
        
        if hours > 0:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}"
        else:
            return f"{minutes:02d}:{secs:02d}"