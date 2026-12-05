"""Expose only the bundled public JavaScript, once per Core process."""
from pathlib import Path
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from .const import DOMAIN, VERSION

CARD_PATH = "/narwal-cloud/narwal-cloud-card.js"

async def async_register_card(hass):
    data = hass.data.setdefault(DOMAIN + "_frontend", {})
    if not data.get("path_registered"):
        await hass.http.async_register_static_paths([
            StaticPathConfig(CARD_PATH, str(Path(__file__).parent / "frontend_assets" / "narwal-cloud-card.js"), False)
        ])
        data["path_registered"] = True
    if not data.get("module_registered"):
        add_extra_js_url(hass, f"{CARD_PATH}?v={VERSION}")
        data["module_registered"] = True
