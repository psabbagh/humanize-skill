# Humanize

**Make AI-written text read like a person wrote it, without changing what it says.** Give it
an email, a blog post, an article, a newsletter or a README. It finds the habits that give
machine writing away and rewrites those sentences. Then it checks that every number, date,
name, link and quotation is still there.

Free, with no API keys, and it runs on your computer. Works in Claude Code and Codex.

The list of habits is built on Wikipedia's
[Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) guide,
checked against it section by section, plus a few shapes the guide doesn't cover. It is not
an AI detector, and it never promises that a text will pass one.

## 1. Install it

**Claude Code.** Open your computer's terminal and run these two commands, one at a time:

```bash
claude plugin marketplace add psabbagh/humanize-skill
```

```bash
claude plugin install humanize@humanize-skill
```

You can also type the same two lines inside Claude Code, starting with `/plugin` instead of
`claude plugin`.

**Codex.** In your terminal:

```bash
codex plugin marketplace add psabbagh/humanize-skill
```

```bash
codex plugin add humanize@humanize-skill
```

Then start a new Claude Code or Codex session so it picks up the skill.

## 2. Paste this first

```text
Humanize this without changing what it says: [paste your text]
```

Or point it at a file: *Make README.md sound less like AI. Keep the code exactly as it is.*

You do not have to type a command; asking is enough. If you prefer one, type `/humanize` in
Claude Code and pick **humanize:humanize**, or type `$` in Codex and pick **humanize**.

## What it looks for

40 kinds of habit, each ranked **strong** (rare in careful human writing) or **weak** (common
in human writing too). A weak one is only mentioned when other habits sit in the same
paragraph, so a single dash or a list of three in your own writing is left alone.

| Kind | For example |
|---|---|
| Staging | "It's not just a tool, it's a teammate." "Here's the thing:" "The result? Two hours saved." |
| Rhythm | A list of three in every sentence. "No setup. No code. Just results." Every sentence the same length |
| Inflation | "marks a pivotal moment", "delve", "a testament to", "nestled", "boasts" |
| No source | "Studies show..." "Experts agree." with nothing named |
| Chatbot leftovers | "Great question!" "I hope this helps." `[Client name]` left unfilled, `utm_source=chatgpt.com` in a link |
| Formatting | Bold labels on every bullet, emoji headings, Title Case headings, a rule between every section |

The full list, with what to write instead, is in
[`skills/humanize/references/tells.md`](skills/humanize/references/tells.md).

## What happens

1. A script reads the text and lists the sentences worth rewriting, each with a hint. It skips
   code, commands, links, quotations, tables and frontmatter, and never changes them.
2. Claude or Codex rewrites those sentences, saying the point directly instead of patching the
   phrase.
3. The script compares the two versions and lists any number, date, name, link, e-mail address
   or quotation that went missing, or that appeared from nowhere. Each one is put back or
   explained.
4. It checks the rewrite again, and stops after two rounds rather than sanding the text flat.

If the text already reads fine, it says so and leaves it alone.

## Make it sound like you

Give it 3 to 10 things you wrote yourself, of the kind you want help with:

```text
Learn how I write from these five emails, then fix this one.
```

It learns your sentence lengths, how often you use contractions, dashes and semicolons, and
which habits on the list are really yours. Those are never flagged for you. You can keep
separate profiles for emails and blog posts. The profile and your samples stay on your
computer in `~/.config/humanize`.

## Works in

| Where | Status |
|---|---|
| Claude Code | Tested: a blog post, a personal post and a README, all facts kept, code untouched |
| Codex | Tested: the whole flow, all facts kept |
| ChatGPT | Works if you upload the skill folder as a ZIP under Skills and use Work mode; not in normal chats |
| Claude apps | Not tested yet |

## What it needs

- Claude Code (a paid Claude plan) or Codex (a ChatGPT plan that includes it).
- Python 3.9 or later. Nothing else to install.
- No API keys and no accounts. Nothing is sent anywhere.

## Also from the same author

Instagram posts have their own rules. For those, the `ig-voice` skill in
[IG Skills](https://github.com/psabbagh/ig-skills) learns the creator's voice and shares this
skill's list of habits.

## Uninstall

```bash
claude plugin uninstall humanize@humanize-skill
```

```bash
codex plugin remove humanize@humanize-skill
```

## For developers

The skill is in [`skills/humanize/`](skills/humanize/). Tests use only the standard library:

```bash
python3 -m unittest discover -s skills/humanize/tests
```

```bash
python3 -m unittest discover -s tests
```

## License

MIT. See [LICENSE](LICENSE). Wikipedia's guide is cited, not copied: everything written here
is original.
