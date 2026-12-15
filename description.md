---
name: form-fill-assistant
version: 0.1.1
license: MIT
requires: []
---
Guardrails for filling out forms and paperwork from typed or voice input.
Takes the form's fields, the user's answers and the form's recent submissions,
from QC Database custom forms, Autodesk Forma's Forms module, fillable PDFs or
any other form system. Checks the last 3 submissions for an accidental repeat,
blocks upload while required fields are missing unless the user forces it,
remembers standing answers, holds entries to the data quality of earlier
submissions, and reads every field back for approval when a form is copied.
Produces a completed form that the user has approved, with comparison tables
and a saved session that can be resumed.

When to use: the user asks to fill out, complete, submit or copy a form,
inspection report, checklist or daily paperwork.
