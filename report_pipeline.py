"""
Staged report generation for INTEL-X on a 16 GB GPU.

Stage 1  analytics in Python   -> typo-tolerant category matching, weighted scores
Stage 2  choose format         -> primary + secondary formats -> ordered sections
Stage 3  batch notes (map)     -> each batch of N records -> short structured notes
Stage 4  compress (reduce)     -> only if a section's notes exceed the prompt budget
Stage 5  write sections        -> one LLM call per section, with a running summary
Stage 6  joint summary         -> written last from the section summaries, placed first
Stage 7  verify                -> event IDs cited by the model that are not in the records

No single LLM call grows with the number of records, so prompt size stays
inside num_ctx whatever the size of the case.

Output text uses "N. TITLE" headers so the existing _generate_docx() keeps
working unchanged.
"""
from __future__ import annotations

import json
import logging
import re
from collections import Counter
from typing import Callable, Dict, List, Optional, Sequence

import requests

from backend.core.app_config import Settings
from backend.services.report_formats import (
    CategoryMatcher, UNKNOWN, choose_plan, score_formats, tag_records,
)

log = logging.getLogger("intelx.report")

GenerateFn = Callable[..., str]          # (prompt, *, temperature, num_predict, json_mode, model) -> str
ProgressFn = Callable[[str, int, int], None]  # (stage, done, total)

CHARS_PER_TOKEN = 3.5      # conservative for mixed-language gists
PROMPT_OVERHEAD_TOKENS = 700


# ---------------------------------------------------------------------------
# LLM call (Ollama). Pass your own generate_fn to reuse llm_service instead.
# ---------------------------------------------------------------------------
def make_ollama_generate(settings: Settings,
                         on_stats: Optional[Callable[[Dict], None]] = None) -> GenerateFn:
    """on_stats receives Ollama's timing fields (model, prompt_eval_count,
    eval_count, eval_duration, total_duration) after every call."""
    llm = settings.llm

    def _generate(prompt: str, *, temperature: float, num_predict: int,
                  json_mode: bool = False, model: Optional[str] = None) -> str:
        options = {
            "temperature": temperature,
            "top_p": llm.top_p,
            "repeat_penalty": llm.repeat_penalty,
            "num_ctx": llm.num_ctx,
            "num_predict": num_predict,
        }
        if llm.seed is not None:
            options["seed"] = llm.seed
        payload = {
            "model": model or llm.model_report,
            "prompt": prompt,
            "stream": False,
            "keep_alive": llm.keep_alive,
            "options": options,
        }
        if json_mode:
            payload["format"] = "json"
        r = requests.post(f"{llm.base_url}/api/generate", json=payload,
                          timeout=llm.timeout_seconds)
        r.raise_for_status()
        data = r.json()
        if on_stats:
            on_stats({k: data.get(k) for k in ("model", "prompt_eval_count", "eval_count",
                                               "eval_duration", "total_duration", "done_reason")})
        return data.get("response", "")

    return _generate


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def est_tokens(text: str) -> int:
    return int(len(text) / CHARS_PER_TOKEN) + 1


def cite_id(r: Dict) -> str:
    """Wan No if mapped, else event id: what the report cites."""
    v = r.get("wan_no") or r.get("event_id")
    return str(v) if v is not None else "?"


def _clip(v, n: int) -> str:
    t = re.sub(r"\s+", " ", str(v or "")).strip()
    return t if len(t) <= n else t[:n] + "..."


def build_basic_analytics(records: Sequence[Dict], target: str, scores: Dict) -> Dict:
    """Analytics block used in every section prompt. Records must already be
    tagged with `categories`."""
    tail = target[-10:]
    contacts: Counter = Counter()
    names: Dict[str, str] = {}
    for r in records:
        a, b = str(r.get("calling_no") or ""), str(r.get("called_no") or "")
        if a.endswith(tail):
            other, pty = b, r.get("called_party")
        else:
            other, pty = a, r.get("calling_party")
        if other:
            contacts[other] += 1
            if pty and other not in names:
                names[other] = _clip(pty, 40)
    dates = sorted(str(r.get("date")) for r in records if r.get("date"))
    langs = Counter(str(r.get("language")) for r in records if r.get("language"))
    return {
        "total_calls": len(records),
        "category_counts": scores["category_counts"],
        "format_shares": scores["format_shares"],
        "top_contacts": [(n, c, names.get(n, "")) for n, c in contacts.most_common(12)],
        "first_date": dates[0] if dates else None,
        "last_date": dates[-1] if dates else None,
        "languages": dict(langs.most_common(5)),
        "sources": dict(Counter(r.get("source") for r in records)),
    }


