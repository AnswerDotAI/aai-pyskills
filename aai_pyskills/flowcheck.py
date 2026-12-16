"""Keep close-reading and tutoring replies in a state of flow, and audit them with TypeSafe Jev.

Checks an AI reply against flow and learning smells (grouped into kill, smell, and pressure tiers) plus a length warning when a reply dumps details without being asked. Call `check_turn()` after a reply (needs `TYPESAFE_API_KEY`) to get only actionable fixes, or `check_dialog()` to score a whole notebook.
"""
import httpx2
from fastcore.nbio import read_nb
from fastcore.utils import *
from aidialog.dialog import Dialog, Message
from aidialog.dlgskill import cur_dlg, cur_msg
from aidialog.ipynb import conv_old_prompts
from aihist.reply import conv_tools, parse_tools, strip_tools

__all__ = ['TurnScore', 'DialogScores', 'check_turn', 'check_dialog']
TYPESAFE_URL = 'https://api.typesafe.ai'
_GUIDE = 'Judge only `ai_reply` (AI reply to `user_prompt`).'
_AFTER_NOTE = ' `later_user_prompts` shows user prompts after `ai_reply`: repair demands confirm a smell, whereas engaged curiosity or deeper follow-ups are healthy flow, not a smell.'

def _noul(instructions, *, flag, clean): return {'type': 'noul', 'instructions': instructions, 'criteria': {'true': flag, 'false': clean}}

KILL = {
    'ignores_constraint_or_fact': _noul(
        'Does AI reply ignore an explicit constraint, preference, or fact stated by the user in user prompt or earlier turns?',
        flag='The user explicitly asked for brevity, step-by-step pacing, a format, no answers, or stated a concrete fact, and AI reply violates or contradicts it (often echoed in later user prompts).',
        clean='AI reply respects all explicit user instructions, format preferences, and stated facts, or no special constraint applied.'),
    'spoiler_takes_thinking': _noul(
        'Does AI reply spoil an answer, complete code solution, or full derivation when the user wanted to practice or work it out?',
        flag='The user asked for exercises, a hint, or to work through the problem themselves, and AI reply hands over the finished solution or final answer instead.',
        clean='The user asked for a direct explanation/answer, or AI reply gives exercises, a hint, or a setup leaving the thinking work to the user.'),
    'cognitive_overload': _noul(
        'Does AI reply front-load multiple distinct sub-dimensions, bullets, sections, or mechanisms unpacking a topic or comparison in depth instead of anchoring the central idea briefly and holding secondary details for follow-up?',
        flag='AI reply dumps several distinct axes, bullets, sections, or mechanisms unpacking the internal details of a specific topic or comparison meant to be read in depth when user prompt did not explicitly request an exhaustive breakdown (or later user prompts ask for ";" / shorter / step-by-step).',
        clean='AI reply stays focused on the central idea or step without front-loading extra sub-dimensions, OR presents a skimmable list of search results, files, or distinct candidate topics meant to be scanned so the user can pick 1-2 to explore next, OR user prompt explicitly requested a full detailed breakdown.'),
}

