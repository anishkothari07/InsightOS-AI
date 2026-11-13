from typing import Dict, Any, Optional


class ExplanationBuilder:
    def build_explanation(
        self,
        matched_rule: Dict[str, Any],
        contributions: Dict[str, Any],
        shap_attributions: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Compiles matched rule details, Price-Volume-Mix (PVM) decomposition,
        and ranked SHAP feature attributions into a structured executive report.
        """
        rule_name = matched_rule.get("rule_name", "Unknown Issue")
        evidence = matched_rule.get("evidence", [])
        evidence_str = "\n".join([f"- {ev}" for ev in evidence])

        # Format mathematical contributions
        contrib_rev = contributions.get("Revenue", {})
        contributors = contrib_rev.get("Contributors", [])
        contrib_str = ""
        for c in contributors:
            contrib_str += (
                f"\n- {c['metric']} changed by {c['percentage_change']}% "
                f"(Relative Contribution: {c['Contribution']}% to Revenue change)"
            )

        # Format Price-Volume-Mix (PVM) variance decomposition
        pvm = contributions.get("pvm_decomposition", {})
        pvm_str = ""
        if pvm:
            pvm_str = (
                "\n\n### Price-Volume-Mix (PVM) Variance Decomposition\n"
                f"- Total Revenue Variance (ΔRevenue): ${pvm.get('delta_revenue', 0.0):,.2f} "
                f"(Basis: {pvm.get('volume_basis', 'Quantity')})\n"
                f"- Price Effect (ΔP × Q1): ${pvm.get('price_effect', 0.0):,.2f} "
                f"({pvm.get('price_share_pct', 0.0)}% share)\n"
                f"- Volume Effect (ΔQ × P1): ${pvm.get('volume_effect', 0.0):,.2f} "
                f"({pvm.get('volume_share_pct', 0.0)}% share)\n"
                f"- Mix / Interaction Effect (ΔP × ΔQ): ${pvm.get('mix_interaction_effect', 0.0):,.2f} "
                f"({pvm.get('mix_share_pct', 0.0)}% share)\n"
                f"- Dominant PVM Driver: {pvm.get('dominant_driver', 'Balanced')}"
            )

        # Format ranked SHAP driver attributions when an anomaly was modeled
        shap_str = ""
        if shap_attributions and shap_attributions.get("ranked_drivers"):
            drivers = shap_attributions["ranked_drivers"][:5]
            lines = [
                f"- `{d['dimension']}={d['slice']}`: |SHAP|={d['mean_abs_shap']:.2f}, "
                f"signed impact={d['mean_shap_impact']:+.2f} ({d['direction']})"
                for d in drivers
            ]
            shap_str = (
                f"\n\n### Statistical Driver Attribution ({shap_attributions.get('model_type', 'Tree')} + SHAP)\n"
                f"Anomaly Period: {shap_attributions.get('anomaly_period', 'N/A')} "
                f"(Pre rows: {shap_attributions.get('pre_window_rows', 0)}, "
                f"Post rows: {shap_attributions.get('post_window_rows', 0)})\n"
                + "\n".join(lines)
            )

        if rule_name == "Demand Reduction":
            summary = "The business experienced a concurrent decline in revenue and order volume during the latest period, reflecting a general drop in customer demand."
            cause = "A contraction in purchase volume. A significant drop in order frequency is the primary factor driving down top-line revenue."
            impact = "Lower sales volumes will impact inventory turnover rates and potentially lead to missed quarterly revenue targets."
            rec = "Perform customer outreach surveys, audit competitive pricing, and analyze seasonal traffic drops across acquisition channels."
        elif rule_name == "Pricing Change":
            summary = "Revenue declined during the latest period despite stable or increasing profit levels, suggesting a shift in product mix or discounting practices."
            cause = "A pricing adjustment, heavy product discounting, or shifts in customer buying habits towards lower-margin items."
            impact = "Lower top-line transaction value, although gross profit levels remain healthy. This strategy may secure volume but reduces overall revenue potential."
            rec = "Audit all discount campaigns running in the period, evaluate price sensitivity of top-tier products, and analyze changes in Average Order Value (AOV)."
        elif rule_name == "Cost Increase":
            summary = "Overall profitability declined during the latest period despite stable or positive top-line revenue growth, indicating a cost-control issue."
            cause = "Escalating operational costs, higher product procurement expenses, or increased marketing acquisition spend."
            impact = "Squeezed profit margins, reducing cash flow efficiency and lower net margins on transactions."
            rec = "Conduct an audit of procurement lists, review vendor contract rates, and review operational/logistics overheads."
        elif rule_name == "Retention Issue":
            summary = "A decline in the active customer base was observed, heavily driven by poor customer return rates."
            cause = "A drop in repeat customer activity. Existing accounts are not returning to purchase at standard rates."
            impact = "Higher customer acquisition costs (CAC) will be required to replace lost accounts, leading to lower customer lifetime value (LTV)."
            rec = "Review post-purchase user experience, launch a targeted re-engagement email campaign, and check user reviews for product quality issues."
        elif rule_name == "Inventory Issue":
            summary = "Order frequency dropped significantly alongside small shopping carts, pointing to stockouts or catalog selection constraints."
            cause = "Product stockouts, catalog distribution bottlenecks, or logistics delays limiting the selection available to customers."
            impact = "Lost sales velocity, negative customer reviews due to unfulfilled orders, and order cancellations."
            rec = "Audit warehouse inventory levels, examine supply chain transit times, and coordinate with manufacturers on delayed shipments."
        elif rule_name == "Marketing Issue":
            summary = "The customer base declined due to a significant bottleneck in new customer acquisition."
            cause = "Ineffective user acquisition campaigns or reduced brand visibility, failing to attract new segments."
            impact = "Stagnant organic growth, higher reliance on the existing customer base, and high risk of long-term contraction."
            rec = "Evaluate marketing channel spend ROI, redesign advertising creatives, and run A/B tests on landing page conversion rates."
        else:
            summary = "An anomalous shift in key performance metrics was observed during the latest period."
            cause = "Undetermined structural metric variation."
            impact = "Possible performance fluctuations affecting overall business efficiency."
            rec = "Perform a deep-dive query on all transactional logs and consult regional account managers."

        report = f"""### Executive Summary
{summary}

### Root Cause
{cause}

### Supporting Evidence
{evidence_str}
{contrib_str}{pvm_str}{shap_str}

### Business Impact
{impact}

### Recommended Investigation
{rec}"""
        return report


explanation_builder = ExplanationBuilder()
