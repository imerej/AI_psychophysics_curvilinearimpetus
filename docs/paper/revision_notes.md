# Revision notes: impetus paper checked against three writing guides

## Guides used
1. **Mensh & Kording (2017), "Ten simple rules for structuring papers"**, *PLOS Computational Biology* 13(9): e1005619. https://doi.org/10.1371/journal.pcbi.1005619
   The rules: one central contribution; write for naive readers with consistent terms; context–content–conclusion at every scale; no zig-zagging; an abstract of context, gap, approach, results and significance; an introduction that funnels to the gap; results in a logical sequence; a discussion that says how the gap was filled and its limits.
2. **Gopen & Swan (1990), "The Science of Scientific Writing"**, *American Scientist* 78(6): 550–558.
   The rules: keep the subject close to its verb; put old, linking information at the start of a sentence (topic position); put the new, important point at the end (stress position); one point per sentence; put the action in the verb.
3. **Whitesides (2004), "Whitesides' Group: Writing a Paper"**, *Advanced Materials* 16(15): 1375–1377. https://doi.org/10.1002/adma.200400767
   The rules: the paper is built around its data, figures and tables; give an informative title; state the conclusions explicitly; list the unsolved problems; avoid vague wording.

## What the check found, and what changed

| Guide rule | Problem in v1 | Change in v2 |
|---|---|---|
| One central message (M&K 1; Whitesides, title) | The title was a question listing three model families. The abstract listed every model and ended with a process sentence. | The title now states the finding. The abstract carries one message: the error appears in one generator family and only when the model must produce the motion. |
| Abstract structure: context, gap, approach, results, significance (M&K 5) | The gap was implicit and the abstract ran to about 280 words, with long lists in parentheses. | Rewritten in that order, at about 220 words. Model lists were moved to the Methods. |
| Introduction funnels to the gap (M&K 6) | The gap ("errors, not accuracy, are untested") was buried mid-paragraph. A project-diary paragraph (Kaggle, A100, dates) closed the introduction. | The gap now has its own paragraph. The introduction ends with the question, the three readouts and a one-line preview of the answer. The diary paragraph was removed, and compute details moved to the Methods. |
| Consistent terms (M&K 2) | "Curving", "impetus", "keeps curving" and "curving future" were used interchangeably. | A **Terms** paragraph defines *keeps curving*, *bends outward*, *straight*, *curving foil* and *straight control*, and they are used consistently. |
| Context–content–conclusion and topic sentences (M&K 3, 7) | Results paragraphs opened with exclusion counts ("Of 180 clips, 36 were excluded…"), which buried the finding. | Every Results paragraph now opens with its conclusion. Exclusions come last in each paragraph. |
| Stress position and one point per sentence (Gopen & Swan) | Long Methods sentences stacked parentheses (models, frames, steps, seeds). Key numbers sat mid-sentence. | Those sentences were split. New and important information (rates, p-values) was moved to the ends of sentences. |
| Figures carry the message (Whitesides; M&K 7) | Captions only described what was plotted. | Each caption for a table or figure of results now opens with its take-home sentence. |
| Discussion: how the gap was filled, then the limits (M&K 8) | The discussion opened with a summary, and the "what absence means" and limitation points mixed. | Discussion subsections are now headed by their claims ("The error can be learned from video", "…is not inevitable", "Generating and judging dissociate"). The limitations are numbered and ordered. |
| Explicit conclusions and unsolved problems (Whitesides) | There was no conclusions statement, and next steps were a to-do list (costs, GPU hours). | Replaced with **Conclusions and open questions**: one sentence of conclusions and three scientific open questions. |
| Statistics stated cleanly | The item-level vs clip-level tests were explained in two places. | The item-level test is declared primary once, in the Methods. The Results give clip-level p-values only for comparison. |
| Citations | Author–year style. | Switched to **numbered citations [1]–[18], ordered by first appearance**. |

Data, numbers, figures and conclusions are unchanged; no new data were collected. The previous version is kept as `src/paper_v1.tex`.
