"""
LHS 1140 b Floating Base v1.1.0
===============================
Ocean-world floating base site selection & sweet spot analysis.
Adapted from the TRAPPIST-1e Base app: same features, new LHS 1140 b logic.
UI: Deep Ocean / Teal-Aqua theme. Map: artistic (auto-generated 'lhs1140b_bw.jpg').
Planet (approx.): 48.8 ly, M4.5V star, R=1.73 Re, M=5.6 Me, g=1.87 G,
P=24.7 d, Teq~226 K, JWST hints of an N2-rich atmosphere (unconfirmed).
v1.1.0: ADDED Planet Scenario toggle (Water world / Rocky + thin atmosphere / Mini-Neptune).
Scores, costs, recommendations, calculators and labels change per scenario. Nothing removed.
"""
import streamlit as st
import folium
from folium.plugins import Fullscreen, MousePosition
from streamlit_folium import st_folium
import pandas as pd
import numpy as np
import json, time, hashlib, math, sqlite3, pickle, base64, io
from datetime import datetime
from typing import Dict, List
from abc import ABC
from pathlib import Path
import plotly.graph_objects as go
import streamlit.components.v1 as components
from PIL import Image, ImageFilter, ImageDraw

C = {'teal': '#00d4c8', 'aqua': '#4df0ff', 'blue': '#2f7bff', 'coral': '#ff6b4a',
     'amber': '#ffb347', 'green': '#39ff14'}
BOXES = {'dv': '0,212,200', 'climate': '77,240,255', 'trek': '47,123,255', 'vent': '0,212,200',
         'water': '47,123,255', 'rad': '255,179,71', 'jwst': '77,240,255', 'flare': '255,107,74',
         'ventp': '0,212,200', 'launch': '64,224,208', 'atmo': '255,179,71', 'fact': '77,240,255',
         'bio': '57,255,20', 'feed': '47,123,255', 'sky': '47,123,255', 'mineral': '255,179,71'}
CSS = """<style>
.stApp{background:linear-gradient(135deg,#020b14 0%,#04202e 50%,#010810 100%)}
.main-title{font-family:'Courier New',monospace;font-size:3.5rem;font-weight:900;
 background:linear-gradient(90deg,#00d4c8,#4df0ff,#fff);-webkit-background-clip:text;
 -webkit-text-fill-color:transparent;letter-spacing:4px;animation:glow 3s ease-in-out infinite}
@keyframes glow{0%,100%{text-shadow:0 0 40px rgba(0,212,200,.6)}50%{text-shadow:0 0 70px rgba(77,240,255,.9)}}
.subtitle{font-family:'Courier New',monospace;color:#00d4c8;font-size:1.1rem;letter-spacing:6px;
 border-bottom:1px solid rgba(0,212,200,.3);padding-bottom:10px;margin-bottom:20px}
.phase-badge{display:inline-block;padding:4px 15px;border-radius:20px;font-family:'Courier New',monospace;
 font-size:.7rem;letter-spacing:2px;font-weight:bold;margin:0 5px;border:1px solid}
.recommendation-container{background:rgba(2,18,28,.85);border:1px solid rgba(0,212,200,.25);
 border-radius:12px;padding:20px;margin:15px 0}
.recommendation-title{color:#00d4c8;font-family:'Courier New',monospace;font-size:1.2rem;font-weight:bold;
 letter-spacing:2px;margin-bottom:10px}
.recommendation-item{color:#fff;font-family:'Courier New',monospace;font-size:.9rem;padding:6px 0;
 border-bottom:1px solid rgba(0,212,200,.1)}
.stButton>button{background:linear-gradient(135deg,rgba(0,212,200,.15),rgba(47,123,255,.15))!important;
 border:1px solid rgba(0,212,200,.5)!important;color:#00d4c8!important;font-family:'Courier New',monospace!important;
 font-weight:bold!important;text-transform:uppercase!important;letter-spacing:2px!important}
.stButton>button:hover{background:linear-gradient(135deg,rgba(0,212,200,.3),rgba(47,123,255,.3))!important;color:#fff!important}
[data-testid="metric-container"]{background:rgba(2,18,28,.8);border:1px solid rgba(0,212,200,.2);border-radius:10px;padding:15px}
[data-testid="metric-container"] label{color:#00d4c8!important}
[data-testid="metric-container"] div{color:#fff!important}
.cyber-divider{height:1px;background:linear-gradient(90deg,transparent,#00d4c8,#4df0ff,#fff,transparent);margin:20px 0;opacity:.6}
.stMarkdown p,.stMarkdown li{color:#fff!important}
.stMarkdown h1{color:#00d4c8!important}.stMarkdown h2{color:#4df0ff!important}.stMarkdown h3{color:#fff!important}
.lhs-banner{background:linear-gradient(135deg,rgba(0,212,200,.15),rgba(47,123,255,.10));border:1px solid rgba(0,212,200,.3);
 border-radius:10px;padding:12px 20px;margin:10px 0;text-align:center;font-family:'Courier New',monospace}
.blocked-score{background:rgba(255,107,74,.15)!important;border:2px solid #ff6b4a!important;border-radius:10px;
 padding:20px;margin:10px 0;text-align:center}
.box{border-radius:12px;padding:20px;margin:15px 0}
""" + "".join(f".box.{k}{{background:linear-gradient(135deg,rgba({v},.12),rgba(0,212,200,.06));"
              f"border:1px solid rgba({v},.5)}}" for k, v in BOXES.items()) + "</style>"

# ============================================================================
# DATA
# ============================================================================
R_PLANET = 6371.0 * 1.73
G_PLANET, DIST_LY = 1.87, 48.8
LHS_SYSTEM = {  # [lat, lon, description, size]
    "LHS 1140 c": [-8.0, -45.0, "Inner super-Earth, 3.8-day orbit (hot, rocky)", 0.60],
    "LHS 1140 b": [0.0, 0.0, "🌊 OUR TARGET — Ocean-world candidate", 1.00],
}
VENTS = {  # hydrothermal vent fields: [lat, lon, tier]
    "Twilight Ridge North": [10.0, 0.0, "High"], "Twilight Ridge South": [-10.0, 0.0, "High"],
    "Eyeball Core Rift": [5.0, 70.0, "Moderate"], "Antistellar Shelf Rift": [0.0, -70.0, "Moderate"],
    "Eastern Trench": [5.0, -50.0, "Low"], "Equatorial Deep Vent": [0.0, 0.0, "High"],
}
BIOSIGNATURES = {"Twilight Equatorial Sea": 0.85, "Northern Twilight Gyre": 0.78,
                 "Southern Twilight Gyre": 0.75, "Terminator Edge Alpha": 0.88,
                 "Terminator Edge Beta": 0.82, "Antistellar Ice Shelf": 0.55,
                 "Substellar Eyeball Ocean": 0.62}
MIN = {
    'ocean': [("Seawater (H2O)", .99), ("Dissolved Salts", .70), ("Magnesium/Lithium Brine", .45), ("Organic Compounds", .35)],
    'vent': [("Seawater (H2O)", .95), ("Hydrothermal Sulfides", .65), ("Manganese Nodules", .50), ("Organic Compounds", .40)],
    'ice': [("H2O Ice", .92), ("CO2 Ice", .55), ("Dissolved Salts", .40), ("Organic Compounds", .20)],
    'rock': [("Silicate Regolith", .85), ("Iron/Nickel Oxides", .60), ("H2O Ice (subsurface)", .35), ("Carbonates", .25)],
    'gas': [("Hydrogen/Helium", .99), ("H2O Vapor", .30), ("Methane/Ammonia", .40), ("Organic Haze", .20)],
}
SITE_MIN = {"Terminator Edge Alpha": 'vent', "Terminator Edge Beta": 'vent', "Antistellar Ice Shelf": 'ice'}
NIGHT_SKY = [
    ("LHS 1140 (star)", "Dominant", "Red dwarf ~2x wider than our Sun appears", 1.00),
    ("LHS 1140 c", "Bright", "Inner planet, visible as a glowing disk", 0.90),
    ("Sun (48.8 ly)", "Barely visible", "Magnitude ~5.7 — a faint naked-eye star", 0.45),
    ("Milky Way", "Brilliant", "Clear band across the ocean horizon", 0.95),
    ("Cetus stars", "Visible", "Home constellation region of LHS 1140", 0.80),
    ("Local Bubble stars", "Moderate", "Nearby stars shift slowly over millennia", 0.65),
    ("Andromeda Galaxy", "Faint", "Faint smudge on dark ocean nights", 0.50),
    ("Aurora / Sea Glow", "Possible", "Possible bioluminescence or atmospheric glow", 0.55),
]
LAUNCH_WINDOWS = [
    {"year": 2030, "tech": "Laser sail (Breakthrough Starshot)", "travel_years": 75, "arrival": 2105},
    {"year": 2050, "tech": "Fusion drive", "travel_years": 120, "arrival": 2170},
    {"year": 2100, "tech": "Antimatter drive", "travel_years": 50, "arrival": 2150},
    {"year": 2200, "tech": "Warp-lite (theoretical)", "travel_years": 12, "arrival": 2212},
]
FACTS = [
    ("Distance from Earth", "48.8 light-years", "0 AU"), ("Star Type", "M4.5V red dwarf", "G2V yellow dwarf"),
    ("Star Temperature", "~3,216 K", "5,778 K"), ("Planet Radius", "1.73 Earth radii", "1.0"),
    ("Planet Mass", "~5.6 Earth masses", "1.0"), ("Gravity", "~1.87 G", "1.0 G"),
    ("Orbital Period", "24.7 days", "365.25 days"), ("Stellar Flux", "~43% of Earth", "100%"),
    ("Equilibrium Temp", "~226 K (-47°C)", "255 K (-18°C)"), ("Atmosphere", "Hint of N2-rich (unconfirmed)", "N2/O2 (78/21)"),
    ("Surface", "Possible global / eyeball ocean", "71% ocean"), ("Radiation (est.)", "~1,200 mSv/year", "2.4 mSv/year"),
]

def S(lat, lon, reg, ill, wa, w, t, dp, ev, vent, note):
    return dict(lat=lat, lon=lon, region=reg, illumination_pct=ill, water_access=wa, wave_m=w,
                temperature_k=t, depth_km=dp, earth_visibility=ev, vent=vent, notes=note)

