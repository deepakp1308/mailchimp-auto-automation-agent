#!/usr/bin/env python3
"""Generate fix-backlog.md from JSONL findings."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.config import AgentConfig
from agent.findings import FindingsLogger

HVC_MRR = {
    "Trigger Selection List Not Searchable": "~$16K/mo cluster",
    "Premature 'Turn On' / Activation Before Content Ready": "~$11,384/mo",
    "Editor / UI Glitches in Journey Builder": "~$10,559/mo",
    "Event-Property Access in Flow Branches/Emails": "~$10,000/mo",
    "Flow Templates Have No Search / Filter": "~$10,000/mo",
    "Better Templates / Pre-built Flows": "BET 3 / UR ProServ gap",
    "Advanced Segmentation in CJB": "~$3,000/mo",
    "Brand Kit Not Applied to Automation Email Templates": "HVC theme",
    "CJB Still Uses Legacy Editor": "HVC + NEB migration",
    "Slow / Confusing Journey Builder UX": "~$5,205/mo",
    "Pop-ups / Forms Not Feeding Flows": "UR Watch Party",
    "No Frequency Cap / Suppression Across Flows": "~$2,576/mo",
}


def card(r: dict, n: int) -> str:
    fix = r.get("fix_proposal") or {}
    theme = r.get("known_theme") or ""
    mrr = r.get("hvc_mrr_proxy") or HVC_MRR.get(theme, "—")
    repro = fix.get("repro_steps") or [
        f"Persona: {r.get('persona')}",
        f"Step: {r.get('step_id')}",
        f"Observed: {r.get('observed', '')[:200]}",
    ]
    return f"""### {n}. [{r.get('severity', '—')}] {r.get('title', 'Issue')}

1. **Problem:** {fix.get('problem') or r.get('title')}
2. **Repro:** {'; '.join(repro) if isinstance(repro, list) else repro}
3. **Stage / persona:** {r.get('stage')} / {r.get('persona')}
4. **Severity / MRR proxy:** {r.get('severity')} / {mrr}
5. **Root-cause hypothesis:** {fix.get('root_cause_hypothesis') or 'UX'}
6. **Proposed fix:** {fix.get('proposed_fix') or 'Validate on next live Scrawler pass.'}
7. **Engineering lane:** {r.get('engineering_lane', 'cjb_canvas_ui')}
8. **Roadmap link:** {r.get('roadmap_link') or 'See initiative canvas'}
9. **Validation:** Re-run agent step `{r.get('step_id')}` after fix.
10. **Effort / confidence:** {fix.get('effort', 'M')} / {fix.get('confidence', 'M')}

"""


def main() -> None:
    config = AgentConfig()
    rows = FindingsLogger.load_findings(config.findings_dir)
    issues = [r for r in rows if r.get("status") in ("fail", "blocked")]

    seen: set[tuple] = set()
    unique: list[dict] = []
    sev_rank = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
    for r in sorted(issues, key=lambda x: sev_rank.get(x.get("severity", "P3"), 9)):
        key = (r.get("stage"), r.get("title", "")[:80])
        if key in seen:
            continue
        seen.add(key)
        unique.append(r)

    output = config.reports_dir / "fix-backlog.md"
    output.parent.mkdir(parents=True, exist_ok=True)

    parts = [
        "# Auto-Automation Agent — Fix Backlog\n\n",
        f"_Generated from {len(rows)} step logs, {len(unique)} deduped issues._\n\n",
        "## Prioritized fix cards\n\n",
    ]
    for i, r in enumerate(unique, 1):
        parts.append(card(r, i))

    output.write_text("".join(parts), encoding="utf-8")
    print(f"Wrote {output} ({len(unique)} cards)")


if __name__ == "__main__":
    main()