def analytics_text(analytics: Dict) -> str:
    lines = [f"Total calls: {analytics.get('total_calls')}",
             f"Period: {analytics.get('first_date')} to {analytics.get('last_date')}"]
    cats = analytics.get("category_counts") or {}
    if cats:
        lines.append("Categories (calls): " + ", ".join(f"{k} {v:g}" for k, v in list(cats.items())[:12]))
    tops = analytics.get("top_contacts") or []
    if tops:
        lines.append("Top contacts: " + "; ".join(
            f"{n}{' ' + nm if nm else ''} ({c} calls)" for n, c, nm in tops))
    if analytics.get("languages"):
        lines.append("Languages: " + ", ".join(f"{k} {v}" for k, v in analytics["languages"].items()))
    srcs = analytics.get("sources") or {}
    if srcs:
        lines.append("Sources: " + ", ".join(f"{k} {v}" for k, v in srcs.items()))
    return "\n".join(lines)


def record_line(r: Dict, gist_max: int) -> str:
    parts = [f"[{cite_id(r)}] {r.get('date', '')} {r.get('time', '') or ''}".rstrip(),
             f"{r.get('calling_no', '')}"
             + (f" ({_clip(r.get('calling_party'), 30)})" if r.get("calling_party") else "")
             + f" -> {r.get('called_no', '')}"
             + (f" ({_clip(r.get('called_party'), 30)})" if r.get("called_party") else ""),
             "/".join(r.get("categories") or []) or str(r.get("category") or "")]
    if r.get("language"):
        parts.append(str(r["language"]))
    if r.get("subject"):
        parts.append("Subject: " + _clip(r["subject"], 120))
    parts.append("Gist: " + _clip(r.get("gist"), gist_max))
    if r.get("summary"):
        parts.append("Summary: " + _clip(r["summary"], gist_max // 2))
    if r.get("comments"):
        parts.append("Comments: " + _clip(r["comments"], gist_max // 3))
    return " | ".join(parts)


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------
NOTES_PROMPT = """You are an intelligence analyst. Read these intercepted call records \
for target {target} and extract every significant fact.

Return JSON: {{"notes": [{{"id": "...", "date": "...", \
"point": "one or two sentences: who, what, where, when, amounts, places, names, flags"}}]}}
Rules: use only facts in the records. Copy the ID in square brackets exactly. \
One note per call that has meaningful content; merge only exact repeats. \
Skip calls with no content. At most {max_notes} notes.

RECORDS ({first} to {last}):
{records}
"""

COMPRESS_PROMPT = """Merge these analyst notes into fewer, denser notes. Keep every \
event ID that supports a kept fact, in square brackets. Drop repetition. \
Plain lines, one fact per line, at most {max_lines} lines.

NOTES:
{notes}
"""

SECTION_PROMPT = """You are writing one section of a formal, detailed intelligence report \
on target {target}. Report type: {report_type}.

SECTION: {title}
{guidance}
CASE ANALYTICS:
{analytics}
{profile}
EARLIER SECTIONS (summary, for continuity, do not repeat):
{running}

EVIDENCE NOTES (cite event IDs in square brackets, e.g. [E123]):
{notes}

Write only the body of this section in formal, detailed prose, 3-6 paragraphs. \
Name people, numbers, places, amounts and dates exactly as in the evidence and cite \
the ID for every fact. Do not write the section title. Do not use markdown. \
Use only the evidence above; if it is thin for this section, say so in one or two sentences."""

SUMMARY_PROMPT = """Write the {title} of a formal intelligence report on target {target}. \
Report type: {report_type}. {guidance} Two or three paragraphs, formal prose, \
no markdown, no title.

CASE ANALYTICS:
{analytics}

SECTION SUMMARIES:
{sections}"""

# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------
class StagedReportGenerator:
    def __init__(self, settings: Settings, generate_fn: Optional[GenerateFn] = None,
                 progress: Optional[ProgressFn] = None):
        self.s = settings
        self.gen = generate_fn or make_ollama_generate(settings)
        self.progress = progress or (lambda stage, done, total: None)
        self.matcher = CategoryMatcher(settings.report)

    # budget for evidence inside one section prompt
    def _evidence_budget_tokens(self) -> int:
        llm = self.s.llm
        return max(800, llm.num_ctx - llm.num_predict_section - PROMPT_OVERHEAD_TOKENS)

    # -- Stage 1/2 ----------------------------------------------------------------
    def plan(self, records: List[Dict], target: str) -> Dict:
        """Tag categories, score formats and choose the section plan. Cheap (no LLM):
        call it on its own to show the analyst the chosen format before generating."""
        corrections = tag_records(records, self.matcher)
        scores = score_formats(records, self.matcher)
        plan = choose_plan(scores, self.matcher)
        plan["scores"] = scores
        plan["category_corrections"] = corrections
        plan["analytics"] = build_basic_analytics(records, target, scores)
        return plan

    # -- Stage 3 ---------------------------------------------------------------
    def batch_notes(self, records: Sequence[Dict], target: str) -> List[Dict]:
        rc, llm = self.s.report, self.s.llm
        batches = [records[i:i + rc.records_per_batch]
                   for i in range(0, len(records), rc.records_per_batch)]
        notes: List[Dict] = []
        for i, batch in enumerate(batches, 1):
            self.progress("notes", i - 1, len(batches))
            prompt = NOTES_PROMPT.format(
                target=target,
                max_notes=len(batch),
                first=batch[0].get("date"), last=batch[-1].get("date"),
                records="\n".join(record_line(r, rc.gist_max_chars) for r in batch),
            )
            raw = self.gen(prompt, temperature=llm.temperature_notes,
                           num_predict=llm.num_predict_notes, json_mode=True,
                           model=llm.model_notes)
            notes.extend(self._parse_notes(raw, batch))
        self.progress("notes", len(batches), len(batches))
        return notes

    @staticmethod
    def _parse_notes(raw: str, batch: Sequence[Dict]) -> List[Dict]:
        """Notes take their categories from the record they cite, not from the model."""
        by_id = {cite_id(r): r for r in batch}
        batch_cats = sorted({c for r in batch for c in (r.get("categories") or [UNKNOWN])})

        def note(nid: str, date: str, point: str) -> Dict:
            nid = nid.strip().strip("[]")
            rec = by_id.get(nid)
            return {"id": nid if rec else "",
                    "date": str(rec.get("date", "")) if rec else date,
                    "categories": (rec.get("categories") or [UNKNOWN]) if rec else batch_cats,
                    "point": point.strip()}
        try:
            data = json.loads(raw)
            items = data.get("notes", data) if isinstance(data, dict) else data
            return [note(str(n.get("id") or n.get("event_id") or ""), str(n.get("date", "")),
                         str(n["point"]))
                    for n in items or [] if isinstance(n, dict) and n.get("point")]
        except (json.JSONDecodeError, AttributeError, TypeError):
            log.warning("notes batch returned non-JSON; keeping as plain text")
            out = []
            for line in raw.splitlines():
                line = line.strip("-• ").strip()
                if not line:
                    continue
                m = re.match(r"\[([^\]]+)\]\s*(.*)", line)
                out.append(note(m.group(1), "", m.group(2)) if m else note("", "", line))
            return out

    @staticmethod
    def note_line(n: Dict) -> str:
        cid = f"[{n['id']}] " if n.get("id") else ""
        return f"{cid}{n.get('date', '')} ({'/'.join(n.get('categories') or [])}): {n['point']}"

    # -- Stage 4 ---------------------------------------------------------------
    def fit_notes(self, lines: List[str], budget: Optional[int] = None) -> str:
        """Compress notes hierarchically until they fit the evidence budget."""
        budget = budget or self._evidence_budget_tokens()
        text = "\n".join(lines)
        rounds = 0
        while est_tokens(text) > budget and rounds < 4:
            rounds += 1
            chunks, cur, cur_tok = [], [], 0
            for ln in text.splitlines():
                t = est_tokens(ln)
                if cur and cur_tok + t > budget:
                    chunks.append(cur)
                    cur, cur_tok = [], 0
                cur.append(ln)
                cur_tok += t
            if cur:
                chunks.append(cur)
            target_lines = max(5, int(len(text.splitlines()) / len(chunks) * 0.5))
            self.progress("compress", 0, len(chunks))
            merged = [self.gen(COMPRESS_PROMPT.format(notes="\n".join(c), max_lines=target_lines),
                               temperature=self.s.llm.temperature_notes,
                               num_predict=self.s.llm.num_predict_notes,
                               model=self.s.llm.model_notes).strip()
                      for c in chunks]
            text = "\n".join(merged)
        if est_tokens(text) > budget:  # hard stop: keep the start
            text = text[: int(budget * CHARS_PER_TOKEN)]
        return text

    def notes_for_section(self, section: Dict, notes: List[Dict]) -> List[str]:
        cats = set(section.get("categories") or [])
        if cats:
            chosen = [n for n in notes if cats & set(n.get("categories") or [])]
        elif section.get("kind") == "opening":
            chosen = sorted(notes, key=lambda n: n.get("date", ""))[:40]
        else:
            chosen = notes
        return [self.note_line(n) for n in (chosen or notes)]

    # -- Stage 5/6 -------------------------------------------------------------
    @staticmethod
    def clean_body(text: str, title: str) -> str:
        text = re.sub(r"\*\*(.+?)\*\*", lambda m: m.group(1), text)
        text = re.sub(r"^#+\s*", "", text, flags=re.M)
        lines = text.strip().splitlines()
        if lines and title.lower() in lines[0].lower() and len(lines[0]) < len(title) + 12:
            lines = lines[1:]
        return "\n".join(lines).strip()

    def _first_sentences(self, text: str) -> str:
        n = self.s.report.running_summary_sentences
        parts = re.split(r"(?<=[.!?])\s+", text.strip())
        return " ".join(parts[:n])[:600]

    def generate(self, records: Sequence[Dict], target: str,
                 target_profile: str = "", plan: Optional[Dict] = None) -> Dict:
        records = list(records)
        if not records:
            raise ValueError("No records to report on")
        plan = plan or self.plan(records, target)
        analytics = plan["analytics"]
        a_text = analytics_text(analytics)
        report_type = plan["primary_title"]
        notes = self.batch_notes(records, target)

        profile = f"TARGET PROFILE:\n{target_profile.strip()}\n" if target_profile else ""
        body = plan["body"]
        bodies: Dict[str, str] = {}
        summaries: List[str] = []
        total = len(body) + 1
        for i, sec in enumerate(body):
            self.progress("sections", i, total)
            lines = self.notes_for_section(sec, notes)
            if sec["kind"] == "closing":
                # closing sections see what the report found, plus the evidence
                lines = ["Findings of earlier sections:"] + summaries + ["", "Evidence:"] + lines
            evidence = self.fit_notes(lines)
            prompt = SECTION_PROMPT.format(
                target=target, report_type=report_type, title=sec["title"].upper(),
                guidance=f"Guidance: {sec['guidance']}\n" if sec.get("guidance") else "",
                analytics=a_text, profile=profile,
                running="\n".join(summaries[-4:]) or "(none yet)",
                notes=evidence,
            )
            text = self.clean_body(self.gen(prompt, temperature=self.s.llm.temperature_report,
                                            num_predict=self.s.llm.num_predict_section),
                                   sec["title"])
            bodies[sec["title"]] = text
            summaries.append(f"{sec['title']}: {self._first_sentences(text)}")

        self.progress("sections", len(body), total)
        sm = plan["summary"]
        summary_text = self.clean_body(self.gen(
            SUMMARY_PROMPT.format(title=sm["title"].upper(), target=target,
                                  report_type=report_type, guidance=sm.get("guidance", ""),
                                  analytics=a_text, sections="\n".join(summaries)),
            temperature=self.s.llm.temperature_report,
            num_predict=self.s.llm.num_predict_section), sm["title"])
        self.progress("sections", total, total)

        ordered = [(sm["title"], summary_text)] + [(s["title"], bodies[s["title"]]) for s in body]
        report_text = "\n\n".join(f"{n}. {t.upper()}\n\n{b}" for n, (t, b) in enumerate(ordered, 1))

        return {
            "report_text": report_text,
            "report_type": report_type,
            "primary_format": plan["primary_format"],
            "secondary_formats": plan["secondary_formats"],
            "sections": [{"title": t, "text": b} for t, b in ordered],
            "notes": notes,
            "analytics": analytics,
            "format_scores": plan["scores"],
            "category_corrections": plan["category_corrections"],
            "unknown_citations": self.verify_citations(report_text, records),
        }

    # -- Stage 7 ---------------------------------------------------------------
    @staticmethod
    def verify_citations(text: str, records: Sequence[Dict]) -> List[str]:
        known = {cite_id(r) for r in records} | {str(r.get("event_id")) for r in records}
        known.discard("?")
        if not known:
            return []
        cited = set()
        for group in re.findall(r"\[([^\[\]]{1,200})\]", text):
            for c in re.split(r"[,;]\s*", group):
                c = c.strip()
                if c and " " not in c:
                    cited.add(c)
        return sorted(c for c in cited if c not in known)