SITES = {  # wave_m = significant wave height, depth_km = ocean depth, vent = hydrothermal proximity
    'Twilight Equatorial Sea': S(0, 0, 'terminator', 65, .99, 3, 288, 80, 'yes', 'Nearby', 'Calm twilight ocean. Prime floating-base and life candidate.'),
    'Northern Twilight Gyre': S(10, 0, 'terminator', 55, .99, 5, 275, 70, 'yes', 'Nearby', 'Slow gyre, stable temperatures.'),
    'Southern Twilight Gyre': S(-10, 0, 'terminator', 55, .99, 6, 273, 70, 'yes', 'Nearby', 'Mirror of the northern gyre.'),
    'Terminator Edge Alpha': S(2, -5, 'terminator', 50, .99, 2, 285, 90, 'yes', 'Excellent', 'Calmest water. Highest biosignature odds.'),
    'Terminator Edge Beta': S(-2, 5, 'terminator', 50, .99, 4, 282, 60, 'yes', 'None', 'Symmetric biosignature candidate.'),
    'Antistellar Ice Shelf': S(0, -70, 'night_side', 5, .90, 8, 150, 30, 'no', 'Nearby', 'Permanent night. Thick sea-ice shelf, not open water.'),
    'Substellar Eyeball Ocean': S(5, 70, 'day_side', 98, .99, 9, 302, 120, 'yes', 'None', 'Permanent noon. Warm open ocean, strong evaporation and storms.'),
}
WEIGHTS = {'illumination': .20, 'water_access': .20, 'wave_safety': .15, 'temperature': .10,
           'depth': .10, 'comms': .05, 'vent_access': .20}
ICONS = {'illumination': '☀️', 'water_access': '💧', 'wave_safety': '🌊', 'temperature': '🌡️',
         'depth': '⚓', 'comms': '📡', 'vent_access': '🔥'}

# ============================================================================
# PLANET SCENARIOS (v1.1.0)
# ============================================================================
SCEN = {
    'water': dict(
        label='🌊 Water world', base='Floating Base', model='Ocean-world', platform='Floating platform',
        terrain='Sea State', unit='m', limit='PLATFORM STABILITY LIMIT', names={},
        status='Leading hypothesis: 9–19% water by mass; JWST disfavours an H2-rich atmosphere. Still unconfirmed.',
        surface='Possible global / eyeball ocean', atmosphere='Hint of N2-rich (unconfirmed)',
        pressure='1.0 atm (possible N2)', t_shift=0, recovery=.45,
        water_title='💧 WATER PRODUCTION (DESALINATION)', water_head='💧 ISRU Desalination Water Calculator',
        water_cap='Estimate daily fresh water from processing LHS 1140 b seawater.', slider='Seawater processing rate (kg/day)',
        rad=(1200.0, .5, None), shield='Water Cover Needed', avail_label='Water Column Available',
        rad_head='☢️ Radiation Shield (Submersion) Depth Calculator',
        rad_cap='Estimate water cover needed over a submerged habitat to reach the target dose.',
        shield_msg='Submerge habitat modules under {d} m of water — plenty of column available.',
        cost=1.0, bio=1.0, vent_mult=1.0, vent_title='HYDROTHERMAL VENT',
        vent_msg='Seafloor vents are nearby: geothermal power, mineral-rich water and a natural chemical energy source. This significantly reduces power costs and supports local resource extraction.',
        vent_good='🔥 Hydrothermal vents nearby — Geothermal power + mineral-rich water!',
        vent_bad='🔌 No vents nearby — Rely on solar/nuclear and imported heat.',
        fail='Platform capsize risk', mid_fix='Breakwater + active ballast required', mid_fix_short='Wave-damping breakwater',
        water_low='Ice-melt processing needed', water_mid='Prospecting vessels', water_high='Desalination highly viable',
        cold_rec='Icebreaker hull and heated habitat mandatory',
        plan='🏗️ Floating platform assembly, mooring and ballast tuning (1.87 G loads).',
        plan2='🚀 Desalination + electrolysis plant (H2O + O2 + brine minerals).',
        regions=('🌗 TWILIGHT SEA\n(Calm)', '🌑 NIGHT SIDE\n(Ice shelf)', '☀️ EYEBALL OCEAN\n(Warm)'),
        rand='🎲 Random LHS 1140 b Ocean Site', hull='Hull Displacement', hull_div=1025, hull_unit='m³',
        gravity_note='1.87× Earth gravity loads every structure and crew member — but a floating hull keeps its buoyancy, because displaced water weight scales with gravity too.',
        profile_head='🌊 Wave Profile (2 km transect)', profile_y='Sea Surface (m)', baseline='Platform Waterline',
        profile_cap='Based on {w} m significant wave height — visualizes the sea state around the platform.'),
    'rocky': dict(
        label='🪨 Rocky + thin atmosphere', base='Surface Base', model='Rocky-planet', platform='Surface lander base',
        terrain='Terrain Slope', unit='°', limit='LANDER STABILITY LIMIT',
        names={'water_access': 'Ice Access', 'wave_safety': 'Terrain Slope', 'depth': 'Regolith Depth', 'vent_access': 'Geothermal Access'},
        status='Unlikely per density models (too light for an Earth-like rocky interior); included as a what-if with an assumed thin N2/CO2 atmosphere.',
        surface='Rocky surface + thin atmosphere (assumed)', atmosphere='Thin N2/CO2 (assumed)',
        pressure='~0.3 atm (thin N2/CO2, assumed)', t_shift=-10, recovery=.25,
        water_title='💧 WATER PRODUCTION (ICE MINING)', water_head='💧 ISRU Ice Mining Water Calculator',
        water_cap='Estimate daily water from mining and melting subsurface ice.', slider='Regolith processing rate (kg/day)',
        rad=(1200.0, .35, 6.0), shield='Regolith Cover Needed', avail_label='Regolith Available',
        rad_head='☢️ Radiation Shield (Regolith) Depth Calculator',
        rad_cap='Estimate regolith overburden needed over a buried habitat to reach the target dose.',
        shield_msg='Bury habitat modules under {d} m of regolith.',
        cost=.85, bio=.6, vent_mult=.5, vent_title='GEOTHERMAL HOTSPOT',
        vent_msg='Geothermal hotspots are nearby: heat and power sources plus mineral-rich ground. This reduces power costs.',
        vent_good='🔥 Geothermal hotspot nearby — Heat, power and mineral-rich ground!',
        vent_bad='🔌 No geothermal source nearby — Rely on solar/nuclear and imported heat.',
        fail='Lander tip-over risk', mid_fix='Site grading and reinforced landing pads required', mid_fix_short='Terrain grading',
        water_low='Ice mining required, deep drilling likely', water_mid='Prospecting rovers', water_high='Ice mining highly viable',
        cold_rec='Cryogenic heated habitat mandatory',
        plan='🏗️ Lander pad, buried habitat excavation and surface power (1.87 G loads).',
        plan2='🚀 Ice-mining plant (H2O + O2 + regolith metals).',
        regions=('🌗 TWILIGHT PLAINS\n(Temperate)', '🌑 NIGHT SIDE\n(Ice sheet)', '☀️ SUBSTELLAR DESERT\n(Scorched)'),
        rand='🎲 Random LHS 1140 b Surface Site', hull='Foundation Footprint', hull_div=3000, hull_unit='m²',
        gravity_note='1.87× Earth gravity loads every structure and crew member — design landers and habitats for heavy structural loads.',
        profile_head='⛰️ Elevation Cross-Section (2 km traverse)', profile_y='Elevation (m)', baseline='Landing Zone',
        profile_cap='Based on {w}° terrain slope — visualizes the lander approach terrain.'),
    'neptune': dict(
        label='🎈 Mini-Neptune', base='Aerostat Base', model='Mini-Neptune', platform='Aerostat platform',
        terrain='Wind Shear', unit='m/s', limit='AEROSTAT STRUCTURAL LIMIT',
        names={'water_access': 'Moisture Access', 'wave_safety': 'Wind Shear', 'depth': 'Envelope Depth', 'vent_access': 'Updraft Access'},
        status='Disfavoured by JWST (hydrogen-dominated atmosphere ruled out), but a thin ~0.1% H/He envelope remains possible. No solid surface to land on, so only aerostats apply.',
        surface='No solid surface (gas envelope over a rocky/ice core)', atmosphere='H/He envelope (assumed)',
        pressure='>>1,000 atm at depth (H/He envelope, assumed)', t_shift=20, recovery=.05,
        water_title='💧 WATER PRODUCTION (CLOUD MOISTURE)', water_head='💧 ISRU Cloud-Moisture Water Calculator',
        water_cap='Estimate daily water harvested from cloud-layer moisture.', slider='Gas processing rate (kg/day)',
        rad=(400.0, 1500.0, 20000.0), shield='Gas Cover Needed', avail_label='Gas Column Available',
        rad_head='☢️ Radiation Shield (Gas Column) Depth Calculator',
        rad_cap='Estimate gas cover needed above a gondola at depth to reach the target dose.',
        shield_msg='Station the gondola below {d} m of gas — shielding is weak and conditions are extreme.',
        cost=1.6, bio=.3, vent_mult=0.0, vent_title='CONVECTIVE UPDRAFT',
        vent_msg='A strong convective updraft is nearby: free lift and energy for the aerostat.',
        vent_good='🔥 Strong convective updraft — Free lift and energy!',
        vent_bad='🔌 No updraft source — Rely on solar/nuclear power and imported heat.',
        fail='Aerostat structural failure risk', mid_fix='Heavy station-keeping thrusters required', mid_fix_short='Station-keeping thrusters',
        water_low='Moisture harvesting marginal', water_mid='Cloud-moisture harvesting marginal', water_high='Cloud-moisture harvesting viable',
        cold_rec='Heated, insulated gondola mandatory',
        plan='🏗️ Aerostat envelope assembly, lift-gas management and station keeping (1.87 G loads).',
        plan2='🚀 Gas-processing plant (H2 + He + volatiles).',
        regions=('🌗 TWILIGHT CLOUDS\n(Calm)', '🌑 NIGHT SIDE\n(Dark deck)', '☀️ SUBSTELLAR DECK\n(Hot)'),
        rand='🎲 Random LHS 1140 b Cloud-Deck Site', hull='Lift-Gas Envelope', hull_div=0.3, hull_unit='m³',
        gravity_note='1.87× Earth gravity means heavy payloads need very large lift envelopes — and there is nowhere to land.',
        profile_head='💨 Wind Shear Profile (2 km transect)', profile_y='Wind Shear (m/s)', baseline='Aerostat Altitude',
        profile_cap='Based on {w} m/s wind shear — visualizes turbulence around the aerostat.'),
}

def SC():
    return SCEN[st.session_state.get('scenario', 'water')]

def adapt_site(d):
    """Re-interpret the shared site data for the selected planet scenario."""
    sc, d = st.session_state.get('scenario', 'water'), dict(d)
    night, day = d['region'] == 'night_side', d['region'] == 'day_side'
    if sc == 'rocky':
        d.update(wave_m=round(d['wave_m'] * 1.2, 1), depth_km=20 if night else 25,
                 water_access=.85 if night else (.10 if day else .35),
                 temperature_k=d['temperature_k'] if night else (362 if day else d['temperature_k'] - 12))
    elif sc == 'neptune':
        d.update(wave_m=round(d['wave_m'] * 2.5, 1), depth_km=3, water_access=.10 if night else .25,
                 temperature_k=d['temperature_k'] + 20, vent='None')
    return d

def facts_for():
    s = SC()
    return [(a, s['surface'] if a == 'Surface' else s['atmosphere'] if a == 'Atmosphere' else b, c) for a, b, c in FACTS]

