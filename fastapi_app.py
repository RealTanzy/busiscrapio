from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Any
from bs4 import BeautifulSoup
import uvicorn

app = FastAPI()

class ScrapeRequest(BaseModel):
    url: str
    html: str

@app.post("/scrape")
async def scrape(request: ScrapeRequest) -> Dict[str, Any]:
    try:
        soup = BeautifulSoup(request.html, "html.parser")
        title = soup.title.string if soup.title else ""
        # Meta description
        meta_desc = ""
        desc_tag = soup.find("meta", attrs={"name": "description"})
        if desc_tag:
            meta_desc = desc_tag.get("content", "")
        # Extract all links
        links = [a.get("href") for a in soup.find_all("a", href=True)]
        # Extract all images
        images = [img.get("src") for img in soup.find_all("img", src=True)]
        return {
            "url": request.url,
            "title": title,
            "description": meta_desc,
            "links": links,
            "images": images
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run("fastapi_app:app", host="0.0.0.0", port=8000, reload=True)
