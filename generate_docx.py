import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, hex_color):
    tcPr = cell._element.get_or_add_tcPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), hex_color)
    tcPr.append(shd)

def create_document():
    doc = docx.Document()
    
    # Page Margins
    for section in doc.sections:
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.85)
        section.right_margin = Inches(0.85)
        
    # Styles / Palette
    # Primary: Deep Indigo (#1E1B4B / #312E81), Secondary: Cyan/Teal (#0284C7 / #0F766E), Charcoal: #334155
    
    # Title
    title_p = doc.add_paragraph()
    title_run = title_p.add_run("Ryokai Web — Project Overview & Architecture Guide")
    title_run.font.name = "Calibri"
    title_run.font.size = Pt(24)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(0x1E, 0x1B, 0x4B)
    title_p.paragraph_format.space_after = Pt(4)
    
    # Subtitle
    sub_p = doc.add_paragraph()
    sub_run = sub_p.add_run("AI Esports Decision-Intelligence Platform | Developer & Architecture Brief")
    sub_run.font.name = "Calibri"
    sub_run.font.size = Pt(13)
    sub_run.font.italic = True
    sub_run.font.color.rgb = RGBColor(0x02, 0x84, 0xC7)
    sub_p.paragraph_format.space_after = Pt(18)
    
    # Section Helper
    def add_heading_1(text):
        h = doc.add_paragraph()
        run = h.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(16)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0x1E, 0x1B, 0x4B)
        h.paragraph_format.space_before = Pt(14)
        h.paragraph_format.space_after = Pt(6)
        return h

    def add_heading_2(text):
        h = doc.add_paragraph()
        run = h.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(13)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0x0F, 0x76, 0x6E)
        h.paragraph_format.space_before = Pt(10)
        h.paragraph_format.space_after = Pt(4)
        return h

    def add_body(text, bold_prefix=None):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.line_spacing = 1.15
        if bold_prefix:
            r_pre = p.add_run(bold_prefix)
            r_pre.font.name = "Calibri"
            r_pre.font.size = Pt(11)
            r_pre.font.bold = True
            r_pre.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
        run = p.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
        return p

    def add_bullet(text, bold_prefix=None):
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.15
        if bold_prefix:
            r_pre = p.add_run(bold_prefix)
            r_pre.font.name = "Calibri"
            r_pre.font.size = Pt(10.5)
            r_pre.font.bold = True
            r_pre.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
        run = p.add_run(text)
        run.font.name = "Calibri"
        run.font.size = Pt(10.5)
        run.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
        return p

    # --- 1. Vision & Problem Statement ---
    add_heading_1("1. Vision & Core Value Proposition")
    add_body("Ryokai is an AI-driven esports decision-intelligence and coaching platform built specifically for competitive gaming ecosystems, starting with League of Legends and the Riot Games title roster.")
    add_body("Unlike conventional analytics portals (OP.GG, Blitz, Mobalytics) which focus almost entirely on post-game aggregate outcomes (e.g., KDA, total damage, CS/min, end-game build), Ryokai evaluates moment-to-moment decision quality using game timeline telemetry.")
    
    add_bullet(" Understand exact moments where advantages were gained or forfeited.", "Root Cause Analysis:")
    add_bullet(" Evaluate alternative choices (e.g. peeling vs. diving, wave resets, baron flips) with quantified gold/objective equity delta.", "Counterfactual Simulation:")
    add_bullet(" Identify habits under tilt, tunnel-vision in skirmishes, and lane-priority mismanagement.", "Behavioral Profiling:")
    add_bullet(" Provide targeted practice drills and micro-lessons rather than static graphs.", "Actionable Directives:")

    # --- 2. Current Progress & Built Architecture ---
    add_heading_1("2. Current Status & Work Completed")
    add_body("The project currently functions as a complete end-to-end prototype consisting of a high-performance backend, an intelligence pipeline, mock data fixtures, and a multi-page web client.")

    add_heading_2("A. Backend & API Services (FastAPI)")
    add_bullet(" Manages developer logins and session-cookie authentication.", "Auth Router (/api/auth):")
    add_bullet(" Delivers player aggregates, performance charts, and match histories.", "Stats Router (/api/stats):")
    add_bullet(" Triggers background analysis jobs and streams real-time evaluation logs over Server-Sent Events (SSE).", "Analysis Router (/api/analysis):")
    add_bullet(" Generates dynamic, shareable SVG Mind Cards showcasing player archetype and decision scoring.", "Card Generator (/api/card):")
    add_bullet(" Telemetry logging, ad slot distribution, impression/click metrics, and platform traction overview.", "Telemetry & Admin:")

    add_heading_2("B. Decision Intelligence Engine (backend/app/services/intel/)")
    add_bullet(" Parses timeline frames to isolate key inflection points (engagements, objectives, rotations).", "decisions.py:")
    add_bullet(" Simulates alternative player decisions and estimates missed opportunity cost.", "counterfactual.py:")
    add_bullet(" Generates composite Decision Quality Index scores.", "scoring.py:")
    add_bullet(" Detects tilt tendencies, repeated gank deaths, and map-blindness habits.", "patterns.py & profile.py:")
    add_bullet(" Translates raw state analysis into tailored drills, takeaway tips, and match narratives.", "coach.py, training.py & language.py:")

    add_heading_2("C. Ingestion & Dual-Provider Design")
    add_bullet(" Abstract base client defining methods for player lookups, match histories, and timeline frames.", "riot_base.py:")
    add_bullet(" Comprehensive, deterministic mock data generator capable of simulating full multi-minute timelines for offline dev and CI.", "mock_riot.py:")
    add_bullet(" Production skeleton ready for Riot Developer API authentication.", "riot_live.py:")

    # --- 3. Technology Stack ---
    add_heading_1("3. Technology Stack & Tooling")
    
    table_data = [
        ("Layer / Component", "Technology", "Role & Rationale"),
        ("Backend Framework", "Python 3.10+, FastAPI, Uvicorn", "Async I/O throughput, SSE support, automated OpenAPI specs."),
        ("ORM & Storage", "SQLAlchemy 2.0, SQLite / PostgreSQL", "Relational mapping for matches, decisions, jobs, and profiles."),
        ("Data Validation", "Pydantic v2, pydantic-settings", "Strict runtime type-checking and environment configuration."),
        ("AI / LLM Layer", "Gemini API (Flash / Pro)", "Cost-effective, low-latency natural language coaching narrative synthesis."),
        ("Game Telemetry", "Riot Developer API (Match-v5, Timeline-v5)", "Official match data, player coordinate deltas, and event frames."),
        ("Frontend UI", "HTML5, Modern CSS, Vanilla JS (ES Modules)", "Fast, zero-bundle latency, lightweight, and modular."),
        ("Graphics / Social", "SVG & Canvas Rendering", "Sharable Mind Cards and interactive timeline visualizations."),
        ("Testing & Quality", "pytest, pytest-asyncio, HTTPX", "Thorough automated test coverage across endpoints and intel algorithms.")
    ]
    
    table = doc.add_table(rows=len(table_data), cols=3)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    
    col_widths = [Inches(1.8), Inches(2.2), Inches(2.7)]
    
    for r_idx, row in enumerate(table.rows):
        for c_idx, cell in enumerate(row.cells):
            cell.width = col_widths[c_idx]
            text = table_data[r_idx][c_idx]
            cell_p = cell.paragraphs[0]
            cell_p.paragraph_format.space_before = Pt(3)
            cell_p.paragraph_format.space_after = Pt(3)
            cell_run = cell_p.add_run(text)
            cell_run.font.name = "Calibri"
            cell_run.font.size = Pt(9.5)
            
            if r_idx == 0:
                set_cell_background(cell, "1E1B4B")
                cell_run.font.bold = True
                cell_run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
            else:
                if r_idx % 2 == 1:
                    set_cell_background(cell, "F8FAFC")
                else:
                    set_cell_background(cell, "FFFFFF")
                cell_run.font.color.rgb = RGBColor(0x33, 0x41, 0x55)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # --- 4. How We Will Build It & Architecture Flow ---
    add_heading_1("4. System Architecture & Ingestion Flow")
    add_body("The platform is engineered around an asynchronous, decoupled pipeline designed to ingest complex multi-megabyte timeline payloads without locking user interactions:")
    
    add_bullet(" Client issues match analysis request; backend queues a background worker task and returns an active job ID.", "1. Job Scheduling:")
    add_bullet(" Client establishes an EventSource connection to /api/analysis/job/{job_id}/stream to receive step-by-step progress events.", "2. SSE Live Streaming:")
    add_bullet(" Match timeline is chunked into discrete decision windows (dragon/baron spawns, isolated skirmishes, split-push movements).", "3. Timeline Chunking:")
    add_bullet(" Each window is fed into counterfactual and scoring algorithms, evaluating alternative options and awarding decision ratings.", "4. Mathematical Evaluation:")
    add_bullet(" Gemini/LLM layer digests top positive and negative decisions into concise coaching directives.", "5. Coaching Synthesis:")
    add_bullet(" Parsed decisions, ratings, and mind cards are written to the database and cached for instant subsequent loads.", "6. Persistence & Caching:")

    # --- 5. Development Roadmap ---
    add_heading_1("5. Development Roadmap")
    
    add_heading_2("Phase 1: Live Riot API Integration & Production Ingestion")
    add_bullet("Complete riot_live.py with Account-v1, Summoner-v4, and Match-v5 integration.")
    add_bullet("Implement proactive rate limit throttling (adhering to Riot's 20 req/sec and 100 req/2 min quotas).")
    add_bullet("Add caching layer (Redis / SQLite cache) to minimize external API roundtrips.")

    add_heading_2("Phase 2: LLM Intelligence & Enhanced Counterfactuals")
    add_bullet("Connect coach.py and language.py to Gemini API for dynamic, contextual coaching text.")
    add_bullet("Expand counterfactual heuristics to factor in warding/vision score, neutral objective health, and wave control.")
    add_bullet("Refine tilt detection algorithms based on repeated death patterns and aggressive forced trades.")

    add_heading_2("Phase 3: Interactive UI/UX & Timeline Scrubber")
    add_bullet("Upgrade match.html to feature an interactive visual timeline scrubber with minimap radar tracking.")
    add_bullet("Polish dark-mode gaming aesthetics with sleek neon/glassmorphism accents and micro-animations.")
    add_bullet("Add one-click social export for dynamic Mind Cards (Discord Webhook and image cards).")

    add_heading_2("Phase 4: Security, Production Deployment & Monetization")
    add_bullet("Replace developer login with official Riot Sign-On (RSO) OAuth2.")
    add_bullet("Migrate from SQLite to PostgreSQL with Alembic database migrations.")
    add_bullet("Introduce tiered access (Tier 1 Free summaries vs. Tier 2 Deep Counterfactual coaching) and containerize with Docker.")

    # --- 6. Prerequisites & Environment Setup ---
    add_heading_1("6. Developer Setup & Prerequisites")
    add_bullet(" Python 3.10+ virtual environment (`.venv`).", "Runtime:")
    add_bullet(" FastAPI, Uvicorn, SQLAlchemy, Pydantic, HTTPX, pytest, python-docx.", "Dependencies:")
    add_bullet(" Obtain from developer.riotgames.com (required when RIOT_MODE=live).", "Riot Developer Key:")
    add_bullet(" For LLM-driven coaching text synthesis.", "Google AI Studio Key (Gemini):")
    add_bullet(" Configure SECRET_KEY, RIOT_MODE=mock (or live), and DATABASE_URL in .env.", "Environment Configuration:")

    doc.save("e:/RYOKAI WEB/ryokai-web/PROJECT_DOCS.docx")
    print("Successfully generated PROJECT_DOCS.docx")

if __name__ == "__main__":
    create_document()