def mineral_profile(rd):
    sc, site = st.session_state.get('scenario', 'water'), rd.get('site_name', '')
    night = SITES.get(site, {}).get('region') == 'night_side'
    if sc == 'rocky': return 'ice' if night else 'rock'
    if sc == 'neptune': return 'gas'
    return SITE_MIN.get(site, 'ocean')

def hav(la1, lo1, la2, lo2):
    a1, b1, a2, b2 = map(math.radians, (la1, lo1, la2, lo2))
    a = math.sin((a2 - a1) / 2) ** 2 + math.cos(a1) * math.cos(a2) * math.sin((b2 - b1) / 2) ** 2
    return R_PLANET * 2 * math.asin(math.sqrt(a))

def box(cls, title, rows=(), note="", color=None):
    h = f'<div class="box {cls}"><div style="color:{color or C["aqua"]};font-size:1.1rem;font-weight:bold;margin-bottom:10px">{title}</div>'
    for label, val, col in rows:
        h += f'<div style="display:flex;justify-content:space-between;margin-bottom:8px"><span>{label}:</span><b style="color:{col}">{val}</b></div>'
    if note:
        h += f'<div style="margin-top:8px;padding:8px;background:rgba(0,212,200,.08);border-radius:6px"><b style="color:#fff">{note}</b></div>'
    st.markdown(h + '</div>', unsafe_allow_html=True)

def tbox(cls, title, rows, note="", color=None):
    h = f'<div class="box {cls}"><div style="color:{color or C["aqua"]};font-size:1.1rem;font-weight:bold;margin-bottom:10px">{title}</div>'
    for a, b, c, bc, cc in rows:
        h += (f'<div style="display:flex;justify-content:space-between;padding:5px 0;border-bottom:1px solid rgba(0,212,200,.1)">'
              f'<span style="color:{C["teal"]};flex:1">{a}</span><b style="color:{bc};flex:1;text-align:center">{b}</b>'
              f'<b style="color:{cc};flex:1;text-align:right">{c}</b></div>')
    if note:
        h += f'<div style="margin-top:10px;padding:10px;background:rgba(255,179,71,.08);border-radius:6px"><b style="color:#fff">{note}</b></div>'
    st.markdown(h + '</div>', unsafe_allow_html=True)

def hr():
    st.write("---")

def tier_color(v, hi, mid, lo):
    return C['green'] if v >= hi else C['aqua'] if v >= mid else C['amber'] if v >= lo else C['coral']

def make_site(lat, lon, label):
    name = f"{label} ({lat:.1f}°, {lon:.1f}°)"
    a = abs(lat)
    ill, wa, w, t, v = (65.0, .99, 4.0, 285, 'Nearby') if a < 15 else (45.0, .95, 7.0, 255, 'None') if a < 40 else (20.0, .85, 10.0, 200, 'None')
    SITES[name] = S(lat, lon, 'custom', ill, wa, w, t, 60.0, 'yes', v, 'Dynamically generated ocean site.')
    return name

# ============================================================================
# SCIENCE ENGINE
# ============================================================================
def compute_delta_v():
    v_esc = 11.186 * math.sqrt(5.6 / 1.73)  # km/s planetary escape velocity
    return {'dv_earth': 44000.0, 'planet_escape_kms': round(v_esc, 1), 'travel_time_days': 120 * 365, 'distance_ly': DIST_LY}

def climate_model(illum):
    t = (30.0 if illum >= 80 else 10.0 if illum >= 40 else -40.0 if illum >= 10 else -120.0) + SC()['t_shift']
    return {'temperature_c': t, 'pressure_atm': SC()['pressure'], 'radiation_msv_year': SC()['rad'][0],
            'source': f"JWST NIRISS / {SC()['model'].lower()} climate models"}

def seasonal_illumination(base, year):
    drift = 2.0 * math.sin(2 * math.pi * ((year - 2026) % 5) / 5.0)  # quiet star: small flare flicker
    return max(0.0, min(100.0, base + drift))

def jwst_distance(lat, lon):
    return {'distance_km': round(hav(0, 0, lat, lon), 1), 'observation_year': 2025,
            'observation_site': 'JWST L2 Halo Orbit'}

def flare_risk(month):
    ls = (month / 12) * 360
    if 90 <= ls <= 270:
        return {'Ls': round(ls, 1), 'risk': 'HIGH', 'color': C['coral']}
    return {'Ls': round(ls, 1), 'risk': 'LOW', 'color': C['green']}

def flare_calendar():
    return pd.DataFrame([{'Month': m, 'Ls (°)': flare_risk(m)['Ls'], 'Risk': flare_risk(m)['risk']} for m in range(1, 13)])

def vent_probability(lat, lon):
    best = min(((hav(lat, lon, v[0], v[1]), n) for n, v in VENTS.items()))
    d, name = best
    p = .95 if d < 30 else .60 if d < 100 else .25 if d < 300 else .05
    p = round(p * SC()['vent_mult'], 2)
    return {'probability': p, 'nearest_vent': name, 'distance_km': round(d, 1)}

def best_transit_window():
    w = next((x for x in LAUNCH_WINDOWS if x['year'] >= 2050), LAUNCH_WINDOWS[1])
    return {'launch_year': w['year'], 'arrival_year': w['arrival'], 'travel_years': w['travel_years'], 'tech': w['tech']}

def diurnal_swing(rd):
    base, amp = rd.get('temperature_k', 280), 3.0  # tidally locked: tiny libration swing
    hours = np.linspace(0, 593.8, 100)  # 24.74 days
    return pd.DataFrame({'Hour': hours, 'Temperature (K)': base - amp * np.cos(2 * np.pi * hours / 593.8)})

def atmosphere_warning(rd):
    ill = rd.get('illumination_pct', 50)
    scn = st.session_state.get('scenario', 'water')
    if scn == 'rocky':
        return {'level': 'THIN N2/CO2 — NOT BREATHABLE', 'pct': .7, 'color': C['coral'], 'action': 'Pressurized habitat and full EVA suits required'}
    if scn == 'neptune':
        return {'level': 'H/He ENVELOPE — CRUSHING PRESSURE & WINDS', 'pct': .9, 'color': C['coral'], 'action': 'Sealed aerostat gondola only; no surface access'}
    if ill >= 40:
        return {'level': 'UNKNOWN — POSSIBLY N2-RICH & HUMID', 'pct': .5, 'color': C['amber'],
                'action': 'Bring sealed air supply; expect salt spray and corrosion'}
    if ill >= 10:
        return {'level': 'COLD, ICE-FOG PRONE', 'pct': .7, 'color': C['coral'], 'action': 'Heated hull and full EVA suits required'}
    return {'level': 'FROZEN / COLLAPSED ATMOSPHERE', 'pct': .9, 'color': C['coral'], 'action': 'Submerged habitat mandatory'}

def biosignature_probability(rd):
    p = BIOSIGNATURES.get(rd.get('site_name', ''), .15) * SC()['bio']
    tier, note = (('VERY HIGH', 'Strong candidate — JWST atmosphere hints + ocean.') if p >= .75 else
                  ('HIGH', 'Good candidate — orbital observations.') if p >= .55 else
                  ('MODERATE', 'Possible — needs in-situ sampling.') if p >= .35 else
                  ('LOW', 'Unlikely — no clear biosignatures.'))
    return {'probability_pct': round(p * 100, 1), 'tier': tier, 'color': tier_color(p, .75, .55, .35), 'note': note}

def jwst_feed():
    return {'observation_year': 2025, 'spectral_features': 'Tentative hints only', 'atmosphere_status': SC()['atmosphere'],
            'co2_level': 'Not detected', 'water_vapor': 'Possible (low confidence)', 'methane': 'Not detected',
            'last_update': 'JWST Cycle 3 (2025)', 'note': '🛰️ JWST continues observing LHS 1140 b'}

def mineral_resources(rd):
    res = []
    for name, ab in MIN[mineral_profile(rd)]:
        tier = 'ABUNDANT' if ab >= .7 else 'COMMON' if ab >= .5 else 'PRESENT' if ab >= .3 else 'TRACE'
        res.append({'mineral': name, 'abundance_pct': round(ab * 100, 1), 'abundance': ab, 'tier': tier,
                    'color': tier_color(ab, .7, .5, .3)})
    return res

def mining_value(minerals):
    score = 0
    for m in minerals:
        n = m['mineral'].lower()
        k = 4.0 if ('h2o' in n) else 3.5 if 'organic' in n else 2.5 if ('sulfide' in n or 'manganese' in n) else 2.0 if ('salt' in n or 'brine' in n) else 3.0 if 'hydrogen' in n else 2.0 if any(x in n for x in ('silicate', 'iron', 'methane', 'carbonate')) else 1.0
        score += m['abundance'] * k
    v, c = (('HIGH — Excellent for ISRU + hull construction', C['green']) if score >= 7 else
            ('GOOD — Good mix for local manufacturing', C['aqua']) if score >= 4.5 else
            ('MODERATE — Selective extraction needed', C['amber']) if score >= 2.5 else
            ('LOW — Import most materials', C['coral']))
    return {'score': round(score, 2), 'value': v, 'color': c}

def night_sky(rd):
    bump = .05 if rd.get('illumination_pct', 50) < 20 else 0
    return [{'object': n, 'visibility': v, 'description': d, 'probability': round(min(1, p + bump), 2)} for n, v, d, p in NIGHT_SKY]

# ============================================================================
# SCORING
# ============================================================================
def _scores(d, ill):
    w, t, dp, v = d['wave_m'], d['temperature_k'], d['depth_km'], d['vent']
    return {'illumination': round(5 * ill / 100, 2), 'water_access': round(5 * d['water_access'], 2),
            'wave_safety': 5.0 if w <= 3 else 4.5 if w <= 6 else 3.0 if w <= 12 else 1.0,
            'temperature': 5.0 if 250 <= t <= 310 else 3.5 if 200 <= t <= 320 else 2.0,
            'depth': 5.0 if dp >= 50 else 4.0 if dp >= 20 else 2.5,
            'comms': {'yes': 5.0, 'partial': 3.0}.get(d['earth_visibility'], 1.0),
            'vent_access': 5.0 if v == 'Excellent' else 4.0 if v == 'Nearby' else 2.0}

def _rate(p):
    return ('Excellent', '🌟') if p >= 80 else ('Good', '👍') if p >= 65 else ('Moderate', '👌') if p >= 50 else ('Limited', '⚠️') if p >= 35 else ('Poor', '❌')

def _quick_static_estimate(d):
    d = adapt_site(d)
    p = round(sum(v * WEIGHTS[k] for k, v in _scores(d, d['illumination_pct']).items()) / 5 * 100, 1)
    return {'suitability': p, 'rating': _rate(p)[0], 'rating_emoji': _rate(p)[1]}

