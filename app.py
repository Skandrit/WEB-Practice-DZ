import logging
from fastapi import FastAPI, Request
from starlette.responses import RedirectResponse
import requests
import time
from datetime import datetime
import asyncio
import functools


app = FastAPI()
start = time.time()

ani_url = 'https://graphql.anilist.co'


def call_counter(func):
    count = 0
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        nonlocal count
        count += 1
        start_time = time.time()
        result = await func(*args, **kwargs)
        end_time = time.time()
        logger.info(f"{func.__name__} called {count} times. Time: {end_time - start_time:.4f}s")
        return result
    return wrapper

def attention(letter, count):
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            total_time = 0
            result = None
            for i in range(count):
                start_time = time.time()
                result = await func(*args, **kwargs)
                total_time += time.time() - start_time
            avg_time = total_time / count
            logger.info(f"{letter} - Average time: {avg_time:.4f}s")
            await here()
            return result
        return wrapper
    return decorator

def retry(max_retries, delay):
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            last_error = None
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_error = e
                    if attempt < max_retries:
                        await asyncio.sleep(delay)
            raise last_error
        return wrapper
    return decorator

def setup_logging():
    logger = logging.getLogger("fastapi_app")
    logger.setLevel(logging.INFO)

    file_handler = logging.FileHandler("logs.txt", encoding='utf-8')
    file_handler.setLevel(logging.INFO)

    formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)

    logger.addHandler(file_handler)

    return logger

logger = setup_logging()

async def here():
    logger.info("Function 'here' called")
    return "here function executed"

@app.get('/uptime')
@call_counter
async def uptime():
    now = time.time()
    return {"uptime": now - start}

@app.get("/wiki/{name:str}")
@call_counter
@attention("W", 3)
async def wiki(name: str):
    return RedirectResponse(f"https://ru.wikipedia.org/wiki/{name}")

@app.get('/anime/{title}')
@call_counter
@retry(max_retries=3, delay=2)
async def anime(title: str):
    query = '''
    query ($search: String) {
        Media (search: $search, type: ANIME) {
            title {
                english
            }
            meanScore
        }
    }
    '''

    variables = {'search': title}

    response = requests.post(ani_url, json={'query': query, 'variables': variables})

    data = response.json()

    return {
        "english_title": data.get('data', {}).get('Media', {}).get('title', {}).get('english'),
        "mean_score": data.get('data', {}).get('Media', {}).get('meanScore')
    }

@app.post('/create-log')
@call_counter
async def create_log():
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_message = f"Create-log endpoint called at {current_time}"

    logger.info(log_message)
    logger.info("Create-log request details: Method=POST, Endpoint=/create-log")

    return {
        "status": "Log created successfully",
        "message": log_message,
        "log_file": "logs.txt"
    }

@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()

    response = await call_next(request)

    process_time = time.time() - start_time
    log_message = f"{request.method} {request.url.path} - {response.status_code} - {process_time:.2f}s"

    logger.info(log_message)

    return response
@app.get('/test-all')
@call_counter
@retry(max_retries=3, delay=1)
@attention("A", 2)
async def test_all():
    await asyncio.sleep(0.2)
    return {"message": "all decorators test"}