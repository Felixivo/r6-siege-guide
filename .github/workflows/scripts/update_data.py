#!/usr/bin/env python3
"""
Actualiza automáticamente index.html con:
  - Íconos de todos los operadores (r6data.com API)
  - Nombre de la temporada actual (r6data.com API)
  - Detección de operadores nuevos

Variables de entorno requeridas:
  R6DATA_API_KEY  — clave de r6data.com/dashboard
"""

import json
import os
import re
import sys
import requests

API_BASE = "https://api.r6data.com"
HTML_FILE = "index.html"

def get_headers():
    key = os.environ.get("R6DATA_API_KEY", "").strip()
    if not key:
        print("❌  R6DATA_API_KEY no está configurada. Abortando.")
        sys.exit(1)
    return {"api-key": key}

# ── 1. Leer el HTML actual ────────────────────────────────────────────────────
with open(HTML_FILE, "r", encoding="utf-8") as f:
    html = f.read()

print("✅  index.html cargado.")

# ── 2. Obtener íconos de operadores ───────────────────────────────────────────
print("🔄  Fetching operadores desde r6data.com…")
try:
    r = requests.get(f"{API_BASE}/api/operators", headers=get_headers(), timeout=15)
    r.raise_for_status()
    operators_api = r.json()
    print(f"✅  {len(operators_api)} operadores recibidos.")
except Exception as e:
    print(f"⚠️   No se pudo obtener operadores: {e}. Se mantiene el HTML sin cambios.")
    sys.exit(0)

# Construir dict nombre_lower → icon_url
icons = {}
for op in operators_api:
    name = op.get("name", "")
    url  = op.get("icon_url", "")
    if name and url:
        icons[name.lower()] = url

# Serializar
icons_js = json.dumps(icons, ensure_ascii=False)

# Reemplazar la línea `let icons={...};` en el HTML
html_new, n = re.subn(
    r"let icons=\{[^;]*\};",
    f"let icons={icons_js};",
    html,
    count=1,
    flags=re.DOTALL
)
if n:
    print(f"✅  {len(icons)} íconos inyectados en el HTML.")
else:
    print("⚠️   No se encontró 'let icons={...};' en el HTML. Revisá la sintaxis.")

# ── 3. Obtener temporada actual ───────────────────────────────────────────────
print("🔄  Fetching temporada actual…")
try:
    r2 = requests.get(f"{API_BASE}/api/seasons", headers=get_headers(), timeout=10)
    r2.raise_for_status()
    seasons = r2.json()
    if seasons:
        # El primer elemento suele ser la más reciente
        latest = seasons[0]
        season_code = latest.get("code", "")
        season_name = latest.get("name", "")
        if season_code:
            # Actualizar el chip de temporada en la nav
            html_new, sn = re.subn(
                r'(<div class="season-chip"[^>]*>)[^<]*(</div>)',
                rf'\g<1>{season_code}\g<2>',
                html_new,
                count=1
            )
            if sn:
                print(f"✅  Temporada actualizada: {season_code} — {season_name}")
            # Actualizar también el footer
            html_new = re.sub(
                r'Y\d+S\d+ Operation [^·]+·',
                f'{season_code} · ',
                html_new,
                count=1
            )
except Exception as e:
    print(f"⚠️   No se pudo obtener la temporada: {e}. Se mantiene el valor actual.")

# ── 4. Detectar operadores nuevos ─────────────────────────────────────────────
# Extraer los nombres que ya están en el HTML
existing_names = set(re.findall(r'\{name:"([^"]+)",side:', html))
api_names = {op.get("name", "") for op in operators_api if op.get("name")}
new_ops = api_names - existing_names

if new_ops:
    print(f"\n⚠️  NUEVOS OPERADORES DETECTADOS (agregalos manualmente al archivo):")
    for op_name in sorted(new_ops):
        op_data = next((o for o in operators_api if o.get("name") == op_name), {})
        print(f"   • {op_name} | lado: {op_data.get('side','?')} | velocidad: {op_data.get('speed','?')}")
    print()
else:
    print("✅  Sin operadores nuevos.")

# ── 5. Escribir HTML actualizado ──────────────────────────────────────────────
with open(HTML_FILE, "w", encoding="utf-8") as f:
    f.write(html_new)

print("\n🎉  index.html actualizado correctamente.")
