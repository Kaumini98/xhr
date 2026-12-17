# 0009: Four languages, and how XHR finds the right one

Date: 2026-12-17 | Status: Accepted | Phase: 1 | Task: T1.5

Evidence of approval: the return of language handling was decided by the senior, 17 Dec 2026,
reported by Kaumini. It replaces the "English only" agreement of 16 Dec 2026. How it works (below)
was approved by Kaumini (developer) in the T1.5 plan, to be reviewed by the senior at the gate.

## Context
Many factory workers read Sinhala or Tamil, or type Singlish (Sinhala in English letters). XHR must
reply in the worker's language, so it must first find out which one that is, for every message.

## Options considered
| Option | For | Against | Evidence |
| --- | --- | --- | --- |
| **Detector** A. Our own: count letters, then look for Singlish words | Free, fast, no new package; nothing leaves our server | The word list needs care and will miss spellings | P1-U3: 40 of 40. On 35 harder messages outside that set (tried by hand, 17 Dec): 33, with 18 of 20 in Singlish |
| B. A language detection library | Knows many languages | A new dependency, and we know of none that offers Singlish | Not tried |
| C. Ask the model | Understands unusual spelling | Cost and waiting time for every message; normal tests may not call it | Not tried |
| **Chosen language** **D. The worker's choice wins over the message** | Helps workers who type Singlish but prefer to read Sinhala | They must type `language auto` to go back | Chosen by Kaumini; not yet tried with workers |
| E. The message wins | Always matches what was typed | The choice almost never has an effect | Not built |

## Decision
A and D. XHR uses the first of these that gives an answer: the language the worker chose, the language
of the message, the language of the last clear message it remembers, English.

## Consequences
- The choice is stored in PostgreSQL (`users.preferred_language`), because our Valkey loses its data
  at `make down`. Empty means automatic.
- **Privacy:** a language can hint at a person's community. Never log it with an employee ID.
- The fixed replies exist in four languages. Every new one needs four texts and a reader who checks
  them.
- Tamil typed in English letters is not supported. It is usually taken for English; the worker can
  type `language tamil`.
- The web pages and the API's error messages stay in English.
- The same person wrote the word list and the test messages, so P1-U3 looks better than real life.
  Replace some messages with real ones from workers.

**Open question for the senior (17 Dec 2026):** later phases also had language work: Sinhala and
Tamil policy documents (T3.1), formats for amounts and dates (T2.9) and language groups in the evals.
Does that come back too, within the same 3 weeks?

## Revisit when
T1.10 shows how well the model writes each language, or real messages from workers are available.
