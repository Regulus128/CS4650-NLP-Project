# Official DROP evaluator provenance

`drop_eval.py` is copied byte-for-byte from AllenAI's
[allennlp-reading-comprehension](https://github.com/allenai/allennlp-reading-comprehension/blob/14fc0a424441de1b1c9cba8745f678df447b407f/allennlp_rc/eval/drop_eval.py),
revision `14fc0a424441de1b1c9cba8745f678df447b407f`.
Retrieved December 3, 2026. No local modifications were made; all upstream
comments and attribution are preserved. The upstream file has no license header.

The upstream repository's `setup.py` declares `license="Apache"` and links to
AllenNLP. An Apache 2.0 license copy from
[AllenNLP](https://github.com/allenai/allennlp/blob/master/LICENSE) is included as
`LICENSE.allennlp`; the reading-comprehension repository itself has no standalone
license file. This notice applies to the vendored code, not to the DROP data or
the project's own code.

Use `answer_json_to_strings` for conversion and `get_metrics` for individual
answer scoring. Do not alter normalization or multi-span alignment locally.
The [JSONL evaluator](evaluate.py) maximizes EM and F1 independently over nonempty
gold alternatives, matching the upstream evaluation loop.
