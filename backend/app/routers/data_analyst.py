from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
import json
import asyncio
from typing import List, Dict, Any

from app.db import get_db
from app.models import User, AnalystChatSession, AnalystChatMessage
from app.schemas import (
    AnalystChatSessionResponse,
    AnalystChatSessionCreate,
    AnalystChatMessageResponse,
    AnalystChatRequest,
    QueryExecuteRequest,
    QueryExecuteResponse
)
from app.auth import get_current_user
from app.services.sql_pipeline import sql_pipeline, SQLValidatorService, ReadOnlyQueryExecutor, ChartGeneratorService

router = APIRouter(prefix="/data-analyst", tags=["data-analyst"])

@router.get("/sessions", response_model=List[AnalystChatSessionResponse])
def get_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all chat sessions for the logged-in user.
    """
    return db.query(AnalystChatSession).filter(
        AnalystChatSession.organization_id == current_user.org_id,
        AnalystChatSession.user_id == current_user.id
    ).order_by(AnalystChatSession.created_at.desc()).all()


@router.post("/sessions", response_model=AnalystChatSessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(
    session_in: AnalystChatSessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Start a new analyst chat session.
    """
    new_session = AnalystChatSession(
        organization_id=current_user.org_id,
        user_id=current_user.id,
        title=session_in.title
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    return new_session


@router.get("/sessions/{session_id}/messages", response_model=List[AnalystChatMessageResponse])
def get_messages(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get all messages in a specific chat session.
    """
    # Verify session belongs to user
    session = db.query(AnalystChatSession).filter(
        AnalystChatSession.id == session_id,
        AnalystChatSession.organization_id == current_user.org_id,
        AnalystChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    return db.query(AnalystChatMessage).filter(
        AnalystChatMessage.session_id == session_id
    ).order_by(AnalystChatMessage.created_at.asc()).all()


@router.post("/chat")
async def chat_analyst(
    req: AnalystChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Streams the response back to the client while storing session history in the MySQL database.
    """
    # Verify session ownership
    session = db.query(AnalystChatSession).filter(
        AnalystChatSession.id == req.session_id,
        AnalystChatSession.organization_id == current_user.org_id,
        AnalystChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # 1. Save User Message
    user_msg = AnalystChatMessage(
        session_id=req.session_id,
        role="user",
        content=req.question
    )
    db.add(user_msg)
    db.commit()

    # 2. Execute SQL Pipeline logic
    pipeline_res = sql_pipeline.process_question(db, req.question, current_user.org_id)
    
    # 3. Save Assistant Message
    assistant_msg = AnalystChatMessage(
        session_id=req.session_id,
        role="assistant",
        content=pipeline_res["explanation"],
        generated_sql=pipeline_res["generated_sql"]
    )
    db.add(assistant_msg)
    db.commit()

    async def stream_generator():
        # First send session metadata
        meta = {
            "type": "meta",
            "generated_sql": pipeline_res["generated_sql"],
            "chart_config": pipeline_res["chart_config"],
            "columns": pipeline_res["columns"],
            "rows": pipeline_res["rows"]
        }
        yield json.dumps(meta) + "\n"
        await asyncio.sleep(0.1)

        # Stream explanation
        explanation = pipeline_res["explanation"]
        # Yield explanation words progressively to simulate streaming
        words = explanation.split(" ")
        for i, word in enumerate(words):
            chunk = {"type": "chunk", "content": (word + " " if i < len(words) - 1 else word)}
            yield json.dumps(chunk) + "\n"
            await asyncio.sleep(0.03)

    return StreamingResponse(
        stream_generator(),
        media_type="application/x-ndjson"
    )


@router.post("/execute-query", response_model=QueryExecuteResponse)
def execute_sql_query(
    req: QueryExecuteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Executes a custom user SELECT SQL statement after thorough validation.
    """
    validator = SQLValidatorService()
    executor = ReadOnlyQueryExecutor()
    chart_gen = ChartGeneratorService()
    
    try:
        # Validate SQL syntax / reject injections and enforce LIMIT 1000
        validated_sql = validator.validate(req.sql, db=db, org_id=current_user.org_id)
        
        # Execute query safely
        columns, rows = executor.execute(db, validated_sql, current_user.org_id)
        
        # Determine chart recommendations
        chart_recommendation = chart_gen.generate_chart_config(columns, rows)
        
        return {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "chart_recommendation": chart_recommendation
        }
    except ValueError as val_err:
        raise HTTPException(status_code=400, detail=str(val_err))
    except Exception as err:
        raise HTTPException(status_code=500, detail=f"Database execution error: {str(err)}")
