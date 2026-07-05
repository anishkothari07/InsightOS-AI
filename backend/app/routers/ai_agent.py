from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

from app.db import get_db
from app.models import User, AnalystChatSession, AnalystChatMessage
from app.auth import get_current_user
from app.services.ai.schema_service import schema_service
from app.services.ai.sql_generator import sql_generator
from app.services.ai.sql_validator import sql_validator
from app.services.ai.query_executor import query_executor
from app.services.ai.chart_selector import chart_selector
from app.services.ai.insight_generator import insight_generator
from app.services.orchestrator import ai_orchestrator

router = APIRouter(prefix="/ai", tags=["ai-agent"])

# Request/Response schemas
class AIQueryRequest(BaseModel):
    question: str
    session_id: Optional[int] = None

class AIQueryResponse(BaseModel):
    question: str
    sql: str
    data: List[Dict[str, Any]]
    chart: Dict[str, Any]
    insights: str
    execution_time: float
    session_id: int

@router.post("/query", response_model=AIQueryResponse)
def execute_ai_query(
    req: AIQueryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    POST /api/ai/query
    Processes user questions dynamically by querying the Gemini API, validating execution,
    running safety filters, selecting visual charts, generating text insights, and tracking history.
    """
    # 1. Resolve Session & Memory Context
    session_id = req.session_id
    history_str = ""

    if session_id is not None:
        # Validate that session belongs to current user
        session = db.query(AnalystChatSession).filter(
            AnalystChatSession.id == session_id,
            AnalystChatSession.organization_id == current_user.org_id,
            AnalystChatSession.user_id == current_user.id
        ).first()
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation session not found."
            )
        
        # Load chat history for memory context
        messages = db.query(AnalystChatMessage).filter(
            AnalystChatMessage.session_id == session_id
        ).order_by(AnalystChatMessage.created_at.asc()).all()
        
        for msg in messages:
            role = "User" if msg.role == "user" else "Assistant"
            history_str += f"{role}: {msg.content}\n"
            if msg.generated_sql:
                history_str += f"Generated SQL: {msg.generated_sql}\n"
    else:
        # Create a new session if none is provided
        title = req.question[:50] + ("..." if len(req.question) > 50 else "")
        session = AnalystChatSession(
            organization_id=current_user.org_id,
            user_id=current_user.id,
            title=title
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        session_id = session.id

    # 2. Get DB Schema
    db_schema = schema_service.get_schema(db)

    # 3. Generate SQL Query
    try:
        sql = sql_generator.generate_sql(req.question, db_schema, history_str)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI Agent failed to formulate a query: {str(e)}"
        )

    # 4. Validate SQL Statement
    try:
        sql_validator.validate(db, sql, current_user.org_id)
    except ValueError as val_err:
        # Return bad request for security warnings or validation issues
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(val_err)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Validator error: {str(e)}"
        )

    # 5. Execute SQL safely
    try:
        exec_res = query_executor.execute(db, sql, current_user.org_id)
    except Exception as e:
        # Return execution failure
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query Execution Error: {str(e)}"
        )

    columns = exec_res["columns"]
    rows = exec_res["rows"]
    execution_time = exec_res["execution_time"]

    # 6. Recommendation Charts
    chart_config = chart_selector.select_chart(columns, rows)

    # 7. Generate text summaries/insights
    try:
        insights = insight_generator.generate_insights(req.question, sql, columns, rows)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Insight synthesis failed: {str(e)}"
        )

    # 8. Record interaction to DB for memory persistence
    user_msg = AnalystChatMessage(
        session_id=session_id,
        role="user",
        content=req.question
    )
    assistant_msg = AnalystChatMessage(
        session_id=session_id,
        role="assistant",
        content=insights,
        generated_sql=sql
    )
    db.add(user_msg)
    db.add(assistant_msg)
    db.commit()

    # Map raw rows lists to standard dictionary list mapping
    data_dict_list = [dict(zip(columns, row)) for row in rows]

    return {
        "question": req.question,
        "sql": sql,
        "data": data_dict_list,
        "chart": chart_config,
        "insights": insights,
        "execution_time": execution_time,
        "session_id": session_id
    }

@router.post("/analyze")
def analyze_full_pipeline(
    req: AIQueryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    POST /api/ai/analyze
    Orchestrates SQL Querying, safe execution, mathematical metrics analysis,
    root cause identification, text insights synthesis, and action recommendations.
    """
    try:
        return ai_orchestrator.run_analysis(req.question, db, current_user, req.session_id)
    except ValueError as val_err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(val_err)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Orchestration failure: {str(e)}"
        )
