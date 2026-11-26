# The tells

Read this when a flag needs explaining, when someone disputes one, or when you change the list in
`scripts/tells.py`.

The list is built on Wikipedia's [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing)
guide, kept by WikiProject AI Cleanup, checked section by section against revision 1387041075 on
2026-11-25 (the map is at the end of this file). Wikipedia's text is not copied here: the entries,
wording and examples are ours. The strong and weak ranking, the shapes the guide does not cover
(run-ups, arguing with no one, set-up questions, fragments) and the checks in the script are ours too.

## Why machine text sounds the way it does

A model picks the most likely next word, so by default it makes the choice that suits the widest
range of readers and subjects. A person writes for one reader about one thing, so their choices are
uneven and specific. Every tell below is a form of that safe default: a sentence that signals
importance instead of adding a fact, a shape used by rule, an ordinary fact dressed up, or text left
over from the chat.

Favorite words change with each model release. The shapes last longer, which is why the list leads
with shapes.

## Strong and weak

Every habit here is something a careful writer can also do on purpose. So each carries a strength:

- **Strong**: rare in careful human writing. One sighting is worth a rewrite.
- **Weak**: common in human writing. Listed only when another, different tell sits in the same
  paragraph, or when the whole text is full of tells (four or more strong ones, at four or more per
  1,000 words). Alone, it is ignored.

In a **message** (chat, comment, a quick note), nothing is listed unless two different tells appear,
or a chatbot line or a knowledge-cutoff line is left in.

Measured on 2026-11-25: five Paul Graham essays (2004 to 2013, 22,400 words) got 0 to 1.1 strong
flags per 1,000 words; four Python PEPs (19,000 words) got none. On 2026-11-25 and 26, the same six
prompts (blog post, email, article, LinkedIn post, README, personal post) went to Claude Code, to
OpenAI's model through Codex, and to Claude with no writing guidance: 11 of the 18 drafts had strong
tells, 5 of them an unfilled placeholder such as `[Client name]`. The OpenAI drafts leaned on lists;
the Claude ones on contrasts and "no X, no Y" fragments. The other 7 drafts had nothing strong, so the
check leaves them alone.

## The list

Names match the `key` in the script's JSON output.

### Staging: signals importance instead of adding a fact

| key | Looks like | Do instead |
|---|---|---|
| `contrast` | "It's not just a tool, it's a teammate." "This doesn't mean X. It means Y." "..., no guessing." | Say the Y. Keep a contrast only when the reader really believed the X, or both halves carry information ("not only X but also Y" is weak for that reason). |
| `closer` | "That's the real win." "That distinction matters." "Let that sink in." The same short line ending several paragraphs. | Cut it, or replace it with the consequence it is pointing at. |
| `saying` | "The real question is..." "At its core..." "Trust is the currency of sales." | State the specific claim. |
| `run-up` | "Let's dive in." "Here's the thing." "Honestly?" "The hard part is..." "What nobody tells you is..." "I'm thrilled to announce..." | Start with the point. Name the thing "the part" stands for. |
| `strawman` | "I'm not saying X." "You might think X, but..." "A tempting approach would be..." "None of this means..." | Cut the defense; keep any real claim inside it. |
| `setup-question` | "The result? Two hours saved." | "We saved two hours." |
| `colon-reveal` | "Here's the truth: most people quit." | "Most people quit." |

### Rhythm: a shape used by rule

