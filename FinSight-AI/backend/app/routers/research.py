from app.services.market_cache import CachedMarketService
import json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.config import get_settings
from app.services.storage import db, current_user
from app.services.yahoo_finance import MarketDataError
from app.services.research import news, retrieve, gemini_answer

router=APIRouter(prefix="/api",tags=["Research"])
service=CachedMarketService()


@router.get("/news/{symbol}")
def headlines(symbol:str,model:str="lexicon"):
    try:
        articles=news(symbol,model)
        return {"symbol":symbol.upper(),"source":"Yahoo Finance","method":"FinBERT headline classification" if model=="finbert" else "Headline keyword heuristic (not FinBERT)","articles":articles,
                "counts":{k:sum(a["sentiment"]==k for a in articles) for k in ("positive","neutral","negative")}}
    except ValueError as exc:
        raise HTTPException(400,str(exc)) from exc
    except MarketDataError as exc:
        raise HTTPException(502,str(exc)) from exc


class Document(BaseModel):
    title:str=Field(min_length=1,max_length=150)
    body:str=Field(min_length=20,max_length=100000)


@router.get("/documents")
def documents(user=Depends(current_user)):
    with db() as conn:
        return [dict(r) for r in conn.execute("SELECT id,title,length(body) AS characters FROM documents WHERE user_id=? ORDER BY id DESC",(user["id"],))]


@router.post("/documents",status_code=201)
def add_doc(body:Document,user=Depends(current_user)):
    with db() as conn:
        if conn.execute("SELECT COUNT(*) FROM documents WHERE user_id=?",(user["id"],)).fetchone()[0]>=10:
            raise HTTPException(400,"Document limit reached (10)")
        ident=conn.execute("INSERT INTO documents(user_id,title,body) VALUES(?,?,?)",(user["id"],body.title,body.body)).lastrowid
    return {"id":ident}


@router.delete("/documents/{ident}")
def delete_doc(ident:int,user=Depends(current_user)):
    with db() as conn:
        if not conn.execute("DELETE FROM documents WHERE id=? AND user_id=?",(ident,user["id"])).rowcount:
            raise HTTPException(404,"Document not found")
    return {"ok":True}


class Question(BaseModel):
    question:str=Field(min_length=3,max_length=2000)
    symbol:str|None=Field(default=None,max_length=30)
    use_gemini:bool=False


@router.get("/assistant/status")
def assistant_status():
    return {"gemini_configured":bool(get_settings().gemini_api_key),"retrieval":"TF-IDF document retrieval"}


@router.post("/assistant")
def assistant(body:Question,user=Depends(current_user)):
    with db() as conn:
        docs=[dict(r) for r in conn.execute("SELECT id,title,body FROM documents WHERE user_id=?",(user["id"],))]
    snippets=retrieve(body.question,docs)
    sources=[{"label":f"Document {i+1}: {d['title']} (chunk {d['chunk']})","text":d["text"]} for i,d in enumerate(snippets)]
    if body.symbol:
        try:
            q=service.get_stock_quote(body.symbol)
            sources.append({"label":"Yahoo Finance quote","text":json.dumps(q.model_dump(),ensure_ascii=False)})
        except (ValueError,MarketDataError) as exc:
            sources.append({"label":"Quote unavailable","text":str(exc)})
    context="\n\n".join(s["label"]+": "+s["text"] for s in sources)
    mode="local retrieval"
    if body.use_gemini:
        try:
            answer=gemini_answer(body.question,context)
        except (ValueError,MarketDataError) as exc:
            raise HTTPException(502,str(exc)) from exc
        if not answer:
            raise HTTPException(400,"Gemini is not configured; use local retrieval or set GEMINI_API_KEY")
        mode="Gemini"
    else:
        answer="Retrieved evidence (not an LLM-generated answer):\n"+context if sources else "No matching evidence. Add relevant research text or specify a stock symbol."
    return {"answer":answer,"mode":mode,"sources":sources,"disclaimer":"Educational research only; not investment advice."}

class PDFDocument(BaseModel):
    title:str=Field(min_length=1,max_length=150)
    content_base64:str=Field(min_length=4,max_length=2800000)


@router.post("/documents/pdf",status_code=201)
def add_pdf(body:PDFDocument,user=Depends(current_user)):
    import base64
    import binascii
    from io import BytesIO
    from pypdf import PdfReader
    try:
        raw=base64.b64decode(body.content_base64,validate=True)
        if len(raw)>2_000_000 or not raw.startswith(b"%PDF"):
            raise ValueError("Use a PDF under 2 MB")
        reader=PdfReader(BytesIO(raw),strict=False)
        if reader.is_encrypted or len(reader.pages)>80:
            raise ValueError("Encrypted PDFs or PDFs over 80 pages are not supported")
        text="\n\n".join(f"[Page {i+1}]\n{p.extract_text() or ''}" for i,p in enumerate(reader.pages))
        if len(text.strip())<20 or not any(len(p.strip())>20 for p in text.splitlines() if not p.startswith("[Page ")):
            raise ValueError("No extractable text; scanned PDFs require OCR")
        return add_doc(Document(title=body.title,body=text[:100000]),user)
    except (ValueError,binascii.Error) as exc:
        raise HTTPException(400,str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(400,"Unable to read PDF") from exc
