from fastapi import FastAPI, Request, BackgroundTasks, UploadFile, File, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from pydantic import BaseModel
from database import DatabaseManager
from config import RETENTION_HOURS, POLLING_INTERVAL
from engine import FeedEngine

app = FastAPI(title="SentinelBrief Dashboard")

BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# Define custom filter for datetime formatting
def format_datetime(value):
    if value is None:
        return ""
    # Value is likely a string from DB or datetime object
    return str(value)

templates.env.filters["datetime"] = format_datetime

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    db_manager = DatabaseManager()
    items = db_manager.get_latest(limit=100) # Fetch more for dashboard
    last_sync = db_manager.get_last_sync()
    
    # Simple count
    with db_manager._get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM feeds")
        count = cursor.fetchone()[0]

    # Format for display (HH:MM)
    last_sync_display = last_sync.strftime("%H:%M") if last_sync.year > 1 else "--:--"

    return templates.TemplateResponse("index.html", {
        "request": request,
        "items": items,
        "last_sync": last_sync.isoformat(),
        "last_sync_display": last_sync_display,
        "count": count,
        "retention": RETENTION_HOURS
    })

@app.post("/api/purge")
async def purge_data():
    db_manager = DatabaseManager()
    db_manager.purge_all()
    return JSONResponse(content={"status": "purged", "message": "Database cleared successfully."})

@app.get("/api/status")
async def get_status():
    db_manager = DatabaseManager()
    with db_manager._get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM feeds")
        count = cursor.fetchone()[0]
    
    return {
        "count": count,
        "last_sync": db_manager.get_last_sync().isoformat(),
        "retention_hours": RETENTION_HOURS
    }

@app.get("/api/keywords")
async def get_keywords():
    db_manager = DatabaseManager()
    keywords = db_manager.get_keywords()
    return [{"id": k[0], "keyword": k[1]} for k in keywords]

class KeywordRequest(BaseModel):
    keyword: str

@app.post("/api/keywords")
async def add_keyword(kw: KeywordRequest):
    db_manager = DatabaseManager()
    db_manager.add_keyword(kw.keyword)
    return JSONResponse(content={"status": "added", "keyword": kw.keyword})

@app.delete("/api/keywords/{keyword_id}")
async def remove_keyword(keyword_id: int):
    db_manager = DatabaseManager()
    db_manager.remove_keyword(keyword_id)
    return JSONResponse(content={"status": "removed", "id": keyword_id})

# --- Interest Keywords APIs ---

@app.get("/api/interest_keywords")
async def get_interest_keywords():
    db_manager = DatabaseManager()
    keywords = db_manager.get_interest_keywords()
    return [{"id": k[0], "keyword": k[1]} for k in keywords]

@app.post("/api/interest_keywords")
async def add_interest_keyword(kw: KeywordRequest):
    db_manager = DatabaseManager()
    db_manager.add_interest_keyword(kw.keyword)
    return JSONResponse(content={"status": "added", "keyword": kw.keyword})

@app.delete("/api/interest_keywords/{k_id}")
async def remove_interest_keyword(k_id: int):
    DatabaseManager().remove_interest_keyword(k_id)
    return JSONResponse(content={"status": "removed"})

# --- RSS Sources API ---

class SourceRequest(BaseModel):
    url: str

@app.get("/api/sources")
async def get_sources():
    sources = DatabaseManager().get_sources() # [(id, url, title)]
    return [{"id": s[0], "url": s[1], "title": s[2]} for s in sources]

@app.post("/api/sources")
async def add_source(req: SourceRequest):
    import sqlite3
    try:
        db = DatabaseManager()
        db.add_source(req.url)
        return JSONResponse(content={"status": "added", "url": req.url})
    except sqlite3.IntegrityError:
        return JSONResponse(
            content={"status": "error", "message": "Duplicate Source"},
            status_code=409
        )
    except Exception as e:
        return JSONResponse(content={"status": "error", "message": str(e)}, status_code=500)

@app.delete("/api/sources/{s_id}")
async def remove_source(s_id: int):
    DatabaseManager().remove_source(s_id)
    return JSONResponse(content={"status": "removed"})

@app.post("/api/sources/import")
async def import_sources(file: UploadFile = File(...)):
    if not file.filename.endswith('.txt'):
        return JSONResponse(content={"error": "Only .txt files allowed"}, status_code=400)
    
    try:
        content = await file.read()
        lines = content.decode('utf-8').splitlines()
        urls = [line.strip() for line in lines if line.strip()]
        
        count = DatabaseManager().bulk_add_rss_sources(urls)
        return JSONResponse(content={"status": "imported", "count": count})
    except Exception as e:
        return JSONResponse(content={"error": str(e)}, status_code=500)

# --- Scan Triggers --- Scan & Config APIs ---

@app.post("/api/scan/{scan_type}")
async def trigger_scan(scan_type: str, background_tasks: BackgroundTasks):
    if scan_type not in ['all', 'critical', 'interest']:
        return JSONResponse(content={"error": "Invalid scan type"}, status_code=400)
    
    db_manager = DatabaseManager()
    engine = FeedEngine(db_manager)
    background_tasks.add_task(engine.poll_feeds, scan_type)
    return JSONResponse(content={"status": "started", "type": scan_type})

class ConfigRequest(BaseModel):
    polling_interval: int
    retention_hours: int
    auto_wipe: bool = False
    dashboard_port: int = 8000

class KeywordRequest(BaseModel):
    keyword: str

class SourceRequest(BaseModel):
    url: str

@app.get("/api/config")
async def get_config():
    db = DatabaseManager()
    return {
        "polling_interval": int(db.get_config('polling_interval', 10)),
        "retention_hours": int(db.get_config('retention_hours', 24)),
        "dashboard_port": int(db.get_config('dashboard_port', 8000)),
        "auto_wipe": db.get_config('auto_wipe_enabled', 'false') == 'true'
    }

@app.post("/api/config")
async def set_config(cfg: ConfigRequest):
    db = DatabaseManager()
    db.set_config('polling_interval', str(cfg.polling_interval))
    db.set_config('retention_hours', str(cfg.retention_hours))
    db.set_config('dashboard_port', str(cfg.dashboard_port))
    db.set_config('auto_wipe_enabled', 'true' if cfg.auto_wipe else 'false')
    return JSONResponse(content={"status": "updated"})
@app.post("/api/keywords/import")
async def import_keywords(category: str = Form(...), file: UploadFile = File(...)):
    """Bulk import keywords from a .txt file."""
    if category not in ['critical', 'interest']:
        return JSONResponse(content={"error": "Invalid category"}, status_code=400)
    
    content = await file.read()
    text = content.decode('utf-8')
    keywords = [line.strip() for line in text.splitlines() if line.strip()]
    
    db_manager = DatabaseManager()
    count = 0
    # Optimize with transaction if possible, but for now simple loop is fine for sqlite
    # Alternatively, add a bulk_add method to db_manager
    # Let's just loop here or add a bulk method. A bulk method is cleaner.
    count = db_manager.bulk_add_keywords(keywords, category)
    
    return JSONResponse(content={"status": "success", "added_count": count})
