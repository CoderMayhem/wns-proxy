from fastapi import FastAPI, Request, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel
import httpx
import os
from typing import Dict, Any, Optional
import json
from urllib.parse import urlencode

app = FastAPI(title="API Proxy", description="A proxy API for forwarding requests to Knowra API")

INTERNAL_API_URL = os.getenv("INTERNAL_API_URL", "https://prod-knowra-etraveli.wns.com/GenAI/get")

class ProxyRequest(BaseModel):
    message: str

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

@app.post("/proxy")
async def proxy_knowra_request(
    request_data: ProxyRequest,
    cookie: Optional[str] = Query(None, description="Cookie to pass as header"),
    csrf_token: Optional[str] = Query(None, description="CSRF token to pass as header")
):
    try:
        async with httpx.AsyncClient() as client:
            headers = {}
            
            if cookie:
                headers["Cookie"] = cookie
            
            if csrf_token:
                headers["X-CSRF-Token"] = csrf_token
            
            params = {
                "staging": "",
                "selected_option": "",
                "gds": "Others",
                "msg": request_data.message,
                "action": "",
                "sub_gds": ""
            }
            
            url = f"{INTERNAL_API_URL}?{urlencode(params)}"
            
            response = await client.get(
                url=url,
                headers=headers,
                timeout=30.0
            )
            
            response_headers = dict(response.headers)
            response_headers.pop("content-encoding", None)
            response_headers.pop("transfer-encoding", None)
            
            return {
                "response": response.text
            }
            
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Gateway timeout")
    except httpx.RequestError as e:
        raise HTTPException(status_code=502, detail=f"Bad gateway: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8847)