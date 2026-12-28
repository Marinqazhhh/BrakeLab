"""Independent sampling sensitivity study for the fixed C051 hard-stop case."""
from csv import DictWriter
from math import ceil, isclose, sqrt
from model import Case, simulate

PERIODS_MS = (50, 100, 110, 120, 125, 150)
CASE = Case(kind="hard", speed=20, gap=40, lag=0.20, brake=7)
CROSSING = (sqrt(65) - 5) / 2
LAST_COMMAND = (65 - 400 / 14) / 20 - CASE.lag


def study():
    """Compare the simulator with a derivation using the first eligible tick."""
    for ms in PERIODS_MS:
        period = ms / 1000
        result, _ = simulate(CASE, threshold=2.5, sample=period)
        command = ceil(CROSSING / period) * period
        margin = 65 - 20 * (command + CASE.lag) - 400 / 14
        impact = sqrt(max(0, -14 * margin))
        checks = (
            isclose(result["trigger"], command, abs_tol=1e-8),
            result["contact"] == (margin <= 0),
            isclose(result["min_gap"], max(margin, 0), abs_tol=1e-8),
            isclose(result["closing_hit"] or 0, impact, abs_tol=1e-8),
        )
        if not all(checks):
            raise AssertionError(f"Analytical mismatch at {ms} ms")
        yield dict(sample_ms=ms, command_s=round(command, 6),
                   onset_s=round(result["brake_on"], 6),
                   signed_stop_margin_m=round(margin, 6),
                   min_gap_m=round(result["min_gap"], 6),
                   contact=result["contact"],
                   relative_impact_mps=round(impact, 6) if result["contact"] else None)


def plot(rows):
    """Render a static chart with no browser scripts or third-party packages."""
    ink, gray, clear, hit = "#122e42", "#4b6479", "#007669", "#ba4925"
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="586" viewBox="0 0 1120 586">',
           '<title>Sampling period and final stopping margin in C051</title>',
           '<desc>At 100 ms the car stops 0.43 m short. At 125 ms it makes contact at 1.00 m/s.</desc>',
           '<rect width="1120" height="586" rx="18" fill="#f3f7f9"/>']

    def label(x, y, msg, size=18, color=ink, weight=400, align="start"):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" '
                   f'font-family="Segoe UI,Arial,sans-serif" fill="{color}" font-weight="{weight}">{msg}</text>')

    label(44, 44, "BRAKELAB    /    C051     +     SAMPLING STUDY", 15, clear, 700)
    label(44, 92, "A 25 ms delay changes the outcome", 37, ink, 700)
    label(44, 128, "At 20 m/s the car travels another 0.50 m in 25 ms. The original clearance was just 0.43 m.", 20, gray)
    for x, name in [(45, "Sample"), (190, "Command"), (360, "Predicted stopping margin (m)"), (877, "Outcome")]:
        label(x, 183, name, 17, gray, 600)
    zero = 505
    svg.append(f'<path d="M{zero} 199v288" stroke="#698295" stroke-width="1.5"/>')
    for i, row in enumerate(rows):
        y = 224 + 47*i
        margin, contact = row["signed_stop_margin_m"], row["contact"]
        col = hit if contact else clear
        edge = zero + 154*margin
        label(45, y+6, str(row["sample_ms"])+" ms", 19, ink, 600)
        label(190, y+6, f"{row['command_s']:.3f} s", 19)
        svg.append(f'<rect x="{min(zero,edge):.2f}" y="{y-9}" width="{abs(edge-zero):.2f}" height="18" rx="3" fill="{col}"/>')
        label(edge+(-10 if contact else 10),y+6,f"{margin:+.2f}",18,col,700,"end" if contact else "start")
        label(877,y+6, f"Hit at {row['relative_impact_mps']:.2f} m/s" if contact else "Clear",18,col,600)
    label(44, 527, "Fixed conditions   /   40 m initial gap     ·     2.5 s TTC threshold     ·     200 ms actuator delay", 17, ink, 600)
    label(44, 559, "Negative margin indicates how far the ideal stop would exceed the available distance. Motion ends at first contact.", 16, gray)
    return "\n".join(svg + ["</svg>"])


def write_study(out):
    rows = list(study())
    with (out / "sampling.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    (out / "sampling.svg").write_text(plot(rows), encoding="utf-8")