def compute_display_score(rd):
    raw, w, t = rd.get('suitability_percentage', 0), rd.get('wave_m', 0), rd.get('temperature_k', 280)
    disp, reason = raw, None
    if st.session_state.get('scenario') == 'neptune':
        disp, reason = min(raw, 35.0), "No solid/liquid surface (Mini-Neptune) — floating base not viable; aerostat only"
    elif w > 12: disp, reason = min(raw, 30.0), f"{SC()['terrain']} {w:.1f} {SC()['unit']} > 12 {SC()['unit']} — {SC()['limit']}"
    elif t < 200: disp, reason = min(raw, 35.0), f"Temperature {t:.0f}K < 200K — " + ("Ice-locked, icebreaker hull required" if st.session_state.get('scenario', 'water') == 'water' else SC()['cold_rec'])
    elif t > 320: disp, reason = min(raw, 40.0), f"Temperature {t:.0f}K > 320K — Extreme heat, cooling impossible"
    capped = disp < raw
    if capped:
        rating, emoji = ('Blocked', '🚫') if disp < 40 else ('High Risk', '🔴') if disp < 60 else ('Limited', '⚠️')
    else:
        rating, emoji = rd.get('rating', 'Unknown'), rd.get('rating_emoji', '⚪')
    return {'display_score': round(disp, 1), 'raw_score': raw, 'display_rating': rating, 'display_emoji': emoji,
            'is_capped': capped, 'cap_reason': reason, 'not_feasible': bool(reason)}

def estimate_cost_range(rd):
    ill, w, wa, t, v = rd.get('illumination_pct', 50), rd.get('wave_m', 6), rd.get('water_access', .9), rd.get('temperature_k', 280), rd.get('vent', 'None')
    base = (560000.0 + 120000.0) * SC()['cost']
    if ill < 50: base += 200000.0
    if w > 6: base += 60000.0
    if wa > .9: base -= 80000.0
    if t < 200: base += 150000.0
    if v in ('Nearby', 'Excellent'): base -= 80000.0
    extras = []
    if w > 8: extras.append(f"{SC()['mid_fix_short']} (~$60T)")
    if ill < 60: extras.append("Nuclear power supplement (~$100T)")
    if rd.get('earth_visibility') == 'no': extras.append("Relay satellite (~$150T)")
    if v == 'None': extras.append("Surface-only power + heat plant (~$120T)")
    return {'low_billion': round(base * .7, 1), 'mid_billion': round(base, 1), 'high_billion': round(base * 1.3, 1),
            'excludes': extras or ['Crew transport', 'Contingency']}

def generate_recommendation_strategy(rd):
    ill, wa, w, t, v = rd.get('illumination_pct', 0), rd.get('water_access', 0), rd.get('wave_m', 0), rd.get('temperature_k', 280), rd.get('vent', 'None')
    score = rd.get('suitability_percentage', 0)
    R = {'immediate_actions': [], 'short_term_actions': [], 'long_term_actions': []}
    def add(b, txt, pr, cost): R[b].append({'text': txt, 'priority': pr, 'cost': cost})
    inv = 'High'
    if ill < 30: add('immediate_actions', f'🚨 ILLUMINATION {ill:.0f}% — Nuclear reactor MANDATORY.', 'Critical', '💸' * 5); inv = 'Extreme'
    elif ill < 50: add('short_term_actions', f'☀️ Illumination {ill:.0f}% — Hybrid solar+nuclear.', 'High', '💸' * 4); inv = 'Very High'
    else: add('immediate_actions', f'✅ Illumination {ill:.0f}% — Solar viable.', 'Low', '💸')
    s = SC()
    wn = s['names'].get('water_access', 'Water access')
    if wa < .5: add('immediate_actions', f'💧 {wn} {wa:.0%} — {s["water_low"]}.', 'High', '💸' * 4)
    elif wa > .8: add('immediate_actions', f'✅ {wn} {wa:.0%} — {s["water_high"]}.', 'Low', '💸')
    else: add('short_term_actions', f'💧 {wn} {wa:.0%} — {s["water_mid"]}.', 'Medium', '💸💸')
    if st.session_state.get('scenario') == 'neptune':
        add('immediate_actions', '🚨 NO SOLID/LIQUID SURFACE — Floating base not viable. Use a sealed aerostat in the cloud layer.', 'Critical', '💸' * 5)
    if w > 12: add('immediate_actions', f'🚨 {s["terrain"].upper()} {w:.1f} {s["unit"]} — {s["fail"]}. SITE BLOCKED.', 'Critical', '💸' * 5)
    elif w > 8: add('short_term_actions', f'🌊 {s["terrain"]} {w:.1f} {s["unit"]} — {s["mid_fix"]}.', 'High', '💸💸💸')
    else: add('immediate_actions', f'✅ {s["terrain"]} {w:.1f} {s["unit"]} — Stable for a {s["platform"].lower()}.', 'Low', '💸')
    if v in ('Nearby', 'Excellent'): add('immediate_actions', s['vent_good'], 'Low', '💸')
    else: add('short_term_actions', s['vent_bad'], 'Medium', '💸💸💸')
    if t < 200: add('immediate_actions', f'❄️ Temperature {t:.0f}K — {SC()["cold_rec"]}.', 'Critical', '💸' * 4)
    elif 250 <= t <= 310: add('immediate_actions', f'✅ Temperature {t:.0f}K — Habitable band.', 'Low', '💸')
    else: add('short_term_actions', f'🌡️ Temperature {t:.0f}K — Thermal control needed.', 'Medium', '💸💸')
    add('long_term_actions', SC()['plan'], 'Medium', '💸💸💸')
    add('long_term_actions', SC()['plan2'], 'High', '💸' * 4)
    crit = sum(1 for a in R['immediate_actions'] if a['priority'] == 'Critical')
    band, emoji = _rate(score)
    if crit >= 3: feas, risk = '❌ Poor - Multiple critical hazards', 'Very High'
    elif crit >= 1: feas, risk = '👌 Moderate - One critical issue', 'High'
    else: feas, risk = f'{emoji} {band}', {'Excellent': 'Low', 'Good': 'Low', 'Moderate': 'Medium'}.get(band, 'High')
    R.update(investment_required=inv, overall_feasibility=feas, risk_level=risk, critical_action_count=crit)
    return R

# ============================================================================
# FEATURE HELPERS
# ============================================================================
def water_production_estimate(rd, seawater_kg=5000.0):
    wa = rd.get('water_access', 0.0)
    liters = seawater_kg * SC()['recovery'] * wa
    return {'water_l_day': round(liters, 1), 'seawater_kg_day': seawater_kg, 'recovery': round(SC()['recovery'] * wa, 3),
            'crew_supported': round(liters / 150.0, 1), 'viable': liters > 100.0}

def radiation_shield_estimate(rd, target=50.0):
    surface, atten, avail_m = SC()['rad']
    depth = 0.0 if target >= surface else atten * math.log(surface / target)
    avail = avail_m if avail_m else rd.get('depth_km', 5.0) * 1000
    vent = rd.get('vent') in ('Nearby', 'Excellent')
    return {'surface_msv_year': surface, 'target_msv_year': target, 'depth_needed_m': round(depth, 2),
            'water_available_m': round(avail, 0), 'can_submerge': avail >= depth, 'has_vent_shield': vent,
            'recommendation': (SC()['shield_msg'].format(d=f'{depth:.2f}')
                               if avail >= depth else 'Cover too shallow for shielding.')}

def generate_wave_profile(rd, length_km=2.0, points=200):
    h = rd.get('wave_m', 3.0)
    np.random.seed(int(hashlib.md5(rd.get('site_name', '').encode()).hexdigest(), 16) % 2 ** 32)
    x = np.linspace(0, length_km, points)
    y = (h / 2) * (np.sin(2 * np.pi * x / .12) + .5 * np.sin(2 * np.pi * x / .05 + 1)) + np.random.normal(0, h * .05, points)
    scn = st.session_state.get('scenario', 'water')
    if scn == 'rocky':
        y = np.tan(np.radians(max(h, .1))) * x * 100 + np.random.normal(0, 6, points)
    elif scn == 'neptune':
        y = (h * 2) * (np.sin(2 * np.pi * x / .5) + .5 * np.sin(2 * np.pi * x / .18 + 2)) + np.random.normal(0, h * .3, points)
    return pd.DataFrame({'Distance (km)': x, 'Sea Surface (m)': y})

def generate_sun_frames(illum, temp_k, n=60):
    return [{'frame': i, 'hour': round(i / n * 593.8, 1), 'sun_angle_deg': round(i / n * 4.0, 1),
             'illumination_pct': round(illum, 1), 'temperature_c': round(temp_k - 273.15, 1)} for i in range(n)]

# ============================================================================
# AUTO-GENERATED MAP BASEMAP
# ============================================================================
def _build_lhs1140b_basemap(path="lhs1140b_bw.jpg", w=2048, h=1024):
    """Create an artistic LHS 1140 b ocean-world basemap if the jpg is missing.
    Saves it to disk so it is reused on subsequent runs."""
    if Path(path).exists():
        return path

    np.random.seed(1140)
    yy, xx = np.mgrid[0:h, 0:w]
    lon = (xx / w) * 360.0 - 180.0          # -180..180
    lat = 90.0 - (yy / h) * 180.0           # 90..-90

    # Substellar point: warm eyeball ocean centred at (lon=70, lat=5)
    sub_lon, sub_lat = 70.0, 5.0
    dlon = np.radians(lon - sub_lon)
    ang = np.arccos(np.clip(
        np.sin(np.radians(lat)) * np.sin(np.radians(sub_lat)) +
        np.cos(np.radians(lat)) * np.cos(np.radians(sub_lat)) * np.cos(dlon), -1, 1))
    heat = np.exp(-(ang / 0.85) ** 2)       # 1 at substellar, →0 at night side

    def fbm(seed, octaves=5):
        r = np.random.RandomState(seed)
        out = np.zeros((h, w)); amp = 1.0; tot = 0.0
        for o in range(octaves):
            f = 2 ** o
            small = r.rand(max(2, f), max(2, f)) * 2 - 1
            big = np.array(Image.fromarray(((small + 1) * 127.5).astype(np.uint8))
                           .resize((w, h), Image.BICUBIC)) / 127.5 - 1
            out += big * amp; tot += amp; amp *= 0.5
        return out / tot
    currents = fbm(7, 5)
    clouds   = fbm(21, 4)

    deep = np.array([2, 10, 20], dtype=float)
    mid  = np.array([0, 60, 80], dtype=float)
    warm = np.array([0, 150, 160], dtype=float)
    ice  = np.array([190, 230, 240], dtype=float)

    t = np.clip(heat + 0.25 * currents, 0, 1)
    img = (deep[None, None, :] * (1 - t)[..., None] +
           mid[None, None, :] * (t * (1 - t))[..., None] * 2 +
           warm[None, None, :] * (t ** 2)[..., None])
    img = np.clip(img, 0, 255)

    night = (heat < 0.12).astype(float)[..., None]
    img = img * (1 - 0.55 * night) + ice[None, None, :] * (0.55 * night)
    img = np.clip(img + (clouds[..., None] * 22.0) * np.clip(heat[..., None], 0.2, 1.0), 0, 255)

    vx = np.linspace(-1, 1, w)[None, :]
    vy = np.linspace(-1, 1, h)[:, None]
    vign = np.clip(1.15 - 0.6 * (vx ** 2 + vy ** 2), 0.25, 1.0)
    img = img * vign[..., None]

    pil = Image.fromarray(img.astype(np.uint8), mode="RGB").filter(ImageFilter.GaussianBlur(1.2))
    grain = (np.random.RandomState(3).randn(h, w, 1) * 4.0)
    pil = Image.fromarray(np.clip(np.array(pil, dtype=float) + grain, 0, 255).astype(np.uint8))

    dr = ImageDraw.Draw(pil, "RGBA")
    for lo in range(-180, 181, 30):
        x = int((lo + 180) / 360 * w)
        dr.line([(x, 0), (x, h)], fill=(0, 212, 200, 28), width=1)
    for la in range(-60, 61, 30):
        y = int((90 - la) / 180 * h)
        dr.line([(0, y), (w, y)], fill=(0, 212, 200, 28), width=1)

    try:
        pil.save(path, format="JPEG", quality=92)
    except Exception:
        pass
    return path

