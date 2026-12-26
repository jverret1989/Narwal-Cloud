"""Expose the bundled card and its two parts image sheets."""
from pathlib import Path
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from .const import DOMAIN, VERSION

CARD_PATH = "/narwal-cloud/narwal-cloud-card.js"

async def async_register_card(hass):
    data = hass.data.setdefault(DOMAIN + "_frontend", {})
    if not data.get("path_registered"):
        assets = Path(__file__).parent / "frontend_assets"
        await hass.http.async_register_static_paths([
            StaticPathConfig(CARD_PATH, str(assets / "narwal-cloud-card.js"), False),
            StaticPathConfig("/narwal-cloud/parts-a.jpg", str(assets / "parts-a.jpg"), True),
            StaticPathConfig("/narwal-cloud/parts-b.jpg", str(assets / "parts-b.jpg"), True),
        ])
        data["path_registered"] = True
    if not data.get("module_registered"):
        add_extra_js_url(hass, f"{CARD_PATH}?v={VERSION}")
        data["module_registered"] = True
