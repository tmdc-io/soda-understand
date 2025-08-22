from abc import abstractmethod
from typing import List, Dict, Optional
import logging

import pandas as pd
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class LabelScore(BaseModel):
    """Score and label information for analysis results."""
    score: float
    columns: List[str] = Field(default_factory=list)


class TableAnalyzer:
    """
    Abstract interface for table analyzers.
    """
    name: str

    @abstractmethod
    def analyze(self, table: str, columns: List[str], dataframes: List[pd.DataFrame]) -> Dict[str, LabelScore]:
        pass


class TableAnalyzerRegistry:
    """
    Registry for a single plugin instance.
    You can register exactly one plugin, and then retrieve it.
    """
    _instance: Optional['TableAnalyzer'] = None

    @classmethod
    def add_table_analyser(cls, plugin: 'TableAnalyzer') -> None:
        """
        Register the one and only plugin instance.
        Replaces existing plugin if one is already registered.
        """
        if cls._instance is not None:
            logger.info("Replacing existing TableAnalyser plugin with new one")
        cls._instance = plugin
        logger.info(f"TableAnalyser plugin registered: {type(plugin).__name__}")

    @classmethod
    def get_table_analyser(cls) -> Optional['TableAnalyzer']:
        """
        Retrieve the registered plugin instance.
        Returns None if no plugin has been registered.
        """
        if cls._instance is None:
            logger.info("No TableAnalyser plugin has been registered - analysis will be skipped")
            return None
        return cls._instance

    @classmethod
    def has_analyzer(cls) -> bool:
        """Check if a table analyzer has been registered."""
        return cls._instance is not None

    @classmethod
    def analyze_table_safe(cls, table: str, columns: List[str], dataframes: List[pd.DataFrame]) -> Dict[str, LabelScore]:
        """
        Safely analyze a table, returning empty dict if no analyzer is registered.
        """
        analyzer = cls.get_table_analyser()
        if analyzer:
            try:
                return analyzer.analyze(table, columns, dataframes)
            except Exception as e:
                logger.warning(f"Table analysis failed: {e}")
                return {}
        else:
            logger.debug("No table analyzer registered, skipping table analysis")
            return {}
