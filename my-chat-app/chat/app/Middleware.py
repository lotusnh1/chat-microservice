from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import httpx

AUTH_SERVER = 'http://account:8001/auth/api/jwt/verify/'


class JWTMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.scope["type"] != "http":
            return await call_next(request)

            auth_header = request.headers.get("Authorization")
            if not auth_header or not auth_header.startswith("Bearer "):
                raise HTTPException(status_code=401, detail="Authorization header missing or invalid")

            jwt_token = auth_header.split("Bearer ")[1]

            async with httpx.AsyncClient() as client:
                try:
                    response = await client.post(AUTH_SERVER, json={"token": jwt_token})
                    if response.status_code != 200:
                        raise HTTPException(status_code=401, detail="JWT is not valid")
                except httpx.RequestError as e:
                    raise HTTPException(status_code=500, detail="Auth server unreachable")

        return await call_next(request)


        # elif request.url.path.startswith("/ws"):
        #     token = request.query_params.get("token")
        #     if not token:
        #         return JSONResponse(status_code=403, content={"detail": "Authorization token missing"})

        #     async with httpx.AsyncClient() as client:
        #         try:
        #             auth_response = await client.post(
        #                 AUTH_SERVER,
        #                 json={"token": token}
        #             )
        #             if auth_response.status_code != 200:
        #                 return JSONResponse(status_code=403, content={"detail": "Invalid token"})
        #             request.state.user = auth_response.json()["user"]
        #         except httpx.RequestError:
        #             return JSONResponse(status_code=500, content={"detail": "Auth service unavailable"})

        # return await call_next(request)


