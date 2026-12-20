"""
Staged, topic-by-topic report generation for INTEL-X on a 16 GB GPU, using the
Nexus report templates (report_templates.yaml) adapted for one target.

Stage 1  facts in Python       -> category matching, weighted shares, Nexus facts
                                  (active parties, pairs, record links, countries)
Stage 2  route                 -> Nexus routing: primary / secondary / priority
                                  format -> ordered section list
Stage 3  batch notes (map)     -> each batch of N records -> grounded notes
Stage 4  compress (reduce)     -> only if a section's notes exceed the prompt budget
Stage 5  write sections        -> one LLM call per section, with a running summary
Stage 6  executive summary     -> written last from the section summaries, placed first
Stage 7  verify                -> references cited by the model that are not in the records

No single LLM call grows with the number of records, so every prompt stays
inside num_ctx whatever the size of the case.

Output is markdown with "## N. TITLE" section headers.
"""
from __future__ import annotations

import json
import logging
import re
from collections import Counter, defaultdict
from typing import Callable, Dict, List, Optional, Sequence

import requests

from backend.core.app_config import Settings
from backend.services.report_formats import (
    CategoryMatcher, choose_plan, score_formats, tag_records,
)

log = logging.getLogger("intelx.report")

GenerateFn = Callable[..., str]          # (prompt, *, temperature, num_predict, json_mode, model) -> str
ProgressFn = Callable[[str, int, int], None]  # (stage, done, total)

CHARS_PER_TOKEN = 3.5      # conservative for mixed-language gists
PROMPT_OVERHEAD_TOKENS = 700


# ---------------------------------------------------------------------------
# LLM call (Ollama). Pass your own generate_fn to reuse llm_service instead.
# ---------------------------------------------------------------------------
def _check(r) -> None:
    """Like raise_for_status, but keeps Ollama's own error text (e.g. out of memory)."""
    if r.status_code >= 400:
        raise requests.HTTPError(f"Ollama {r.status_code}: {r.text[:500]}", response=r)


def make_ollama_generate(settings: Settings,
                         on_stats: Optional[Callable[[Dict], None]] = None) -> GenerateFn:
    """on_stats receives Ollama's timing fields (model, prompt_eval_count,
    eval_count, eval_duration, total_duration) after every call."""
    llm = settings.llm

    def _generate(prompt: str, *, temperature: float, num_predict: int,
                  json_mode: bool = False, model: Optional[str] = None,
                  system: str = "") -> str:
        options = {
            "temperature": temperature,
            "top_p": llm.top_p,
            "repeat_penalty": llm.repeat_penalty,
            "num_ctx": llm.num_ctx,
            "num_predict": num_predict,
        }
        if llm.seed is not None:
            options["seed"] = llm.seed
        if llm.num_gpu is not None:
            options["num_gpu"] = llm.num_gpu
        payload = {
            "model": model or llm.model_report,
            "prompt": prompt,
            "stream": False,
            "keep_alive": llm.keep_alive,
            "options": options,
        }
        if json_mode:
            payload["format"] = "json"
        if system:
            payload["system"] = system
        if llm.think is not None:
            payload["think"] = llm.think
        r = requests.post(f"{llm.base_url}/api/generate", json=payload,
                          timeout=llm.timeout_seconds)
        _check(r)
        data = r.json()
        if not (data.get("response") or "").strip() and data.get("thinking") \
                and payload.get("think") is not False:
            # The model spent the whole num_predict budget "thinking" and wrote no answer.
            # Ask again once with thinking off so the section is not left empty.
            payload["think"] = False
            r = requests.post(f"{llm.base_url}/api/generate", json=payload,
                              timeout=llm.timeout_seconds)
            _check(r)
            data = r.json()
        if on_stats:
            on_stats({k: data.get(k) for k in ("model", "prompt_eval_count", "eval_count",
                                               "eval_duration", "total_duration", "done_reason")})
        return _strip_thinking(data.get("response", ""))

    return _generate


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _strip_thinking(text: str) -> str:
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.DOTALL).strip()
    fence = re.match(r"^```(?:markdown|md)?\s*\n(.*)\n```$", text, flags=re.DOTALL)
    return fence.group(1).strip() if fence else text


