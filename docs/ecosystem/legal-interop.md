# Interop with legal rules-as-code projects

_Checked 2026-12-16._

## Landscape

| Project | What it is (Dec 2026) | Relationship to lexcore |
|---|---|---|
| **Catala** | Literate programming language for law built on default logic. Releases 1.1.0 (Jan 2026), 1.2.0 (Jun), 1.3.0 (Oct). Backends: OCaml, Python, JS, Java, R, plus a Z3 proof platform. **No Lean backend** ([releases](https://github.com/CatalaLang/catala/releases), [opam](https://opam.ocaml.org/packages/catala/), [paper](https://arxiv.org/pdf/2103.03198)) | Closest semantic cousin: defeasible rules with exceptions, like lexcore's `Rule` with exceptions |
| **OpenFisca** | Python tax-benefit engine. Country packages hold YAML **parameters** (values over dates, with a legislative `reference` in metadata) and Python **variables**. Web API with `/parameters`, `/variables`, `/calculate` and an OpenAPI spec ([parameters](https://openfisca.org/doc/coding-the-legislation/legislation_parameters.html), [web API](https://openfisca.org/doc/openfisca-web-api/endpoints.html)) | Dated, cited numeric thresholds, the same data lexcore pins |
| **Blawx** | Visual (Blockly) authoring over s(CASP). v3.0.1, a **Blawx-MCP** server that exposes encodings to coding agents, and an H2 2026 roadmap on "Validation and Harnesses" ([blog](https://app.blawx.dev/content/)) | Agent-facing law encodings; possible test-harness partner |
| **L4** (legalese) | Its CLI exports to `dmn`, `bpmn`, `openfisca` and `catala` (Sept 2026) ([PR #474](https://github.com/legalese/l4-ide/pull/474)) | Shows the export-hub pattern |
| **Akoma Ntoso** | OASIS XML for legislative documents. **AKN 3.1 (Akoma Ntoso v2.0 Part 2) became an OASIS Standard on 13 Oct 2026**, with better metadata for modifications and point-in-time versions. The namespace is unchanged ([OASIS](https://www.oasis-open.org/2026/10/13/akoma-ntoso-v2-0-approved-as-oasis-standard-for-machine-readable-legal-and-legislative-documents/)) | **Source-text format** to import and the identifier scheme to adopt |
| **LegalRuleML** | OASIS rule-metadata vocabulary (deontic operators, authority, temporal validity). No 2026 standard change found ([Vergottini](https://grantvergottini.com/akoma-ntoso/)) | Export target for rule metadata |
| **legislation.gov.uk** | Every item and section is available as AKN by appending `/data.akn`. CLML at `/data.xml`, point-in-time via `/{date}/`. Official MCP server: `legislation/legislation-mcp-ts` ([formats](https://legislation.github.io/data-documentation/formats/overview.html), [drafting tools](https://www.legislation.gov.uk/projects/drafting-tool)) | Direct source for the UK corpus (FSMA s21) |
| **LogiKEy** (Isabelle/HOL) | Deontic logics embedded in HOL for normative reasoning ([paper](https://arxiv.org/pdf/1903.10187), [dataset](https://pmc.ncbi.nlm.nih.gov/articles/PMC7586073/)) | Academic reference for modelling obligation and permission; no direct interop |

### Lean law formalisation efforts (all recent)

- **lexifina/lean-us-law**: US federal law in force (USC + CFR) in Lean 4.35, core only, CC0. Reports 65,288 faults, about 26k proved in Lean. These are the project's own figures and the counts differ between sources ([repo](https://github.com/lexifina/lean-us-law), [coverage](https://techwhoknows.com/business/lexifina-says-it-put-us-federal-law-into-lean-and-found-65-288-faults-1-516-of-them-in-logic)).
- **lean-cn-law**: PRC statutory law in Lean 4.36.0, core only, Apache-2.0 plus a NOTICE for the statute text. Uses a four-layer verification that ends in a kernel axiom audit ([repo](https://github.com/lean-cn-law/lean-cn-law)).
- **LexLean** (UOR Foundation) is a framework that embeds legal concepts in Lean 4 ([issue #435](https://github.com/UOR-Foundation/LexLean/issues/435)).
- **awesome-formal-law** lists 369 projects and a draft shared `STANDARDS.md` ([list](https://github.com/lexifina/awesome-formal-law)).
- Papers: *Closing the Loop: Formally Verified Law as a Reward Signal* ([arXiv 2606.23913](https://arxiv.org/pdf/2606.23913)), and Catala-to-Lean porting in `arniber21/ustax`, which is building a Lean decimal and rounding library that matches Catala semantics ([epic #3](https://github.com/arniber21/ustax/issues/3)).

**Overlap today.** lexcore already pins 17 CFR provisions from eCFR (Regulation D 230.501–506, Rule 144, 240.15c3-5 and others). lean-us-law encodes the same CFR, so the two projects can be checked against each other directly.

The generated [lean-us-law identifier crosswalk](lean-us-law-crosswalk.md) compares the
pinned sections, lean-us-law statuses and subdivision paths. It is identifier-only:
lean-us-law's generated `Sec` values carry no source-text hash, so that comparison is
reported separately as unavailable. The [eCFR hash follow-up](lean-us-law-hashes.md)
verifies all 938 pinned identifiers against official eCFR versioner XML at lexcore's
`as_of` and at lean-us-law's 2026-12-03 edition; all reproduce at the pinned date, and
the earlier edition differs only at 40.11's section root.

**Where lexcore stands out.** These efforts cover general statute law (US, China) or tax. None is a **cross-jurisdiction G20 financial-regulation** library meant to be *built on*. lexcore's distinguishing features are the pinned verbatim text plus hash and the sourced observations on interpretive choices. Position it as a library others import, not as a fault-finding report.

## Import paths (into lexcore)

1. **Akoma Ntoso → Provision.** Teach the Python register pipeline to ingest AKN 3.x. Use the AKN `eId` and FRBR Work/Expression URIs as **stable provision identifiers** in `Provision`, and hash the normalised text of the AKN element. Start with legislation.gov.uk's `/data.akn` for FSMA, and use the point-in-time URL for the version date. EU (EUR-Lex/Formex) and other G20 sources vary. Record the format per jurisdiction in the register.
2. **OpenFisca parameters → thresholds.** Where an OpenFisca country package already carries a dated, cited parameter, import it as a cross-check, never as the source of truth. lexcore's pinned text stays authoritative.
3. **Catala test cases → differential tests.** Catala programs ship with test scopes. When a Catala encoding covers the same provision, run its cases against lexcore's verdicts. Differences become `Observation`s.

## Export paths (from lexcore)

1. **lexcore → Akoma Ntoso references.** Emit AKN-compatible `eId`/URI references on every provision, so any AKN-aware tool can link to them. This is cheap and the most interoperable step ([#68](https://github.com/esploro-group/lexcore/issues/68), [#77](https://github.com/esploro-group/lexcore/issues/77)).
2. **lexcore → LegalRuleML** metadata for rules: deontic operator, authority, temporal validity. Do this only if a consumer asks; it is low priority.
3. **lexcore → Catala** scopes for a rule pack, for reviewers who read Catala's literate style. L4's Catala exporter shows it is feasible ([PR #474](https://github.com/legalese/l4-ide/pull/474)). Later, experimental ([#77](https://github.com/esploro-group/lexcore/issues/77)).
4. **lexcore → OpenFisca** parameters YAML for numeric thresholds, carrying lexcore's citation and hash in `metadata.reference`. This gives OpenFisca users a sourced value.
5. **JSON export of the register and verdict semantics** (already the Python package's job), documented as a stable schema. Every other export derives from it.

## Collaborations we would welcome

- **awesome-formal-law / STANDARDS.md**: help draft a shared **provision identity and hash** convention: which text normalisation, which hash, which identifier scheme (AKN). lexcore already does this, and a shared convention lets lean-us-law, lean-cn-law and lexcore cross-reference each other. This is the highest-value collaboration.
- **lean-us-law and lean-cn-law**: agree on a common minimal `Provision` interface, possibly a tiny shared package, so that cross-border financial rules (e.g. US securities law vs. a G20 peer) can be compared in one Lean environment. All three are core-only, so they can be combined.
- **Catala team**: share the default-logic ↔ three-valued semantics correspondence. A Lean formalisation of Catala's default calculus would interest both sides.
- **Blawx**: Blawx-MCP plus a lexcore MCP server could support side-by-side agent harness tests.
