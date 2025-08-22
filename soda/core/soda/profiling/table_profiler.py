from __future__ import annotations

from typing import TYPE_CHECKING

import pandas as pd

from soda.analyzer.table_analyzer import TableAnalyzerRegistry
from soda.execution.query.query import Query
from soda.profiling.profile_columns_result import ProfileTableResult

if TYPE_CHECKING:
    from soda.execution.data_source_scan import DataSourceScan


class TableProfiler:
    def __init__(
        self,
        data_source_scan: DataSourceScan,
        table_name: str,
        column_names: list[str],
    ) -> None:
        self.data_source_scan = data_source_scan
        self.data_source = self.data_source_scan.data_source
        self.logs = data_source_scan.scan._logs
        self.table_name = table_name
        self.column_names = column_names
        self.result_table = ProfileTableResult(table_name=table_name)

    def profile(self) -> ProfileTableResult | None:
        self.logs.debug(f"Profiling table columns {self.column_names} of table {self.table_name}")

        exist = self._set_result_table_text_labels()
        if exist:
            return self.result_table
        else:
            return None


    def _set_result_table_text_labels(self) -> bool:
        # Check if table analyzer is available before proceeding
        if not TableAnalyzerRegistry.has_analyzer():
            self.logs.debug(f"No table analyzer registered, skipping table analysis for {self.table_name}")
            return False

        sample_rows = self._compute_table_column_sample_values()
        if len(sample_rows) > 0:
            try:
                df = pd.DataFrame(sample_rows, columns=self.column_names)
                sample_data = [df[[col]] for col in self.column_names]

                # Use the safe analyze method for graceful error handling
                results = TableAnalyzerRegistry.analyze_table_safe(
                    table=self.table_name,
                    columns=self.column_names,
                    dataframes=sample_data
                )

                if results:
                    self.result_table.set_table_labels(results)
                    self.logs.debug(f"Successfully analyzed table {self.table_name} with {len(results)} labels")
                    return True
                else:
                    self.logs.debug(f"No table labels generated for {self.table_name}")
                    return False

            except Exception as e:
                self.logs.warning(f"Failed to analyze table {self.table_name}: {e}")
                return False
        else:
            self.logs.warning(
                f"Unable to analyze text for {self.table_name}, "
                f"columns: {self.column_names} due to lack of sample values."
            )
            return False

    def _compute_table_column_sample_values(self) -> list[tuple] | None:
        try:
            # SQL query to fetch sample values for table profiling
            columns = ", ".join(self.column_names)

            # Check if data source supports table sample values query
            if hasattr(self.data_source, 'profiling_sql_table_sample_values_query'):
                sample_values_sql = self.data_source.profiling_sql_table_sample_values_query(self.table_name, columns)
            else:
                # Fallback to basic sampling query
                sample_values_sql = f"SELECT {columns} FROM {self.table_name} LIMIT 1000"

            sample_values_query = Query(
                data_source_scan=self.data_source_scan,
                unqualified_query_name=f"profiling-{self.table_name}-table-sample-values",
                sql=sample_values_sql,
            )
            sample_values_query.execute()
            sample_rows = sample_values_query.rows
            return sample_rows if sample_rows else []

        except Exception as e:
            self.logs.warning(f"Failed to get sample data for table {self.table_name}: {e}")
            return []

