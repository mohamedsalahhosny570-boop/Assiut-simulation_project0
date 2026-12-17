"""Streamlit Cloud entry point. The Python simulation from assiut_sim.py runs
inside each viewer's browser (Pyodide), so every viewer gets a separate copy."""
import json
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from assiut_sim import PAGE

# only the model part of assiut_sim.py (no local web server)
source = (Path(__file__).parent / "assiut_sim.py").read_text(encoding="utf-8")
model = source[:source.index('DASH = """')]
model = model.replace(", webbrowser", "").replace("from http.server import BaseHTTPRequestHandler, HTTPServer", "")

BRIDGE = '''
from urllib.parse import urlparse, parse_qs
sim = Sim()
def api(path):
    global sim
    url = urlparse(path)
    a = {k: v[0] for k, v in parse_qs(url.query).items()}
    if url.path == "/reset":
        sim = Sim(int(a["c"]), float(a["surge"]), int(a["smart"]), lead=int(a["lead"]))
    elif url.path == "/step":
        sim.run(float(a["h"]))
    elif url.path == "/drain":
        u = sim.units[int(a["i"])]
        u["stock"] = min(u["stock"], u["s"])
        if not u["onorder"]: sim.order(int(a["i"]))
    elif url.path == "/crowd":
        for _ in range(8):
            sim.pid += 1
            sim.line.append((sim.pid, sim.rng.choice(["kit", "serum", "vaccine"])))
            sim.units[5]["q"].append(sim.t)
        sim.start(5)
    return json.dumps(sim.state())
'''

code = json.dumps(model + BRIDGE).replace("</", "<\\/")
shim = """<div id=wait style="color:#22d3ee;font-size:20px">Loading Python, please wait...</div>
<script src="https://cdn.jsdelivr.net/pyodide/v0.26.4/full/pyodide.js"></script>
<script>
const ready=(async()=>{const py=await loadPyodide();py.runPython(__CODE__);
document.getElementById("wait").remove();return py.globals.get("api")})();
async function pyCall(u){const api=await ready;return JSON.parse(api(u))}
</script>""".replace("__CODE__", code)

call = "await(await fetch(u)).json()"
assert call in PAGE
page = PAGE.replace("<meta charset=utf-8>", "<meta charset=utf-8>" + shim, 1).replace(call, "await pyCall(u)")

st.set_page_config(page_title="Assiut Simulation", layout="wide")
# fill the whole window: no Streamlit margins, one scrollbar (inside the page)
st.markdown("""<style>
header, footer {display:none!important}
.stApp {background:#0c1424}
.block-container, [data-testid="stMainBlockContainer"] {padding:0!important;max-width:100%!important}
[data-testid="stVerticalBlock"] {gap:0!important}
iframe {width:100%!important;height:100vh!important;height:100dvh!important;border:0}
</style>""", unsafe_allow_html=True)
components.html(page, height=800, scrolling=True)
