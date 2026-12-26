import uuid, json, asyncio
from fastapi import FastAPI, HTTPException, Header
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from app.db import init_db,connect,now,timeline,add_message,get_messages
from app.tms import TMSClient
from app.agent import process,start_message
from app.config import ENABLE_EVAL_HOOKS,TMS_API_KEY
from fastapi.middleware.cors import CORSMiddleware
app = FastAPI(title="Dellivery NDR Rescue", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app=FastAPI(title="Dellivery NDR Rescue",version="0.1.0")
tms=TMSClient()
@app.on_event("startup")
def startup(): init_db()
class Start(BaseModel): awb:str
class Msg(BaseModel): text:str
class KeyBody(BaseModel): awb:str; tms_api_key:str
async def create_from_event(event):
    awb=event.get("awb"); cid=str(uuid.uuid4())
    customer=event.get("customer",{}); address=event.get("address",{})
    with connect() as c:
        old=c.execute("SELECT id FROM conversations WHERE awb=?",(awb,)).fetchone()
        if old: return old["id"]
        c.execute("INSERT INTO conversations(id,awb,ndr,brand,language,reason,status,customer,address,created,updated) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
        (cid,awb,event.get("ndr_id"),event.get("brand"),customer.get("preferred_language") or event.get("language") or "en",event.get("reason_code"),"active",customer.get("name",""),json.dumps(address),now(),now()))
    timeline(awb,"ndr_ingested",event.get("reason_code","")); greeting=start_message(event); add_message(cid,"agent",greeting); timeline(awb,"conversation_started")
    return cid
@app.post("/api/conversations")
async def start(body:Start):
    data=await tms.get_ndr(body.awb)
    event=data.get("item",data.get("ndr",data.get("data",data)))
    cid=await create_from_event(event)
    return {"conversation_id":cid,"messages":[{"text":x["text"]} for x in get_messages(cid) if x["sender"]=="agent"]}
@app.post("/api/conversations/{cid}/messages")
async def message(cid:str,body:Msg):
    try: replies=await process(cid,body.text,tms)
    except Exception as e: raise HTTPException(502,"TMS/action failed; please retry or take over")
    return {"messages":[{"text":x} for x in replies]}
@app.get("/api/conversations")
def conversations(status:str|None=None,brand:str|None=None):
    q="SELECT * FROM conversations WHERE 1=1"; p=[]
    if status: q+=" AND status=?"; p.append(status)
    if brand: q+=" AND brand=?"; p.append(brand)
    q+=" ORDER BY updated DESC"
    with connect() as c: rows=[dict(x) for x in c.execute(q,p)]
    for x in rows: x["address"]=json.loads(x["address"] or "{}"); x.pop("customer",None)
    return rows
@app.get("/api/conversations/{cid}")
def detail(cid:str):
    with connect() as c: r=c.execute("SELECT * FROM conversations WHERE id=?",(cid,)).fetchone()
    if not r: raise HTTPException(404,"not found")
    x=dict(r); x["messages"]=get_messages(cid)
    with connect() as c: x["timeline"]=[dict(z) for z in c.execute("SELECT * FROM timeline WHERE awb=? ORDER BY id",(r["awb"],))]
    return x
@app.post("/api/conversations/{cid}/takeover")
def takeover(cid:str):
    with connect() as c: c.execute("UPDATE conversations SET takeover=1,status='human_takeover',updated=? WHERE id=?",(now(),cid))
    timeline(cid,"human_takeover","Ops desk assumed conversation"); return {"ok":True}
@app.get("/api/metrics")
def metrics():
    with connect() as c:
        total=c.execute("SELECT COUNT(*) n FROM conversations").fetchone()["n"]
        resolved=c.execute("SELECT COUNT(*) n FROM conversations WHERE outcome IS NOT NULL").fetchone()["n"]
        rescued=c.execute("SELECT COUNT(*) n FROM conversations WHERE outcome IN ('reattempt','address_update','prepaid')").fetchone()["n"]
        optouts=c.execute("SELECT COUNT(*) n FROM conversations WHERE opted_out=1").fetchone()["n"]
    return {"total":total,"contacted":total,"resolved":resolved,"rescued":rescued,"rescued_pct":round(rescued/max(total,1)*100,1),"optouts":optouts,"estimated_cost_per_rescued_inr":None}
@app.post("/api/poll")
async def poll():
    events=await tms.list_ndrs("open"); created=[]
    for e in events: created.append(await create_from_event(e))
    return {"ingested":len(created)}
@app.post("/api/eval/conversations")
async def eval_start(body:KeyBody):
    if not ENABLE_EVAL_HOOKS: raise HTTPException(404,"eval hooks disabled")
    data=await TMSClient(key=body.tms_api_key).get_ndr(body.awb)
    event=data.get("item",data.get("ndr",data.get("data",data)))
    cid=await create_from_event(event)
    return {"conversation_id":cid,"messages":[{"text":x["text"]} for x in get_messages(cid) if x["sender"]=="agent"]}
@app.post("/api/eval/conversations/{cid}/messages")
async def eval_message(cid:str,body:Msg):
    if not ENABLE_EVAL_HOOKS: raise HTTPException(404,"eval hooks disabled")
    return await message(cid,body)
@app.get("/",response_class=HTMLResponse)
def home(): return open("app/static/index.html",encoding="utf8").read()
