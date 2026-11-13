import time
import logging
from typing import Dict, Any, Optional

from app.models import AnalystChatSession, AnalystChatMessage
from app.services.ai.schema_service import schema_service
from app.services.ai.sql_generator import sql_generator
from app.services.ai.sql_validator import sql_validator
from app.services.ai.query_executor import query_executor
from app.services.ai.chart_selector import chart_selector
from app.services.analytics import analytics_engine
from app.services.root_cause import root_cause_engine
from app.services.insights import insight_generator as new_insight_generator
from app.services.business_advisor import advisor_engine

logger = logging.getLogger(__name__)

class AIOrchestrator:
    def run_analysis(self, question: str, db, current_user, session_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Orchestrates full diagnostic pipeline:
        SQL Generation -> Validation -> Query Execution -> Analytics -> Root Cause -> Insights -> Business Advisor.
        Calculates execution time for each individual pipeline component.
        """
        timings = {}
        total_start = time.perf_counter()

        # 1. Resolve Session & Memory Context
        history_str = ""
        if session_id is not None:
            session = db.query(AnalystChatSession).filter(
                AnalystChatSession.id == session_id,
                AnalystChatSession.organization_id == current_user.org_id,
                AnalystChatSession.user_id == current_user.id
            ).first()
            if session:
                messages = db.query(AnalystChatMessage).filter(
                    AnalystChatMessage.session_id == session_id
                ).order_by(AnalystChatMessage.created_at.asc()).all()
                for msg in messages:
                    role = "User" if msg.role == "user" else "Assistant"
                    history_str += f"{role}: {msg.content}\n"
                    if msg.generated_sql:
                        history_str += f"Generated SQL: {msg.generated_sql}\n"
        else:
            # Create session dynamically
            title = question[:50] + ("..." if len(question) > 50 else "")
            session = AnalystChatSession(
                organization_id=current_user.org_id,
                user_id=current_user.id,
                title=title
            )
            db.add(session)
            db.commit()
            db.refresh(session)
            session_id = session.id

        # 2. SQL Generation Stage
        sql_start = time.perf_counter()
        db_schema = schema_service.get_schema(db)
        sql = sql_generator.generate_sql(question, db_schema, history_str)
        timings["sql_generation"] = round(time.perf_counter() - sql_start, 4)

        # 3. Validation & Query Execution Stage (with 1-retry self-healing on syntax/execution errors)
        exec_start = time.perf_counter()
        exec_res, sql, _healed = query_executor.execute_with_retry(
            db=db,
            sql=sql,
            org_id=current_user.org_id,
            question=question,
            schema=db_schema,
            history=history_str,
            max_retries=1,
        )
        columns = exec_res["columns"]
        rows = exec_res["rows"]
        timings["query_execution"] = round(time.perf_counter() - exec_start, 4)

        # 4. Chart Recommendation Selection (Quick heuristics)
        chart_config = chart_selector.select_chart(columns, rows)

        # Map raw rows lists to standard dictionary list mapping
        query_results = [dict(zip(columns, row)) for row in rows]

        # 5. Analytics Stage
        analytics_start = time.perf_counter()
        analytics_out = analytics_engine.analyze_data(query_results)
        timings["analytics"] = round(time.perf_counter() - analytics_start, 4)

        # 6. Root Cause Stage
        rc_start = time.perf_counter()
        rc_out = root_cause_engine.analyze_root_cause(analytics_out)
        timings["root_cause"] = round(time.perf_counter() - rc_start, 4)

        # 7. Insights Stage
        insights_start = time.perf_counter()
        insight_out = new_insight_generator.generate_insights(analytics_out, rc_out)
        timings["insights"] = round(time.perf_counter() - insights_start, 4)

        # 8. Business Advisor Stage
        advisor_start = time.perf_counter()
        advisor_out = advisor_engine.generate_recommendations(analytics_out, rc_out)
        timings["business_advisor"] = round(time.perf_counter() - advisor_start, 4)

        # 9. Record conversation messages to memory
        user_msg = AnalystChatMessage(
            session_id=session_id,
            role="user",
            content=question
        )
        assistant_msg = AnalystChatMessage(
            session_id=session_id,
            role="assistant",
            content=insight_out.get("summary", ""),
            generated_sql=sql
        )
        db.add(user_msg)
        db.add(assistant_msg)
        db.commit()

        timings["total"] = round(time.perf_counter() - total_start, 4)

        return {
            "question": question,
            "generated_sql": sql,
            "execution_time": timings["query_execution"],
            "chart": chart_config,
            "query_results": {
                "columns": columns,
                "rows": rows
            },
            "analytics": analytics_out,
            "root_cause": rc_out,
            "insights": insight_out,
            "recommendations": advisor_out,
            "timings": timings,
            "session_id": session_id
        }

ai_orchestrator = AIOrchestrator()
