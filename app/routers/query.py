from fastapi import APIRouter, HTTPException
from app.models.schemas import QueryRequest, TableResponse, ErrorResponse
from app.session_store import get_session, add_to_history, build_history_context
# from app.db.database import execute_safe_query
from app.tools.agent import _model,SCHEMA
from app.tools.query_agent import SQLPipeline
router = APIRouter()

pipeline = SQLPipeline(_model, SCHEMA)


@router.post("/",)
async def query(body: QueryRequest):
    """
    Process a natural language question using the agent.
    Returns structured JSON ready for tabular display.
    """
    # 1. Validate session token
    # session = get_session(body.token)
    # if not session:
    #     raise HTTPException(
    #         status_code=401,
    #         detail="Invalid or expired session token. Start a new session via /session/start."
    #     )

    # user_id = session["user_id"]
    # history_context = build_history_context(session["history"])

    # print(await pipeline.sql_agent.run("select "))

    result = await pipeline.run(
        question=body.question,
        user_id="1234",
        history=""
    )

    print(result)
    return result
    # # 2. Run PydanticAI agent → get validated SQL + explanation
    # try:
    #     agent_output = await run_agent(
    #         question=body.question,
    #         user_id=user_id,
    #         history_context=history_context,
    #     )
    # except Exception as e:
    #     raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")

    # # 3. Execute validated SQL against DB
    # try:
    #     columns, rows = execute_safe_query(agent_output.sql)
    # except ValueError as e:
    #     raise HTTPException(status_code=400, detail=f"SQL safety check failed: {str(e)}")
    # except Exception as e:
    #     raise HTTPException(status_code=500, detail=f"DB error: {str(e)}")

    # # 4. Store turn in session memory
    # add_to_history(
    #     token=body.token,
    #     question=body.question,
    #     sql=agent_output.sql,
    #     explanation=agent_output.explanation,
    # )

    # # 5. Return structured table response
    # return TableResponse(
    #     question=body.question,
    #     sql=agent_output.sql,
    #     columns=columns,
    #     rows=rows,
    #     row_count=len(rows),
    #     note=agent_output.explanation,
    # )
