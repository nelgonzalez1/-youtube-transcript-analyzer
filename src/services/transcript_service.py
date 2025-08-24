"""
YouTube Transcript Service
Handles transcript extraction and processing from YouTube videos
"""

import re
from typing import Dict, List, Any, Optional
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import NoTranscriptFound, TranscriptsDisabled


class TranscriptService:
    """Service for extracting and processing YouTube video transcripts"""
    
    def __init__(self):
        self.api = YouTubeTranscriptApi()
    
    def extract_video_id(self, url: str) -> Optional[str]:
        """
        Extract video ID from YouTube URL
        
        Args:
            url: YouTube video URL
            
        Returns:
            Video ID or None if not found
        """
        patterns = [
            r'(?:youtube\.com/watch\?v=|youtu\.be/)([a-zA-Z0-9_-]{11})',
            r'youtube\.com/embed/([a-zA-Z0-9_-]{11})',
            r'youtube\.com/v/([a-zA-Z0-9_-]{11})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None
    
    def get_transcript(self, video_url: str, languages: List[str] = None) -> Dict[str, Any]:
        """
        Get transcript for a YouTube video
        
        Args:
            video_url: YouTube video URL
            languages: Preferred languages for transcript (default: ['en', 'es'])
            
        Returns:
            Dictionary with transcript data and metadata
        """
        if languages is None:
            languages = ['en', 'es']
            
        video_id = self.extract_video_id(video_url)
        if not video_id:
            return {
                'success': False,
                'error': 'Invalid YouTube URL - could not extract video ID',
                'url': video_url
            }
        
        try:
            # Get available transcripts
            transcript_list = self.api.list(video_id)
            
            # Try preferred languages first
            for lang in languages:
                try:
                    transcript = transcript_list.find_transcript([lang])
                    transcript_data = transcript.fetch()
                    
                    # Process transcript data
                    return self._process_transcript_data(
                        transcript_data, video_id, video_url, lang
                    )
                except:
                    continue
            
            # If no preferred language found, try first available
            try:
                available_transcripts = list(transcript_list)
                if available_transcripts:
                    transcript = available_transcripts[0]
                    transcript_data = transcript.fetch()
                    
                    return self._process_transcript_data(
                        transcript_data, video_id, video_url, transcript.language_code
                    )
            except:
                pass
                
            return {
                'video_id': video_id,
                'url': video_url,
                'success': False,
                'error': 'No transcript available for this video'
            }
            
        except (NoTranscriptFound, TranscriptsDisabled) as e:
            return {
                'video_id': video_id,
                'url': video_url,
                'success': False,
                'error': f'Transcript not available: {str(e)}'
            }
        except Exception as e:
            return {
                'video_id': video_id,
                'url': video_url,
                'success': False,
                'error': f'Unexpected error: {str(e)}'
            }
    
    def _process_transcript_data(self, transcript_data: List[Any], video_id: str, 
                               video_url: str, language: str) -> Dict[str, Any]:
        """
        Process raw transcript data into structured format
        
        Args:
            transcript_data: Raw transcript data from API
            video_id: YouTube video ID
            video_url: Original video URL
            language: Detected language code
            
        Returns:
            Processed transcript dictionary
        """
        # Extract plain text
        full_text = " ".join([item.text for item in transcript_data])
        
        # Create timestamped text
        timestamped_text = ""
        timestamped_entries = []
        
        for item in transcript_data:
            minutes, seconds = divmod(int(item.start), 60)
            timestamp = f"({minutes:02d}:{seconds:02d})"
            timestamped_line = f"{timestamp} {item.text}"
            timestamped_text += timestamped_line + " "
            
            # Store individual entries for more detailed processing
            timestamped_entries.append({
                'start': item.start,
                'duration': item.duration,
                'text': item.text,
                'timestamp': timestamp
            })
        
        return {
            'video_id': video_id,
            'url': video_url,
            'language': language,
            'transcript': full_text.strip(),
            'timestamped_transcript': timestamped_text.strip(),
            'entries': timestamped_entries,
            'entry_count': len(transcript_data),
            'total_duration': max([item.start + item.duration for item in transcript_data]),
            'success': True
        }
    
    def export_transcript_only(self, transcript_data: Dict[str, Any], 
                             include_timestamps: bool = True) -> str:
        """
        Export transcript as plain text for manual processing
        
        Args:
            transcript_data: Processed transcript data
            include_timestamps: Whether to include timestamps
            
        Returns:
            Plain text transcript
        """
        if not transcript_data.get('success'):
            return f"Error: {transcript_data.get('error', 'Unknown error')}"
        
        output = f"# Transcript for Video: {transcript_data['video_id']}\n"
        output += f"URL: {transcript_data['url']}\n"
        output += f"Language: {transcript_data['language']}\n"
        output += f"Duration: {transcript_data.get('total_duration', 'Unknown')} seconds\n"
        output += f"Entries: {transcript_data.get('entry_count', 0)}\n\n"
        
        if include_timestamps and 'timestamped_transcript' in transcript_data:
            output += "## Transcript with Timestamps\n\n"
            output += transcript_data['timestamped_transcript']
        else:
            output += "## Plain Transcript\n\n"
            output += transcript_data['transcript']
        
        return output