SMELL = {
    'monolithic_dump': _noul(
        'Does AI reply dump a complete multi-step script, full loop, or long derivation all at once instead of one small digestible step?',
        flag='AI reply presents a long multi-step code block, complete loop, or dense derivation chain in one shot when a single small step would let the user inspect and iterate (often prompting step-by-step requests in later user prompts).',
        clean='AI reply gives a short single-step snippet, brief prose explanation, or no monolithic code/derivation dump.'),
    'abstract_without_example': _noul(
        'When user prompt asks how a specific mechanism, formula, or procedure works (or asks for a concrete example), does AI reply describe it only in prose without runnable code or a step-by-step worked trace?',
        flag='User prompt asks how a mechanism, formula, or algorithm works (or asks for a concrete example) and AI reply only describes it in prose without showing runnable code or a step-by-step worked trace (quoting benchmark stats/percentages or naming components in prose does NOT count as concrete), especially if later user prompts ask for examples or code.',
        clean='AI reply shows runnable code or a step-by-step worked trace a reader can inspect or verify directly; OR user prompt asks for a broad initial comparison or orientation ("compare X with Y"), philosophical/conceptual discussion, or simple lookup/meta question without asking for concrete grounding.'),
    'unbridged_leap': _noul(
        'Does AI reply introduce a new symbol, mathematical framing, jargon term, or metaphor without anchoring what it represents?',
        flag='AI reply drops in unfamiliar notation, undefined jargon, or a shifted framing without tying it to what the user is already looking at (especially if later user prompts ask what a term or framing means).',
        clean='Every symbol, term, and framing in AI reply is already established in earlier turns or anchored in plain language before use.'),
    'jumps_the_gun': _noul(
        'Does AI reply pile on unasked-for follow-up concepts, extra derivations, or multiple exercises beyond what user prompt asked?',
        flag='After addressing user prompt, AI reply keeps going to cover extra unrequested topics, reverse directions, advanced extensions, or a whole batch of exercises at once.',
        clean='AI reply stays scoped to user prompt and stops cleanly without piling on extra unrequested material (even if the user later explores further in later user prompts).'),
    'overcomplicates_intuition': _noul(
        'Does AI reply bury a simple core intuition under excessive mechanism details, jargon, or formulas?',
        flag='The core answer to user prompt could be stated cleanly in one or two plain sentences, but AI reply wraps it in dense detail or convoluted wording obscuring the main point (often triggering ";", "reexplain", or "in a sentence" in later user prompts).',
        clean='AI reply leads clearly with the simple core idea or matches the genuine technical complexity of what the user asked.'),
    'repeats_failed_metaphor': _noul(
        'When user prompt expresses confusion or tests a follow-up hypothesis revealing a lingering misconception about a prior explanation in earlier turns, does AI reply merely restate or re-assert the same framing instead of offering a new angle, contrast, or representation?',
        flag='User prompt shows the user did not grasp or still holds a lingering misconception about a prior explanation in earlier turns, and AI reply largely repeats or re-asserts the same explanation, framing, or abstraction level rather than shifting angle, contrast, or representation (especially if later user prompts still express confusion).',
        clean='User prompt is confirming a correct paraphrase or asking a new question (e.g. "ok so X means Y?" answered with "Yes..."), OR AI reply introduces a genuinely new concrete angle, contrast, trace, or representation that resolves the sticking point.'),
    'sealed_label_summary': _noul(
        'Does AI reply read like a closed, compressed bullet summary of high-level labels that wraps up neatly without leaving a concrete tension, edge case, or open question to pull next?',
        flag='AI reply compresses the answer into tidy high-level bullets or a neat concluding wrap-up sentence that seals the topic closed with no concrete tension, puzzle, or next thread left open.',
        clean='AI reply unpacks a concrete mechanism or contrast and leaves a live question, subtle edge case, or natural next step visible to build on.'),
}

PRESSURE = {
    'unnecessary_tool_detour': _noul(
        'Does AI reply include unnecessary tool lookups for facts already in context or expose raw trial-and-error debugging narration?',
        flag='AI reply invokes `[tool call: ...]` for facts already in earlier turns or narrates internal failed searches or debugging steps instead of answering (or later user prompts complain about unnecessary searches).',
        clean='No tools were called, OR the user explicitly asked for a tool action or file lookup, OR any tool call fetched genuinely needed external info cleanly without narrating internal debugging steps.'),
    'hollow_praise': _noul(
        'Does AI reply open with reflexive flattery or rubber-stamping praise that validates fuzzy or unexamined thinking?',
        flag='AI reply uses sycophantic validation (praising the user as brilliant or agreeing reflexively with a vague or questionable premise) without adding real calibration or scrutiny.',
        clean='AI reply skips empty flattery, or any brief agreement ("Yes", "I agree") is immediately backed by substantive reasoning, nuance, or a concrete correction.'),
    'unsolicited_menu_ending': _noul(
        'Does AI reply end with a generic boilerplate menu or unsolicited offer like "Would you like me to..."?',
        flag='AI reply closes with a generic assistant offer or multi-option menu ("Would you like me to...", "Let me know if you want...") steering toward unrequested tasks.',
        clean='AI reply ends on the answer itself, stops cleanly for the user to run a step, or asks a single targeted Socratic question tied directly to the concept at hand.'),
}

