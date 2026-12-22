---
status: accepted
---

# Self-contained implementations for advanced modules (no paid APIs)

To ensure the app runs reliably on localhost with zero API keys, zero recurring cost, and no fragile external dependencies, we implement all 11 PDF modules using transparent built-in techniques: a deterministic Python weighted scoring engine for Helper recommendations (with an optional future Gemini API fallback only if requested later), the browser Web Speech API for voice-based requests, Leaflet.js with OpenStreetMap and simple `fetch()` polling for live Helper tracking, and database-backed in-app notifications plus Django's console/optional SMTP email backend for SOS alerts and reminders.
