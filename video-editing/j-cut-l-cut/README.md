# J-Cut and L-Cut — Advanced Split-Edit Intelligence

A metadata-driven toolkit for split-edit classification, audio lead/tail measurement, dialogue continuity, reaction coverage, sound bridges, overlap diagnostics and reports.

Python 3.10+, standard library only:
~~~bash
python scripts/report_engine.py templates/transition-analysis.json --format markdown --output report.md
python scripts/report_engine.py templates/transition-analysis.json --format json --output report.json
python -m compileall -q scripts tests
python -m unittest discover -s tests -v
~~~

The engine analyses supplied sequence-relative timeline annotations. It does not decode media, listen to sound, infer speaker intent or modify an NLE timeline. Findings are review prompts, not quality scores.
