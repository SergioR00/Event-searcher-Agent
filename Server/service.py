import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from agente import agent

app = FastAPI(title="Tech & Science Event Scout")


class PromptRequest(BaseModel):
    prompt: str


class PromptResponse(BaseModel):
    response: str


@app.post("/chat", response_model=PromptResponse)
def chat_endpoint(request: PromptRequest):
    try:
        result = agent(request.prompt)
        return PromptResponse(response=str(result))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run("service:app", host="0.0.0.0", port=8000, reload=True)