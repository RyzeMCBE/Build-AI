"""Small, transactionally saved project histories on the server."""
import json
import os
from pathlib import Path
import secrets
import sqlite3
import time
import zlib
from contextlib import contextmanager


@contextmanager
def database():
    folder=Path(os.getenv("BUILD_STUDIO_DATA",os.getenv("STATE_DIRECTORY",str(Path.home()/".build-studio"))))
    folder.mkdir(exist_ok=True,parents=True)
    db=sqlite3.connect(folder/"projects.sqlite3",timeout=10)
    db.row_factory=sqlite3.Row
    try:
        with db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("CREATE TABLE IF NOT EXISTS project(id TEXT PRIMARY KEY,name TEXT NOT NULL,pos INTEGER NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS revision(project TEXT REFERENCES project ON DELETE CASCADE,seq INTEGER,data BLOB NOT NULL,PRIMARY KEY(project,seq))")
            db.execute("""CREATE TABLE IF NOT EXISTS job(id TEXT PRIMARY KEY, request TEXT NOT NULL,
                       provider TEXT NOT NULL, state TEXT NOT NULL, resumed INTEGER NOT NULL DEFAULT 0,
                       project TEXT, seq INTEGER, created INTEGER NOT NULL)""")
            db.execute("BEGIN IMMEDIATE")
            yield db
    finally:
        db.close()


def lookup(db,key):
    row=db.execute("SELECT * FROM project WHERE id=?",(key,)).fetchone()
    if not row: raise KeyError("Proyecto no disponible")
    return row


def create(db,name):
    if db.execute("SELECT count(*) FROM project").fetchone()[0]>=64:
        raise ValueError("Hay 64 proyectos. Elimina uno para continuar.")
    key=secrets.token_hex(12)
    db.execute("INSERT INTO project VALUES(?,?,0)",(key,name))
    return key


def save(data,key=None,expected=None,job_id=None):
    packed=zlib.compress(json.dumps(data,separators=(",",":")).encode(),1)
    with database() as db:
        if key is None:
            key=create(db,data.get("plan",{}).get("title","Diseño rápido"))
        row=lookup(db,key)
        if expected is not None and expected!=row["pos"]:
            raise ValueError("El proyecto cambió durante la generación")
        seq=row["pos"]+1
        db.execute("DELETE FROM revision WHERE project=? AND (seq>=? OR seq<=?)",(key,seq,seq-20))
        db.execute("INSERT INTO revision VALUES(?,?,?)",(key,seq,packed))
        db.execute("UPDATE project SET pos=? WHERE id=?",(seq,key))
        if job_id is not None:
            db.execute("UPDATE job SET state='ready',project=?,seq=? WHERE id=?",(key,seq,job_id))
    return dict(data,project_id=key,sequence=seq)


def catalog():
    with database() as db:
        return [dict(r) for r in db.execute("SELECT * FROM project ORDER BY rowid DESC")]


def current(key,action="open",name=None):
    with database() as db:
        row=lookup(db,key)
        seq=row["pos"]
        if action=="delete":
            db.execute("DELETE FROM project WHERE id=?",(key,))
            return {}
        if action=="rename":
            db.execute("UPDATE project SET name=? WHERE id=?",(name,key))
        if action in ("undo","redo"):
            seq+=1 if action=="redo" else -1
        if action=="duplicate":
            dest=create(db,row["name"]+" · copia")
            db.execute("INSERT INTO revision SELECT ?,seq,data FROM revision WHERE project=?",(dest,key))
            key=dest
        if action=="history":
            return {"revisions":[r[0] for r in db.execute("SELECT seq FROM revision WHERE project=? ORDER BY seq DESC",(key,))]}
        if action=="restore": seq=int(name)
        record=db.execute("SELECT data FROM revision WHERE project=? AND seq=?",(key,seq)).fetchone()
        if not record: raise ValueError("Revisión no disponible")
        db.execute("UPDATE project SET pos=? WHERE id=?",(seq,key))
        return dict(json.loads(zlib.decompress(record[0])),project_id=key,sequence=seq)

def queue_job(key,payload,provider):
    with database() as db:
        db.execute("DELETE FROM job WHERE state!='working' AND created<?",(int(time.time())-86400,))
        db.execute("INSERT INTO job(id,request,provider,state,created) VALUES(?,?,?,'working',?)",
                   (key,payload,provider,int(time.time())))


def finish_job(key,state):
    with database() as db: db.execute("UPDATE job SET state=? WHERE id=? AND state='working'",(state,key))


def interrupted_jobs():
    with database() as db:
        db.execute("UPDATE job SET state='error' WHERE state='working' AND (resumed>0 OR created<?)",
                   (int(time.time())-900,))
        rows=db.execute("SELECT * FROM job WHERE state='working' ORDER BY created DESC").fetchall()
        db.execute("UPDATE job SET resumed=1 WHERE state='working'")
        return [dict(row) for row in rows]


def job_status(key):
    with database() as db:
        row=db.execute("SELECT state,project,seq FROM job WHERE id=?",(key,)).fetchone()
        if not row: raise KeyError(key)
        if row["state"]=="ready":
            record=db.execute("SELECT data FROM revision WHERE project=? AND seq=?",(row["project"],row["seq"])).fetchone()
            if record:
                return {"state":"ready","result":dict(json.loads(zlib.decompress(record[0])),
                                                       project_id=row["project"],sequence=row["seq"])}
        if row["state"]=="cancelled": return {"state":"cancelled"}
        return {"state":"error","error":"La generación se interrumpió o la revisión ya no está disponible."}
