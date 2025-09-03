#!/usr/bin/env python3
"""
RFC API Gateway - Intelligent Router for Agent Zero Functions
Transforms RFC into a powerful API Gateway with multiple interfaces
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import Dict, Any, List, Optional
import asyncio
import aiohttp
import json
import hashlib
import time
import redis.asyncio as redis
from datetime import datetime, timedelta
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("rfc-gateway")

app = FastAPI(
    title="RFC API Gateway",
    description="Intelligent Router for Agent Zero Remote Function Calls",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
class Config:
    RFC_PASSWORD = "agent1234"
    RFC_ENDPOINTS = {
        "main": "http://localhost:55080",
        "ui": "http://localhost:55081",
        "tools": "http://localhost:55082"
    }
    REDIS_URL = "redis://localhost:6379"
    CACHE_TTL = 300  # 5 minutes
    RATE_LIMIT = 100  # requests per minute

config = Config()

# Global connections
redis_client = None
function_registry = {}

class RFCClient:
    """Enhanced RFC Client with caching, retry, and monitoring"""
    
    def __init__(self):
        self.session = None
        self.call_stats = {}
        
    async def init_session(self):
        """Initialize aiohttp session with connection pooling"""
        if not self.session:
            connector = aiohttp.TCPConnector(
                limit=100,
                ttl_dns_cache=300
            )
            self.session = aiohttp.ClientSession(connector=connector)
    
    def _hash_data(self, data: str, password: str) -> str:
        """Create RFC hash for authentication"""
        return hashlib.sha256(f"{data}{password}".encode()).hexdigest()
    
    async def call_rfc(
        self,
        endpoint: str,
        module: str,
        function_name: str,
        args: list = None,
        kwargs: dict = None,
        timeout: int = 30
    ) -> Any:
        """Execute RFC call with retry logic and monitoring"""
        await self.init_session()
        
        # Prepare RFC input
        rfc_input = {
            "module": module,
            "function_name": function_name,
            "args": args or [],
            "kwargs": kwargs or {}
        }
        
        rfc_input_json = json.dumps(rfc_input)
        rfc_call = {
            "rfc_input": rfc_input_json,
            "hash": self._hash_data(rfc_input_json, config.RFC_PASSWORD)
        }
        
        # Track call statistics
        start_time = time.time()
        
        try:
            # Try cache first
            cache_key = f"rfc:{module}:{function_name}:{json.dumps(args)}:{json.dumps(kwargs)}"
            if redis_client:
                cached = await redis_client.get(cache_key)
                if cached:
                    logger.info(f"Cache hit for {module}.{function_name}")
                    return json.loads(cached)
            
            # Make RFC call with retry
            for attempt in range(3):
                try:
                    async with self.session.post(
                        f"{endpoint}/rfc",
                        json=rfc_call,
                        timeout=aiohttp.ClientTimeout(total=timeout)
                    ) as response:
                        if response.status == 200:
                            result = await response.json()
                            
                            # Cache successful results
                            if redis_client:
                                await redis_client.setex(
                                    cache_key,
                                    config.CACHE_TTL,
                                    json.dumps(result)
                                )
                            
                            # Update statistics
                            elapsed = time.time() - start_time
                            self.call_stats[f"{module}.{function_name}"] = {
                                "last_call": datetime.now().isoformat(),
                                "response_time": elapsed,
                                "success": True
                            }
                            
                            return result
                        else:
                            error = await response.text()
                            raise Exception(f"RFC error: {error}")
                            
                except asyncio.TimeoutError:
                    if attempt < 2:
                        await asyncio.sleep(1 * (attempt + 1))
                        continue
                    raise
                    
        except Exception as e:
            # Update error statistics
            self.call_stats[f"{module}.{function_name}"] = {
                "last_call": datetime.now().isoformat(),
                "error": str(e),
                "success": False
            }
            raise HTTPException(status_code=500, detail=str(e))
    
    async def close(self):
        """Close aiohttp session"""
        if self.session:
            await self.session.close()

# Initialize RFC client
rfc_client = RFCClient()

@app.on_event("startup")
async def startup():
    """Initialize gateway services"""
    global redis_client, function_registry
    
    logger.info("Starting RFC API Gateway...")
    
    # Initialize Redis
    try:
        redis_client = await redis.from_url(config.REDIS_URL)
        logger.info("Redis connected")
    except:
        logger.warning("Redis not available, running without cache")
    
    # Initialize RFC client
    await rfc_client.init_session()
    
    # Discover available functions
    await discover_functions()

@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown"""
    await rfc_client.close()
    if redis_client:
        await redis_client.close()

