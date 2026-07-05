import pandas as pd
import numpy as np
from typing import Union, List, Dict, Any

class DataNormalizer:
    # Column mapping dictionary
    COLUMN_MAP = {
        # Revenue
        "amount": "revenue",
        "sales": "revenue",
        "revenue_total": "revenue",
        "total_spent": "revenue",
        "total_revenue": "revenue",
        "total_amount": "revenue",
        "revenue": "revenue",
        
        # Profit
        "total_profit": "profit",
        "gross_profit": "profit",
        "profit": "profit",
        
        # Quantity
        "quantity": "quantity",
        "qty": "quantity",
        "units_sold": "quantity",
        "units": "quantity",
        
        # Date
        "date": "date",
        "month": "date",
        "year": "date",
        "quarter": "date",
        "qtr": "date",
        "day": "date",
        
        # Customer
        "customer_id": "customer_id",
        "cust_id": "customer_id",
        "customer": "customer_id",
        
        # Product
        "product_id": "product_id",
        "prod_id": "product_id",
        "product": "product_id",
        
        # Category
        "category": "category",
        "product_category": "category",
        
        # City/Region
        "city": "city",
        "region": "city",
        
        # Orders
        "order_id": "orders",
        "orders": "orders",
        "id": "orders",
        "order_count": "orders"
    }

    def normalize(self, data: Union[List[Dict[str, Any]], Dict[str, Any]]) -> pd.DataFrame:
        """
        Converts raw SQL query results into a standardized, clean Pandas DataFrame.
        Supports both List[Dict] and Dict[columns, rows] formats.
        """
        if not data:
            return pd.DataFrame()
            
        # 1. Convert to DataFrame
        if isinstance(data, dict) and "columns" in data and "rows" in data:
            df = pd.DataFrame(data["rows"], columns=data["columns"])
        elif isinstance(data, list):
            df = pd.DataFrame(data)
        elif isinstance(data, dict):
            # Fallback if it is a single dictionary
            df = pd.DataFrame([data])
        else:
            return pd.DataFrame()

        # 2. Standardize column names
        # Map columns case-insensitively, strip spaces
        new_cols = []
        for col in df.columns:
            col_clean = str(col).strip().lower()
            mapped_col = self.COLUMN_MAP.get(col_clean, col_clean)
            new_cols.append(mapped_col)
        df.columns = new_cols

        # 3. Handle NULL values and coerce data types
        # Identify date column if present and parse it
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"], errors="coerce")
            # Drop rows with invalid dates
            df = df.dropna(subset=["date"])

        # Coerce numeric columns and fill NaNs
        numeric_cols = ["revenue", "profit", "quantity", "orders"]
        for col in numeric_cols:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
                df[col] = df[col].fillna(0.0)

        # Standardize categorical column NaNs
        categorical_cols = ["customer_id", "product_id", "category", "city"]
        for col in categorical_cols:
            if col in df.columns:
                df[col] = df[col].fillna("Unknown").astype(str)

        return df

data_normalizer = DataNormalizer()
