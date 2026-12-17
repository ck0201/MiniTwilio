"""MiniTwilio FastAPI backend for programmable voice calls via FreeSWITCH ESL."""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

import db
from esl_client import ESLClient

esl = ESLClient()


async def _handle_esl_event(event: dict[str, str]) -> None:
    event_name = event.get("Event-Name")
    uuid = event.get("Unique-ID")
    if not uuid:
        return

    if event_name == "CHANNEL_CREATE":
        caller = event.get("Caller-Caller-ID-Number", "")
        callee = event.get("Caller-Destination-Number", "")
        db.record_create(uuid, caller, callee)
    elif event_name == "CHANNEL_ANSWER":
        db.record_answer(uuid)
    elif event_name == "CHANNEL_HANGUP":
        cause = event.get("Hangup-Cause", "")
        billsec_raw = event.get("variable_billsec")
        duration = float(billsec_raw) if billsec_raw else None
        db.record_hangup(uuid, cause, duration)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_db()
    task = asyncio.create_task(esl.listen_events(_handle_esl_event))
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(title="MiniTwilio", version="0.1.0", lifespan=lifespan)


class CallRequest(BaseModel):
    from_ext: str = "1001"
    to_ext: str = "1002"


@app.get("/health")
async def health() -> dict[str, str]:
    """Verify FastAPI can reach FreeSWITCH ESL."""
    try:
        output = await esl.send_api("status")
        return {"status": "ok", "freeswitch": output.splitlines()[0] if output else "connected"}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"ESL connection failed: {exc}")


@app.get("/registrations")
async def registrations() -> dict[str, str]:
    """Return currently registered SIP extensions on the internal profile."""
    try:
        output = await esl.send_api("sofia status profile internal reg")
        return {"registrations": output}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.post("/calls")
async def originate_call(req: CallRequest) -> dict[str, str]:
    """Originate a call from `from_ext` and bridge it to `to_ext`."""
    cmd = f"originate user/{req.from_ext} &bridge(user/{req.to_ext})"
    try:
        output = await esl.send_api(cmd)
        return {"command": cmd, "result": output}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/calls")
async def active_calls() -> dict[str, str]:
    """List active calls in FreeSWITCH."""
    try:
        output = await esl.send_api("show calls")
        return {"calls": output}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.get("/cdr")
async def call_records(limit: int = 50) -> dict[str, list[dict]]:
    """Return recent call detail records from SQLite."""
    return {"records": db.list_calls(limit=limit)}


@app.delete("/calls/{uuid}")
async def hangup_call(uuid: str) -> dict[str, str]:
    """Hang up an active call by its FreeSWITCH channel UUID."""
    try:
        output = await esl.send_api(f"uuid_kill {uuid}")
        return {"uuid": uuid, "result": output}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