async def discover_functions():
    """Discover available functions from Agent Zero instances"""
    global function_registry
    
    # This would normally query each instance for available functions
    # For now, we'll use a predefined registry
    function_registry = {
        "python.helpers.files": {
            "functions": ["read_file", "write_file", "delete_file", "list_files"],
            "description": "File system operations"
        },
        "python.tools.code_execution_tool": {
            "functions": ["execute_code", "run_shell_command"],
            "description": "Code and command execution"
        },
        "python.agent.agent": {
            "functions": ["message_loop", "process_tools", "save_memory"],
            "description": "Core agent operations"
        },
        "python.helpers.runtime": {
            "functions": ["get_system_info", "get_memory_usage"],
            "description": "System runtime information"
        }
    }
    
    logger.info(f"Discovered {len(function_registry)} modules")

# Authentication dependency
async def verify_api_key(request: Request):
    """Simple API key verification"""
    api_key = request.headers.get("X-API-Key")
    # In production, verify against database
    if api_key != "demo-api-key" and api_key is not None:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return True

# REST API Endpoints

@app.get("/")
async def root():
    """Gateway information"""
    return {
        "name": "RFC API Gateway",
        "version": "1.0.0",
        "endpoints": {
            "rest": "/api/v1",
            "graphql": "/graphql",
            "websocket": "/ws",
            "discovery": "/discovery"
        },
        "status": "operational"
    }

@app.get("/discovery")
async def get_function_registry():
    """Get all available functions"""
    return {
        "modules": function_registry,
        "total_modules": len(function_registry),
        "timestamp": datetime.now().isoformat()
    }

@app.get("/discovery/{module}")
async def get_module_functions(module: str):
    """Get functions for a specific module"""
    if module not in function_registry:
        raise HTTPException(status_code=404, detail=f"Module {module} not found")
    
    return {
        "module": module,
        "info": function_registry[module],
        "timestamp": datetime.now().isoformat()
    }

@app.post("/api/v1/rfc/{module}/{function}")
async def rest_rfc_call(
    module: str,
    function: str,
    request: Request,
    authenticated: bool = Depends(verify_api_key)
):
    """REST API endpoint for RFC calls"""
    try:
        body = await request.json()
        args = body.get("args", [])
        kwargs = body.get("kwargs", {})
        
        # Select best endpoint based on function type
        endpoint = select_endpoint(module, function)
        
        result = await rfc_client.call_rfc(
            endpoint=endpoint,
            module=module,
            function_name=function,
            args=args,
            kwargs=kwargs
        )
        
        return {
            "status": "success",
            "module": module,
            "function": function,
            "result": result,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/batch")
async def batch_rfc_calls(
    request: Request,
    authenticated: bool = Depends(verify_api_key)
):
    """Execute multiple RFC calls in parallel"""
    try:
        body = await request.json()
        calls = body.get("calls", [])
        
        # Execute all calls in parallel
        tasks = []
        for call in calls:
            endpoint = select_endpoint(call["module"], call["function"])
            task = rfc_client.call_rfc(
                endpoint=endpoint,
                module=call["module"],
                function_name=call["function"],
                args=call.get("args", []),
                kwargs=call.get("kwargs", {})
            )
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Format results
        response = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                response.append({
                    "call": calls[i],
                    "status": "error",
                    "error": str(result)
                })
            else:
                response.append({
                    "call": calls[i],
                    "status": "success",
                    "result": result
                })
        
        return {
            "status": "completed",
            "total_calls": len(calls),
            "results": response,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats")
async def get_statistics():
    """Get gateway statistics"""
    return {
        "call_stats": rfc_client.call_stats,
        "uptime": "calculating...",
        "cache_status": "enabled" if redis_client else "disabled",
        "timestamp": datetime.now().isoformat()
    }

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time RFC calls"""
    await websocket.accept()
    
    try:
        while True:
            # Receive message
            data = await websocket.receive_json()
            
            # Handle different message types
            if data["type"] == "rfc":
                result = await rfc_client.call_rfc(
                    endpoint=select_endpoint(data["module"], data["function"]),
                    module=data["module"],
                    function_name=data["function"],
                    args=data.get("args", []),
                    kwargs=data.get("kwargs", {})
                )
                
                await websocket.send_json({
                    "type": "result",
                    "id": data.get("id"),
                    "result": result
                })
                
            elif data["type"] == "subscribe":
                # Subscribe to function events
                await websocket.send_json({
                    "type": "subscribed",
                    "channel": data["channel"]
                })
                
            elif data["type"] == "ping":
                await websocket.send_json({"type": "pong"})
                
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.close()

def select_endpoint(module: str, function: str) -> str:
    """Select best endpoint for a given function"""
    # Route based on function type
    if "ui" in module or "interface" in function:
        return config.RFC_ENDPOINTS.get("ui", config.RFC_ENDPOINTS["main"])
    elif "tool" in module or "execution" in function:
        return config.RFC_ENDPOINTS.get("tools", config.RFC_ENDPOINTS["main"])
    else:
        return config.RFC_ENDPOINTS["main"]

# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "redis": "connected" if redis_client else "disconnected",
        "rfc_endpoints": config.RFC_ENDPOINTS,
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9000, reload=True)