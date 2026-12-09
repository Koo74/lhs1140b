<div align="center">

# 🌊 LHS 1140 b Floating Base Selector 🛰️
### *Ocean-World Site Selection & Sweet Spot Analysis for a 48.8 Light-Year Journey*

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://lhs1140b.streamlit.app)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Buy Me A Coffee](https://img.shields.io/badge/Buy%20Me%20A%20Coffee-☕-yellow?style=flat&logo=buy-me-a-coffee)](https://buymeacoffee.com/stargazex)

**🚀 [Launch the Live App](https://lhs1140b.streamlit.app) 🚀**

</div>
<a href="https://buymeacoffee.com/stargazex" target="_blank"> <img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" style="height: 60px !important;width: 217px !important;" > </a>

---

## 🪐 What is this?
In 2024, the James Webb Space Telescope (JWST) hinted that the exoplanet **LHS 1140 b** might be a massive ocean world. But where do you land? And how do you survive?

This isn't just a pretty map. **LHS 1140 b Floating Base Selector** is a full simulation engine that evaluates the extreme physics of building a base on a tidally locked, 1.87G super-Earth. 

Toggle between three scientifically plausible scenarios, map your base, and let the built-in physics engine tell you if you'll survive.
<a href="https://buymeacoffee.com/stargazex" target="_blank"> <img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy Me A Coffee" style="height: 60px !important;width: 217px !important;" > </a>

## ✨ Killer Features

*   **🌍 3 Dynamic Planet Scenarios:** 
    *   🌊 **Water World:** Build a floating platform on a global ocean.
    *   🪨 **Rocky Planet:** Build a surface base on a thin-atmosphere rock.
    *   🎈 **Mini-Neptune:** Deploy a flying aerostat into a crushing gas envelope.
*   **📊 Real-time Physics & Scoring:** Dynamic calculation of wave heights, wind shear, temperature, and biosignature probability. *If the physics say "No" (like trying to float a base on a gas giant), the app caps your score at 35% and tells you why.*
*   **💧 ISRU Calculators:** Interactive sliders for In-Situ Resource Utilization. Calculate exactly how many liters of water you can pull from seawater vs. cloud moisture, and how much regolith/water is needed to shield your crew from 1,200 mSv/year of radiation.
*   **🗺️ Interactive Leaflet Map:** Click anywhere on the artistic terminator line to generate a custom site, calculate its distance to JWST, and evaluate its hydrothermal vent proximity.
*   **🚀 Interstellar Logistics:** Real-time calculations for Delta-V, optimal launch windows (Fusion vs. Antimatter drives), and planetary escape velocity.
*   **🧠 Persistent Memory:** Uses SQLite to remember your past site analyses across sessions.
  <a href="https://www.buymeacoffee.com/stargazex" target="_blank">
  <img src="https://cdn.buymeacoffee.com/buttons/default-orange.png" 
       alt="Buy Me A Coffee" 
       height="41" 
       width="174">
</a>

## 🧪 The Science Behind the Code
Every score is grounded in real astrophysics:
*   **Tidal Locking:** The planet is likely locked, meaning one side always faces the star. The "Terminator Line" (twilight zone) is the only habitable band.
*   **1.87G Gravity:** This means a 150-ton floating platform requires **500,000 m³** of lift gas just to stay afloat in the Mini-Neptune scenario.
*   **Radiation Attenuation:** Uses logarithmic math to calculate the exact meter-depth of water or gas needed to reduce the 1,200 mSv/year surface dose down to a safe 50 mSv/year.
