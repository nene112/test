from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from app.knowledge_base import KnowledgeBase, PaperRecord
from app.llm import LLMConfig, extract_structured
from app.zotero import iter_items


BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES = Jinja2Templates(directory=str(BASE_DIR / "templates"))


app = FastAPI(title="Zotero Knowledge Base")


def _get_default_zotero_path() -> Optional[str]:
    return os.getenv("ZOTERO_DB_PATH")


def _get_default_kb_path() -> str:
    return os.getenv("KNOWLEDGE_DB_PATH", str(BASE_DIR / "knowledge.db"))


def _get_llm_config() -> Optional[LLMConfig]:
    api_base = os.getenv("LLM_API_BASE")
    api_key = os.getenv("LLM_API_KEY")
    model = os.getenv("LLM_MODEL")
    if not (api_base and api_key and model):
        return None
    return LLMConfig(api_base=api_base, api_key=api_key, model=model)


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    kb = KnowledgeBase(Path(_get_default_kb_path()))
    kb.initialize()
    papers = kb.list_papers()
    return TEMPLATES.TemplateResponse(
        "index.html",
        {
            "request": request,
            "papers": papers,
            "default_zotero_path": _get_default_zotero_path() or "",
            "default_kb_path": _get_default_kb_path(),
        },
    )


@app.post("/ingest")
def ingest(
    zotero_db_path: str = Form(...),
    kb_db_path: str = Form(...),
    api_base: str = Form(""),
    api_key: str = Form(""),
    model: str = Form(""),
):
    kb_path = Path(kb_db_path)
    kb = KnowledgeBase(kb_path)
    kb.initialize()

    llm_config = None
    if api_base and api_key and model:
        llm_config = LLMConfig(api_base=api_base, api_key=api_key, model=model)

    records = []
    for item in iter_items(Path(zotero_db_path)):
        extraction = None
        if llm_config and item.abstract:
            extraction = extract_structured(llm_config, item.abstract)
        records.append(
            PaperRecord(
                zotero_item_id=item.item_id,
                title=item.title,
                authors=item.authors,
                venue=item.venue,
                abstract=item.abstract,
                research_question=extraction.research_question if extraction else None,
                methods=extraction.methods if extraction else None,
                results=extraction.results if extraction else None,
                conclusion=extraction.conclusion if extraction else None,
            )
        )

    kb.upsert_papers(records)
    return RedirectResponse("/", status_code=303)


@app.get("/paper/{paper_id}", response_class=HTMLResponse)
def paper_detail(request: Request, paper_id: int):
    kb = KnowledgeBase(Path(_get_default_kb_path()))
    kb.initialize()
    paper = kb.get_paper(paper_id)
    return TEMPLATES.TemplateResponse(
        "paper.html",
        {
            "request": request,
            "paper": paper,
        },
    )
