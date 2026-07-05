import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional

class Metric:
    def __init__(self, name: str, column: str, aggregation: str = "sum"):
        self.name = name
        self.column = column
        self.aggregation = aggregation  # 'sum', 'mean', 'count', 'nunique'

class MetricsEngine:
    def __init__(self):
        self.registry: Dict[str, Metric] = {}
        self._register_defaults()

    def register_metric(self, name: str, column: str, aggregation: str = "sum") -> None:
        """
        Dynamically registers a metric in the engine.
        """
        self.registry[name] = Metric(name, column, aggregation)

    def _register_defaults(self) -> None:
        # Standard default metrics
        self.register_metric("Total Revenue", "revenue", "sum")
        self.register_metric("Total Profit", "profit", "sum")
        self.register_metric("Total Quantity", "quantity", "sum")
        self.register_metric("Total Orders", "orders", "count")
        self.register_metric("Total Customers", "customer_id", "nunique")

    def calculate_metrics(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculates all registered and derived metrics from the normalized DataFrame.
        """
        if df.empty:
            return {}

        results = {}

        # 1. Calculate registered metrics dynamically based on present columns
        for name, metric in self.registry.items():
            if metric.column in df.columns:
                series = df[metric.column]
                if metric.aggregation == "sum":
                    results[name] = float(series.sum())
                elif metric.aggregation == "mean":
                    results[name] = float(series.mean())
                elif metric.aggregation == "count":
                    results[name] = int(series.count())
                elif metric.aggregation == "nunique":
                    results[name] = int(series.nunique())

        # Fill missing key metrics with defaults if not present
        total_revenue = results.get("Total Revenue", 0.0)
        total_profit = results.get("Total Profit", 0.0)
        total_orders = results.get("Total Orders", 0)
        total_quantity = results.get("Total Quantity", 0.0)
        total_customers = results.get("Total Customers", 0)

        if "Total Revenue" not in results and "revenue" in df.columns:
            results["Total Revenue"] = float(df["revenue"].sum())
        if "Total Profit" not in results and "profit" in df.columns:
            results["Total Profit"] = float(df["profit"].sum())

        # 2. Compute composite metrics
        # Profit Margin (%)
        results["Profit Margin"] = (total_profit / total_revenue * 100) if total_revenue > 0 else 0.0

        # Average Order Value (AOV)
        results["Average Order Value"] = (total_revenue / total_orders) if total_orders > 0 else 0.0

        # Average Items Per Order
        results["Average Items Per Order"] = (total_quantity / total_orders) if total_orders > 0 else 0.0

        # Repeat Customer Rate (%)
        if "customer_id" in df.columns:
            customer_counts = df["customer_id"].value_counts()
            repeat_customers = int((customer_counts > 1).sum())
            total_unique_customers = int(len(customer_counts))
            results["Repeat Customer Rate"] = (repeat_customers / total_unique_customers * 100) if total_unique_customers > 0 else 0.0
        else:
            results["Repeat Customer Rate"] = 0.0

        # New Customers
        if "customer_type" in df.columns:
            results["New Customers"] = int((df["customer_type"].str.strip().str.lower() == "new").sum())
        elif "customer_id" in df.columns:
            # Sort by date first if present to find first occurrence chronologically
            temp_df = df.sort_values("date") if "date" in df.columns else df
            results["New Customers"] = int(temp_df["customer_id"].duplicated(keep="first").eq(False).sum())
        else:
            results["New Customers"] = 0

        # 3. Categorical Breakdowns
        # Top Customers
        if "customer_id" in df.columns and "revenue" in df.columns:
            top_cust = df.groupby("customer_id")["revenue"].sum().sort_values(ascending=False).head(10)
            results["Top Customers"] = [{"customer_id": str(k), "revenue": float(v)} for k, v in top_cust.items()]
        else:
            results["Top Customers"] = []

        # Top Products
        if "product_id" in df.columns and "revenue" in df.columns:
            top_prod = df.groupby("product_id")["revenue"].sum().sort_values(ascending=False).head(10)
            results["Top Products"] = [{"product_id": str(k), "revenue": float(v)} for k, v in top_prod.items()]
        else:
            results["Top Products"] = []

        # Top Categories
        if "category" in df.columns and "revenue" in df.columns:
            top_cat = df.groupby("category")["revenue"].sum().sort_values(ascending=False).head(10)
            results["Top Categories"] = [{"category": str(k), "revenue": float(v)} for k, v in top_cat.items()]
        else:
            results["Top Categories"] = []

        # Top Regions/Cities
        if "city" in df.columns and "revenue" in df.columns:
            top_cities = df.groupby("city")["revenue"].sum().sort_values(ascending=False).head(10)
            results["Top Regions"] = [{"city": str(k), "revenue": float(v)} for k, v in top_cities.items()]
        else:
            results["Top Regions"] = []

        # 4. Time Series Trend & Growth
        results["Sales Trend"] = []
        results["Profit Trend"] = []
        results["Customer Growth"] = []
        results["Revenue Growth"] = 0.0
        results["Profit Growth"] = 0.0
        results["Month-over-Month Growth"] = 0.0
        results["Year-over-Year Growth"] = 0.0

        if "date" in df.columns:
            df_sorted = df.sort_values("date")
            monthly_group = df_sorted.groupby(df_sorted["date"].dt.strftime('%Y-%m'))
            
            # Trends
            if "revenue" in df.columns:
                sales_trend = monthly_group["revenue"].sum()
                results["Sales Trend"] = [{"period": str(k), "value": float(v)} for k, v in sales_trend.items()]
                
                # Revenue Growth MoM
                if len(sales_trend) >= 2:
                    prev_r = sales_trend.iloc[-2]
                    curr_r = sales_trend.iloc[-1]
                    growth_val = ((curr_r - prev_r) / prev_r * 100) if prev_r > 0 else 0.0
                    results["Revenue Growth"] = float(growth_val)
                    results["Month-over-Month Growth"] = float(growth_val)
                
                # Revenue YoY Growth (compare latest month with 12 periods back)
                if len(sales_trend) >= 13:
                    prev_y = sales_trend.iloc[-13]
                    curr_r = sales_trend.iloc[-1]
                    yoy_val = ((curr_r - prev_y) / prev_y * 100) if prev_y > 0 else 0.0
                    results["Year-over-Year Growth"] = float(yoy_val)

            if "profit" in df.columns:
                profit_trend = monthly_group["profit"].sum()
                results["Profit Trend"] = [{"period": str(k), "value": float(v)} for k, v in profit_trend.items()]
                
                # Profit Growth MoM
                if len(profit_trend) >= 2:
                    prev_p = profit_trend.iloc[-2]
                    curr_p = profit_trend.iloc[-1]
                    results["Profit Growth"] = float(((curr_p - prev_p) / prev_p * 100) if prev_p > 0 else 0.0)

            if "customer_id" in df.columns:
                cust_trend = monthly_group["customer_id"].nunique()
                results["Customer Growth"] = [{"period": str(k), "value": int(v)} for k, v in cust_trend.items()]

        return results

metrics_engine = MetricsEngine()
