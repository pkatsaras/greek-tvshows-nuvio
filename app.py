import os
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
import httpx
import uvicorn

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

TARGET_BASE = "https://7043eb19dc52-greflix.baby-beamup.club"
SHOWS_CATALOG_ID = "greek_tv_shows_view"


def fix_episodes(obj):
    if isinstance(obj, dict):
        for k, v in list(obj.items()):
            if k == "episode" and isinstance(v, float):
                obj[k] = int(v)
            else:
                fix_episodes(v)
    elif isinstance(obj, list):
        for item in obj:
            fix_episodes(item)


def clean_headers(req_headers):
    return {
        k: v
        for k, v in req_headers.items()
        if k.lower() not in ["host", "accept-encoding", "connection", "content-length"]
    }


@app.get("/manifest.json")
async def get_manifest(request: Request):
    async with httpx.AsyncClient(timeout=25.0, follow_redirects=True) as client:
        try:
            r = await client.get(f"{TARGET_BASE}/manifest.json", headers=clean_headers(request.headers))
            data = r.json()
            fix_episodes(data)
        except Exception:
            return Response(status_code=502, content="Upstream manifest error")

    if isinstance(data, dict):
        data["name"] = "Greek TV Shows"
        data["id"] = "org.pano.greektvshows.view"
        catalogs = list(data.get("catalogs") or [])

        # Προσθέτουμε την προβολή εκπομπών χωρίς να αφαιρούμε τους καταλόγους του GreFlix
        already_has_view = any(c.get("id") == SHOWS_CATALOG_ID for c in catalogs if isinstance(c, dict))
        if not already_has_view:
            extra_options = []
            for c in catalogs:
                if isinstance(c, dict) and c.get("type") == "series":
                    for ex in c.get("extra") or []:
                        if isinstance(ex, dict) and ex.get("name") == "genre" and ex.get("options"):
                            extra_options = ex["options"]
                            break
                    if extra_options:
                        break

            shows_extra = []
            if extra_options:
                shows_extra.append({"name": "genre", "options": extra_options, "isRequired": False})
            shows_extra.append({"name": "search", "isRequired": False})
            shows_extra.append({"name": "skip", "isRequired": False})

            catalogs.insert(
                0,
                {
                    "type": "series",
                    "id": SHOWS_CATALOG_ID,
                    "name": "Εκπομπές (Greek TV Shows)",
                    "extra": shows_extra,
                },
            )
            data["catalogs"] = catalogs

    return data


@app.get("/catalog/{content_type}/{catalog_id}.json")
@app.get("/catalog/{content_type}/{catalog_id}/{extra_str:path}.json")
async def get_catalog(request: Request, content_type: str, catalog_id: str, extra_str: str = ""):
    headers = clean_headers(request.headers)
    async with httpx.AsyncClient(timeout=25.0, follow_redirects=True) as client:
        target_id = "greflix.series.byChannel" if catalog_id == SHOWS_CATALOG_ID else catalog_id
        target_type = "series" if catalog_id == SHOWS_CATALOG_ID else content_type

        upstream_url = (
            f"{TARGET_BASE}/catalog/{target_type}/{target_id}/{extra_str}.json"
            if extra_str
            else f"{TARGET_BASE}/catalog/{target_type}/{target_id}.json"
        )
        if request.url.query:
            upstream_url += f"?{request.url.query}"

        r = await client.get(upstream_url, headers=headers)
        try:
            data = r.json()
            fix_episodes(data)
            return data
        except Exception:
            resp_headers = dict(r.headers)
            resp_headers.pop("content-encoding", None)
            resp_headers.pop("content-length", None)
            resp_headers.pop("transfer-encoding", None)
            return Response(content=r.content, status_code=r.status_code, headers=resp_headers)

@app.api_route("/{path_name:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_all(request: Request, path_name: str):
    try:
        async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
            url = f"{TARGET_BASE}/{path_name}"
            if request.url.query:
                url += f"?{request.url.query}"

            response = await client.request(
                method=request.method,
                url=url,
                headers=clean_headers(request.headers),
            )

            try:
                data = response.json()
                fix_episodes(data)
                return data
            except Exception:
                resp_headers = dict(response.headers)
                resp_headers.pop("content-encoding", None)
                resp_headers.pop("content-length", None)
                resp_headers.pop("transfer-encoding", None)
                return Response(
                    content=response.content,
                    status_code=response.status_code,
                    headers=resp_headers,
                )
    except Exception as e:
        return {"error": True, "message": f"Proxy upstream error: {str(e)}"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 8000)))