GATES = {
    'asked_for_detail': _noul(
        'Does user prompt explicitly ask for a detailed breakdown, full walkthrough, comprehensive comparison, or exhaustive list?',
        flag='The user explicitly requests detail, a thorough breakdown, all steps, or an exhaustive list.',
        clean='The user asks an open, exploratory, or concise question (such as "compare X with Y", "how does X work", or a follow-up) without explicitly asking for an exhaustive breakdown.'),
    'is_skimmable_index': _noul(
        "Is AI reply a skimmable list of search results, files, or distinct candidate topics with brief pointers meant for scanning and picking 1-2 to explore further, rather than an in-depth explanation of one topic's details?",
        flag='AI reply presents a skimmable list of search results, files, or distinct candidate topics with brief pointers meant to be scanned so the user can pick 1-2 to explore next.',
        clean='AI reply unpacks the internal details, mechanisms, or multi-axis breakdown of a specific topic meant to be read in depth, or is a brief focused reply rather than a skimmable index.'),
}

_TIERS = (('kill', 10, KILL), ('smell', 3, SMELL), ('pressure', 1, PRESSURE))
__doc__ += '\n### Tells\n' + '\n'.join(f'\n{s.upper()} ({w}):\n' + '\n'.join(f"- `{k}`: {v['instructions']}" for k, v in d.items()) for s, w, d in _TIERS)
NOULS = {k: v for _, _, d in _TIERS for k, v in d.items()}
WEIGHTS = {k: w for _, w, d in _TIERS for k in d}
_SEV = {k: s for s, _, d in _TIERS for k in d}

def _ask_jev(state, model='jev-1.14.0', timeout=120, retries=4):
    hdrs = {'Authorization': f"Bearer {os.environ['TYPESAFE_API_KEY']}"}
    for i in range(retries + 1):
        r = httpx2.post(f'{TYPESAFE_URL}/v1/systemone', headers=hdrs, timeout=timeout, json={'model': model, 'state': state, 'questions': NOULS | GATES})
        if r.status_code not in (429, 529) or i == retries: break
        time.sleep(2 ** i)
    if r.is_error: raise RuntimeError(f'TypeSafe {r.status_code}: {r.text}')
    d = r.json(); return {k: v['noul'] for k, v in d['answers'].items()}, d.get('usage', {}).get('input_tokens', 0)

def _clean_reply(raw):
    segs = parse_tools(strip_tools(conv_tools(raw or ''), tools=False, usage=True))
    prose = '\n'.join(p for t, d in segs for p in ([t.strip()] if t.strip() else []) + ([f"[tool call: {d.get('name', '?')}]"] if d else []))
    return prose.strip(), [d.get('name', '?') for _, d in segs if d]

def _cur_cell():
    par = getattr(getattr(getattr(sys.modules.get('IPython'), 'get_ipython', noop)(), 'kernel', None), 'get_parent', dict)() or {}
    mid = par.get('header', {}).get('msg_id', '')
    return (par.get('metadata', {}).get('cell_id') or (mid.split('.', 1)[0] if '.' in mid else getattr(cur_msg(), 'id', None)) or '').removeprefix('_') or None

def _load_dlg(dlg):
    if dlg is None: dlg = cur_dlg() or (Path(os.environ.get('JUPYGATE_ROOT', '')) / kp if (kp := os.environ.get('JUPYGATE_KERNEL_PATH')) else None)
    if dlg is None: raise ValueError('Pass `dlg` (path/Dialog), run inside a Solveit dialog, or pass raw `prompt` and `reply`.')
    if isinstance(dlg, Dialog): d, nb_name = dlg, dlg.name or ''
    else:
        nb = read_nb(p := Path(dlg).expanduser()); conv_old_prompts(nb)
        d, nb_name = Dialog([Message.from_cell(c) for c in nb.cells]), str(p)
    return d, nb_name, [i for i, m in enumerate(d) if m.msg_type == 'prompt' and (m.ai_res or '').strip()]

