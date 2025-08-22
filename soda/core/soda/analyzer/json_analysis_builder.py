import logging
from collections import Counter
from typing import Dict, List, Optional, Union, Iterator, Tuple

from presidio_analyzer import RecognizerResult
from presidio_structured.analysis_builder import AnalysisBuilder

logger = logging.getLogger(__name__)

class CustomJsonAnalysisBuilder(AnalysisBuilder):
    """Enhanced Analysis Builder for JSON data with Pandas-like score strategies."""

    entity_selection_strategies = {"highest_confidence", "mixed", "most_common"}

    def generate_analysis(
        self,
        data: Dict[str, List[str]],
        language: str = "en",
        score_threshold: Optional[float] = None,
        selection_strategy: str = "most_common",
        mixed_strategy_threshold: float = 0.0,
    ) -> List[Dict[str, Union[str, float]]]:
        # Generate a configuration from the given JSON data with Pandas-like score strategies.
        if selection_strategy not in self.entity_selection_strategies:
            raise ValueError(
                f"Unsupported selection strategy: {selection_strategy}. "
                f"Supported strategies are {self.entity_selection_strategies}."
            )

        logger.debug("Starting JSON BatchAnalyzer analysis with flexible strategies")

        results = []
        for key, values in data.items():
            if isinstance(values, list):
                analyzer_results = self.batch_analyzer.analyze_iterator(
                    texts=values, language=language
                )
                aggregated_result = self._aggregate_results(
                    key, analyzer_results, selection_strategy, mixed_strategy_threshold
                )
                results.append(aggregated_result)
            else:
                logger.warning(f"Unsupported data format for key: {key}. Expected a list.")

        return results

    def _aggregate_results(
        self,
        column_name: str,
        analyzer_results: Iterator[List[RecognizerResult]],
        selection_strategy: str,
        mixed_strategy_threshold: float,
    ) -> Dict[str, Union[str, float]]:
        # Aggregate analyzer results for a specific key (column) using the selected strategy.
        flat_results = self._flatten_results(analyzer_results)

        if not flat_results:
            return {}

        # Use the selected strategy
        if selection_strategy == "most_common":
            selected_result = self._select_most_common_entity(flat_results)
        elif selection_strategy == "highest_confidence":
            selected_result = self._select_highest_confidence_entity(flat_results)
        elif selection_strategy == "mixed":
            selected_result = self._select_mixed_strategy_entity(flat_results, mixed_strategy_threshold)
        else:
            raise ValueError(f"Unsupported selection strategy: {selection_strategy}")

        return {"column_name": column_name, "type": selected_result.entity_type, "score": selected_result.score}

    def _select_most_common_entity(self, flat_results: List[Tuple[int, RecognizerResult]]) -> RecognizerResult:
        # Select the most common entity type based on frequency.
        type_counter = Counter(res.entity_type for _, res in flat_results)
        most_common_type, most_common_count = type_counter.most_common(1)[0]
        score = most_common_count / len(flat_results)
        return RecognizerResult(entity_type=most_common_type, start=0, end=1, score=score)

    def _select_highest_confidence_entity(self, flat_results: List[Tuple[int, RecognizerResult]]) -> RecognizerResult:
        # Select the entity type with the highest individual confidence score.
        return max((res for _, res in flat_results), key=lambda res: res.score)

    def _select_mixed_strategy_entity(
        self, flat_results: List[Tuple[int, RecognizerResult]], threshold: float
    ) -> RecognizerResult:
        # Use a mixed strategy to select the entity type.
        highest_confidence_result = self._select_highest_confidence_entity(flat_results)
        if highest_confidence_result.score > threshold:
            return highest_confidence_result
        return self._select_most_common_entity(flat_results)

    @staticmethod
    def _flatten_results(analyzer_results: Iterator[List[RecognizerResult]]) -> List[Tuple[int, RecognizerResult]]:
        # Flatten nested lists of RecognizerResults.
        return [
            (cell_idx, res)
            for cell_idx, cell_results in enumerate(analyzer_results)
            for res in cell_results
        ]
