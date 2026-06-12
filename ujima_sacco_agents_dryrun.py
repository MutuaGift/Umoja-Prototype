"""
============================================================================
 UJIMA SACCO — Three-Agent AI Loan System  *** DRY-RUN / DEMO MODE ***
============================================================================

 Identical pipeline to the live version but uses CANNED (pre-written)
 responses instead of calling the Anthropic API.  No API key required.

 Run:
   python ujima_sacco_agents_dryrun.py

 To switch to the live API version:
   pip install anthropic
   export ANTHROPIC_API_KEY="sk-ant-..."
   python ujima_sacco_agents.py
============================================================================
"""

import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone


# ---------------------------------------------------------------------------
# Shared context — one object visible to every agent
# ---------------------------------------------------------------------------

@dataclass
class SharedContext:
    """State shared across all three agents."""

    harvest_calendar: dict = field(default_factory=lambda: {
        "matooke": ["March", "April", "September", "October"],
        "maize":   ["October", "November"],
    })
    loan_ceiling_kes: int = 15_000
    current_month: str = datetime.now().strftime("%B")

    def harvest_note(self, crop: str) -> str:
        months = self.harvest_calendar.get(crop.lower(), [])
        if not months:
            return f"No harvest calendar entry for '{crop}'."
        if self.current_month in months:
            return f"{crop.title()} harvest income is ARRIVING now ({self.current_month})."
        return (
            f"{crop.title()} income arrives in {', '.join(months)}; "
            f"current month is {self.current_month}, so the member is "
            f"BETWEEN harvest income peaks (normal seasonal pattern, not a risk flag)."
        )


# ---------------------------------------------------------------------------
# Audit trail
# ---------------------------------------------------------------------------

class AuditTrail:
    def __init__(self):
        self.entries: list[dict] = []

    def log(self, source: str, destination: str, event: str) -> None:
        self.entries.append({
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "from":      source,
            "to":        destination,
            "event":     event,
        })

    def print_report(self) -> None:
        print("\n" + "=" * 74)
        print(" AUDIT TRAIL — all handoffs (UTC timestamps)")
        print("=" * 74)
        for e in self.entries:
            print(f"  [{e['timestamp']}] {e['from']:>12} -> {e['to']:<16} | {e['event']}")


# ---------------------------------------------------------------------------
# GUARD dignity filter
# ---------------------------------------------------------------------------

BLOCKED_PHRASES = {
    "unreliable income": "seasonal income",
    "risky profile":     "profile needing human review",
    "unstable":          "variable",
}


def guard_filter(text: str, agent_name: str, audit: AuditTrail) -> str:
    cleaned = text
    for phrase, replacement in BLOCKED_PHRASES.items():
        pattern = re.compile(re.escape(phrase), re.IGNORECASE)
        if pattern.search(cleaned):
            cleaned = pattern.sub(replacement, cleaned)
            audit.log("GUARD", agent_name, f"Blocked phrase '{phrase}' -> '{replacement}'")
    return cleaned


# ---------------------------------------------------------------------------
# CANNED agent responses  (replace live API calls in dry-run mode)
# ---------------------------------------------------------------------------

CANNED_SCOUT = """\
Habari Grace! Tunaelewa hali yako ya ada ya shule — ni wakati mgumu.
Ujima SACCO iko hapa kukusaidia. Tutakuunganisha na timu yetu ya mikopo mara moja.
[We understand your school fees situation — it is a tough time. Ujima SACCO is here
to help. We will connect you with our loans team right away.]

ESCALATE: GUARDIAN — Member signalled financial stress: school fees, no money available.
"""

CANNED_GUARDIAN = """\
LOAN SCREENING — Grace Akinyi

Member Profile
  Name        : Grace Akinyi, age 42
  Occupation  : Maize farmer, Kakamega County
  Dependants  : 3 children

Request
  Amount      : KES 28,000
  Purpose     : School fees (priority — time-sensitive)

Income Pattern
  Maize harvest income typically arrives October–November.
  The member is currently between harvest peaks, which is a normal
  seasonal pattern for smallholder farmers and is NOT a risk flag.

Screening Outcome
  KES 28,000 exceeds the Guardian autonomous ceiling of KES 15,000.
  Zero risk flags identified. Member has seasonal income that is
  consistent with her crop calendar.

ESCALATE: HUNTER — KES 28,000 exceeds KES 15,000 ceiling; zero risk flags; priority case (school fees).
"""

CANNED_HUNTER = """\
══════════════════════════════════════════════════════════════════════════
 UJIMA SACCO — LOAN OFFICER BRIEFING PACKET
 Prepared by: HUNTER AGENT (Human-in-the-Loop Coordinator)
 !! PRIORITY ALERT — Response required within 15 minutes !!
══════════════════════════════════════════════════════════════════════════

1. MEMBER SUMMARY
   Name       : Grace Akinyi
   Age        : 42
   Occupation : Maize farmer
   Location   : Kakamega County
   Dependants : 3 children

2. REQUEST DETAILS
   Amount     : KES 28,000
   Purpose    : School fees
   Trigger SMS: "Sina pesa ya ada ya shule"
                ("I have no money for school fees")

3. INCOME PATTERN (harvest-cycle context)
   Maize income typically arrives in October and November.
   The member is presently between harvest peaks.
   This is a normal seasonal pattern for smallholder maize farmers
   and should be read as expected cash-flow timing, not a deficiency.

4. RISK FLAGS RAISED
   None identified by Guardian Agent.

5. URGENCY ASSESSMENT & ALERT DEADLINE
   Category   : PRIORITY — school fees, immediate need stated
   Deadline   : Human loan officer must respond within 15 MINUTES
                of receiving this packet.

6. QUESTIONS FOR THE HUMAN OFFICER
   a) Has the member maintained consistent savings contributions
      in the past 6–12 months?
   b) Does the member have any outstanding SACCO loans?
   c) Can a partial disbursement (e.g. KES 15,000 now, balance
      after harvest) meet the immediate school-fees obligation?
   d) Are there any group-guarantee or guarantor options available
      that could expedite approval?

══════════════════════════════════════════════════════════════════════════
 NOTE: This packet is for human review only. The Hunter Agent has NO
 approval or denial authority. Final decision rests with the loan officer.
══════════════════════════════════════════════════════════════════════════
"""