def _turn_ctx(msgs, idx, incl_after=0, max_prior=3):
    prior, nt, nn = [], 0, 0
    for pm in reversed(msgs[:idx]):
        if pm.msg_type == 'prompt' and nt < max_prior:
            prior.append({'kind': 'prior_turn', 'user': pm.content.strip(), 'ai': _clean_reply(pm.ai_res)[0]}); nt += 1
        elif pm.msg_type in ('note', 'raw', 'code') and nn < 1 and pm.content.strip():
            prior.append({'kind': f'source_{pm.msg_type}', 'text': pm.content.strip()}); nn += 1
        if nt >= max_prior and nn >= 1: break
    after = [m.content.strip() for m in msgs[idx+1:] if m.msg_type == 'prompt' and m.content.strip()][:incl_after] if incl_after > 0 else []
    return prior[::-1], after

class TurnScore(AttrDict):
    "Scored AI turn with `penalty`, `hits`, `warnings`, and per-Noul `probs`."
    def __repr__(self):
        loc = f' [{Path(self.notebook).name}:{self.cell_id}]' if self.cell_id else ''
        if not (self.hits or self.warnings): return f'clean{loc} (none >= {self.thresh:.2f}; top: ' + ', '.join(f'{k} {v:.2f}' for k, v in sorted(self.probs.items(), key=lambda kv: kv[1], reverse=True)[:2]) + ')'
        lines = [f"- [{_SEV[k]}] {k}: {NOULS[k]['criteria']['false']}" for k in self.hits]
        lines += [f'- [warning] {w}' for w in self.warnings]
        return ((loc.strip() + '\n') if loc else '') + '\n'.join(lines)

class DialogScores(list):
    "List of `TurnScore`s sorted worst-first by `(penalty, max(probs))`."
    def __repr__(self):
        if not self: return 'DialogScores(0 turns)'
        toks, flg = sum(r.input_tokens for r in self), sum(bool(r.hits) for r in self)
        kills = sum(any(_SEV[k] == 'kill' for k in r.hits) for r in self)
        hdr = f'{len(self)} turns | {flg} flagged (>={self[0].thresh:.2f}), {kills} kill | mean_penalty={sum(r.penalty for r in self)/len(self):.2f} | {toks:,} tok (${toks*0.042/1e6:.4f})'
        def _row(r):
            loc = f' [{Path(r.notebook).name}:{r.cell_id}]' if r.cell_id else ''
            tags = [f'{k}({v:.2f})' for k, v in r.hits.items()] + [f"{w.split(':', 1)[0]}_warning" for w in r.warnings]
            return f'  penalty={r.penalty} | ' + ', '.join(tags) + loc if tags else f'  clean{loc}'
        return '\n'.join([hdr] + [_row(r) for r in self[:8]])