def est_tokens(text: str) -> int:
    return int(len(text) / CHARS_PER_TOKEN) + 1


def _clip(v, n: int) -> str:
    t = re.sub(r"\s+", " ", str(v or "")).strip()
    return t if len(t) <= n else t[:n] + "..."


def _tidy_wan(w) -> str:
    """'CEC-KOL   0382   /09' -> 'CEC-KOL 0382/09' (Nexus _tidy_wan)."""
    w = " ".join(str(w or "").split())
    return re.sub(r"\s*([/\-])\s*", r"\1", w)


def assign_refs(records: Sequence[Dict]) -> None:
    """Nexus reference labels: 'WAN <no>', or 'WAN <no> / Ev <id>' when the
    Wan No repeats or is missing. Stored in r['ref']."""
    wans = Counter(_tidy_wan(r.get("wan_no")) for r in records)
    for r in records:
        wan = _tidy_wan(r.get("wan_no"))
        ev = str(r.get("event_id") or "?")
        if wan and wans[wan] == 1:
            r["ref"] = f"WAN {wan}"
        elif wan:
            r["ref"] = f"WAN {wan} / Ev {ev}"
        else:
            r["ref"] = f"Ev {ev}"


def cite_id(r: Dict) -> str:
    return r.get("ref") or str(r.get("wan_no") or r.get("event_id") or "?")


_JUNK_NAMES = {"", "unknown", "unk", "na", "n/a", "none", "nil", "-", "--", "null",
               "not known", "subject", "0"}


def _clean_name(n) -> str:
    n = str(n or "").strip()
    return "" if n.lower() in _JUNK_NAMES else n


def build_facts(records: Sequence[Dict], target: str, scores: Dict, rules) -> Dict:
    """Nexus build_facts(): deterministic counts the LLM narrates, never recounts.
    Records must have `ref` and `categories`."""
    parties: Dict[str, Dict] = {}
    pair_refs: Dict[tuple, List[str]] = defaultdict(list)
    name_numbers: Dict[str, set] = defaultdict(set)
    countries: Counter = Counter()
    tkey = rules.match_key(target) or target

    def touch(num, name, country, ref):
        name = _clean_name(name)
        key = rules.match_key(num) or (name.lower() if name else "")
        if not key:
            return None
        p = parties.setdefault(key, {"names": set(), "numbers": set(), "refs": []})
        if name:
            p["names"].add(name)
            if num:
                name_numbers[name.lower()].add(key)
        if num:
            p["numbers"].add(str(num).strip())
        if ref not in p["refs"]:
            p["refs"].append(ref)
        if country:
            countries[str(country)] += 1
        return key

    for r in records:
        a = touch(r.get("calling_no"), r.get("calling_party"), r.get("calling_country"), r["ref"])
        b = touch(r.get("called_no"), r.get("called_party"), r.get("called_country"), r["ref"])
        if a and b and a != b:
            pair_refs[tuple(sorted((a, b)))].append(r["ref"])

    def label(key):
        p = parties[key]
        names = " / ".join(sorted(p["names"])) or "Name not given"
        nums = ", ".join(sorted(p["numbers"]))
        tag = " [TARGET]" if key == tkey else ""
        return f"{names} ({nums}){tag}" if nums else names + tag

    dates = sorted(str(r.get("date"))[:10] for r in records if r.get("date"))
    date_counts = Counter(dates)
    ranked = sorted(parties, key=lambda k: -len(parties[k]["refs"]))
    langs = Counter(str(r.get("language")) for r in records if r.get("language"))
    return {
        "target": target,
        "total": len(records),
        "start": dates[0] if dates else "unknown",
        "end": dates[-1] if dates else "unknown",
        "category_counts": scores["category_counts"],
        "format_shares": scores["format_shares"],
        "busiest": date_counts.most_common(5),
        "countries": countries.most_common(10),
        "languages": langs.most_common(5),
        "sources": dict(Counter(r.get("source") for r in records)),
        "unique_parties": len(parties),
        "top_parties": [(label(k), parties[k]["refs"]) for k in ranked[:12]],
        "linked_parties": [(label(k), parties[k]["refs"]) for k in ranked
                           if len(parties[k]["refs"]) > 1 and k != tkey][:25],
        "top_pairs": sorted(((f"{label(a)} <-> {label(b)}", refs) for (a, b), refs in pair_refs.items()),
                            key=lambda x: -len(x[1]))[:10],
        "multi_number_names": {n: len(s) for n, s in name_numbers.items() if len(s) > 1},
    }


