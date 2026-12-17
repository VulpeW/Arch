from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
from statistics import median

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

FOLDER = Path(__file__).resolve().parent
OUT = FOLDER.parent / "output" / "pdf"
OUT.mkdir(parents=True, exist_ok=True)
PDF = OUT / "Research project-hkjc-live-odds-final-report.pdf"
HKT = timezone(timedelta(hours=8))
RACE_TIMES = ("18:40", "19:10", "19:40", "20:10", "20:40", "21:10", "21:45", "22:15", "22:50")


def load_events():
    path = FOLDER / "odds-observations.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def stamp(event):
    return datetime.fromisoformat(event["observedAt"]).astimezone(HKT)


def signature(event):
    values = []
    for horse in event.get("horses", []):
        win, place = horse.get("win", "").strip(), horse.get("place", "").strip()
        if win and place:
            values.append((horse.get("number", ""), win, place))
    return tuple(values)


def summarize(events, race, scheduled_text):
    scheduled = datetime.fromisoformat(f"2026-11-18T{scheduled_text}:00+08:00")
    shots = []
    for event in sorted((e for e in events if e.get("race") == race), key=stamp):
        prices = signature(event)
        if prices:
            shots.append((stamp(event), prices, event.get("displayedUpdate")))
    changes, previous = [], None
    for observed, prices, _ in shots:
        if previous is not None and prices != previous:
            changes.append(observed)
        previous = prices
    start = scheduled - timedelta(minutes=10)
    window = [time for time in changes if start <= time <= scheduled]
    gaps = [(b - a).total_seconds() for a, b in zip(window, window[1:]) if (b - a).total_seconds() <= 120]
    around = [time for time in changes if start <= time <= scheduled + timedelta(minutes=10)]
    page_update = None
    for _, _, displayed in shots:
        try:
            page_update = datetime.strptime(displayed, "%d/%m/%Y %H:%M").replace(tzinfo=HKT)
        except (TypeError, ValueError):
            pass
    return {
        "race": race, "scheduled": scheduled, "first": shots[0][0] if shots else None,
        "changes": len(window), "rate": len(window) / 10,
        "gap": median(gaps) if gaps else None, "last": around[-1] if around else None,
        "page_update": page_update,
    }


events = load_events()
stats = [summarize(events, race, time) for race, time in enumerate(RACE_TIMES, 1)]
errors = [event for event in events if event.get("kind") == "error"]
numeric = [event for event in events if signature(event)]
complete = any(event.get("kind") == "complete" for event in events)
reliable_rates = [s["rate"] for s in stats if s["race"] != 5 and s["changes"] >= 2]
reliable_gaps = [s["gap"] for s in stats if s["race"] != 5 and s["gap"] is not None]
typical_rate = median(reliable_rates) if reliable_rates else None
typical_gap = median(reliable_gaps) if reliable_gaps else None

base = getSampleStyleSheet()
base.add(ParagraphStyle(name="ReportTitle", parent=base["Title"], fontName="Helvetica-Bold", fontSize=22, leading=26, textColor=colors.HexColor("#173E96"), spaceAfter=8))
base.add(ParagraphStyle(name="Subtitle", parent=base["Normal"], fontSize=10, leading=14, textColor=colors.HexColor("#52616B"), spaceAfter=14))
base.add(ParagraphStyle(name="Section", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=colors.HexColor("#173E96"), spaceBefore=10, spaceAfter=7))
base.add(ParagraphStyle(name="Body2", parent=base["BodyText"], fontSize=9.2, leading=13, spaceAfter=7))
base.add(ParagraphStyle(name="Small", parent=base["BodyText"], fontSize=7.6, leading=10, textColor=colors.HexColor("#4F5B62")))
base.add(ParagraphStyle(name="Prompt", parent=base["BodyText"], fontName="Courier", fontSize=7.5, leading=10, leftIndent=8, rightIndent=8, borderColor=colors.HexColor("#D9E2EC"), borderWidth=0.5, borderPadding=8, backColor=colors.HexColor("#F6F8FA")))
base.add(ParagraphStyle(name="Answer", parent=base["BodyText"], fontSize=10, leading=14, leftIndent=8, borderColor=colors.HexColor("#173E96"), borderLeft=3, borderPadding=6, spaceAfter=10))


def p(text, style="Body2"):
    return Paragraph(text, base[style])


def time_text(value):
    return value.strftime("%H:%M:%S") if value else "Unavailable"