# ============================================================================
# MEMORY REPOSITORY
# ============================================================================
class MemoryRepository:
    def __init__(self, db_path="lhs1140b_memory.db"):
        self.db_path = db_path
        with sqlite3.connect(db_path) as c:
            c.execute("""CREATE TABLE IF NOT EXISTS analysis_memory (id INTEGER PRIMARY KEY AUTOINCREMENT,
                query TEXT NOT NULL, query_hash TEXT NOT NULL, result_summary TEXT, success INTEGER,
                execution_time REAL, parameters TEXT, timestamp TEXT, embedding BLOB)""")

    def store_analysis(self, query, summary, success, exec_time, params):
        with sqlite3.connect(self.db_path) as c:
            c.execute("""INSERT INTO analysis_memory (query, query_hash, result_summary, success, execution_time,
                parameters, timestamp, embedding) VALUES (?,?,?,?,?,?,?,?)""",
                      (query, hashlib.md5(query.lower().encode()).hexdigest(), summary, 1 if success else 0,
                       exec_time, json.dumps(params), datetime.now().isoformat(), pickle.dumps([])))

    def get_all_analyses(self, limit=20):
        with sqlite3.connect(self.db_path) as c:
            rows = c.execute("SELECT * FROM analysis_memory ORDER BY timestamp DESC LIMIT ?", (limit,)).fetchall()
        return [{'query': r[1], 'result_summary': r[3], 'success': bool(r[4]), 'execution_time': r[5],
                 'parameters': json.loads(r[6]) if r[6] else {}, 'timestamp': r[7]} for r in rows]

    def get_analysis_stats(self):
        with sqlite3.connect(self.db_path) as c:
            tot = c.execute("SELECT COUNT(*) FROM analysis_memory").fetchone()[0]
            ok = c.execute("SELECT COUNT(*) FROM analysis_memory WHERE success = 1").fetchone()[0]
        return {'total_analyses': tot, 'successful_analyses': ok, 'success_rate': ok / tot if tot else 0}

    def clear_all(self):
        with sqlite3.connect(self.db_path) as c:
            c.execute("DELETE FROM analysis_memory")

# ============================================================================
# ANALYSIS STRATEGY
# ============================================================================
class LhsSiteAnalysisStrategy(ABC):
    def __init__(self, region="terminator"):
        self.region = region

    def analyse(self, site_name: str, params: Dict) -> Dict:
        d = adapt_site(SITES.get(site_name) or S(0, 0, 'unknown', 50, .5, 15, 250, 5, 'partial', 'None', 'Unknown site'))
        year = params.get('mission_year', 2050)
        ill = seasonal_illumination(d['illumination_pct'], year)
        sc = _scores(d, ill)
        total = sum(sc[k] * WEIGHTS[k] for k in WEIGHTS)
        pct = round(total / 5 * 100, 1)
        rating, emoji = _rate(pct)
        src = {'illumination': f'JWST NIRISS (Year {year})', 'water_access': f"{SC()['model']} models", 'wave_safety': f"{SC()['terrain']} models",
               'temperature': 'JWST + climate models', 'depth': 'Interior structure models', 'comms': 'Geometry', 'vent_access': f"{SC()['vent_title'].title()} models"}
        vals = {'illumination': f"{ill:.0f}%", 'water_access': f"{d['water_access']:.0%}", 'wave_safety': f"{d['wave_m']:.1f} {SC()['unit']}",
                'temperature': f"{d['temperature_k']:.0f}K", 'depth': f"{d['depth_km']:.0f} km",
                'comms': d['earth_visibility'].capitalize(), 'vent_access': d['vent']}
        return {
            'success': True, 'scores': sc, 'weighted_score': total, 'max_possible_score': 5.0,
            'details': {k: {'score': sc[k], 'value': vals[k], 'weight': WEIGHTS[k], 'source': src[k]} for k in WEIGHTS},
            'suitability_percentage': pct, 'base_percentage': pct, 'rating': rating, 'rating_emoji': emoji,
            'location': f"{site_name} ({d['lat']:.4f}, {d['lon']:.4f})", 'site_name': site_name, 'region': self.region,
            'lat': d['lat'], 'lon': d['lon'], 'illumination_pct': ill, 'water_access': d['water_access'],
            'wave_m': d['wave_m'], 'temperature_k': d['temperature_k'], 'depth_km': d['depth_km'],
            'earth_visibility': d['earth_visibility'], 'vent': d['vent'], 'mission_year': year, 'notes': d['notes'],
            'analysis_method': f"LHS 1140 b: JWST + {SC()['model'].lower()} models", 'scenario': st.session_state.get('scenario', 'water'),
        }

# ============================================================================
# SESSION STATE
# ============================================================================
def init_session_state():
    defaults = {'analysis_history': [], 'region': 'terminator', 'selected_site_name': 'Twilight Equatorial Sea',
                'current_results': None, 'mission_year': 2050, 'show_system': False, 'compare_mode': False,
                'water_seawater_kg': 5000.0, 'radiation_target_msv': 50.0, 'show_vents': False,
                'show_biosignatures': False, 'show_minerals': False, 'scenario': 'water'}
    if 'memory_repo' not in st.session_state:
        st.session_state.memory_repo = MemoryRepository()
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)

def render_randomizer():
    st.markdown(f'<div style="color:{C["teal"]};font-family:Courier New,monospace;letter-spacing:2px;font-size:.9rem;'
                f'margin-bottom:10px;text-align:center">🎲 SURPRISE ME</div>', unsafe_allow_html=True)
    if st.button(SC()['rand'], use_container_width=True):
        st.session_state.selected_site_name = make_site(np.random.uniform(-30, 30), np.random.uniform(-180, 180), "Random Site")
        st.session_state.current_results = None
        st.rerun()

# ============================================================================
# MAP
# ============================================================================
def render_map(params, region):
    st.subheader(f"🌊 {region.replace('_', ' ').title()} LHS 1140 b Site Map")
    sel = SITES.get(st.session_state.selected_site_name)
    center = [sel['lat'], sel['lon']] if sel else [0.0, 0.0]
    dark = "<style>.leaflet-container{background:#020b14 !important;}</style>"

    basemap_path = _build_lhs1140b_basemap("lhs1140b_bw.jpg")

    try:
        with open(basemap_path, "rb") as f:
            uri = "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()
        m = folium.Map(location=center, zoom_start=3, tiles=None)
        folium.raster_layers.ImageOverlay(image=uri, bounds=[[-90, -180], [90, 180]], opacity=1.0, interactive=False).add_to(m)
        m.get_root().html.add_child(folium.Element(
            "<style>.leaflet-image-layer{filter:contrast(120%) brightness(80%) sepia(100%) hue-rotate(140deg) saturate(300%);"
            "mix-blend-mode:screen;}.leaflet-container{background:#020b14 !important;}</style>"))
    except Exception:
        st.warning("⚠️ Could not load basemap. Using blank ocean canvas.")
        m = folium.Map(location=center, zoom_start=3, tiles=None)
        m.get_root().html.add_child(folium.Element(dark))

    def circle(lat, lon, color, radius, popup, dash=None, op=.2):
        folium.CircleMarker(location=[lat, lon], radius=radius, color=color, fill=True, fill_color=color,
                            fill_opacity=op, weight=2, dash_array=dash, popup=popup, tooltip=popup).add_to(m)

    if st.session_state.show_system:
        for name, (lat, lon, desc, prob) in LHS_SYSTEM.items():
            if name != "LHS 1140 b":
                circle(lat, lon, C['teal'], 30 * prob, f"<b>🌟 {name}</b><br>{desc}", '5,5', .25)
    if st.session_state.show_vents:
        for name, (lat, lon, tier) in VENTS.items():
            circle(lat, lon, C['aqua'] if tier == 'High' else C['teal'] if tier == 'Moderate' else C['amber'],
                   40 if tier == 'High' else 25 if tier == 'Moderate' else 15, f"<b>🔥 {name}</b><br>Vent probability: {tier}")
    if st.session_state.show_biosignatures:
        for n, p in BIOSIGNATURES.items():
            p = p * SC()['bio']
            if n in SITES:
                circle(SITES[n]['lat'], SITES[n]['lon'], tier_color(p, .75, .55, .35),
                       40 if p >= .75 else 30 if p >= .55 else 22, f"<b>🧬 {n}</b><br>Biosignature: {p * 100:.0f}%")
    if st.session_state.show_minerals:
        for n, d in SITES.items():
            if d['region'] != 'custom':
                circle(d['lat'], d['lon'], C['amber'], 35, f"<b>💎 {n}</b>", '3,3', .15)
    for name, d in SITES.items():
        if d['region'] != region:
            continue
        s = _quick_static_estimate(d)['suitability']
        folium.Marker([d['lat'], d['lon']], popup=f"<b>{name}</b><br>Score: {s:.0f}%<br>Illum: {d['illumination_pct']}%",
                      tooltip=f"{name}: {s:.0f}%",
                      icon=folium.Icon(color='green' if s >= 80 else 'lightgreen' if s >= 65 else 'orange' if s >= 50 else 'red',
                                       icon='star', prefix='fa')).add_to(m)
    if sel:
        folium.Marker([sel['lat'], sel['lon']], popup=f"<b>🎯 {st.session_state.selected_site_name}</b>",
                      icon=folium.Icon(color='blue', icon='crosshairs', prefix='fa')).add_to(m)
    try:
        Fullscreen(position='topleft').add_to(m)
        MousePosition(position='bottomleft', prefix='LHS 1140 b Coords: ').add_to(m)
    except Exception:
        pass
    md = st_folium(m, width=None, height=500, use_container_width=True)
    if md and md.get('last_clicked'):
        name = make_site(md['last_clicked']['lat'], md['last_clicked']['lng'], "Custom Site")
        if st.session_state.selected_site_name != name:
            st.session_state.selected_site_name = name
            st.rerun()
    st.markdown(f'<div class="box trek" style="text-align:center"><a href="https://science.nasa.gov/exoplanet-catalog/lhs-1140-b/" '
                f'target="_blank" style="color:{C["teal"]};font-weight:bold;text-decoration:none">'
                f'🌊 Open NASA Exoplanet Catalog (LHS 1140 b) ↗</a></div>', unsafe_allow_html=True)

