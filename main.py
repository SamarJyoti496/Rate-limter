import os
from fastapi import FastAPI, Request, HTTPException, Depends
from redis import Redis
from rate_limiter import RateLimiter



app = FastAPI()

print(os.getenv("REDIS_HOST"))
REDIS_HOST =  os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = os.getenv("REDIS_PORT", 6379)

redis_conn = Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)


general_limiter = RateLimiter(redis_conn, limit=10, window_sec=60)

def  rate_limit(limiter: RateLimiter):
     def dependency(request: Request):
          user_id = request.client.host

          if not limiter.is_allowed(user_id):
               raise HTTPException(
                    status_code=429,
                    detail="Too many requests",
                    headers = {"Retry-After": str(limiter.window_sec)}
               )

          return True
     return dependency


@app.get("/")
def read_root():
    return {"message": "Welcome! This endpoint is not rate-limited."}

@app.get(
     "/general",
     dependencies=[Depends(rate_limit(general_limiter))],
     summary="A general endpoint with a lenient rate limit (10/min)"
)
def genral_endpoint():
     return {"message": "You have accessed the general endpoint."}