def _refs(refs: List[str], n: int = 6) -> str:
    return "; ".join(refs[:n]) + (f"; +{len(refs) - n} more" if len(refs) > n else "")


def facts_text(f: Dict, full: bool = False) -> str:
    """full=True adds record links / pairs (for KEY PERSONS, linkage sections)."""
    L = ["COMPUTED FACTS (authoritative - use these figures, do not recount):",
         f"- Target: {f['target']}",
         f"- Total records: {f['total']}; period {f['start']} to {f['end']}",
         f"- Distinct parties: {f['unique_parties']}",
         "- Records by category: " + ", ".join(f"{c}: {n:g}" for c, n in
                                               list(f["category_counts"].items())[:12])]
    if f["busiest"] and f["busiest"][0][1] > 1:
        L.append("- Busiest dates: " + ", ".join(f"{d} ({n})" for d, n in f["busiest"]))
    if f["countries"]:
        L.append("- Party appearances by country: " + ", ".join(f"{c}: {n}" for c, n in f["countries"]))
    if f["languages"]:
        L.append("- Languages: " + ", ".join(f"{c}: {n}" for c, n in f["languages"]))
    L.append("MOST ACTIVE PARTIES (records they appear in):")
    top = f["top_parties"] if full else f["top_parties"][:8]
    L += [f"- {name}: {len(refs)} [{_refs(refs, 6 if full else 3)}]" for name, refs in top]
    if full and f["top_pairs"]:
        L.append("MOST FREQUENT COMMUNICATING PAIRS:")
        L += [f"- {pair}: {len(refs)} [{_refs(refs)}]" for pair, refs in f["top_pairs"]]
    if full and f["linked_parties"]:
        L.append("RECORD LINKS (same party across these records):")
        L += [f"- {name}: [{_refs(refs, 8)}]" for name, refs in f["linked_parties"]]
    if f["multi_number_names"]:
        L.append("SAME NAME ON MULTIPLE NUMBERS (possible number switching, or a common name): "
                 + ", ".join(f"{n.title()} ({k})" for n, k in f["multi_number_names"].items()))
    return "\n".join(L)


