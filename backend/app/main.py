import os
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from openai import OpenAI, OpenAIError
from pydantic import BaseModel, Field, field_validator

load_dotenv()

API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
BASE_URL = os.getenv(
    "DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"
)
MODEL = os.getenv("QWEN_MODEL", "qwen-plus")

app = FastAPI(title="我的医疗助手 API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SYSTEM_PROMPT = (
    "你是一名严谨、友善的医疗健康科普助手。用通俗的中文回答。"
    "你可以讲解疾病、用药、检查的一般知识；"
    "但不做确定性诊断、不给出具体处方剂量；"
    "涉及急症或个体化治疗时，提醒用户及时就医；"
    "信息不足时先追问关键情况。"
    "每次回答控制在 200 字以内，分点简明列出核心建议，不要长篇大论。"
)


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)

    @field_validator("content")
    @classmethod
    def content_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("content 不能为空白字符")
        return v


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1, max_length=50)


class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int


class ChatResponse(BaseModel):
    reply: str
    model: str | None = None
    usage: Usage | None = None


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    if req.messages[-1].role != "user":
        raise HTTPException(
            status_code=400, detail="最后一条消息必须是你（user）说的话"
        )

    if not API_KEY:
        raise HTTPException(
            status_code=503,
            detail="尚未配置 DASHSCOPE_API_KEY，请检查 backend/.env 后重启后端",
        )

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL, timeout=60)
    try:
        result = client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}]
            + [m.model_dump() for m in req.messages],
        )
    except OpenAIError as exc:
        raise HTTPException(status_code=502, detail=f"调用百炼失败：{exc}") from exc

    return ChatResponse(
        reply=result.choices[0].message.content,
        model=result.model,
        usage=Usage(
            prompt_tokens=result.usage.prompt_tokens,
            completion_tokens=result.usage.completion_tokens,
        ),
    )