import logging
from typing import Optional
from presidio_analyzer import AnalyzerEngine

logger = logging.getLogger(__name__)

# Disable verbose presidio analyzer logs - more aggressive approach
logging.getLogger('presidio_analyzer').setLevel(logging.ERROR)
logging.getLogger('presidio_analyzer.analyzer_engine').setLevel(logging.ERROR)
logging.getLogger('presidio_analyzer.nlp_engine').setLevel(logging.ERROR)
logging.getLogger('presidio_analyzer.recognizer_registry').setLevel(logging.ERROR)

# Also disable at root level for presidio
for name in logging.root.manager.loggerDict:
    if 'presidio' in name:
        logging.getLogger(name).setLevel(logging.ERROR)


class ColumnAnalyzer:
    _analyzer_instance: Optional[AnalyzerEngine] = None
    
    @classmethod
    def get_analyzer(cls) -> AnalyzerEngine:
        """Get the analyzer instance, creating it if necessary."""
        if cls._analyzer_instance is None:
            cls._analyzer_instance = AnalyzerEngine()
        return cls._analyzer_instance

    @classmethod
    def set_analyzer(cls, new_analyzer_instance: AnalyzerEngine):
        """Set a custom analyzer instance."""
        if isinstance(new_analyzer_instance, AnalyzerEngine):
            cls._analyzer_instance = new_analyzer_instance
            logger.info("Custom analyzer instance set successfully")
        else:
            raise TypeError("new_analyzer_instance must be an instance of AnalyzerEngine")

    @classmethod
    def add_recognizer(cls, new_recognizer):
        """Add a custom recognizer to the analyzer."""
        analyzer = cls.get_analyzer()
        if hasattr(analyzer, 'registry'):
            analyzer.registry.add_recognizer(new_recognizer)
            logger.info(f"Added custom recognizer: {type(new_recognizer).__name__}")
        else:
            raise AttributeError("AnalyzerEngine instance has no registry attribute")

    @classmethod
    def analyze_text(cls, text: str, language: str = "en"):
        """Analyze text for PII."""
        analyzer = cls.get_analyzer()
        return analyzer.analyze(text=text, language=language)

    @classmethod
    def has_recognizers(cls) -> bool:
        """Check if any custom recognizers have been added."""
        analyzer = cls.get_analyzer()
        if hasattr(analyzer, 'registry') and hasattr(analyzer.registry, 'recognizers'):
            # Check if there are any custom recognizers beyond the default ones
            return len(analyzer.registry.recognizers) > 0
        return False