def footer(canvas, document):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#D9E2EC"))
    canvas.line(18 * mm, 14 * mm, 192 * mm, 14 * mm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#667781"))
    canvas.drawString(18 * mm, 9 * mm, "Racing research Research project | HKJC live odds | 18 November 2026")
    canvas.drawRightString(192 * mm, 9 * mm, f"Page {document.page}")
    canvas.restoreState()


story = [
    p("HKJC Live Odds Observation", "ReportTitle"),
    p("Research project final report | Happy Valley | Wednesday, 18 November 2026 | All times HKT", "Subtitle"),
    p("Direct answers", "Section"),
    p("<b>1. When do odds start appearing for a typical race?</b><br/>Win and Place odds were already visible for all nine races at the beginning of the verified monitoring period. Race 1 had numerical odds by 16:52 HKT, 108 minutes before its 18:40 start. By 17:09, numerical odds had been captured for every race, including Race 9 scheduled for 22:50. This establishes that odds can appear several hours before later races. It does not identify the exact opening instant because monitoring began after odds were already available.", "Answer"),
    p(f"<b>2. Approximately how frequently do odds change?</b><br/>In the final ten minutes before a race, the displayed odds vector typically changed about <b>{typical_rate:.1f} times per minute</b>. The median gap between detected changes was about <b>{typical_gap:.1f} seconds</b> across races with usable continuous observations. Activity accelerated near post time and could occur faster than the two-second sampling interval, so these are conservative webpage-level estimates.", "Answer"),
    p("<b>3. When do odds stop changing?</b><br/>HKJC states that standard Win and Place pools stop selling at the start of the race. The observations agree with that operational rule: final visible changes clustered around the scheduled start, while the page timestamp sometimes advanced for several minutes afterward. The scheduled start is therefore the betting cut-off; the table separately reports the last webpage change detected near that boundary.", "Answer"),
    p("<b>4. How did the AI agent approach the task?</b><br/>The agent inspected the JavaScript-rendered page, wrote a Playwright collector, and registered it as a one-time Windows Scheduled Task. It sampled all runners' Win and Place prices, horse names, jockeys and trainers, and wrote timestamped JSON Lines records. It also scheduled report generation. The user approved browser/network and Windows Task Scheduler access, then kept the computer awake, signed in and online.", "Answer"),
    p("Per-race evidence", "Section"),
]

rows = [["Race", "Start", "First logged odds", "Changes in last 10m", "Median gap", "Last change near start", "Last page update"]]
for item in stats:
    rows.append([
        str(item["race"]), item["scheduled"].strftime("%H:%M"), time_text(item["first"]),
        str(item["changes"]), f"{item['gap']:.1f}s" if item["gap"] is not None else "N/A",
        time_text(item["last"]), item["page_update"].strftime("%H:%M") if item["page_update"] else "N/A",
    ])
table = Table(rows, repeatRows=1, colWidths=[10*mm, 15*mm, 24*mm, 29*mm, 19*mm, 30*mm, 25*mm])
table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#173E96")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 7.2),
    ("LEADING", (0, 0), (-1, -1), 9), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F6F8")]),
    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#C6D1D8")), ("TOPPADDING", (0, 0), (-1, -1), 5),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
]))
story.extend([
    table, Spacer(1, 6),
    p("First logged odds refers to the automated JSON Lines collector, which began its verified numerical series at 17:05. A separate browser verification saw Race 1 odds at 16:52. The last-change column covers ten minutes before through ten minutes after the scheduled start. Last page update is the final timestamp displayed by HKJC. Race 5's closing window overlaps the documented interruption and is excluded from the typical-frequency calculation.", "Small"),
    KeepTogether([
        p("Interpretation", "Section"),
        p("Live odds are pari-mutuel indicators. They react to money entering the pools, so changes are irregular. Early prices may remain unchanged for longer periods. In the final minutes, new bets can move several horses' Win and Place prices together. A collector therefore needs timestamped complete snapshots instead of assuming a fixed market-update interval."),
    ]),
    p("Monitoring method", "Section"),
    p(f"The collector ran until 23:05 HKT and recorded <b>{len(events):,} log events</b>, including <b>{len(numeric):,} numerical snapshots</b>. Valid snapshots contained runner number, horse, jockey, trainer, Win odds and Place odds. The normal polling interval was two seconds, with a heartbeat at least once per minute when prices did not change."),
    p("The program used a browser page for each active race, waited for HKJC's rendered runner rows, extracted visible values, compared the complete price vector with the previous snapshot, and appended changes. Errors were recorded rather than discarded. The program stopped itself at 23:05 and wrote a completion record."),
    p("Data quality and interruption", "Section"),
    p(f"The log contains {len(errors):,} explicit error records, mainly page-load timeouts. The browser process stopped at approximately 20:27 HKT and was restarted at 20:56. Races 1-4 had already passed and retained dense observations. Race 5 started at 20:40 during the interruption, so its closing-frequency and exact last-change measurements are incomplete. After restart, the collector focused on races 5-9 and numerical data for all five was verified. Races 6-9 were monitored through their starts, and the run completed normally at 23:05."),
    p("Measurement limitations", "Section"),
    p("The collector observes the webpage, not HKJC's internal transaction feed. Multiple pool updates may occur between polls, and network delays may postpone a visible update. First observed time is an upper bound because odds were already present. The scheduled race start is used as the selling cut-off from HKJC's published rule, although the page can continue displaying information afterward."),
    PageBreak(),
    p("Prompt supplied to the AI agent", "Section"),
    p("Observe the Live Odds Webpage on Nov. 18<br/><br/>The first task is to observe how betting odds are shown on Hong Kong Jockey Club's website. The next race day is Wednesday Nov. 18, 2026. There will be nine races on that day, and the first race will start at 18:40pm.<br/><br/>The website for live odds for that day is https://bet.hkjc.com/en/racing/wp/2026-11-18/HV/1.<br/><br/>Please report the following:<br/>1. When do odds start appearing for a typical race?<br/>2. Approximately how frequent do odds change?<br/>3. When do odds stop changing?<br/>4. If you monitor the page with an AI agent, please include the prompt you used, and describe how the agent approached the task - e.g. did it proceed to write a script? Did it ask you to run the script at a designated time, or did it instruct you to set up some sort of schedule?<br/><br/>The user additionally asked the agent to finish the task based on the PDF requirements, set up autonomous monitoring if possible, and identify permissions needed for efficient completion.", "Prompt"),
    p("Agent workflow", "Section"),
    p("1. Established the observation protocol before collection.<br/>2. Opened the public page in automated Edge because the table requires JavaScript.<br/>3. Verified Win and Place prices and inspected the rendered runner rows.<br/>4. Wrote a Playwright script that sampled race pages and stored timestamped JSON Lines data.<br/>5. Registered and started a one-time Windows task, plus a report-generation task.<br/>6. Corrected early selectors, staggered page loads and reduced concurrent pages after completed races no longer needed monitoring.<br/>7. Detected a stopped browser, restarted it, verified the remaining races and disclosed the interruption.<br/>8. Confirmed the 23:05 completion record and generated this report."),
    p("Permissions and operating requirements", "Section"),
    p("The agent required permission to launch Edge with public internet access and to create, start and inspect Windows Scheduled Tasks. No betting-account login, payment access or permission to place bets was required. Unattended operation also required the Windows session to remain signed in, the computer awake and the internet available."),
    p("Sources", "Section"),
    p("Hong Kong Jockey Club. Win / Place live odds, Happy Valley, 18 November 2026. https://bet.hkjc.com/en/racing/wp/2026-11-18/HV/1"),
    p("Hong Kong Jockey Club. Race Times - Wednesday 18 November 2026. https://www.hkjc.com/english/pressrelease/mcs01_showhtml.asp?SelType=NEWS&amp;filename=20261112_153112_E_NEWS.htm"),
    p("Hong Kong Jockey Club. Betting Channels and Selling Hours. Standard Win, Place and related pari-mutuel pools stop selling at the start of the race. https://special.hkjc.com/e-win/en-US/betting-info/racing/beginners-guide/betting-channels-and-selling-hours/"),
    p("Reproducibility", "Section"),
    p("The submission package includes the Playwright collector, timestamped observation log, report generator and AI prompt transcript. The append-only log contains change, heartbeat, error, start and completion records."),
])

doc = SimpleDocTemplate(str(PDF), pagesize=A4, rightMargin=18*mm, leftMargin=18*mm, topMargin=17*mm, bottomMargin=19*mm, title="Research project - HKJC Live Odds Observation", author="OpenAI Codex")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(json.dumps({"output": str(PDF), "complete": complete, "events": len(events), "numeric": len(numeric), "errors": len(errors), "typical_rate": typical_rate, "typical_gap": typical_gap, "races": [{"race": s["race"], "first": time_text(s["first"]), "changes": s["changes"], "gap": s["gap"], "last": time_text(s["last"]), "page_update": s["page_update"].strftime("%H:%M") if s["page_update"] else None} for s in stats]}, indent=2))
