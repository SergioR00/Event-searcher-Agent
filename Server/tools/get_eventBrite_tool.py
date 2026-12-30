import json
import re
from typing import Optional
import httpx
from strands import tool

EVENTBRITE_BASE_URL = "https://www.eventbrite.es/b/"


def _slugify_location(location: str) -> str:
    loc = location.strip().lower()
    if not loc:
        return "spain--madrid"
    if "--" in loc:
        return loc.replace(" ", "-")
    return f"spain--{loc.replace(' ', '-')}"


@tool
def get_eventbrite_tech_events(location: str = "spain--madrid", limit: int = 10) -> str:
    limit = max(1, min(limit, 20))
    loc_slug = _slugify_location(location)
    url = f"{EVENTBRITE_BASE_URL}{loc_slug}/science-and-tech/"

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
    }

    try:
        response = httpx.get(url, headers=headers, follow_redirects=True, timeout=15.0)
        response.raise_for_status()
    except Exception as e:
        return f"Error consultando Eventbrite ({url}): {e}"

    # Eventbrite suele incrustar los eventos en etiquetas ld+json (Schema.org)
    ld_json_blocks = re.findall(
        r'<script type="application/ld\+json">(.*?)</script>',
        response.text,
        re.DOTALL,
    )

    events = []
    for block in ld_json_blocks:
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue

        # A veces viene como lista de eventos (ItemList o list directa)
        items = []
        if isinstance(data, list):
            items = data
        elif isinstance(data, dict):
            if data.get("@type") == "ItemList":
                items = [el.get("item", el) for el in data.get("itemListElement", [])]
            elif data.get("@type") == "Event":
                items = [data]

        for ev in items:
            if not isinstance(ev, dict) or ev.get("@type") != "Event":
                continue

            loc_data = ev.get("location") or {}
            if isinstance(loc_data, dict):
                addr = loc_data.get("address") or {}
                if isinstance(addr, dict):
                    place_parts = [
                        p
                        for p in [
                            loc_data.get("name"),
                            addr.get("streetAddress"),
                            addr.get("addressLocality"),
                            addr.get("addressCountry"),
                        ]
                        if p
                    ]
                    place = ", ".join(place_parts) if place_parts else "Ubicación por confirmar"
                else:
                    place = loc_data.get("name") or str(addr)
            else:
                place = "Ubicación por confirmar"

            description = (ev.get("description") or "").strip().replace("\n", " ")
            if len(description) > 220:
                description = description[:217].rstrip() + "..."

            events.append(
                {
                    "title": ev.get("name", "Sin título"),
                    "startDate": ev.get("startDate", "Fecha por confirmar"),
                    "endDate": ev.get("endDate"),
                    "place": place,
                    "url": ev.get("url", str(response.url)),
                    "description": description,
                }
            )


    seen_urls = set()
    unique_events = []
    for ev in events:
        ev_url = ev.get("url")
        if ev_url in seen_urls:
            continue
        seen_urls.add(ev_url)
        unique_events.append(ev)
        if len(unique_events) >= limit:
            break

    if not unique_events:
        return (
            f"No se pudieron extraer eventos de tecnología desde Eventbrite "
            f"(url: {response.url}). Es posible que la página cargue los datos por JS o haya bloqueado la petición."
        )

    return json.dumps(
        {
            "source_url": str(response.url),
            "returned": len(unique_events),
            "events": unique_events,
        },
        ensure_ascii=False,
        indent=2,
    )