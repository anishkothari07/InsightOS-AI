from typing import List, Dict, Any

class ChartSelector:
    def select_chart(self, columns: List[str], rows: List[List[Any]]) -> Dict[str, Any]:
        """
        Analyzes the columns and rows to select the best matching chart representation:
        KPI, Table, Bar, Line, Pie, or Area.
        """
        row_count = len(rows)
        col_count = len(columns)
        
        if row_count == 0 or col_count == 0:
            return {"type": "Table", "config": {}}

        # Inspect data types based on the first row
        numeric_indices = []
        datetime_indices = []
        string_indices = []
        
        first_row = rows[0]
        for idx, val in enumerate(first_row):
            col_name = columns[idx].lower()
            if isinstance(val, (int, float)):
                # If column name sounds like ID/ZIP, don't categorize as numeric for charting
                if any(kw in col_name for kw in ["id", "zip", "code", "phone"]):
                    string_indices.append(idx)
                else:
                    numeric_indices.append(idx)
            elif any(kw in col_name for kw in ["date", "time", "month", "year", "quarter", "qtr", "day"]):
                datetime_indices.append(idx)
            else:
                string_indices.append(idx)

        # 1. Single metric KPI (e.g. SELECT SUM(amount)...)
        if row_count == 1 and len(numeric_indices) >= 1:
            val_col = columns[numeric_indices[0]]
            return {
                "type": "KPI",
                "config": {
                    "valueKey": val_col,
                    "title": val_col.replace("_", " ").title()
                }
            }

        # 2. Time Series: Line or Area
        if len(datetime_indices) >= 1 and len(numeric_indices) >= 1:
            time_col = columns[datetime_indices[0]]
            val_col = columns[numeric_indices[0]]
            # Choose Area chart if name implies volumes/growth/aggregates
            chart_type = "Area" if any(kw in val_col.lower() for kw in ["total", "cumulative", "volume"]) else "Line"
            return {
                "type": chart_type,
                "config": {
                    "xKey": time_col,
                    "yKey": val_col
                }
            }

        # 3. Categorical broken down by metric: Pie chart (small dataset 2-5 rows)
        if len(string_indices) >= 1 and len(numeric_indices) >= 1 and 2 <= row_count <= 5:
            cat_col = columns[string_indices[0]]
            val_col = columns[numeric_indices[0]]
            return {
                "type": "Pie",
                "config": {
                    "nameKey": cat_col,
                    "valueKey": val_col
                }
            }

        # 4. Categorical broken down by metric: Bar chart
        if len(string_indices) >= 1 and len(numeric_indices) >= 1:
            cat_col = columns[string_indices[0]]
            val_col = columns[numeric_indices[0]]
            return {
                "type": "Bar",
                "config": {
                    "xKey": cat_col,
                    "yKey": val_col
                }
            }

        # 5. Default fallback: Table
        return {
            "type": "Table",
            "config": {
                "columns": columns
            }
        }

chart_selector = ChartSelector()
