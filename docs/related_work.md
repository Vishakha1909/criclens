# Related work for CricLens

Status: targeted literature review for the midway report. Sources below are
primary papers or official ACL Anthology records. This is a reproducible
starting set, not a claim of an exhaustive systematic review.

## 1. Sports commentary and cricket summarization

[Yao et al. (2017)](https://aclanthology.org/W17-3504/) formulate sports-news
construction from live commentary as streaming content selection. Their system
scores incoming commentary sentences and retains high-value text under a
length budget. This is the closest methodological precursor for treating
commentary summarization as content selection. CricLens differs by studying
short aligned windows from multiple sources, abstractive LLM summaries,
source-specific coverage, and claim-level faithfulness rather than online
extractive match-report construction.

[Gaur et al. (2024)](https://aclanthology.org/2024.icon-1.14/) study language
model summaries of 2023 ODI World Cup scorecards and assess factual accuracy,
sports-specific significance, completeness, correctness, and conciseness. It
is directly relevant cricket-domain evidence. Their input is structured
scorecard data; CricLens instead asks what independently written commentary
adds beyond event outcomes and how multiple commentary sources should be
combined.

These papers mean CricLens should not claim novelty merely from applying
language models or summarization to cricket. Its distinct question is
multi-source commentary coverage with source-attributed human ground truth.

## 2. Multi-document coverage and content units

[Nenkova and Passonneau (2004)](https://aclanthology.org/N04-1019/) introduce
the Pyramid Method, which evaluates summary content using human-defined
semantic content units found across multiple reference summaries. CricLens
adopts the core idea that semantic propositions, rather than lexical overlap,
are the right unit for measuring coverage. It changes the role of the units:
they are extracted from source commentary and labeled for source presence,
salience, and factual status rather than weighted only by occurrence in gold
summaries.

[Liu et al. (2023)](https://aclanthology.org/2023.acl-long.228/) propose Atomic
Content Units and release the RoSE human-evaluation benchmark. Their work shows
that fine-grained semantic units can support more robust human evaluation and
highlights protocol effects. CricLens should cite ACUs as a direct annotation
precursor and avoid presenting atomic units themselves as new.

[Wolhandler et al. (2022)](https://aclanthology.org/2022.emnlp-main.389/) ask
whether multi-document benchmarks truly require multiple documents and find
that a single document can sometimes cover the reference content. This
motivates CricLens' RQ1: before claiming a benefit from multiple commentary
sources, quantify the proportion and salience of genuinely source-specific
units.

## 3. Summarization evaluation and factual consistency

[Fabbri et al. (2021)](https://aclanthology.org/2021.tacl-1.24/) provide
SummEval, comparing automatic summarization metrics with expert and crowd human
judgments. It supports evaluating metrics against humans rather than relying on
one automatic score.

[Laban et al. (2022)](https://aclanthology.org/2022.tacl-1.10/) introduce
SummaC and show that input granularity matters for NLI-based inconsistency
detection. CricLens' short over-level passages reduce the long-document
granularity problem but add sports terminology, source disagreement, and
attributed interpretation.

[Fabbri et al. (2022)](https://aclanthology.org/2022.naacl-main.187/) compare
QA- and entailment-based factuality metrics and introduce QAFactEval. The paper
is a reference-free factuality baseline, but its reported benchmark performance
does not establish validity on cricket commentary. CricLens therefore compares
any automatic judge with held-out human labels.

[Honovich et al. (2022)](https://aclanthology.org/2022.naacl-main.287/)
introduce TRUE, an example-level meta-evaluation over factual-consistency data
from multiple grounded-generation tasks. This supports reporting claim/example
classification performance rather than only system-level score correlation.

[Pagnoni et al. (2021)](https://aclanthology.org/2021.naacl-main.383/) provide
FRANK, a human-annotated factuality benchmark with a fine-grained error
typology. CricLens similarly separates unsupported content, contradiction, and
attribution errors instead of reducing every failure to one binary label.

[Scialom et al. (2021)](https://aclanthology.org/2021.emnlp-main.529/) introduce
QuestEval, a reference-free QA-based metric addressing factual consistency and
relevance. It is useful related work for the distinction between requiring no
gold summary and requiring grounding in the input documents.

## 4. LLM judges and claim decomposition

[Fu et al. (2023)](https://aclanthology.org/2023.gem-1.25/) study LLMs as
factuality judges and evaluate them by correlation with human annotations. This
supports the professor's suggestion that an LLM judge may be useful, while also
supporting CricLens' decision not to treat it as unquestioned ground truth.

[Liu et al. (2023)](https://aclanthology.org/2023.emnlp-main.153/) introduce
G-Eval, an LLM-based form-filling evaluation method that reports stronger human
alignment on summarization while also identifying possible bias toward
LLM-generated text. It is a plausible judge design reference, not evidence that
an unvalidated cricket-domain judge will be reliable.

[Wanner et al. (2024)](https://aclanthology.org/2024.starsem-1.13/) show that
factuality scores can be sensitive to how text is decomposed into claims. This
is directly relevant because CricLens' human and automatic protocols both use
atomic claims. Unit extraction errors must be reported separately from support
classification errors where feasible.

## 5. Positioning matrix

| Work | Sports/cricket | Multiple independent commentary sources | Human semantic units | Faithfulness against sources | Meta-evaluates automatic judge |
|---|---:|---:|---:|---:|---:|
| Yao et al. (2017) | yes | no | no | no | no |
| Gaur et al. (2024) | cricket | no; scorecards | no | factual review of scorecard summaries | no |
| Pyramid / RoSE | no | reference summaries | yes | not the primary focus | RoSE evaluates metrics |
| Wolhandler et al. (2022) | no | yes | automated source-dispersion analysis | no | no |
| QAFactEval / SummaC / QuestEval / TRUE | no | generally single-source news or grounded generation | no | yes | benchmarked against human labels |
| CricLens (proposed) | cricket | yes, conditional on permission | yes, source-attributed | yes, plus structured checks | yes, on a cricket subset |

## 6. Literature-backed design consequences

1. Measure source complementarity before claiming multi-source value.
2. Treat atomic-unit annotation as an adaptation of prior protocols, not a new
   general evaluation paradigm.
3. Keep coverage and faithfulness separate: a supported summary may still omit
   unique information.
4. Separate claim decomposition quality from claim support classification.
5. Validate automatic metrics and LLM judges on the target domain.
6. Compare against strong direct-LLM baselines at matched input and output
   budgets.
7. Keep structured score evidence supplementary; it cannot verify tactics,
   conditions, or opinions.
