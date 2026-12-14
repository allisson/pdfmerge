# PDF Merge

A tool that combines several PDF files, in a chosen order, into one PDF that meets a chosen standard.

## Language

**Output format**:
The PDF standard the merged result must meet: PDF, PDF/A, PDF/X-1a or PDF/X-3.
_Avoid_: type, profile, standard (alone)

**Session**:
A user's workspace on the server, holding their uploaded files and merge result, restorable from a cookie until the user ends it. Exists only in the server edition; the browser edition has no session — closing or reloading the tab discards everything.
_Avoid_: workspace, job
