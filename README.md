# Form Fill Assistant

*Developed by the [qcdatabase.ai](https://qcdatabase.ai) team.*

Guardrails for AI-assisted paperwork. This skill turns an AI agent into a
conscientious form-filling partner for workers dictating or typing reports in
the field, guarding against the classic failure modes of fast paperwork:

1. **Duplicate submissions** — before completing any form, the agent fetches
   the last 3 submissions of that form type and infers whether the new one is
   a repeat ("you already reported that hydro test yesterday").
2. **Missing required fields** — the agent asks for missing context before
   uploading; the user can force an upload, but the agent guides completion.
3. **Missing optional fields** — a single light probe, never nagging.
4. **Redundant questions** — standing answers like "always skip field X" are
   saved to project memory or an instructions file so nobody is asked twice.
5. **Data quality degradation** — the agent holds each submission to the
   quality bar of the form's own history (prefer `A106` over `Carbon Steel`
   in a pipe grade field if that's what prior forms contain).
6. **Pencil-whipping** — "just copy the last form" triggers a full read-back
   of every field with explicit verbal or typed approval required.
7. **Unreviewed uploads** — every fill ends with a mandatory final sign-off:
   the agent shows the collected data (a field-by-field read-back or the
   comparison table with previous forms) and gets explicit approval of its
   transcription work before anything is uploaded.

The guardrails are pure agent behavior, backed by one stdlib-only helper for
speed: `scripts/form_session.py` keeps the whole fill in a single JSON
session dict — the last 3 submissions plus the in-progress draft — renders a
side-by-side comparison table (markdown inline, or HTML for an artifact) with
one column per previous form plus the new entry, and lets a partially filled
form be saved to file and resumed later without re-fetching the previous
submissions. Previews are on demand, not every fill: the agent shows previous
work when the user asks or when something needs context (a suspected
duplicate, a data-quality question).

## Where it shines

Ideal for **custom forms on the QCDatabase.AI MCP server** and the **Forms
module of Autodesk Forma** (assuming the user has an MCP server for it), but
the guardrails work with any form system, including a plain folder of
fillable PDFs.

## Install

Load `form_fill_assistant.skill` into Claude Code / the Agent SDK. No Python
dependencies.

## License

MIT

## Repository

[github.com/ProcessQualitySolutions/form_fill_assistant](https://github.com/ProcessQualitySolutions/form_fill_assistant)
