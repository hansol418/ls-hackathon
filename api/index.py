"""Vercel Python 함수 진입점. 화면(Next.js)은 /api/py/* 요청을 이 앱으로 보낸다."""

from fastapi import FastAPI

# 경로에 /api/py 접두어를 붙이는 이유: Vercel에서 rewrite된 요청이 원래 경로를 그대로 가지고 들어오고,
# Next.js 자체의 /api 경로와 겹치지 않게 하기 위해서다.
app = FastAPI(docs_url="/api/py/docs", openapi_url="/api/py/openapi.json")


@app.get("/api/py/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
