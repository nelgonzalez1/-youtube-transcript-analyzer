"""
OpenAI Service
Handles AI-powered content summarization using OpenAI's API
"""

import json
import openai
from typing import Dict, List, Optional, Any
from ..utils.i18n import I18n


class OpenAIService:
    """Service for AI-powered content analysis using OpenAI"""
    
    def __init__(self, api_key: str, model: str = "gpt-4o-mini", i18n: I18n = None):
        """
        Initialize OpenAI service
        
        Args:
            api_key: OpenAI API key
            model: Model to use for completions
            i18n: Internationalization instance
        """
        self.client = openai.OpenAI(api_key=api_key) if api_key else None
        self.model = model
        self.i18n = i18n or I18n()
    
    def is_available(self) -> bool:
        """Check if OpenAI service is available"""
        return self.client is not None
    
    def analyze_content(self, transcript: str, video_info: Dict = None, 
                       focus_topics: List[str] = None, 
                       output_language: str = "en") -> Dict[str, Any]:
        """
        Analyze video content using AI
        
        Args:
            transcript: Video transcript text
            video_info: Additional video metadata
            focus_topics: Topics to focus analysis on
            output_language: Language for the output
            
        Returns:
            Analysis results dictionary
        """
        if not self.is_available():
            return {"error": self.i18n.t("errors.openai_not_configured")}
        
        if not transcript or len(transcript.strip()) < 10:
            return {"error": "Transcript too short for analysis"}
        
        # Truncate transcript if too long (to stay within token limits)
        max_chars = 12000
        if len(transcript) > max_chars:
            transcript = transcript[:max_chars] + "..."
        
        # Build analysis prompt
        prompt = self._build_analysis_prompt(
            transcript, video_info, focus_topics, output_language
        )
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system", 
                        "content": self._get_system_prompt(output_language)
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                response_format={"type": "json_object"}
            )
            
            result = json.loads(response.choices[0].message.content)
            return result
            
        except Exception as e:
            return {"error": f"OpenAI API error: {str(e)}"}
    
    def _get_system_prompt(self, language: str) -> str:
        """Get system prompt in specified language"""
        if language == "es":
            return ("Eres un experto analista de contenido técnico sobre IA, programación "
                   "y desarrollo de software. Respondes siempre en JSON válido.")
        else:
            return ("You are an expert technical content analyst specialized in AI, "
                   "programming and software development. Always respond with valid JSON.")
    
    def _build_analysis_prompt(self, transcript: str, video_info: Dict = None,
                              focus_topics: List[str] = None, 
                              output_language: str = "en") -> str:
        """Build the analysis prompt based on language and parameters"""
        
        focus_topics_str = ", ".join(focus_topics) if focus_topics else "AI, Programming, Development"
        
        if output_language == "es":
            return self._build_spanish_prompt(transcript, focus_topics_str)
        else:
            return self._build_english_prompt(transcript, focus_topics_str)
    
    def _build_english_prompt(self, transcript: str, focus_topics: str) -> str:
        """Build analysis prompt in English"""
        return f"""
        Analyze this YouTube video transcript and provide a comprehensive analysis focused on: {focus_topics}
        
        Please extract and provide the following information in JSON format:
        
        {{
            "executive_summary": "Brief summary of the main content and purpose (2-3 sentences)",
            "key_points": ["List of 3-5 main takeaways or insights"],
            "tools_mentioned": ["List of specific tools, libraries, or technologies mentioned"],
            "technical_concepts": ["List of technical concepts or methodologies discussed"],
            "best_practices": ["List of recommendations or best practices mentioned"],
            "code_examples": ["Brief descriptions of any code examples or implementations shown"],
            "resources": ["List of any URLs, links, or resources mentioned"],
            "important_quotes": ["2-3 notable quotes that capture key insights"],
            "tags": ["5-8 relevant tags categorizing the content"],
            "relevance_score": "Rate relevance to {focus_topics} from 1-10",
            "difficulty_level": "Beginner/Intermediate/Advanced",
            "implementation_time": "Estimated time to implement discussed concepts"
        }}
        
        TRANSCRIPT:
        {transcript}
        
        Provide the response ONLY in valid JSON format.
        """
    
    def _build_spanish_prompt(self, transcript: str, focus_topics: str) -> str:
        """Build analysis prompt in Spanish"""
        return f"""
        Analiza esta transcripción de video de YouTube y proporciona un análisis completo enfocado en: {focus_topics}
        
        Por favor extrae y proporciona la siguiente información en formato JSON:
        
        {{
            "executive_summary": "Resumen breve del contenido principal y propósito (2-3 oraciones)",
            "key_points": ["Lista de 3-5 puntos clave o insights principales"],
            "tools_mentioned": ["Lista de herramientas, librerías o tecnologías específicas mencionadas"],
            "technical_concepts": ["Lista de conceptos técnicos o metodologías discutidas"],
            "best_practices": ["Lista de recomendaciones o mejores prácticas mencionadas"],
            "code_examples": ["Descripciones breves de ejemplos de código o implementaciones mostradas"],
            "resources": ["Lista de URLs, links o recursos mencionados"],
            "important_quotes": ["2-3 citas notables que capturen insights clave"],
            "tags": ["5-8 tags relevantes categorizando el contenido"],
            "relevance_score": "Califica relevancia a {focus_topics} de 1-10",
            "difficulty_level": "Principiante/Intermedio/Avanzado",
            "implementation_time": "Tiempo estimado para implementar los conceptos discutidos"
        }}
        
        TRANSCRIPCIÓN:
        {transcript}
        
        Proporciona la respuesta SOLO en formato JSON válido.
        """