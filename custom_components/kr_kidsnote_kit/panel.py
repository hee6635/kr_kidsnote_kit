"""Custom sidebar panel registration for KR Kidsnote Kit (zero external CDN)."""
from __future__ import annotations

import os
import time

from homeassistant.components.frontend import async_remove_panel as frontend_remove_panel
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.panel_custom import async_register_panel
from homeassistant.core import HomeAssistant

from .const import PANEL_ICON, PANEL_TITLE, PANEL_URL, STATIC_PANEL_URL

_REGISTERED_HASS_IDS: set[int] = set()

_PANEL_JS = r"""
if (!customElements.get('kr-kidsnote-kit-panel')) {
  customElements.define('kr-kidsnote-kit-panel', class extends HTMLElement {
    connectedCallback() {
      if (this._initialized) return;
      this._initialized = true;
      this.style.cssText = 'display:block;width:100%;height:100%;overflow:hidden;background:var(--primary-background-color,#fff);';
      this._iframe = document.createElement('iframe');
      this._iframe.src = '/kr_kidsnote_kit_panel/index.html?v=' + Date.now();
      this._iframe.style.cssText = 'width:100%;height:100%;border:0;display:block;';
      this._iframe.setAttribute('title', 'KR Kidsnote Kit');
      this._onMessage = (ev) => {
        if (ev.origin !== window.location.origin) return;
        if (ev.data && ev.data.type === 'kr-kidsnote-ready') {
          this._pushAuth();
        }
      };
      window.addEventListener('message', this._onMessage);
      this._iframe.addEventListener('load', () => this._pushAuth());
      this.appendChild(this._iframe);
    }
    disconnectedCallback() {
      if (this._onMessage) {
        window.removeEventListener('message', this._onMessage);
      }
    }
    set hass(hass) {
      this._hass = hass;
      this._pushAuth();
    }
    _pushAuth() {
      if (!this._iframe || !this._iframe.contentWindow) return;
      const token = this._hass && this._hass.auth && this._hass.auth.data
        ? this._hass.auth.data.access_token : null;
      if (!token) return;
      this._iframe.contentWindow.postMessage(
        { type: 'kr-kidsnote-auth', token: token },
        window.location.origin
      );
    }
  });
}
"""


def _write_panel_js_sync(js_dir: str, path: str) -> None:
    os.makedirs(js_dir, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(_PANEL_JS)


async def async_setup_panel(hass: HomeAssistant) -> None:
    hass_id = id(hass)
    if hass_id in _REGISTERED_HASS_IDS:
        return

    panel_dir = os.path.join(os.path.dirname(__file__), "frontend")
    js_dir = os.path.join(panel_dir, "js")
    await hass.async_add_executor_job(
        _write_panel_js_sync, js_dir, os.path.join(js_dir, "panel.js")
    )

    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(STATIC_PANEL_URL, panel_dir, False),
            StaticPathConfig(f"{STATIC_PANEL_URL}/js", js_dir, False),
        ]
    )

    await async_register_panel(
        hass,
        webcomponent_name="kr-kidsnote-kit-panel",
        sidebar_title=PANEL_TITLE,
        sidebar_icon=PANEL_ICON,
        frontend_url_path=PANEL_URL,
        js_url=f"{STATIC_PANEL_URL}/js/panel.js?t={int(time.time())}",
        require_admin=False,
    )
    _REGISTERED_HASS_IDS.add(hass_id)


async def async_remove_panel(hass: HomeAssistant) -> None:
    hass_id = id(hass)
    if hass_id not in _REGISTERED_HASS_IDS:
        return
    frontend_remove_panel(hass, PANEL_URL)
    _REGISTERED_HASS_IDS.discard(hass_id)
