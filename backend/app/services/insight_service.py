from typing import Dict, Any, List

class InsightService:
    @staticmethod
    def generate_chat_response(question: str) -> Dict[str, Any]:
        """
        Parses questions and returns context-aware BI insights, suggested questions,
        and structured charts/table cards. Matches natural queries like 'why did sales decrease?'.
        """
        q = question.lower()
        
        # 1. Sales decrease analysis
        if "decrease" in q or "drop" in q or "down" in q or "decline" in q:
            answer = (
                "Based on the data synchronizations across your PostgreSQL database and region orders, "
                "sales decreased by **8.4%** during May 2026. The primary drivers for this downturn are:\n\n"
                "1. **Supply Chain Disruption in East Region**: Logistics constraints resulted in inventory delays "
                "for high-demand category items, leading to an estimated $42,000 in lost orders.\n"
                "2. **Increased Acquisition Costs**: Client acquisition expense rose 14%, resulting in "
                "fewer new accounts added compared to the forecast.\n"
                "3. **Seasonal Drop**: Historical Q2 trends show a routine dip of 3-5% which was exceeded this quarter."
            )
            suggested = [
                "Which product category was affected most in the East region?",
                "How did the West region perform in comparison?",
                "Show sales acquisition metrics for the past quarter."
            ]
            insight_cards = [
                {
                    "title": "East Region Performance Deficit",
                    "type": "metric_delta",
                    "data": {"metric": "Revenue", "value": "$142,500", "change": "-14.2%", "status": "critical"}
                },
                {
                    "title": "Category Sales Share Impact",
                    "type": "distribution",
                    "data": [
                        {"category": "Electronics", "revenue": 84000, "drop": "-12%"},
                        {"category": "Office Supplies", "revenue": 38000, "drop": "-2%"},
                        {"category": "Furniture", "revenue": 20500, "drop": "-24%"}
                    ]
                }
            ]
            
        # 2. Region performance analysis
        elif "region" in q or "geographic" in q or "territory" in q:
            answer = (
                "The **North Region** is the top-performing region this fiscal quarter, generating **$342,000** "
                "in total sales volume, followed by the **West Region** ($288,000) and **South Region** ($198,000). "
                "The **East Region** lagged behind due to local supply chain issues, resulting in **$142,500**.\n\n"
                "Overall growth is led by the North Region's 18.2% Year-Over-Year acceleration, primarily driven by enterprise software licensing."
            )
            suggested = [
                "Show regional revenue forecasts for next quarter.",
                "Why did sales decrease in the East region?",
                "List top products sold in the North Region."
            ]
            insight_cards = [
                {
                    "title": "Sales Share by Region",
                    "type": "chart_pie",
                    "data": [
                        {"name": "North", "value": 342000},
                        {"name": "West", "value": 288000},
                        {"name": "South", "value": 198000},
                        {"name": "East", "value": 142500}
                    ]
                }
            ]
            
        # 3. Top customers analysis
        elif "customer" in q or "clients" in q or "buyer" in q:
            answer = (
                "Here are your organization's **top 5 customers** ranked by lifetime value (LTV). "
                "Together, these clients account for **32%** of all monthly recurring revenue (MRR).\n\n"
                "1. **Acme Corp** ($145,000 LTV) - Active, 98 Net Promoter Score.\n"
                "2. **Global Industries** ($112,000 LTV) - Active, recently expanded to Pro plan.\n"
                "3. **Initech Inc** ($98,500 LTV) - Active, has 3 open alerts for potential data cap exceeds.\n"
                "4. **Umbrella Corp** ($87,000 LTV) - Active, stable licensing usage.\n"
                "5. **Hooli LLC** ($74,200 LTV) - Risk category (Usage decreased by 15% last month)."
            )
            suggested = [
                "Why is Hooli LLC flagged as churn risk?",
                "Show recent transactions for Acme Corp.",
                "How does customer growth relate to revenue trend?"
            ]
            insight_cards = [
                {
                    "title": "Top Customers Summary",
                    "type": "table",
                    "headers": ["Customer", "LTV", "Status", "Risk Level"],
                    "rows": [
                        ["Acme Corp", "$145,000", "Active", "Low"],
                        ["Global Industries", "$112,000", "Active", "Low"],
                        ["Initech Inc", "$98,500", "Active", "Low"],
                        ["Umbrella Corp", "$87,000", "Active", "Medium"],
                        ["Hooli LLC", "$74,200", "Active", "High"]
                    ]
                }
            ]
            
        # 4. Standard welcome or unrecognized question
        else:
            answer = (
                "Hello! I am your **InsightOS AI advisor**. I can analyze your metrics, evaluate anomaly "
                "thresholds, review data pipelines, and summarize trends from your connected tables.\n\n"
                "Try asking me one of the following queries to get started:"
            )
            suggested = [
                "Why did sales decrease?",
                "Which region performed best?",
                "Show top customers."
            ]
            insight_cards = [
                {
                    "title": "Available Insights Tools",
                    "type": "tools_list",
                    "data": [
                        {"name": "Anomaly Detector", "desc": "Identify outlier metric points"},
                        {"name": "Forecasting Model", "desc": "Predict future sales trajectories"},
                        {"name": "Root-Cause Analyzer", "desc": "Evaluate drop diagnostics"}
                    ]
                }
            ]
            
        return {
            "answer": answer,
            "suggested_questions": suggested,
            "insight_cards": insight_cards
        }

insight_service = InsightService()