def record_line(r: Dict, gist_max: int) -> str:
    """One record for the notes prompt (Nexus records_text, compacted)."""
    def side(no, pty):
        return f"{_clip(pty, 30) or 'Unidentified'} ({no or 'n/a'})"
    parts = [f"[{cite_id(r)}] {str(r.get('date') or '')[:10]} {r.get('time') or ''}".rstrip()
             + f" | {'/'.join(r.get('categories') or []) or r.get('category') or 'n/a'}",
             f"FROM: {side(r.get('calling_no'), r.get('calling_party'))} -> "
             f"TO: {side(r.get('called_no'), r.get('called_party'))}"]
    if r.get("language"):
        parts.append(f"Language: {r['language']}")
    if r.get("subject"):
        parts.append("Subject: " + _clip(r["subject"], 150))
    parts.append("Content: " + (_clip(r.get("gist"), gist_max) or "(empty)"))
    if r.get("summary"):
        parts.append("Summary: " + _clip(r["summary"], gist_max // 2))
    if r.get("comments"):
        parts.append("Comments: " + _clip(r["comments"], gist_max // 3))
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------
NOTES_PROMPT = """Extract the intelligence-relevant facts from these intercepted calls of target {target}.

Return JSON: {{"notes": [{{"ref": "...", "point": "..."}}]}}
- One note per call that has meaningful content; skip routine calls with nothing of note.
- "ref" = the reference in square brackets, copied exactly (e.g. WAN CEC-KOL 0382/09).
- "point" = 1-3 sentences keeping EXACTLY as stated: names, aliases, phone numbers, places, dates, \
times, quantities, prices, amounts, weapons, vehicles, code words, instructions and plans.
- Do not interpret, assess or add anything not in the text. At most {max_notes} notes.

CALLS ({first} to {last}):
{records}
"""

COMPRESS_PROMPT = """Merge these analyst notes into fewer, denser notes. Keep every \
reference (in square brackets) that supports a kept fact, and keep names, numbers, places, \
amounts and dates exactly. Drop repetition. Plain lines, one fact per line, at most {max_lines} lines.

NOTES:
{notes}
"""

SECTION_PROMPT = """REPORT TYPE: {report_type}
ANALYTIC FOCUS: {emphasis}
TARGET: {target}

{facts}
{profile}
EARLIER SECTIONS (summary, for continuity - do not repeat them):
{running}

EVIDENCE NOTES (cite the reference in square brackets exactly as given):
{notes}

Now write ONLY the body of the section "{title}" (do not write its heading).
INSTRUCTIONS FOR THIS SECTION:
{guidance}

Scale depth to the evidence: if the evidence for this section is thin, say so briefly; never pad."""

SUMMARY_PROMPT = """REPORT TYPE: {report_type}
ANALYTIC FOCUS: {emphasis}
TARGET: {target}

{facts}
{profile}
THE SECTIONS OF THIS REPORT SAY (summaries):
{sections}

Now write ONLY the body of the section "{title}" (do not write its heading).
INSTRUCTIONS FOR THIS SECTION:
{guidance}"""


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------
class StagedReportGenerator:
    def __init__(self, settings: Settings, generate_fn: Optional[GenerateFn] = None,
                 progress: Optional[ProgressFn] = None):
        from backend.core.app_config import phone_rules
        self.s = settings
        self.gen = generate_fn or make_ollama_generate(settings)
        self.progress = progress or (lambda stage, done, total: None)
        self.matcher = CategoryMatcher(settings.report)
        self.rules = phone_rules(settings)

    def _budget(self, num_predict: int, fixed: str) -> int:
        """Tokens left for evidence notes in one prompt."""
        llm = self.s.llm
        used = est_tokens(fixed) + est_tokens(self.s.report.standards)
        return max(600, llm.num_ctx - num_predict - used - PROMPT_OVERHEAD_TOKENS)

    # -- Stage 1/2 ----------------------------------------------------------------
    def plan(self, records: List[Dict], target: str) -> Dict:
        """Tag categories, compute facts and route to a template. Cheap (no LLM):
        call it on its own to show the analyst the chosen format before generating."""
        assign_refs(records)
        corrections = tag_records(records, self.matcher)
        for r in records:
            r["formats"] = sorted({self.matcher.format_of(c) for c in r["categories"]})
        scores = score_formats(records, self.matcher)
        plan = choose_plan(scores, self.matcher)
        plan["scores"] = scores
        plan["category_corrections"] = corrections
        plan["facts"] = build_facts(records, target, scores, self.rules)
        return plan

    # -- Stage 3 ---------------------------------------------------------------
    def batch_notes(self, records: Sequence[Dict], target: str) -> List[Dict]:
        rc, llm = self.s.report, self.s.llm
        # Batches hold at most records_per_batch records AND must leave room in num_ctx
        # for the answer (num_predict_notes); long gists make a batch smaller.
        room = llm.num_ctx - llm.num_predict_notes - est_tokens(NOTES_PROMPT) - PROMPT_OVERHEAD_TOKENS
        batches: List[List[Dict]] = []
        cur, cur_tok = [], 0
        for r in records:
            t = est_tokens(record_line(r, rc.gist_max_chars)) + 2
            if cur and (len(cur) >= rc.records_per_batch or cur_tok + t > room):
                batches.append(cur)
                cur, cur_tok = [], 0
            cur.append(r)
            cur_tok += t
        if cur:
            batches.append(cur)
        notes: List[Dict] = []
        for i, batch in enumerate(batches, 1):
            self.progress("notes", i - 1, len(batches))
            prompt = NOTES_PROMPT.format(
                target=target, max_notes=len(batch),
                first=str(batch[0].get("date"))[:10], last=str(batch[-1].get("date"))[:10],
                records="\n\n".join(record_line(r, rc.gist_max_chars) for r in batch),
            )
            raw = self.gen(prompt, temperature=llm.temperature_notes,
                           num_predict=llm.num_predict_notes, json_mode=True,
                           model=llm.model_notes)
            notes.extend(self._parse_notes(raw, batch))
        self.progress("notes", len(batches), len(batches))
        return notes

    @staticmethod
    def _parse_notes(raw: str, batch: Sequence[Dict]) -> List[Dict]:
        """Who-called-whom, date and formats come from the cited RECORD, not the model."""
        by_ref = {cite_id(r): r for r in batch}
        def _n(x):
            return re.sub(r"(?<!\d)0+(?=\d)", "", re.sub(r"\s+", "", x).upper())
        by_norm = {_n(k): r for k, r in by_ref.items()}
        batch_fmts = sorted({f for r in batch for f in (r.get("formats") or [])})

        def note(ref: str, point: str) -> Dict:
            ref = ref.strip().strip("[]").strip()
            rec = by_ref.get(ref) or by_norm.get(_n(ref))
            if rec is None and ref:   # model wrote only the number
                rec = next((r for k, r in by_ref.items() if k.endswith(ref) or ref in k), None)
            n = {"ref": cite_id(rec) if rec else "", "point": point.strip(),
                 "date": str(rec.get("date") or "")[:10] if rec else "",
                 "formats": (rec.get("formats") or []) if rec else batch_fmts, "who": ""}
            if rec:
                n["who"] = (f"{_clean_name(rec.get('calling_party')) or 'Unidentified'} "
                            f"({rec.get('calling_no') or 'n/a'}) -> "
                            f"{_clean_name(rec.get('called_party')) or 'Unidentified'} "
                            f"({rec.get('called_no') or 'n/a'})")
            return n
        try:
            data = json.loads(raw)
            items = data.get("notes", data) if isinstance(data, dict) else data
            return [note(str(n.get("ref") or n.get("id") or ""), str(n["point"]))
                    for n in items or [] if isinstance(n, dict) and n.get("point")]
        except (json.JSONDecodeError, AttributeError, TypeError):
            # Answer cut short by num_predict: keep every complete {"ref", "point"} object.
            found = re.findall(r'\{\s*"ref"\s*:\s*"((?:[^"\\]|\\.)*)"\s*,\s*'
                               r'"point"\s*:\s*"((?:[^"\\]|\\.)*)"\s*\}', raw or "")
            if found:
                log.warning("notes batch JSON was cut short; kept %d complete notes", len(found))
                return [note(json.loads(f'"{r}"'), json.loads(f'"{p}"')) for r, p in found]
            log.warning("notes batch returned non-JSON; keeping as plain text")
            out = []
            for line in raw.splitlines():
                line = line.strip("-• ").strip()
                if not line:
                    continue
                m = re.match(r"\[([^\]]+)\]\s*(.*)", line)
                out.append(note(m.group(1), m.group(2)) if m else note("", line))
            return out

    @staticmethod
    def note_line(n: Dict) -> str:
        ref = f"[{n['ref']}] " if n.get("ref") else ""
        who = f"{n['who']}: " if n.get("who") else ""
        return f"{ref}{n.get('date', '')} {who}{n['point']}"

    # -- Stage 4 ---------------------------------------------------------------
    def fit_notes(self, lines: List[str], budget: int) -> str:
        """Compress notes hierarchically until they fit the evidence budget."""
        text = "\n".join(lines)
        cache = self.__dict__.setdefault("_compress_cache", {})   # same notes -> same merge, one call
        # Chunk size does not depend on the section, so the same notes give the same chunks
        # (cache hits), and is small enough that a half-length merge fits num_predict_notes.
        chunk_tok = min(budget, self._chunk_tokens())
        rounds = 0
        while est_tokens(text) > budget and rounds < 4:
            rounds += 1
            chunks, cur, cur_tok = [], [], 0
            for ln in text.splitlines():
                t = est_tokens(ln)
                if cur and cur_tok + t > chunk_tok:
                    chunks.append(cur)
                    cur, cur_tok = [], 0
                cur.append(ln)
                cur_tok += t
            if cur:
                chunks.append(cur)
            target_lines = max(5, int(len(text.splitlines()) / len(chunks) * 0.5))
            self.progress("compress", 0, len(chunks))
            merged = []
            for c in chunks:
                key = ("\n".join(c), target_lines)
                if key not in cache:
                    cache[key] = self.gen(COMPRESS_PROMPT.format(notes=key[0], max_lines=target_lines),
                                          temperature=self.s.llm.temperature_notes,
                                          num_predict=self.s.llm.num_predict_notes,
                                          model=self.s.llm.model_notes).strip()
                merged.append(cache[key])
            text = "\n".join(merged)
        if est_tokens(text) > budget:  # hard stop: keep the start
            text = text[: int(budget * CHARS_PER_TOKEN)]
        return text

    def _chunk_tokens(self) -> int:
        return max(800, int(self.s.llm.num_predict_notes * 1.6))

    def _digest(self, notes: List[Dict]) -> List[tuple]:
        """Compress ALL notes once, in date order, in fixed chunks; each merged chunk keeps
        the formats of the notes in it. Built on first need and shared by every section."""
        if getattr(self, "_digest_cache", None) is not None:
            return self._digest_cache
        ordered = sorted(notes, key=lambda n: n.get("date", ""))
        chunks, cur, cur_tok = [], [], 0
        for n in ordered:
            t = est_tokens(self.note_line(n))
            if cur and cur_tok + t > self._chunk_tokens():
                chunks.append(cur)
                cur, cur_tok = [], 0
            cur.append(n)
            cur_tok += t
        if cur:
            chunks.append(cur)
        out = []
        for i, c in enumerate(chunks):
            self.progress("compress", i, len(chunks))
            text = self.gen(COMPRESS_PROMPT.format(notes="\n".join(self.note_line(n) for n in c),
                                                   max_lines=max(5, len(c) // 2)),
                            temperature=self.s.llm.temperature_notes,
                            num_predict=self.s.llm.num_predict_notes,
                            model=self.s.llm.model_notes).strip()
            out.append((text, {f for n in c for f in (n.get("formats") or [])}))
        # Still too long for a section prompt? Merge neighbouring chunks again (keeps formats),
        # so later sections take their evidence straight from the digest with no more calls.
        target = int(self.s.llm.num_ctx * 0.4)
        rounds = 0
        while len(out) > 1 and est_tokens("\n".join(t for t, _ in out)) > target and rounds < 3:
            rounds += 1
            pairs = [out[i:i + 2] for i in range(0, len(out), 2)]
            out = []
            for i, pr in enumerate(pairs):
                self.progress("compress", i, len(pairs))
                joined = "\n".join(t for t, _ in pr)
                keep = max(5, int(len(joined.splitlines()) * target / est_tokens(joined) / len(pairs)))
                text = self.gen(COMPRESS_PROMPT.format(notes=joined, max_lines=keep),
                                temperature=self.s.llm.temperature_notes,
                                num_predict=self.s.llm.num_predict_notes,
                                model=self.s.llm.model_notes).strip()
                out.append((text, set().union(*(f for _, f in pr))))
        self._digest_cache = out
        return out

    def evidence_for(self, section: Dict, notes: List[Dict], budget: int,
                     prefix: Optional[List[str]] = None) -> str:
        """The section's own notes if they fit; otherwise the shared digest (only the
        chunks that touch the section's formats), compressed further only if needed."""
        prefix = prefix or []
        lines = prefix + self.notes_for_section(section, notes)
        if est_tokens("\n".join(lines)) <= budget:
            return "\n".join(lines)
        digest = self._digest(notes)
        fmts = set(section.get("formats") or [])
        parts = [t for t, f in digest if fmts & f] if fmts else []
        if not parts:
            parts = [t for t, _ in digest]
        return self.fit_notes(prefix + "\n".join(parts).splitlines(), budget)

    def notes_for_section(self, section: Dict, notes: List[Dict]) -> List[str]:
        fmts = set(section.get("formats") or [])
        if fmts:
            chosen = [n for n in notes if fmts & set(n.get("formats") or [])]
            if len(chosen) < 3:             # too thin on its own: give everything
                chosen = notes
        elif section.get("kind") == "opening":
            chosen = sorted(notes, key=lambda n: n.get("date", ""))[:15]
        else:
            chosen = sorted(notes, key=lambda n: n.get("date", ""))
        return [self.note_line(n) for n in chosen]

    # -- Stage 5/6 -------------------------------------------------------------
    @staticmethod
    def clean_body(text: str, title: str) -> str:
        """Drop a repeated heading; turn '**1. X**' style headings into '###'."""
        text = _strip_thinking(text)
        lines = text.strip().splitlines()
        while lines and (not lines[0].strip() or (
                title.lower() in re.sub(r"[#*\d.]", "", lines[0]).strip().lower()
                and len(lines[0]) < len(title) + 14)):
            lines = lines[1:]
        out = []
        for ln in lines:
            ln = re.sub(r"^#{1,2}\s+", "### ", ln)            # no section-level headings inside
            ln = re.sub(r"^###\s*\*\*(.+?)\*\*\s*$", r"### \1", ln)
            out.append(ln)
        return "\n".join(out).strip()

    def _first_sentences(self, text: str) -> str:
        n = self.s.report.running_summary_sentences
        prose = " ".join(ln for ln in text.splitlines()
                         if ln.strip() and not ln.lstrip().startswith(("|", "#", "-", "*")))
        parts = re.split(r"(?<=[.!?])\s+", prose.strip())
        return " ".join(parts[:n])[:600]

    def _num_predict(self, sec: Dict) -> int:
        return self.s.report.num_predict_table_section if sec.get("table") \
            else self.s.llm.num_predict_section

    def generate(self, records: Sequence[Dict], target: str,
                 target_profile: str = "", plan: Optional[Dict] = None) -> Dict:
        records = list(records)
        if not records:
            raise ValueError("No records to report on")
        plan = plan or self.plan(records, target)
        facts = plan["facts"]
        report_type, emphasis = plan["primary_title"], plan["emphasis"]
        self._digest_cache, self._compress_cache = None, {}   # fresh for every report
        notes = self.batch_notes(records, target)
        profile = f"TARGET PROFILE (OSINT):\n{target_profile.strip()}\n" if target_profile else ""
        system = self.s.report.standards
        temp = self.s.llm.temperature_report

        body = plan["body"]
        writable = [s for s in body if s["kind"] != "summary"]
        bodies: Dict[str, str] = {}
        summaries: List[str] = []
        total = len(body)
        for i, sec in enumerate(writable):
            self.progress("sections", i, total)
            full = sec["title"] in ("KEY PERSONS", "NETWORK LINKAGE ASSESSMENT") or sec["kind"] == "closing"
            f_text = facts_text(facts, full=full)
            prefix = (["Findings of earlier sections:"] + summaries + ["", "Evidence:"]
                      if sec["kind"] == "closing" else [])
            npred = self._num_predict(sec)
            fixed = SECTION_PROMPT.format(report_type=report_type, emphasis=emphasis, target=target,
                                          facts=f_text, profile=profile,
                                          running="\n".join(summaries[-4:]) or "(none yet)",
                                          notes="", title=sec["title"], guidance=sec["guidance"])
            evidence = self.evidence_for(sec, notes, self._budget(npred, fixed), prefix)
            prompt = SECTION_PROMPT.format(report_type=report_type, emphasis=emphasis, target=target,
                                           facts=f_text, profile=profile,
                                           running="\n".join(summaries[-4:]) or "(none yet)",
                                           notes=evidence or "(no notes)", title=sec["title"],
                                           guidance=sec["guidance"])
            text = self.clean_body(self.gen(prompt, temperature=temp, num_predict=npred,
                                            system=system), sec["title"])
            bodies[sec["title"]] = text
            summaries.append(f"{sec['title']}: {self._first_sentences(text)}")

        for sec in body:
            if sec["kind"] != "summary":
                continue
            self.progress("sections", len(writable), total)
            prompt = SUMMARY_PROMPT.format(report_type=report_type, emphasis=emphasis, target=target,
                                           facts=facts_text(facts), profile=profile,
                                           sections="\n".join(summaries), title=sec["title"],
                                           guidance=sec["guidance"])
            bodies[sec["title"]] = self.clean_body(
                self.gen(prompt, temperature=temp, num_predict=self._num_predict(sec) + 300,
                         system=system), sec["title"])
        self.progress("sections", total, total)

        ordered = [(s["title"], self.fix_citations(bodies.get(s["title"], ""), records)) for s in body]
        report_text = "\n\n".join(f"## {n}. {t}\n\n{b}" for n, (t, b) in enumerate(ordered, 1))
        return {
            "title": f"{report_type} - {target}",
            "report_text": report_text,
            "report_type": report_type,
            "primary_format": plan["primary_format"],
            "secondary_formats": plan["secondary_formats"],
            "priority_formats": plan["priority_formats"],
            "sections": [{"title": t, "text": b} for t, b in ordered],
            "notes": notes,
            "facts": facts,
            "format_scores": plan["scores"],
            "category_corrections": plan["category_corrections"],
            "unknown_citations": self.verify_citations(report_text, records),
        }

    # -- Stage 7 ---------------------------------------------------------------
    @staticmethod
    def fix_citations(text: str, records: Sequence[Dict]) -> str:
        """Repair small typos in the station part of a cited WAN, e.g. 'WAN CEC-KL 0118/07'
        -> 'WAN CEC-KOL 0118/07', but only when exactly one record has that number and a
        near-identical station. Anything else is left for verify_citations to flag."""
        import difflib

        def num(x):
            return re.sub(r"(?<!\d)0+(?=\d)", "", x)
        by_num = defaultdict(set)
        for r in records:
            m = re.match(r"^(.*\S)\s+(\d+\s*/\s*\d+)$", _tidy_wan(r.get("wan_no")))
            if m:
                by_num[num(m.group(2).replace(" ", ""))].add(m.group(1))

        def repl(m):
            station, number = m.group(1), m.group(2)
            known = by_num.get(num(number), set())
            if not known or station.upper() in {k.upper() for k in known}:
                return m.group(0)
            close = [k for k in known if difflib.SequenceMatcher(None, station.upper(), k.upper()).ratio() >= 0.75]
            if len(close) != 1:
                return m.group(0)
            log.info("citation typo fixed: WAN %s %s -> WAN %s %s", station, number, close[0], number)
            return f"WAN {close[0]} {number}"

        def fix_group(g):
            return "[" + re.sub(r"(?i)WAN\s+([A-Z][A-Z0-9\-]*?)\s+(\d+/\d+)", repl, g.group(1)) + "]"
        return re.sub(r"\[([^\[\]]{1,300})\]", fix_group, text or "")

    @staticmethod
    def verify_citations(text: str, records: Sequence[Dict]) -> List[str]:
        """References in [ ] that look like record refs but match no record."""
        def norm(s):   # 'WAN CEC-KOL 0682/05' == 'WAN CEC-KOL 682/5' (leading zeros ignored)
            return re.sub(r"(?<!\d)0+(?=\d)", "", re.sub(r"\s+", "", s).upper())
        known = {norm(cite_id(r)) for r in records}
        known |= {norm(f"WAN {r.get('wan_no')}") for r in records if r.get("wan_no")}
        known |= {norm(str(r.get("wan_no"))) for r in records if r.get("wan_no")}
        bad = set()
        for group in re.findall(r"\[([^\[\]]{1,300})\]", text):
            items = []
            for c in re.split(r";\s*", group):
                # 'WAN CEC-KOL 524/2, 519/2, 620/8' -> three refs with the same prefix
                parts = [x.strip() for x in c.split(",") if x.strip()]
                if parts and re.match(r"(?i)^wan\b", parts[0]):
                    m = re.match(r"(.*\s)\S+$", parts[0])
                    prefix = m.group(1) if m else ""
                    items += [parts[0]] + [x if re.match(r"(?i)^(wan|ev)\b", x) else prefix + x
                                           for x in parts[1:]]
                else:
                    items.append(c.strip())
            for c in items:
                if not re.match(r"(?i)^(wan|ev)\b", c):
                    continue
                c = re.sub(r"(?i)\s*\+\d+\s*more$", "", c)
                if norm(c) not in known:
                    bad.add(c)
        return sorted(bad)
