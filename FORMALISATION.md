# Formalisation style guide

This guide says how to turn a pinned provision into Lean that others can rely on. The worked
example is [`Lexcore/UK/FSMA/S21.lean`](Lexcore/UK/FSMA/S21.lean). Copy its structure.

## 1. Before you start

- The provision must be in the corpus. If it is not, ingest it first
  (`python -m lexcore.ingest <source> <doc>`), in its own pull request with its licence and
  attribution recorded. Never type legal text by hand, and never invent a hash.
- Run `lexcore show <provision-id>` to read the verbatim text and to get the Lean name and hash.
- Read the whole provision and its definitions before writing any code. Note every place where you
  will have to make a choice. Each one becomes an observation.

## 2. Naming

| thing | convention | example |
|---|---|---|
| module file | `Lexcore/<ISO-or-EU>/<Instrument>/<Section>.lean` | `Lexcore/UK/FSMA/S21.lean` |
| jurisdiction | ISO 3166-1 alpha-2 country code; `EU` for EU law; `INTL` for international standards | `UK`, `US`, `DE`, `JP`, `EU` |
| instrument | the instrument's common short name or abbreviation, in UpperCamel or capitals | `FSMA`, `FPO2005`, `MiCA`, `CFR17` |
| section | the unit you formalise, prefixed with its type | `S21`, `Art63`, `Rule144`, `Sch1` |
| namespace | the module path | `Lexcore.UK.FSMA.S21` |
| facts | lowerCamel, a statement that is true or false | `communicatorAuthorised` |
| rules and exceptions | lowerCamel nouns | `restriction`, `authorisedPerson` |
| observation decls | `obs<What>` | `obsTerritorial` |
| observation ids | `<iso>.<instrument>.<section>.<slug>`, lower case, stable forever | `uk.fsma.s21.territorial-limit` |

Use `UK` for the United Kingdom, as legislation.gov.uk does, even though its ISO code is `GB`.

Corpus modules are generated (`Lexcore/Corpus/<Source>/<Doc>.lean`). Never edit them by hand.

## 3. Structure of a module

1. A module docstring. It names the source document, its `as_of` date and licence, says what is
   formalised and what is not, and lists the theorems.
2. `@[citations] def citations : List Pin`, which pins every provision the module rests on.
3. Facts, as numbered indices with a docstring each that cites its provision. Every fact is
   three-valued and has no default.
4. The model, written with `Lexcore.Core` (`Cond`, `Exception`, `Rule`, `Pack`), so that the
   generic theorems apply to it.
5. Observations (`@[observation]`) and a `def observations : List Observation`.
6. Provenance theorems: `allPinned citations`, `citesOnly citations (...)` for every id the
   rules cite, and `observations.all Observation.ok`.
7. Semantic theorems (see section 6).
8. Worked examples, proved by `decide`, which show that the model can reach each verdict.

## 4. When an observation is required

Write one observation for **every** interpretive step. Concretely, an observation is required
when:

| kind | required when |
|---|---|
| `ambiguity` | a word or phrase has more than one reasonable reading, or is undefined and you model it as an input fact. List at least one rejected alternative |
| `carve-out` | you encode, mark or exclude an exception, exemption, proviso or limit. Every carve-out marker the corpus detects in a cited provision must be accounted for by an observation about that carve-out. One observation may cover a provision and its sub-paragraphs |
| `cross-reference` | the text points to another provision, instrument or regulator's rules that the model does not formalise, and so takes as an input |
| `definition-dependency` | the rule uses a defined term. Say where the definition is and how the model represents it |
| `discretion` | someone (a regulator, minister, firm or court) decides something the model cannot decide |
| `temporal` | commencement, transitional provisions, repeal powers, dates or durations matter |
| `scope` | the model covers less (or more) than the provision, or treats a limit on application differently from an exception |
| `translation` | the model reads a translation, or language versions differ. List the alternative readings |

The structure of `Observation` enforces some of this, and so do the checks:

- `quote` must be the verbatim words the choice rests on, copied from `lexcore show`. It is checked
  as a whitespace-normalised substring of the provision text. Quote as little as makes the point.
- `sha256` is a literal hash. It is proved equal to the generated corpus hash.
- `interpretation` says what the model does, in plain words, not what the law "really means".
- `alternatives` gives each rejected reading with the reason for rejecting it. A reason refers to
  the text ("the text says 'applies only if'"), not to convenience.
- `effect` names the facts, conditions or exceptions the choice creates. `affects` lists them as
  ``` ``name ``` so they must exist.
- `tests/test_registry.py` fails when a module cites a provision with exception markers and has no
  observation on that provision, unless the gap is in its list of known gaps.

If you are unsure whether something needs an observation, it does.

## 5. Translations

- **The original-language text is authoritative.** It is pinned as its own corpus document with
  its `lang` and `authoritative: true`.
- **A translation is pinned separately**, as a different corpus document with `authoritative:
  false` and `translation_of` naming the original. Its provisions have their own hashes.
- A rule cites the authoritative text. A formalisation may read a translation for convenience,
  but then needs a `translation` observation that quotes the original (and, where useful, the
  translation in the observation's interpretation). `allAuthoritative citations` should hold for
  the pins a rule rests on.
- EU law is equally authentic in all official languages. The corpus pins the English version. If
  another language version reads differently and the difference matters, write a `translation`
  observation and pin that language version as its own document.
- Never put a machine translation in the corpus as if it were source text. Any translation must
  come from a published source, with its licence recorded.

## 6. Proof expectations

Every formalisation proves at least:

- **Provenance.** `allPinned citations = true`, `citesOnly citations (rule and exception
  cites) = true`, and `observations.all Observation.ok = true`, by `decide` (use `decide +kernel`
  if the elaborator's recursion depth is the limit).
- **Exemptions work.** For each encoded carve-out, a known exemption means the rule does not fire
  (for example `exempt_never_violates`).
- **Fail closed.** `compliant` rests on known facts the text makes decisive (for example
  `compliant_has_known_basis`), and with nothing known the model does not say `compliant`.
- **Not vacuous.** Worked examples reach `violation`, `escalate` and `compliant`.

Rules:

- No `sorry`, `admit`, `native_decide`, `axiom` or `implemented_by` in proofs. The axiom audit
  allows only `propext`, `Classical.choice` and `Quot.sound`.
- No mathlib. Lean core only (Batteries at most, if a later need is agreed).
- Use the generic theorems in `Lexcore.Theorems` rather than re-proving monotonicity.
- Keep proofs robust: prefer `simp only [...]` with named lemmas to a bare `simp`.

## 7. Review checklist

Before asking for review, check:

- [ ] The module path and namespace follow section 2, and `Lexcore.lean` imports the module.
- [ ] Every provision used is pinned in `citations`, and each hash was read with `lexcore show`.
- [ ] Every carve-out marker in every cited provision (`lexcore show` lists them) is accounted
      for by a `carve-out`, `cross-reference` or `scope` observation about that carve-out.
- [ ] Every input fact that stands for an undefined or delegated concept has an observation.
- [ ] Each `quote` is verbatim and minimal, and each rejected alternative has a textual reason.
- [ ] Unknown facts never yield `compliant`. There is a theorem, and a worked example escalates.
- [ ] `lake build`, `lake env lean scripts/AuditAxioms.lean` and
      `uv run lexcore registry --export` all succeed, and the updated `index/registry.json` is
      committed.
- [ ] The module docstring says what is not formalised.
- [ ] No legal advice is implied: the module says it is a reading of the text, and whether it has
      had legal review.

Reviewers read the observations first, then check the model against them, and the proofs last.
