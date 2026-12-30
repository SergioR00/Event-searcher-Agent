import json
import re
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlencode
import httpx
from strands import tool

MEETUP_FIND_URL = "https://www.meetup.com/find/"
TECH_CATEGORY_ID = "546"


def _resolve_ref(apollo_state: dict, value):
    if isinstance(value, dict) and "__ref" in value:
        return apollo_state.get(value["__ref"], {})
    return value if isinstance(value, dict) else {}


def _parse_datetime(dt_str: Optional[str]) -> Optional[datetime]:
    if not dt_str:
        return None
    try:
        return datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
    except ValueError:
        return None


@tool
def get_meetup_tech_events(location: str = "", keywords: str = "", online_only: bool = False, limit: int = 10,) -> str:
    limit = max(1, min(limit, 20))

    params = {
        "source": "EVENTS",
        "categoryId": TECH_CATEGORY_ID,
        "sortField": "DATETIME",
    }
    if location.strip():
        params["location"] = location.strip()
    if keywords.strip():
        params["keywords"] = keywords.strip()
    if online_only:
        params["eventType"] = "online"

    url = f"{MEETUP_FIND_URL}?{urlencode(params)}"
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
        return f"Error consultando Meetup ({url}): {e}"

    match = re.search(
        r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>',
        response.text,
        re.DOTALL,
    )
    if not match:
        return f"No se pudieron extraer los datos de eventos desde Meetup ({response.url})."

    try:
        next_data = json.loads(match.group(1))
        page_props = next_data.get("props", {}).get("pageProps", {})
        apollo_state = page_props.get("__APOLLO_STATE__", {})
    except json.JSONDecodeError as e:
        return f"Error parseando la respuesta JSON de Meetup: {e}"

    now = datetime.now(timezone.utc)
    parsed_events = []

    for key, raw_event in apollo_state.items():
        if not key.startswith("Event:") or not isinstance(raw_event, dict):
            continue

        dt_str = raw_event.get("dateTime")
        dt = _parse_datetime(dt_str)
        if dt is not None:
            dt_utc = dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
            if dt_utc < now:
                continue
        else:
            dt_utc = datetime.max.replace(tzinfo=timezone.utc)

        group = _resolve_ref(apollo_state, raw_event.get("group"))
        venue = _resolve_ref(apollo_state, raw_event.get("venue"))

        event_type = raw_event.get("eventType") or ("ONLINE" if raw_event.get("isOnline") else "")
        city = venue.get("city", "")
        country = venue.get("country", "")
        venue_name = venue.get("name", "")
        address = venue.get("address", "")

        if str(event_type).upper() == "ONLINE" or venue_name.lower() == "online event":
            place = "Online"
        else:
            place_parts = [p for p in [venue_name, address, city, country] if p]
            place = ", ".join(place_parts) if place_parts else "Ubicación por confirmar"

        event_url = raw_event.get("eventUrl")
        if not event_url and group.get("urlname") and raw_event.get("id"):
            event_url = f"https://www.meetup.com/{group['urlname']}/events/{raw_event['id']}/"

        description = (raw_event.get("description") or "").strip().replace("\n", " ")
        if len(description) > 220:
            description = description[:217].rstrip() + "..."

        going = raw_event.get("going")
        attendees = going.get("totalCount") if isinstance(going, dict) else None

        parsed_events.append(
            (
                dt_utc,
                {
                    "title": raw_event.get("title", "Sin título"),
                    "dateTime": dt_str or "Fecha por confirmar",
                    "group": group.get("name", "Grupo desconocido"),
                    "eventType": event_type or "Desconocido",
                    "place": place,
                    "attendees": attendees,
                    "url": event_url or str(response.url),
                    "description": description,
                },
            )
        )

    parsed_events.sort(key=lambda item: item[0])
    results = [ev for _, ev in parsed_events[:limit]]

    if not results:
        return (
            f"No se encontraron próximos eventos tecnológicos en Meetup para la búsqueda "
            f"(url: {response.url})."
        )

    return json.dumps(
        {
            "source_url": str(response.url),
            "total_found": len(parsed_events),
            "returned": len(results),
            "events": results,
        },
        ensure_ascii=False,
        indent=2,
    )


