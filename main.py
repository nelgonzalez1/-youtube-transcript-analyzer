#!/usr/bin/env python3
"""
YouTube Research Automation Tool - Main CLI Entry Point
Enhanced version with modular architecture and multilanguage support

Author: YouTube Research Automation Project
Version: 2.0.0
"""

import argparse
import sys
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.core.youtube_research_tool import YouTubeResearchTool


def create_parser():
    """Create command line argument parser"""
    parser = argparse.ArgumentParser(
        description='YouTube Research Automation Tool - Extract, analyze and document YouTube videos',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s https://www.youtube.com/watch?v=VIDEO_ID
  %(prog)s URL1 URL2 URL3 --batch-size 5
  %(prog)s URL1 --transcript-only
  %(prog)s URL1 --config custom_config.json
  %(prog)s URL1 --no-ai-summary --include-transcript
        """
    )
    
    # Required arguments
    parser.add_argument(
        'urls',
        nargs='+',
        help='YouTube video URLs to process'
    )
    
    # Optional arguments
    parser.add_argument(
        '--config',
        default='config.json',
        help='Configuration file path (default: config.json)'
    )
    
    parser.add_argument(
        '--transcript-only',
        action='store_true',
        help='Only extract transcripts without AI analysis'
    )
    
    parser.add_argument(
        '--no-ai-summary',
        action='store_true',
        help='Disable AI-powered summarization (equivalent to --transcript-only)'
    )
    
    parser.add_argument(
        '--include-transcript',
        action='store_true',
        help='Force include full transcript in output (overrides config)'
    )
    
    parser.add_argument(
        '--batch-size',
        type=int,
        default=10,
        help='Maximum number of videos to process in each batch (default: 10)'
    )
    
    parser.add_argument(
        '--output-dir',
        help='Output directory (overrides config setting)'
    )
    
    parser.add_argument(
        '--language',
        choices=['en', 'es'],
        help='Output language for UI and generated content'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='YouTube Research Automation Tool v2.0.0'
    )
    
    return parser


def validate_urls(urls):
    """Validate YouTube URLs"""
    import re
    
    youtube_patterns = [
        r'(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/|youtube\.com/v/)([a-zA-Z0-9_-]{11})',
    ]
    
    valid_urls = []
    invalid_urls = []
    
    for url in urls:
        is_valid = False
        for pattern in youtube_patterns:
            if re.search(pattern, url):
                is_valid = True
                break
        
        if is_valid:
            valid_urls.append(url)
        else:
            invalid_urls.append(url)
    
    return valid_urls, invalid_urls


def main():
    """Main CLI function"""
    parser = create_parser()
    args = parser.parse_args()
    
    # Validate URLs
    valid_urls, invalid_urls = validate_urls(args.urls)
    
    if invalid_urls:
        print(f"Warning: Invalid YouTube URLs found and will be skipped:")
        for url in invalid_urls:
            print(f"  - {url}")
        print()
    
    if not valid_urls:
        print("Error: No valid YouTube URLs provided.")
        sys.exit(1)
    
    try:
        # Initialize the tool
        tool = YouTubeResearchTool(config_path=args.config)
        
        # Override config with command line arguments
        if args.output_dir:
            tool.config['output_directory'] = args.output_dir
        
        if args.language:
            tool.config.setdefault('output', {})['language'] = args.language
            # Reinitialize i18n with new language
            from src.utils.i18n import I18n
            tool.i18n = I18n(language=args.language)
            tool.document_service.i18n = tool.i18n
        
        if args.include_transcript:
            tool.config.setdefault('features', {})['export_full_transcript'] = True
        
        # Determine processing mode
        transcript_only = args.transcript_only or args.no_ai_summary
        if transcript_only:
            tool.config.setdefault('features', {})['generate_ai_summary'] = False
        
        # Process videos in batches
        batch_size = args.batch_size
        all_results = {
            "total_processed": 0,
            "successful": 0,
            "failed": 0,
            "results": []
        }
        
        print(f"Processing {len(valid_urls)} video(s)...")
        if transcript_only:
            print("Mode: Transcript extraction only (no AI analysis)")
        
        for i in range(0, len(valid_urls), batch_size):
            batch_urls = valid_urls[i:i + batch_size]
            batch_num = (i // batch_size) + 1
            total_batches = (len(valid_urls) + batch_size - 1) // batch_size
            
            print(f"\nProcessing batch {batch_num} of {total_batches} ({len(batch_urls)} video(s))")
            
            # Process batch
            batch_results = tool.process_videos(batch_urls, transcript_only)
            
            # Aggregate results
            all_results["total_processed"] += batch_results["total_processed"]
            all_results["successful"] += batch_results["successful"]
            all_results["failed"] += batch_results["failed"]
            all_results["results"].extend(batch_results["results"])
        
        # Print summary
        print(f"\n🎉 Processing completed!")
        print(f"✅ Successful videos: {all_results['successful']}")
        print(f"❌ Failed videos: {all_results['failed']}")
        
        if all_results['successful'] > 0:
            output_dir = tool.config.get('output_directory', './research_output')
            print(f"\nFiles saved to: {output_dir}")
            print("- INDEX.md: Master index with all results")
            print("- results.json: Detailed processing data")
            print("- Individual analysis files for each video")
            if tool.config.get('output', {}).get('separate_transcript_file', True):
                print("- Separate transcript files (.txt)")
        
        # Exit with error code if all videos failed
        if all_results['failed'] > 0 and all_results['successful'] == 0:
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
        sys.exit(1)
    except FileNotFoundError as e:
        print(f"Error: Configuration file not found: {e}")
        print("\nCreate a config.json file or use --config to specify a different file.")
        print("You can copy config_template.json from the config/ directory.")
        sys.exit(1)
    except Exception as e:
        print(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()