# ============================================================================
# SIDEBAR
# ============================================================================
def render_region_switcher():
    st.markdown(f'<div style="text-align:center;margin:10px 0;color:{C["teal"]};font-family:Courier New,monospace;'
                f'letter-spacing:3px;font-size:.9rem">🌊 SELECT LHS 1140 b OCEAN REGION</div>', unsafe_allow_html=True)
    r = SC()['regions']
    opts = [('terminator', r[0], 'Twilight Equatorial Sea'), ('night_side', r[1], 'Antistellar Ice Shelf'),
            ('day_side', r[2], 'Substellar Eyeball Ocean')]
    for col, (key, label, site) in zip(st.columns(3), opts):
        with col:
            if st.button(label, use_container_width=True, type="primary" if st.session_state.region == key else "secondary"):
                st.session_state.region, st.session_state.selected_site_name = key, site
                st.session_state.current_results = None
                st.rerun()
    return st.session_state.region

def render_sidebar(region):
    with st.sidebar:
        st.markdown(f"""<div style="text-align:center;padding:10px 0"><div style="font-size:2.2rem;font-family:'Courier New',monospace;
            background:linear-gradient(90deg,#00d4c8,#4df0ff,#fff);-webkit-background-clip:text;-webkit-text-fill-color:transparent;
            font-weight:900;letter-spacing:3px">LHS 1140</div><div style="color:#00d4c8;font-size:.75rem;font-family:'Courier New',monospace;
            letter-spacing:4px">🌊 b · {region.replace('_', ' ').upper()}</div><div class="cyber-divider"></div></div>""", unsafe_allow_html=True)
        render_randomizer()
        st.divider()
        st.markdown(f'<div style="color:{C["amber"]};font-family:Courier New,monospace;letter-spacing:2px;font-size:.9rem">🪐 PLANET SCENARIO</div>', unsafe_allow_html=True)
        keys = list(SCEN.keys())
        pick = st.radio("Planet Scenario", keys, index=keys.index(st.session_state.scenario), format_func=lambda k: SCEN[k]['label'],
                        label_visibility="collapsed", key="scenario_radio")
        if pick != st.session_state.scenario:
            st.session_state.scenario = pick
            st.session_state.current_results = None
            st.rerun()
        st.caption(SCEN[pick]['status'])
        st.caption("Site names are shared across scenarios; 'sea' = surface or cloud-deck region in the other scenarios.")
        st.divider()
        st.markdown(f'<div style="color:{C["teal"]};font-family:Courier New,monospace;letter-spacing:2px;font-size:.9rem">🌊 SITE SELECTOR</div>', unsafe_allow_html=True)
        names = [k for k, v in SITES.items() if v['region'] == region]
        st.info(f"Showing {len(names)} candidate sites")
        idx = names.index(st.session_state.selected_site_name) if st.session_state.selected_site_name in names else 0
        quick = st.selectbox("Select Site", names, index=idx)
        if st.button("⚡ GO TO SITE", use_container_width=True):
            st.session_state.selected_site_name = quick
            st.rerun()
        st.divider()
        st.markdown(f'<div style="color:{C["aqua"]};font-family:Courier New,monospace;letter-spacing:2px;font-size:.9rem">🛰️ LHS 1140 SYSTEM OVERLAY</div>', unsafe_allow_html=True)
        st.session_state.show_system = st.toggle("Show LHS 1140 System (planets b, c)", value=st.session_state.show_system,
                                                 help="Overlay the known planets in the LHS 1140 system.")
        st.caption("Teal dashed = other planets.")
        st.session_state.show_vents = st.toggle("🔥 Show Hydrothermal Vent Map", value=st.session_state.show_vents,
                                                help="Overlay seafloor vent probability zones.")
        st.caption("Aqua = high · Teal = moderate · Amber = low.")
        st.session_state.show_biosignatures = st.toggle("🧬 Show Biosignature Probability Map", value=st.session_state.show_biosignatures,
                                                        help="Overlay biosignature hotspots.")
        st.caption("Green = very high · Aqua = high.")
        st.session_state.show_minerals = st.toggle("💎 Show Mineral Resource Map", value=st.session_state.show_minerals,
                                                   help="Overlay mineral-rich zones.")
        st.caption("Amber dashed circles = mineral-rich zones.")
        st.divider()
        st.markdown(f'<div style="color:{C["teal"]};font-family:Courier New,monospace;letter-spacing:2px;font-size:.9rem">📅 MISSION YEAR</div>', unsafe_allow_html=True)
        year = st.slider("Mission Year", 2030, 2200, 2050, step=10)
        st.session_state.mission_year = year
        st.caption("LHS 1140 b is likely tidally locked — no seasonal drift.")
        st.divider()
        st.markdown(f'<div style="color:{C["teal"]};font-family:Courier New,monospace;letter-spacing:2px;font-size:.9rem">🧠 MEMORY</div>', unsafe_allow_html=True)
        stats = st.session_state.memory_repo.get_analysis_stats()
        c1, c2 = st.columns(2)
        c1.metric("Analyses", stats['total_analyses'])
        c2.metric("Success", f"{stats['success_rate'] * 100:.0f}%")
        if st.button("🗑️ CLEAR MEMORY", use_container_width=True):
            st.session_state.memory_repo.clear_all()
            try: Path("lhs1140b_memory.db").unlink(missing_ok=True)
            except Exception: pass
            st.session_state.analysis_history, st.session_state.current_results = [], None
            st.session_state.memory_repo = MemoryRepository()
            st.success("Memory cleared!")
            st.rerun()
        return {'radius': 10000, 'mission_year': year, 'scenario': st.session_state.scenario}

# ============================================================================
# QUERY & RESULTS
# ============================================================================
def render_query_interface(params, region):
    st.subheader("💬 Analyse LHS 1140 b Site")
    query = st.text_area("Describe your analysis goal:", placeholder="e.g., Evaluate this site for a permanent floating base", height=100)
    c1, c2, _ = st.columns([1, 1, 2])
    go_btn = c1.button("🌊 ANALYSE SITE", type="primary", use_container_width=True)
    if c2.button("🧹 CLEAR", use_container_width=True):
        st.session_state.current_results = None
        st.rerun()
    if go_btn:
        with st.spinner(f"🌊 Scoring against JWST / {SC()['model'].lower()} criteria..."):
            t0 = time.time()
            result = LhsSiteAnalysisStrategy(region).analyse(st.session_state.selected_site_name, params)
            elapsed = time.time() - t0
            st.session_state.current_results = result
            st.session_state.analysis_history.append(result)
            st.session_state.memory_repo.store_analysis(query or f"Evaluate {st.session_state.selected_site_name}",
                                                        result.get('location', ''), True, elapsed, params)
            st.success(f"✅ Analysis complete in {elapsed:.2f}s")
            st.rerun()

