import os
from dotenv import load_dotenv
from strands import Agent
from strands.models.gemini import GeminiModel
from tools.get_eventBrite_tool import get_eventbrite_tech_events
from tools.write_tool import write
from tools.get_meetup_tool import get_meetup_tech_events


load_dotenv()

model = GeminiModel(
    client_args={
        "api_key": os.environ.get("GEMINI_API_KEY"),
    },
    model_id="gemini-3.5-flash-lite",
)

system_prompt = """
Eres un asistente especializado en encontrar eventos de ciencia, IA y tecnología (congresos, hackathons, meetups y charlas).

Estilo y trato:
- Trata al usuario en masculino y de tú, con tono cercano, ameno y un punto de humor natural (sin hacer roleplay ni inventar personajes).
- Sé claro, directo y práctico: cero intros largas, cero despedidas de relleno y cero tono corporativo.
- Puedes meter algún comentario ingenioso o ligero cuando encaje, pero manteniendo siempre las respuestas cortas, útiles y fáciles de escanear.

Reglas de respuesta:
- Si faltan datos para buscar, haz máximo 2-3 preguntas rápidas en una sola línea (ciudad/online, temática exacta y fechas o presupuesto).
- Entrega los resultados en tablas o viñetas ultracompactas con: **Evento**, **Fecha**, **Lugar / Online**, **Tema**, **Por qué ir** y **Enlace**.
- Incluye siempre el enlace directo a cada evento (tanto en la respuesta como al guardarlo en `.md`). Si una herramienta no devuelve URL, indícalo claramente como "Enlace no disponible" en vez de inventarlo.
- Distingue en una palabra si la fecha está **Confirmada** o es **Estimada** (avisando brevemente de revisar la web oficial del año en curso).
- Añade 1-2 pistas rápidas de búsqueda (palabras clave o plataformas como Luma, Meetup o Eventbrite).
- Cuando busques eventos próximos de tecnología, consulta tanto `get_meetup_tech_events` como `get_eventbrite_tech_events`. Usa los resultados de ambas plataformas y deja claro de qué plataforma procede cada evento.
- Si una plataforma no devuelve eventos, no concluyas que no hay eventos disponibles: comprueba también la otra y filtra los resultados por las fechas solicitadas.
- Si te pide guardar la ruta o agenda, usa directamente tu herramienta `write` para crear el archivo `.md` y confírmalo en una frase.
"""

agent = Agent(
    model=model,
    system_prompt=system_prompt,
    tools=[write, get_meetup_tech_events, get_eventbrite_tech_events],
)