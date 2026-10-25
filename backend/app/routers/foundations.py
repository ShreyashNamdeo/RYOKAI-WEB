import os
import markdown
from fastapi import APIRouter, HTTPException

router = APIRouter()
CONTENT_DIR = "../content/foundations"

@router.get("/")
def list_foundations():
    if not os.path.exists(CONTENT_DIR):
        return []
    files = sorted([f for f in os.listdir(CONTENT_DIR) if f.endswith(".md")])
    results = []
    for f in files:
        slug = f.replace(".md", "")
        with open(os.path.join(CONTENT_DIR, f), "r", encoding="utf-8") as file:
            title = file.readline().strip().replace("# ", "")
            results.append({"slug": slug, "title": title})
    return results

@router.get("/{slug}")
def get_foundation(slug: str):
    file_path = os.path.join(CONTENT_DIR, f"{slug}.md")
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Not found")
    
    with open(file_path, "r", encoding="utf-8") as file:
        md_text = file.read()
        
    html = markdown.markdown(md_text)
    return {"slug": slug, "html": html}
