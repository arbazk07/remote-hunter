from __future__ import annotations
import sqlite3
from pathlib import Path
from typing import Iterable
from datetime import datetime, timezone
from ..models import Job, MatchResult

SCHEMA="""CREATE TABLE IF NOT EXISTS jobs(job_key TEXT PRIMARY KEY,payload TEXT NOT NULL,discovered_at TEXT NOT NULL); CREATE TABLE IF NOT EXISTS matches(job_key TEXT PRIMARY KEY,payload TEXT NOT NULL,scored_at TEXT NOT NULL); CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY AUTOINCREMENT,created_at TEXT NOT NULL,event_type TEXT NOT NULL,job_key TEXT,detail TEXT NOT NULL);"""

class Database:
    def __init__(self,path:str):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True); self.conn=sqlite3.connect(self.path); self.conn.executescript(SCHEMA)
    def upsert_jobs(self,jobs:Iterable[Job])->int:
        count=0
        for job in jobs:
            key=f"{job.source}:{job.source_job_id}"
            self.conn.execute("INSERT OR REPLACE INTO jobs(job_key,payload,discovered_at) VALUES(?,?,?)",(key,job.model_dump_json(),job.discovered_at.isoformat())); count+=1
        self.conn.commit(); return count
    def save_matches(self,results:Iterable[MatchResult],now:str|None=None)->None:
        now=now or datetime.now(timezone.utc).isoformat()
        for r in results: self.conn.execute("INSERT OR REPLACE INTO matches(job_key,payload,scored_at) VALUES(?,?,?)",(r.job_key,r.model_dump_json(),now))
        self.conn.commit()
    def event(self,event_type:str,detail:str,job_key:str|None=None)->None:
        self.conn.execute("INSERT INTO events(created_at,event_type,job_key,detail) VALUES(?,?,?,?)",(datetime.now(timezone.utc).isoformat(),event_type,job_key,detail)); self.conn.commit()