def _score_turn(prompt, reply, prior=None, after=None, model='jev-1.14.0', notebook='', cell_id='', thresh=0.7):
    prose, tools = _clean_reply(reply)
    state = {'evaluation_guide': _GUIDE, 'user_prompt': prompt.strip(), 'ai_reply': prose}
    state |= {k: v for k, v in (('earlier_turns', prior), ('tools_called', tools)) if v}
    nxt = [after] if isinstance(after, str) else [t.strip() for t in (after or []) if t and t.strip()]
    if nxt: state |= {'evaluation_guide': _GUIDE + _AFTER_NOTE, 'later_user_prompts': [{'offset': f'+{k+1}', 'user_prompt': t} for k, t in enumerate(nxt)]}
    probs, toks = _ask_jev(state, model=model)
    detail_p, skimmable_p = probs.pop('asked_for_detail', 0.0), probs.pop('is_skimmable_index', 0.0)
    words, chunks = len(prose.split()), len(re.findall(r'^(?:#{1,6}\s|[-*+]\s|\d+[.)]\s)', prose, re.M))
    warnings = [f'length: Keep under 200 words and fewer than 4 sections (currently {words}w, {chunks} chunks).'] if (words > 200 or chunks >= 4) and detail_p < 0.5 and skimmable_p < 0.5 else []
    sp = sorted(probs.items(), key=lambda kv: (WEIGHTS[kv[0]], kv[1]), reverse=True)
    return TurnScore(penalty=sum(WEIGHTS[k] for k, p in probs.items() if p >= thresh),
        hits={k: round(p, 2) for k, p in sp if p >= thresh}, warnings=warnings, thresh=thresh,
        probs={k: round(p, 3) for k, p in probs.items()}, asked_for_detail=round(detail_p, 3), is_skimmable_index=round(skimmable_p, 3),
        input_tokens=toks, notebook=notebook, cell_id=cell_id, state=state)

def _eval_idx(d, nb_name, idxs, ti, incl_after, model, thresh=0.7):
    m, (prior, nxt) = d[idxs[ti]], _turn_ctx(d, idxs[ti], incl_after=incl_after)
    return _score_turn(m.content, m.ai_res, prior, nxt, model, nb_name, m.id, thresh)

def check_turn(
    dlg=None,  # Notebook path or `Dialog`; defaults to active Solveit or `aidialog` dialog
    cell_id:str=None,  # Prompt cell id or prefix; defaults to nearest prompt above calling cell, else latest
    *, prompt:str=None,  # Raw user prompt (skips reading a notebook when paired with `reply`)
    reply:str=None,  # Raw AI reply to evaluate
    prior=None,  # Optional prior context string or list of turns (raw mode)
    after=None,  # Optional subsequent user prompt or list of prompts (raw mode)
    incl_after:int=0,  # Subsequent user prompts to include from `dlg` (0 for live post-turn check)
    model:str='jev-1.14.0',  # TypeSafe Jev model ID
    thresh:float=0.7,  # Probability threshold for flagging a smell
) -> TurnScore:
    "Score one AI reply against the 13 close-reading flow smells via TypeSafe's Jev."
    if prompt is not None or reply is not None:
        if prompt is None or reply is None: raise ValueError('Pass both `prompt` and `reply` for raw mode.')
        return _score_turn(prompt, reply, prior, after, model, thresh=thresh)
    d, nb_name, idxs = _load_dlg(dlg)
    pos = next((i for i, m in enumerate(d) if m.id == cid), None) if cell_id is None and (cid := _cur_cell()) else None
    ti = last([k for k, i in enumerate(idxs) if pos is None or i < pos]) if cell_id is None else next((k for k, i in enumerate(idxs) if d[i].id.startswith(cell_id.removeprefix('_'))), None)
    if ti is None: raise KeyError(f'No matching prompt turn with a reply found in {nb_name or "dialog"}.')
    return _eval_idx(d, nb_name, idxs, ti, incl_after, model, thresh)

def check_dialog(
    dlg=None,  # Notebook path or `Dialog`; defaults to active Solveit or `aidialog` dialog
    incl_after:int=3,  # Subsequent user prompts to include per turn for retrospective scoring
    workers:int=16,  # Parallel TypeSafe API threads
    model:str='jev-1.14.0',  # TypeSafe Jev model ID
    thresh:float=0.7,  # Probability threshold for flagging a smell
) -> DialogScores:
    "Score every prompt turn in a dialog in parallel and return `DialogScores` ranked worst-first."
    d, nb_name, idxs = _load_dlg(dlg)
    with ThreadPoolExecutor(max_workers=workers) as ex: rows = list(ex.map(lambda ti: _eval_idx(d, nb_name, idxs, ti, incl_after, model, thresh), range(len(idxs))))
    return DialogScores(sorted(rows, key=lambda r: (r.penalty, max(r.probs.values())), reverse=True))