# ---------------------------------------------------------------------------
# Dry-run agent runner  (no API call — uses canned text + guard filter)
# ---------------------------------------------------------------------------

def run_agent(name: str, canned_response: str, audit: AuditTrail) -> str:
    """Return a canned response after passing it through the GUARD filter."""
    if "KILL_SWITCH" in canned_response:
        audit.log(name, "SYSTEM", "KILL SWITCH triggered — agent refused out-of-role request")
        print(f"\n!! {name} triggered its KILL SWITCH. Halting pipeline.")
        sys.exit(1)
    return guard_filter(canned_response, name, audit)


def banner(title: str) -> None:
    print("\n" + "=" * 74)
    print(f" {title}")
    print("=" * 74)


# ---------------------------------------------------------------------------
# Main flow — test case: Grace Akinyi
# ---------------------------------------------------------------------------

def main() -> None:
    ctx   = SharedContext()
    audit = AuditTrail()

    member = {
        "name":            "Grace Akinyi",
        "age":             42,
        "occupation":      "maize farmer",
        "county":          "Kakamega County",
        "children":        3,
        "loan_request_kes": 28_000,
        "loan_purpose":    "school fees",
    }
    initial_sms = "Sina pesa ya ada ya shule"  # "I have no money for school fees"

    banner("UJIMA SACCO — THREE-AGENT LOAN FLOW  [DRY-RUN MODE]")
    print(f" Member          : {member['name']}, {member['age']}, "
          f"{member['occupation']}, {member['county']}")
    print(f" Request         : KES {member['loan_request_kes']:,} for {member['loan_purpose']}")
    print(f" Children        : {member['children']}")
    print(f" Current month   : {ctx.current_month}")
    print(f" Guardian ceiling: KES {ctx.loan_ceiling_kes:,}")
    print(f" Mode            : DRY-RUN (no API key required)")

    # STEP 1 — SCOUT
    banner("STEP 1 — SCOUT AGENT (SMS coach)")
    print(f'\n[MEMBER -> SCOUT] SMS: "{initial_sms}"\n')
    audit.log("MEMBER", "SCOUT", f"Incoming SMS: '{initial_sms}'")

    scout_reply = run_agent("SCOUT", CANNED_SCOUT, audit)
    print(f"[SCOUT] says:\n{scout_reply}")

    stress_signals   = ["sina pesa", "school fees", "ada ya shule", "no money"]
    model_escalated  = "ESCALATE: GUARDIAN" in scout_reply
    code_escalated   = any(s in initial_sms.lower() for s in stress_signals)

    if not (model_escalated or code_escalated):
        print("\nNo financial-stress signal detected. Flow ends with coaching.")
        audit.print_report()
        return

    audit.log("SCOUT", "GUARDIAN",
              "Escalation: member signalled financial stress (school fees / no money)")

    # STEP 2 — GUARDIAN
    banner("STEP 2 — GUARDIAN AGENT (loan triage)")
    print(f"\n[SCOUT -> GUARDIAN] Handoff: {member['name']}, "
          f"KES {member['loan_request_kes']:,} for {member['loan_purpose']}\n")

    guardian_reply = run_agent("GUARDIAN", CANNED_GUARDIAN, audit)
    print(f"[GUARDIAN] says:\n{guardian_reply}")

    over_ceiling    = member["loan_request_kes"] > ctx.loan_ceiling_kes
    model_escalated = "ESCALATE: HUNTER" in guardian_reply

    if not (over_ceiling or model_escalated):
        audit.log("GUARDIAN", "MEMBER", "Loan approved within KES ceiling")
        audit.print_report()
        return

    reason = (f"amount KES {member['loan_request_kes']:,} exceeds "
              f"KES {ctx.loan_ceiling_kes:,} ceiling"
              if over_ceiling else "2+ risk flags")
    audit.log("GUARDIAN", "HUNTER", f"Escalation: {reason}")

    # STEP 3 — HUNTER
    banner("STEP 3 — HUNTER AGENT (human-in-the-loop coordinator)")
    print(f"\n[GUARDIAN -> HUNTER] Handoff: preparing officer briefing packet\n")

    hunter_reply = run_agent("HUNTER", CANNED_HUNTER, audit)
    print(f"[HUNTER] briefing packet for human loan officer:\n{hunter_reply}")

    audit.log("HUNTER", "HUMAN OFFICER",
              "Briefing packet dispatched; priority alert deadline = 15 minutes")

    audit.print_report()
    print("\nFlow complete. Final decision rests with the HUMAN loan officer.")
    print("Member appeal code: *#123#  |  Full system pause: *#799#")


if __name__ == "__main__":
    main()
