#!/usr/bin/env python3
"""
Start ChainGuard FastAPI server with error handling
"""
import sys
import traceback

try:
    print("=" * 50)
    print("Starting ChainGuard API Server")
    print("=" * 50)
    
    # Import and verify
    print("\n[1/3] Importing API module...")
    from api import app
    print("✓ API module imported successfully")
    
    print("\n[2/3] Starting uvicorn server...")
    print("Server will be available at: http://localhost:8000")
    print("API docs at: http://localhost:8000/docs")
    print("\nPress Ctrl+C to stop the server\n")
    
    # Start server
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=False,  # Disable reload for stability
        log_level="info"
    )
    
except KeyboardInterrupt:
    print("\n\nServer stopped by user")
    sys.exit(0)
except Exception as e:
    print(f"\n❌ ERROR starting server: {e}")
    print("\nFull traceback:")
    traceback.print_exc()
    sys.exit(1)