def render_results():
    st.subheader(f"🌊 LHS 1140 b {SC()['base']} Analysis Results")
    rd = st.session_state.current_results
    if not rd:
        st.info("No results yet. Pick a site and click ANALYSE.")
        return
    st.success(f"🌐 **JWST DATA** · {rd['site_name']} · Mission Year: {rd.get('mission_year', 2050)}")
    st.warning(f"🪐 Scenario: {SC()['label']} — {SC()['status']}")
    disp = compute_display_score(rd)
    if disp['is_capped']:
        st.markdown(f'<div class="blocked-score"><div style="color:{C["coral"]};font-size:2.5rem;font-weight:900">'
                    f'{disp["display_score"]}% {disp["display_emoji"]}</div><div style="color:#fff;font-size:.9rem">'
                    f'⚠️ Capped: {disp["cap_reason"]}</div></div>', unsafe_allow_html=True)
    else:
        st.metric("🌊 LHS 1140 b Suitability", f"{rd['suitability_percentage']}%", delta=f"{rd['rating']} {rd['rating_emoji']}")
    cols = st.columns(5)
    for col, (lab, val) in zip(cols, [("Illumination", f"{rd['illumination_pct']:.0f}%"), (SC()['terrain'], f"{rd['wave_m']:.1f} {SC()['unit']}"),
                                      (SC()['names'].get('water_access', 'Water'), f"{rd['water_access']:.0%}"), ("Vents", rd['vent']),
                                      ("Earth Comms", rd['earth_visibility'].capitalize())]):
        col.metric(lab, val)
    hr()
    st.write("**🛰️ Real-Time JWST Tracker**")
    p = jwst_distance(rd['lat'], rd['lon'])
    box('jwst', '🛰️ JWST OBSERVATION POINT', [('Observation Site', p['observation_site'], C['aqua']),
        ('Observation Year', p['observation_year'], C['teal']), ('Distance to this site', f"{p['distance_km']:,.1f} km (projected)", C['green'])])
    hr()
    st.write("**🧬 Biosignature Probability**")
    b = biosignature_probability(rd)
    box('bio', f"🧬 BIOSIGNATURE PROBABILITY: {b['tier']}", [('Probability', f"{b['probability_pct']}%", b['color'])], f"💡 {b['note']}", b['color'])
    hr()
    st.write("**🔬 JWST Atmospheric Data Feed**")
    f = jwst_feed()
    box('feed', f"🔬 JWST ATMOSPHERIC DATA (Year {f['observation_year']})", [
        ('Atmosphere Status', f['atmosphere_status'], C['amber']), ('Spectral Features', f['spectral_features'], C['aqua']),
        ('CO2 Level', f['co2_level'], C['coral']), ('Water Vapor', f['water_vapor'], C['aqua']), ('Methane', f['methane'], C['coral']),
        ('Last Update', f"{f['last_update']} · {f['note']}", C['teal'])], color=C['teal'])
    hr()
    st.write("**💎 Mineral Resource Map**")
    mins = mineral_resources(rd)
    mv = mining_value(mins)
    tbox('mineral', '💎 MINERAL COMPOSITION', [(m['mineral'], m['tier'], f"{m['abundance_pct']}%", m['color'], C['aqua']) for m in mins],
         f"🎯 Extraction Value: {mv['value']}", C['amber'])
    hr()
    st.write("**⚡ Best Transit Window Recommender**")
    w = best_transit_window()
    box('launch', '⚡ OPTIMAL LAUNCH WINDOW', [('Recommended Technology', w['tech'], C['teal']), ('Recommended Launch', w['launch_year'], C['aqua']),
        ('Travel Time', f"{w['travel_years']} years", C['amber']), ('Arrival', w['arrival_year'], C['green'])], color=C['teal'])
    hr()
    dv = compute_delta_v()
    box('dv', '🚀 INTERSTELLAR DELTA-V & TRAVEL TIME', [('Earth → LHS 1140 b', f"{dv['dv_earth']:,.0f} m/s", C['teal']),
        ('Distance', f"{dv['distance_ly']} light-years", C['aqua']), ('Travel Time (fusion)', f"~{dv['travel_time_days'] / 365:.0f} years", C['amber']),
        ('Planet Escape Velocity', f"{dv['planet_escape_kms']} km/s (1.87 G)", C['coral'])], "* Tidally locked — no rotation boost; high gravity raises return-launch cost.", C['teal'])
    cl = climate_model(rd['illumination_pct'])
    box('climate', '🌡️ JWST THERMAL MODEL', [('Temperature', f"{cl['temperature_c']} °C", C['teal']),
        ('Atmosphere', f"{cl['pressure_atm']}", C['amber']), ('Radiation', f"{cl['radiation_msv_year']:,.0f} mSv/year", C['coral'])], f"* Source: {cl['source']}")
    hr()
    st.write("**🧂 Atmosphere & Sea-Spray Warning**")
    a = atmosphere_warning(rd)
    box('atmo', f"🧂 ATMOSPHERE: {a['level']}", [('Uncertainty', f"{a['pct'] * 100:.0f}%", a['color'])], f"💡 {a['action']}", C['amber'])
    if rd['vent'] in ('Nearby', 'Excellent'):
        box('vent', f"🔥 {SC()['vent_title']}S DETECTED", [], SC()['vent_msg'], C['aqua'])
    hr()
    st.write(f"**🔥 {SC()['vent_title'].title()} Probability**")
    vp = vent_probability(rd['lat'], rd['lon'])
    box('ventp', '🔥 VENT PROBABILITY', [('Probability within 30 km', f"{vp['probability'] * 100:.0f}%", C['teal']),
        ('Nearest Vent Field', vp['nearest_vent'], C['aqua']), ('Distance', f"{vp['distance_km']:,.0f} km", C['green'])])
    cc, cl2 = st.columns(2)
    with cc:
        st.write("**💰 Estimated Cost Breakdown**")
        fig = go.Figure(go.Pie(labels=['Launch', SC()['platform'], 'Power', 'Desal/ISRU', 'Comms'], values=[55, 20, 10, 10, 5], hole=.4,
                               marker=dict(colors=[C['teal'], C['aqua'], C['amber'], C['coral'], C['blue']])))
        fig.update_layout(paper_bgcolor='rgba(0,0,0,0)', font=dict(color='white'), showlegend=False, margin=dict(t=0, b=0, l=0, r=0))
        st.plotly_chart(fig, use_container_width=True)
    with cl2:
        st.write("**Cost Estimates**")
        cost = estimate_cost_range(rd)
        st.metric("Low", f"${cost['low_billion'] / 1000:.0f}T")
        st.metric("Mid", f"${cost['mid_billion'] / 1000:.0f}T")
        st.metric("High", f"${cost['high_billion'] / 1000:.0f}T")
    hr()
    st.write("**🌍 Frame of Reference (Earth vs LHS 1140 b)**")
    ce, cm = st.columns(2)
    ce.metric("Earth Gravity", "1.0 G", delta="Baseline")
    cm.metric("LHS 1140 b Gravity", f"{G_PLANET} G", delta=f"+{G_PLANET - 1:.2f} G")
    st.caption(SC()['gravity_note'])
    hr()
    st.write("**🌌 Night Sky from LHS 1140 b**")
    st.caption("LHS 1140 b sees a very different sky than Earth.")
    tbox('sky', f"🌌 CELESTIAL OBJECTS FROM {rd['lat']:.1f}°", [(e['object'], e['visibility'], e['description'],
         tier_color(e['probability'], .85, .65, .45), C['amber']) for e in night_sky(rd)], color=C['teal'])
    hr()
    st.write("**📊 LHS 1140 b vs Earth Fact Panel**")
    tbox('fact', '📊 LHS 1140 b VS EARTH — QUICK FACTS', [(a_, b_, c_, C['aqua'], C['amber']) for a_, b_, c_ in facts_for()])
    hr()
    st.write(f"**{SC()['profile_head']}**")
    prof = generate_wave_profile(rd)
    fw = go.Figure(go.Scatter(x=prof['Distance (km)'], y=prof['Sea Surface (m)'], mode='lines', fill='tozeroy',
                              line=dict(color=C['teal'], width=3), fillcolor='rgba(0,212,200,.15)'))
    fw.add_hline(y=0, line_dash="dash", line_color=C['green'], annotation_text=SC()['baseline'], annotation_position="top left")
    fw.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(2,18,28,.6)', font=dict(color='white'), height=300,
                     xaxis_title="Distance (km)", yaxis_title=SC()['profile_y'], margin=dict(t=20, b=40, l=40, r=20),
                     xaxis=dict(gridcolor='rgba(0,212,200,.1)'), yaxis=dict(gridcolor='rgba(0,212,200,.1)'))
    st.plotly_chart(fw, use_container_width=True)
    st.caption(SC()['profile_cap'].format(w=f"{rd['wave_m']:.1f}"))
    hr()
    st.write(f"**{SC()['water_head']}**")
    st.caption(SC()['water_cap'])
    kg = st.slider(SC()['slider'], 1000, 20000, int(st.session_state.water_seawater_kg), step=1000, key="water_slider")
    st.session_state.water_seawater_kg = kg
    wp = water_production_estimate(rd, kg)
    box('water', SC()['water_title'], [('Daily Water Output', f"{wp['water_l_day']:,.0f} L/day", C['teal']),
        ('Recovery Fraction', f"{wp['recovery'] * 100:.1f}%", C['aqua']), ('Crew Supported (people)', f"{wp['crew_supported']:.1f}", C['green']),
        ('Status', '✅ Viable' if wp['viable'] else '❌ Not viable', C['green'] if wp['viable'] else C['coral'])])
    hr()
    st.write(f"**{SC()['rad_head']}**")
    st.caption(SC()['rad_cap'])
    tgt = st.slider("Target dose (mSv/year)", 10, 500, int(st.session_state.radiation_target_msv), step=10, key="rad_slider")
    st.session_state.radiation_target_msv = tgt
    sh = radiation_shield_estimate(rd, tgt)
    box('rad', '☢️ RADIATION SHIELDING', [('Surface Dose', f"{sh['surface_msv_year']:,.0f} mSv/year", C['coral']),
        ('Target Dose', f"{sh['target_msv_year']:.0f} mSv/year", C['teal']), (SC()['shield'], f"{sh['depth_needed_m']:.2f} m", C['aqua']),
        (SC()['avail_label'], f"{sh['water_available_m']:,.0f} m", C['aqua'])], f"💡 {sh['recommendation']}", C['amber'])
    hr()
    st.write("**🌅 Sun Position Animation — LHS 1140 b Day**")
    st.caption("LHS 1140 b is likely tidally locked — the star barely moves in the sky.")
    frames = generate_sun_frames(rd['illumination_pct'], rd['temperature_k'])
    df = pd.DataFrame(frames)
    s1, s2 = st.columns([1, 2])
    with s1:
        i = st.slider("Day progress", 0, 59, 0, key="sun_slider", help="Drag to see how sunlight changes over an LHS 1140 b day.")
        cf = frames[i]
        st.metric("Illumination", f"{cf['illumination_pct']:.0f}%")
        st.metric("Temperature", f"{cf['temperature_c']:.0f} °C")
        st.metric("Sun Angle", f"{cf['sun_angle_deg']:.1f}°")
        st.metric("Planet Hour", f"{cf['hour']:.1f} h")
    with s2:
        fs = go.Figure()
        fs.add_trace(go.Scatter(x=df['hour'], y=df['illumination_pct'], mode='lines', line=dict(color=C['aqua'], width=3),
                                fill='tozeroy', fillcolor='rgba(77,240,255,.15)'))
        fs.add_trace(go.Scatter(x=[cf['hour']], y=[cf['illumination_pct']], mode='markers', marker=dict(color=C['coral'], size=18, symbol='star')))
        fs.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(2,18,28,.6)', font=dict(color='white'), height=320,
                         xaxis_title="Planet Hour (0 → 593.8 h)", yaxis_title="Illumination %", margin=dict(t=20, b=40, l=40, r=20),
                         xaxis=dict(gridcolor='rgba(77,240,255,.1)'), yaxis=dict(gridcolor='rgba(77,240,255,.1)'), showlegend=False)
        st.plotly_chart(fs, use_container_width=True)
    hr()
    st.write("**🌡️ Day/Night Temperature Swing (LHS 1140 b Day)**")
    st.caption("How temperature varies over a 593.8-hour LHS 1140 b day.")
    dn = diurnal_swing(rd)
    fd = go.Figure(go.Scatter(x=dn['Hour'], y=dn['Temperature (K)'], mode='lines', fill='tozeroy',
                              line=dict(color=C['teal'], width=3), fillcolor='rgba(0,212,200,.15)'))
    fd.add_hline(y=273.15, line_dash="dot", line_color=C['aqua'], annotation_text="Water Freezing (273K)", annotation_position="top left")
    fd.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(2,18,28,.6)', font=dict(color='white'), height=320,
                     xaxis_title="Planet Hour (0 → 593.8 h)", yaxis_title="Temperature (K)", margin=dict(t=20, b=40, l=40, r=20),
                     xaxis=dict(gridcolor='rgba(0,212,200,.1)'), yaxis=dict(gridcolor='rgba(0,212,200,.1)'), showlegend=False)
    st.plotly_chart(fd, use_container_width=True)
    st.caption(f"Swing: **{dn['Temperature (K)'].max():.0f}K → {dn['Temperature (K)'].min():.0f}K** · ΔT = "
               f"{dn['Temperature (K)'].max() - dn['Temperature (K)'].min():.0f}K · Tidally locked — minimal swing.")
    hr()
    st.write("**🌪️ Flare Storm Probability Calendar**")
    st.caption("LHS 1140 (M4.5V) is a relatively quiet red dwarf, but flares still occur. Avoid high-risk months for landing.")
    cal = flare_calendar()
    st.dataframe(cal, use_container_width=True, hide_index=True)
    fc = go.Figure(go.Bar(x=cal['Month'], y=cal['Ls (°)'], marker=dict(color=[C['coral'] if r == 'HIGH' else C['green'] for r in cal['Risk']]),
                          text=cal['Risk'], textposition='outside'))
    fc.update_layout(paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(2,18,28,.6)', font=dict(color='white'), height=280,
                     xaxis_title="Month", yaxis_title="Orbital Phase (°)", margin=dict(t=20, b=40, l=40, r=20),
                     xaxis=dict(gridcolor='rgba(0,212,200,.1)'), yaxis=dict(gridcolor='rgba(0,212,200,.1)'), showlegend=False)
    st.plotly_chart(fc, use_container_width=True)
    hr()
    st.write("**Detailed Scoring Breakdown:**")
    rows = [{'Criteria': f"{ICONS[k]} {SC()['names'].get(k, k.replace('_', ' ').title())}", 'Score': f"{d['score']:.1f}/5", 'Value': d['value'],
             'Weight': f"{d['weight'] * 100:.0f}%", 'Source': d['source']} for k, d in rd['details'].items()]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    st.bar_chart(pd.DataFrame([{'Criteria': r['Criteria'], 'Score': float(r['Score'].split('/')[0])} for r in rows]).set_index('Criteria'))
    hr()
    st.write("**📋 Recommendation Strategy**")
    recs = generate_recommendation_strategy(rd)
    risk = recs['risk_level']
    rc = C['coral'] if risk in ('High', 'Very High') else C['green'] if risk == 'Low' else C['amber']
    st.markdown(f'<div class="recommendation-container"><div class="recommendation-title">🎯 Overall Feasibility</div>'
                f'<div style="color:#fff;font-size:1.1rem;padding:10px">{recs["overall_feasibility"]}</div>'
                f'<div style="display:flex;gap:20px;margin-top:10px;flex-wrap:wrap"><div style="color:{C["teal"]}">💰 Investment: '
                f'<b style="color:{C["aqua"]}">{recs["investment_required"]}</b></div><div style="color:{C["teal"]}">⚠️ Risk: '
                f'<b style="color:{rc}">{risk}</b></div></div></div>', unsafe_allow_html=True)
    for bucket, title in [('immediate_actions', '🔴 IMMEDIATE ACTIONS'), ('short_term_actions', '🟡 SHORT-TERM ACTIONS'),
                          ('long_term_actions', '🟢 LONG-TERM ACTIONS')]:
        if recs[bucket]:
            h = f'<div class="recommendation-container"><div class="recommendation-title">{title}</div>'
            for x in recs[bucket]:
                h += f'<div class="recommendation-item"><span>{x["priority"]}</span> {x["text"]}</div>'
            st.markdown(h + '</div>', unsafe_allow_html=True)