| key | Looks like | Do instead |
|---|---|---|
| `triad` | Three or more "A, B, and C" lists, more than about one per 120 words (or twice the writer's rate). | Keep the lists whose meaning has three parts; merge or cut the rest. |
| `fragments` | "No setup. No code. Just results." "Every. Single. Day." "No hype, no tips, no tricks." | One sentence that says what it is. |
| `dash` | Em or en dashes in prose. Always weak: Wikipedia now lists heavy dash use as a historical sign, since newer models often avoid dashes altogether. With a profile, a whole-text note when the draft uses more than twice the writer's rate. | Period, comma, colon or parentheses, whichever says how the parts relate. |
| `same-opening` | Three sentences in a row starting with the same word (four is strong). | Merge some, or start with the action. |
| `mirrored-pair` | "The fix takes an hour. The routing takes two weeks." (weak) | Fine once. |
| `hedge` | "could potentially", "might arguably" (strong); a single "arguably" (weak). | One qualifier where the doubt is real. |
| `hyphen` | "The report is high-quality." (weak) | "The report is high quality." Keep the hyphen before a noun. |

### Inflation: an ordinary fact dressed up

| key | Looks like | Do instead |
|---|---|---|
| `ai-word` | delve, tapestry, testament, interplay, intricacies, garner, underscore (the verb), showcase, meticulous, bolster (strong); crucial, pivotal, robust, enhance, valuable, seamless, quietly, multifaceted, leverage, prioritize, dependable, universally... (weak) | The everyday word, or none. Which words a model overuses changes with every release; Wikipedia keeps the list by era. |
| `significance` | "marks a pivotal moment", "plays a key role", "sets the stage", "has shaped broader discussions about", "represents a shift", "the future looks bright", "faces several challenges", "despite these challenges" | Keep the fact, drop the significance. End on the last concrete fact. |
| `ing-tail` | "..., highlighting how much people wanted it." | Cut it, or make it its own sentence with its own evidence. |
| `sales` | nestled, breathtaking, boasts, unlock, supercharge, cutting-edge, renowned, world-class (all weak: Wikipedia lists promotional wording as a historical sign, and human ads are full of it) | Say plainly what the thing is or does. |
| `authority` | "Studies show...", "Experts agree.", "several publications", "some critics argue". The first kind is skipped when the sentence links or names its source or gives a year. | Name the source and what it found, or cut the claim. |
| `notability` | "featured in several national outlets", "independent coverage", "maintains an active social media presence" (strong); "records identify her as" (weak) | Say what the subject did. |
| `copula` | "serves as", "stands as" (weak) | "is". |

### Leftovers: never meant for the reader

| key | Looks like | Do instead |
|---|---|---|
| `chatbot` | "Great question!" "I hope this helps." "Would you like me to...?" "Here's a revised version:" "Is there anything else?" "while preserving the original meaning" "verify before publishing" | Cut the wrapper, keep the content. |
| `cutoff` | "As of my last update..." "Information is not publicly available." "in the provided sources" "maintains a low profile" | Say what the source doesn't show, or cut. Never fill the gap with a guess. |
| `corrective` | "should be treated as X rather than Y", "does not by itself establish" (strong, typical of models from mid-2026); "should not be confused with" (weak) | State what the source shows. |
| `placeholder` | `[Client name]`, `[new date]`, `PASTE_URL_HERE`, `2025-XX-XX`, "(if available)". Not links, footnotes, `[sic]`, or code such as `List[int]`. | Fill it in or cut it before it goes out. |
| `chatbot-link` | A link ending in `utm_source=chatgpt.com`, `utm_source=openai`, `utm_source=copilot.com` or `referrer=grok.com`. | Remove the tag, and check the source really says what the text claims. |
| `citation-artifact` | `contentReference[oaicite:1]`, `turn0search3`, `【4†source】` | Remove it and cite the real source. |
| `self-ref` | "This article explores..." "In this post, we'll..." (weak) | Say the thing. |
| `heading-echo` | A heading, then a one-line paragraph that repeats it. | Cut the line. |

### Stock lines: fine once, a tell when several gather (all weak)

`stock`: "I hope this email finds you well", "I wanted to reach out", "please don't hesitate",
"at the end of the day", "when it comes to", "it's worth noting". `connector`: a sentence starting
with "Moreover", "Furthermore", "Additionally", "In conclusion".

### Whole text

A stock section heading ("Awards and recognition", "Challenges and legacy", "Future outlook",
"Conclusion"); two or more top-level headings; bold labels starting most list items; four or more bold phrases in running text; two or more headings
or list items starting with an emoji or arrow; two or more Title Case headings (unless the profile
uses them); a horizontal rule between almost every section; three or more one-line paragraphs after
longer ones (not in emails, messages or docs); eight or more sentences all within a few words of the same
length.

## What is never read

Fenced and indented code, reStructuredText literal blocks and directives, inline code, URLs, link
targets, e-mail addresses, tables, HTML, frontmatter, block quotes, and anything in double quotes.
Only the leftovers (`placeholder`, `chatbot-link`, `citation-artifact`) are looked for in tables and
HTML too, since a pasted tag is just as wrong there; never in code.
A phrase someone is quoting or discussing is not a phrase they are using.

## Changing the list

`scripts/tells.py` is shared with `ig-voice` as an identical copy; change both, or the drift test in
each fails. Every new entry needs a test that it fires and, if it is strong, a run over human text to
check it doesn't fire there. A new habit earns an entry only when no existing one covers it.

## Map to Wikipedia's guide

Each section of [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing)
(revision 1387041075, read 2026-11-25), and what this list does with it.

| Wikipedia section | Here |
|---|---|
| Caveats: detection tools, your own detection ability | The reason the skill never claims to be a detector or to beat one, and why weak tells need company |
| Undue emphasis on significance, legacy and broader trends; claims a topic shaped discussions | `significance`, `ing-tail` |
| Undue emphasis on notability, attribution and media coverage; identification by sources; online presence | `notability` |
| Superficial analyses | `ing-tail`, `ai-word` ("valuable insights", "resonate with") |
| Vague expression of connection or association | Rewriting guidance only: "associated with" is too common in human writing to flag by rule |
| Vague attributions and overgeneralization of opinions | `authority` |
| Outline-like conclusions about challenges and future prospects | `significance` ("faces several challenges", "despite these challenges"), stock headings |
| "Awards and recognition" section | Stock headings (whole text) |
| High density of "AI vocabulary" words | `ai-word`, strong for the rarest words, weak for the rest; synonyms are deliberately not added, as the guide asks |
| Avoidance of basic copulatives | `copula`, `sales` ("boasts") |
| Negative parallelisms (not just X but also Y; not X but Y; Y rather than X) | `contrast`, `fragments` ("no X, no Y, just Z"); a plain "rather than" is left alone, since people write it constantly |
| Leads treating lists or broad titles as proper nouns | Not covered: specific to encyclopedia leads |
| Rule of three | `triad` |
| Style: title case, boldface, inline-header lists, wrong heading levels, emoji, curly quotes | Whole-text notes; curly quotes are only made consistent when the text mixes both, because most editors curl quotes on their own |
| Collaborative communication | `chatbot` |
| Hedging disclaimers about source availability (2023-2024, 2024-2025, mid-2026 on) | `cutoff`, `corrective`, `stock` ("it's worth noting") |
| Phrasal templates and placeholder text, date and URL placeholders | `placeholder` |
| Markup irregularities | `citation-artifact`, Markdown markers in a document are covered by the whole-text notes on bold and headings |
| Citations: utm_source | `chatbot-link`; the rest of the citations section (DOIs, ISBNs, access-dates) is specific to encyclopedia references |
| Edit summaries, comments, miscellaneous (AfC, user pages, permissions) | `chatbot` covers "preserved the meaning" lines; the rest is about Wikipedia's editing process |
| Signs of human writing (age of text, plain is/has, plain verbs, qualifiers) | The false-alarm test uses text from before November 30, 2022; the plain-verb advice is in `rewriting.md` |
| Ineffective indicators (perfect grammar, mixed registers, bland or formal prose, transitions alone, unsourced content) | None of these is flagged; transitions (`connector`) are weak only |
| Historical indicators: promotional language, knowledge cutoffs, section summaries, prompt refusals, em dashes, cut-offs, elegant variation | Promotional wording and dashes are weak; cutoff and refusal lines stay strong because they are unmistakable when they do appear; section summaries are weak (`connector`, `closer`); cut-offs and elegant variation are not checked |