# ============================================================================
# COMPARE MODE, SIM LAB, MEMORY EXPLORER
# ============================================================================
def render_compare_mode(region):
    st.subheader("⚖️ Compare Sites Side-by-Side")
    st.caption("Select 2–3 candidate sites to compare their metrics, costs, and scores.")
    names = [k for k, v in SITES.items() if v['region'] == region]
    if len(names) < 2:
        st.info("Need at least 2 sites in this region to compare.")
        return
    chosen = st.multiselect("Choose 2-3 sites to compare", options=names, default=names[:min(3, len(names))],
                            max_selections=3, key="compare_multiselect")
    if len(chosen) < 2:
        st.info("Select at least 2 sites to see the comparison.")
        return
    strat = LhsSiteAnalysisStrategy(region)
    results = [strat.analyse(n, {'mission_year': st.session_state.mission_year}) for n in chosen]
    winner = max(results, key=lambda r: r['suitability_percentage'])
    st.write("### 📊 Side-by-Side Metrics")
    st.dataframe(pd.DataFrame([{'🏆': '🏆' if r is winner else '', 'Site': r['site_name'],
        'Score': f"{r['suitability_percentage']}% {r['rating_emoji']}", 'Illum %': f"{r['illumination_pct']:.0f}",
        f"{SC()['terrain']} ({SC()['unit']})": f"{r['wave_m']:.1f}", 'Water %': f"{r['water_access'] * 100:.0f}", 'Temp K': f"{r['temperature_k']:.0f}",
        'Vents': r['vent'], 'Comms': r['earth_visibility'].capitalize(), 'Rating': r['rating']} for r in results]),
        use_container_width=True, hide_index=True)
    st.write("### 🕸️ Radar Comparison")
    cats = [SC()['names'].get(k, k.replace('_', ' ').title()) for k in WEIGHTS]
    fr = go.Figure()
    pal = [C['teal'], C['aqua'], C['amber'], C['coral']]
    for i, r in enumerate(results):
        vals = [r['details'][k]['score'] for k in WEIGHTS]
        fr.add_trace(go.Scatterpolar(r=vals + [vals[0]], theta=cats + [cats[0]], fill='toself', name=r['site_name'][:25],
                                     line=dict(color=pal[i % 4], width=2), opacity=.6))
    fr.update_layout(polar=dict(bgcolor='rgba(2,18,28,.6)', radialaxis=dict(visible=True, range=[0, 5], gridcolor='rgba(0,212,200,.2)'),
                                angularaxis=dict(gridcolor='rgba(0,212,200,.15)')),
                     paper_bgcolor='rgba(0,0,0,0)', font=dict(color='white'), height=450, legend=dict(bgcolor='rgba(0,0,0,0)'))
    st.plotly_chart(fr, use_container_width=True)
    st.write("### 🏆 Recommended Site")
    st.markdown(f'<div class="recommendation-container" style="border-color:{C["green"]}"><div class="recommendation-title" '
                f'style="color:{C["green"]}">🏆 {winner["site_name"]}</div><div style="color:#fff;padding:6px">Highest suitability score: '
                f'<b style="color:{C["aqua"]}">{winner["suitability_percentage"]}%</b> ({winner["rating"]} {winner["rating_emoji"]})</div></div>',
                unsafe_allow_html=True)

def render_simulation_lab():
    st.subheader("🧪 Simulation Lab (What-If)")
    st.markdown("Adjust parameters to see how the floating base scales.")
    c1, c2, c3 = st.columns(3)
    crew = c1.slider("Crew Size", 4, 100, 10)
    mass = c2.slider("Platform Mass (Tons)", 50, 500, 150)
    power = c3.selectbox("Power Source", ["Hybrid (Solar+Nuclear)", "Solar Only", "Nuclear Only", "Hydrothermal + Nuclear"])
    cost = (560000.0 + crew * 5000.0 + mass * 1000.0) * SC()['cost']
    cost += {"Nuclear Only": 50000.0, "Solar Only": -30000.0, "Hydrothermal + Nuclear": -50000.0}.get(power, 0.0)
    st.markdown("---")
    st.write("### 📊 Updated Mission Output")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("New Cost", f"${cost / 1000:.0f}T")
    m2.metric("Air Needed", f"{crew * 200:,} L/day")
    m3.metric("Water Needed", f"{crew * 150:,} L/day")
    m4.metric(SC()['hull'], f"{mass * 1000 / SC()['hull_div']:,.0f} {SC()['hull_unit']}")

def render_memory_explorer():
    st.subheader("💾 Memory Explorer")
    analyses = st.session_state.memory_repo.get_all_analyses(limit=20)
    if not analyses:
        st.info("No past analyses yet.")
        return
    st.write(f"**{len(analyses)} past analyses**")
    for e in analyses:
        prev = e['query'][:50] + "..." if len(e['query']) > 50 else e['query']
        with st.expander(f"{'✅' if e['success'] else '❌'} {prev}"):
            st.write(f"**Query:** {e['query']}")
            st.write(f"**Time:** {e['execution_time']:.2f}s")
            st.write(f"**Timestamp:** {e['timestamp']}")

# ============================================================================
# MAIN
# ============================================================================
def main():
    st.set_page_config(page_title="LHS 1140 b Floating Base", page_icon="🌊", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    badges = "".join(f'<span class="phase-badge" style="color:{c};border-color:{c};background:rgba(0,212,200,.05)">{t}</span>'
                     for c, t in [(C['teal'], '☀️ ILLUMINATION'), (C['aqua'], '💧 WATER'), (C['blue'], '🌊 SEA STATE'), (C['coral'], '🧬 BIOSIGNATURE')])
    st.markdown(f"""<div style="text-align:center;padding:20px 0 10px 0"><div class="main-title">🌊 LHS 1140 b</div>
        <div class="subtitle">🌊 FLOATING BASE SELECTION · v1.1.0</div>
        <div style="display:flex;justify-content:center;gap:10px;margin:10px 0">{badges}</div><div class="cyber-divider"></div>
        <div class="lhs-banner">🛰️ JWST DATA · ☀️ ILLUMINATION · 💧 WATER · 🌊 SEA STATE · 🔥 VENTS · 🧬 BIOSIGNATURE</div></div>""",
                unsafe_allow_html=True)
    init_session_state()
    st.info(f"🪐 Planet Scenario: {SC()['label']} — {SC()['status']}")
    region = render_region_switcher()
    n = sum(1 for v in SITES.values() if v['region'] == region)
    st.markdown(f"""<div style="display:flex;justify-content:space-between;padding:8px 15px;border:1px solid rgba(0,212,200,.15);
        border-radius:8px;background:rgba(0,212,200,.03);margin-bottom:15px"><span style="color:{C['aqua']};font-family:'Courier New';font-size:.7rem">📍 SITES LOADED</span>
        <span style="color:{C['teal']};font-family:'Courier New';font-size:.8rem;font-weight:bold">{n} candidate sites</span>
        <span style="color:{C['aqua']};font-family:'Courier New';font-size:.6rem">{region.replace('_', ' ').upper()}</span></div>""",
                unsafe_allow_html=True)
    params = render_sidebar(region)
    col1, col2 = st.columns([1.5, 1])
    with col1:
        render_map(params, region)
        render_query_interface(params, region)
    with col2:
        if st.session_state.selected_site_name:
            st.markdown(f"""<div style="padding:10px 15px;border:1px solid rgba(0,212,200,.2);border-radius:8px;background:rgba(0,212,200,.03);
                margin-bottom:15px"><div style="color:{C['aqua']};font-family:'Courier New';font-size:.6rem;letter-spacing:1px">SELECTED SITE</div>
                <div style="color:{C['teal']};font-family:'Courier New';font-size:.9rem">{st.session_state.selected_site_name}</div></div>""",
                        unsafe_allow_html=True)
    st.divider()
    c1, _ = st.columns([1, 3])
    st.session_state.compare_mode = c1.toggle("⚖️ Compare Mode", value=st.session_state.compare_mode,
                                              help="Enable side-by-side comparison of up to 3 sites.")
    if st.session_state.compare_mode:
        render_compare_mode(region)
        st.divider()
    if st.session_state.current_results:
        tab1, tab2 = st.tabs(["📊 Analysis Results", "🛰️ NASA Eyes on Exoplanets"])
        with tab1:
            a, b = st.columns(2)
            with a: render_results()
            with b: render_memory_explorer()
            with st.expander("🧪 Simulation Lab (What-If)"):
                render_simulation_lab()
        with tab2:
            st.markdown("### 🛰️ NASA Eyes on Exoplanets — LHS 1140")
            st.markdown("Powered by **NASA's Eyes on Exoplanets**.")
            components.iframe(src="https://eyes.nasa.gov/apps/exo/#/planet/LHS_1140_b", height=600, scrolling=True)
    else:
        render_memory_explorer()
    st.markdown(f"""<div class="cyber-divider"></div><div style="text-align:center;padding:15px 0;color:#333;font-family:'Courier New';
        font-size:.6rem;letter-spacing:2px"><span style="color:{C['teal']}">[</span> LHS 1140 b FLOATING BASE v1.1.0 · JWST DATA · OCEAN-WORLD ALIGNED
        <span style="color:{C['teal']}">]</span></div>
        <div style="text-align:center;padding:20px 0 40px 0"><a href="https://buymeacoffee.com/stargazex" target="_blank">
        <img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" style="height:60px !important;width:217px !important;"></a></div>""",
                unsafe_allow_html=True)

if __name__ == "__main__":
    main()