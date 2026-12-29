import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.Eurlex.Celex32023R1114

/-!
# EU: MiCA (Regulation (EU) 2023/1114), Title VI: market abuse

Source: `corpus/eurlex/32023R1114.jsonl` (EUR-Lex via Cellar, consolidated version
02023R1114-20240109, reuse under Commission Decision 2011/833/EU). Every provision used below is
a generated, pinned `Lexcore.Corpus.Eurlex.Celex32023R1114` definition; `citations` pins their
hashes. The consolidated text is documentation; the Official Journal text is authentic.

## What is formalised

Three prohibitions and two obligations:

| rule | text |
|---|---|
| `eu.mica.art89.2.insider_dealing` | (89)(1)-(2): no person shall engage or attempt to engage in insider dealing or use inside information |
| `eu.mica.art89.2.recommend_inside_information` | (89)(2)-(3): no person shall recommend or induce another person to deal on inside information |
| `eu.mica.art91.1.market_manipulation` | (91)(1)-(3): no person shall engage in or attempt to engage in market manipulation |
| `eu.mica.art92.1.arrangements` | (92)(1): a person professionally arranging or executing transactions must have arrangements, systems and procedures to prevent and detect market abuse |
| `eu.mica.art92.1.report_suspicion` | (92)(1): that person must report any reasonable suspicion to the competent authority without delay |

## What is not formalised (inputs)

The definition of "inside information" (Art 87) and what a person knows or ought to know are
inputs. Whether conduct is market manipulation under the open-ended limbs of Art 91(2)-(3) is an
input (`manipulativeBehaviour`); the limbs themselves are described in the observations. The
ESMA technical standards and guidelines of Art 92(2)-(3) are not encoded.

No legal review: this is a reading of the text, recorded with its observations.
-/

-- Legacy documentation backlog; new modules remain checked by the global missingDocs linter.
set_option linter.missingDocs false

namespace Lexcore.EU.MiCA.TitleVI

open Lexcore
open Lexcore.Corpus.Eurlex

/-! ## Pinned citations -/

@[citations] def citations : List Pin := [
  pin Celex32023R1114.art89_1 "ca8c1207d1d1508bb61d75c39a1ac137a38ad3bfdf8904db60dbcd2a95056f0f",
  pin Celex32023R1114.art89_2 "28bd21cd31a72791493eec911c10e3ced955e4d5be40b5824748cf6aaa0adc2f",
  pin Celex32023R1114.art89_3 "1ff61c050a265f1c2d9ff008a4416d8958af22be131138b638ef99009c8ee0c2",
  pin Celex32023R1114.art89_4 "ebfcacf33839e568ba4021a6226532ac3d3c8f0e6373369af7691fb2e3aececa",
  pin Celex32023R1114.art89_5 "c4961a08a066d8c0cc0fad6f253ca5bf02968bdbc6041e72b2cf56b2f7766014",
  pin Celex32023R1114.art89_6 "32482ba6087add52c6cd3aea010042492545978e47adf5e5d261d30994ad3447",
  pin Celex32023R1114.art91_1 "e2624020a6679f2c5916429a5f564579c4b49ff1786b80840bd80afd6fef7d79",
  pin Celex32023R1114.art91_2 "271f2684178b01706d54eb08b2b708229f13b4578e697736c5f4e826ac5197c6",
  pin Celex32023R1114.art91_2_a "ebd689722cc041def00552eb62fa37eaa6f1e13a72bf782ca4f69e0638de4080",
  pin Celex32023R1114.art91_2_b "78317790622b09214a7110b7c152ce6602fb7dc0034e4d53b3fd4a364c8e60ea",
  pin Celex32023R1114.art91_2_c "1c2f6fc6a2c06a9843e6491b6f6a7615c37a87386419748ae79c87f827fa4821",
  pin Celex32023R1114.art91_3 "63a80f15c75fed98b6d993f0d256861c3b13f95aea46886487c0835001f4a9a8",
  pin Celex32023R1114.art91_3_a "2a7fa305039d9ff0141fa971158bddfc2a7fbcc013be5d907abe7c9f2c469eda",
  pin Celex32023R1114.art91_3_b "326b92235c702b9d8336fb19f25d7eead66ec26fb3efeebe3589d3f3078c0331",
  pin Celex32023R1114.art91_3_c "cccff8fb95f8931541c2674d1a994d5cb3084009df624363cfab82b9fa6b17cf",
  pin Celex32023R1114.art92_1 "1adff10ddb456727a13dae89b740c8e207a6c2bad25a661bfd9b0e58dda7a362",
  pin Celex32023R1114.art92_2 "3ad786d5d0fdef0bcb1621258c481e708594433fd444150f3947e9373109a2c9"
]

/-! ## Facts -/

/-- The person possesses inside information about crypto-assets (Art 89(1), (5)). -/
def possessesInsideInfo : Nat := 0
/-- The person uses inside information by acquiring or disposing of crypto-assets, cancelling or
amending an order, or submitting, modifying or withdrawing a bid (Art 89(1)-(2)). -/
def usesInsideInfo : Nat := 1
/-- The person recommends or induces another person to engage in insider dealing, based on inside
information (Art 89(2)-(3)). -/
def recommendsOrInduces : Nat := 2
/-- The person engages in or attempts to engage in market manipulation (Art 91(1)-(3)). -/
def manipulativeBehaviour : Nat := 3
/-- The person professionally arranges or executes transactions in crypto-assets (Art 92(1)). -/
def professionalArranger : Nat := 4
/-- The person has in place effective arrangements, systems and procedures to prevent and detect
market abuse (Art 92(1)). -/
def preventionArrangements : Nat := 5
/-- There is a reasonable suspicion of market abuse regarding an order or transaction (Art 92(1)). -/
def hasSuspicion : Nat := 6
/-- The person reported that suspicion to the competent authority without delay (Art 92(1)). -/
def reportsSuspicion : Nat := 7

def facts : List FactDecl := [
  ⟨"person.possesses_inside_information", .bool⟩,
  ⟨"person.uses_inside_information", .bool⟩,
  ⟨"person.recommends_or_induces", .bool⟩,
  ⟨"person.market_manipulation", .bool⟩,
  ⟨"person.professional_arranger", .bool⟩,
  ⟨"firm.prevent_detect_arrangements", .bool⟩,
  ⟨"firm.reasonable_suspicion", .bool⟩,
  ⟨"firm.reported_suspicion", .bool⟩]

def holds (f : Nat) : Cond := .bool f true
def notHolds (f : Nat) : Cond := .not (.bool f true)

def insiderDealingRule : Rule where
  id := "eu.mica.art89.2.insider_dealing"
  title := "No person shall engage or attempt to engage in insider dealing or use inside information"
  cites := [Celex32023R1114.art89_1.id, Celex32023R1114.art89_2.id]
  status := .draft
  applies := .all []
  violated := holds usesInsideInfo

def recommendRule : Rule where
  id := "eu.mica.art89.2.recommend_inside_information"
  title := "No person shall recommend or induce another person to deal on inside information"
  cites := [Celex32023R1114.art89_2.id, Celex32023R1114.art89_3.id]
  status := .draft
  applies := .all []
  violated := holds recommendsOrInduces

def marketManipulationRule : Rule where
  id := "eu.mica.art91.1.market_manipulation"
  title := "No person shall engage in or attempt to engage in market manipulation"
  cites := [Celex32023R1114.art91_1.id, Celex32023R1114.art91_2.id, Celex32023R1114.art91_3.id]
  status := .draft
  applies := .all []
  violated := holds manipulativeBehaviour

def arrangementsRule : Rule where
  id := "eu.mica.art92.1.arrangements"
  title := "A person professionally arranging or executing transactions must have arrangements to prevent and detect market abuse"
  cites := [Celex32023R1114.art92_1.id]
  status := .draft
  applies := holds professionalArranger
  violated := notHolds preventionArrangements

def reportRule : Rule where
  id := "eu.mica.art92.1.report_suspicion"
  title := "Report any reasonable suspicion of market abuse to the competent authority without delay"
  cites := [Celex32023R1114.art92_1.id]
  status := .draft
  applies := holds professionalArranger
  violated := .all [holds hasSuspicion, notHolds reportsSuspicion]

def rules : List Rule := [
  insiderDealingRule, recommendRule, marketManipulationRule, arrangementsRule, reportRule]

def pack : Pack where
  id := "eu-mica-title-vi"
  facts := facts
  requireApproved := false
  rules := rules

/-! ## Observations -/

@[observation] def obsInsiderDealing : Observation where
  id := "eu.mica.title6.insider-dealing"
  kind := .ambiguity
  provision := Celex32023R1114.art89_1
  sha256 := "ca8c1207d1d1508bb61d75c39a1ac137a38ad3bfdf8904db60dbcd2a95056f0f"
  quote := "insider dealing shall be deemed to arise where a person possesses inside information and uses that information by acquiring or disposing of, for its own account or for the account of a third party, directly or indirectly, crypto-assets to which that information relates"
  interpretation := "(89)(1) deems insider dealing to arise from possessing inside information and using it. The use is an input fact `usesInsideInfo`; it also covers cancelling or amending an order and submitting, modifying or withdrawing a bid, which the paragraph deems insider dealing."
  alternatives := [
    { reading := "Model only acquiring or disposing of crypto-assets as use."
      rejectedBecause := "The second and third sentences of (89)(1) deem cancelling or amending an order and bidding to be use of inside information too." }]
  effect := "Facts `possessesInsideInfo`, `usesInsideInfo`."
  affects := [``possessesInsideInfo, ``usesInsideInfo, ``insiderDealingRule]

@[observation] def obsAttemptAndThirdParties : Observation where
  id := "eu.mica.title6.attempt-and-third-parties"
  kind := .scope
  provision := Celex32023R1114.art89_2
  sha256 := "28bd21cd31a72791493eec911c10e3ced955e4d5be40b5824748cf6aaa0adc2f"
  quote := "No person shall engage or attempt to engage in insider dealing or use inside information about crypto-assets to acquire, or dispose of, those crypto-assets, directly or indirectly, whether for that person’s own account or for the account of a third party."
  interpretation := "The prohibition covers an attempt and acting directly or indirectly for the account of a third party. The model does not separate these: the input `usesInsideInfo` is any use (including an attempt or a use for another's account), so the rule is violated when it is true."
  alternatives := [
    { reading := "Add separate facts for attempting and for acting for a third party's account."
      rejectedBecause := "All routes are prohibited in the same sentence; one fact for the prohibited conduct is enough to state the prohibition." }]
  effect := "`insiderDealingRule.violated` = `usesInsideInfo`."
  affects := [``usesInsideInfo, ``insiderDealingRule]

@[observation] def obsRecommendation : Observation where
  id := "eu.mica.title6.recommend-or-induce"
  kind := .definitionDependency
  provision := Celex32023R1114.art89_3
  sha256 := "1ff61c050a265f1c2d9ff008a4416d8958af22be131138b638ef99009c8ee0c2"
  quote := "No person in the possession of inside information about crypto-assets shall, based on that inside information, recommend or induce another person"
  interpretation := "(89)(2) and (89)(3) prohibit recommending or inducing another person on the basis of inside information. The input `recommendsOrInduces` records that conduct; the model does not assess whether a statement is a recommendation."
  alternatives := [
    { reading := "Separately require possession and a recommendation."
      rejectedBecause := "The input is any recommendation or inducement based on inside information; possession is part of what it states." }]
  effect := "Fact `recommendsOrInduces`; `recommendRule.violated` = it."
  affects := [``recommendsOrInduces, ``recommendRule]

@[observation] def obsKnowledge : Observation where
  id := "eu.mica.title6.knows-or-ought-to-know"
  kind := .ambiguity
  provision := Celex32023R1114.art89_4
  sha256 := "ebfcacf33839e568ba4021a6226532ac3d3c8f0e6373369af7691fb2e3aececa"
  quote := "where the person using that recommendation or inducement knows or ought to know that it is based on inside information"
  interpretation := "Whether a person knows or ought to know that a recommendation is based on inside information is an input fact, folded into `usesInsideInfo` and `recommendsOrInduces`; the model does not decide it."
  alternatives := [
    { reading := "Model knowledge as a separate fact and require it for the rule."
      rejectedBecause := "The knowledge condition states when a use amounts to insider dealing; whether it is met is part of the same conduct input." }]
  effect := "Facts `usesInsideInfo`, `recommendsOrInduces`."
  affects := [``usesInsideInfo, ``recommendsOrInduces]

@[observation] def obsKnowledgeScope : Observation where
  id := "eu.mica.title6.knows-or-ought-to-know-scope"
  kind := .scope
  provision := Celex32023R1114.art89_4
  sha256 := "ebfcacf33839e568ba4021a6226532ac3d3c8f0e6373369af7691fb2e3aececa"
  quote := "where the person using that recommendation or inducement knows or ought to know that it is based on inside information"
  interpretation := "The knowledge condition limits when the deeming rule applies: a person who uses a recommendation or inducement is treated as insider dealing only where they know or ought to know it is based on inside information. The model carries that knowledge as part of the inputs `possessesInsideInfo` and `usesInsideInfo`, so the condition narrows the scope of `insiderDealingRule`."
  effect := "Scope of `insiderDealingRule`: the facts `possessesInsideInfo` and `usesInsideInfo` already include the knowledge condition."
  affects := [``possessesInsideInfo, ``usesInsideInfo, ``insiderDealingRule]

@[observation] def obsPersonsCovered : Observation where
  id := "eu.mica.title6.persons-covered"
  kind := .scope
  provision := Celex32023R1114.art89_5
  sha256 := "c4961a08a066d8c0cc0fad6f253ca5bf02968bdbc6041e72b2cf56b2f7766014"
  quote := "This Article also applies to any person who possesses inside information under circumstances other than those referred to in the first subparagraph where that person knows or ought to know that it is inside information."
  interpretation := "(89)(5) extends the Article to a person who has inside information in other circumstances and knows or ought to know that it is inside information. That state is folded into `possessesInsideInfo`; the model does not list the circumstances of the first subparagraph."
  alternatives := [
    { reading := "Enumerate the categories in (89)(5)(a)-(d)."
      rejectedBecause := "The extension in the second subparagraph is the operative part for other persons; the list is evidence of what possession means and is left as an input." }]
  effect := "Fact `possessesInsideInfo`."
  affects := [``possessesInsideInfo]

@[observation] def obsLegalPersons : Observation where
  id := "eu.mica.title6.legal-persons"
  kind := .scope
  provision := Celex32023R1114.art89_6
  sha256 := "32482ba6087add52c6cd3aea010042492545978e47adf5e5d261d30994ad3447"
  quote := "Where person as referred to in paragraph 1 is a legal person, this Article shall apply, in accordance with national law, to the natural persons who participate in the decision"
  interpretation := "(89)(6) applies the Article to the natural persons who decide for a legal person. The model treats the person as the actor it names and does not split a legal person into its employees."
  alternatives := [
    { reading := "Model a separate rule for the natural persons behind a legal person."
      rejectedBecause := "The paragraph says the Article applies to those persons; the same prohibitions then apply to them as to any person." }]
  effect := "Scope only; no new facts."
  affects := [``rules]

@[observation] def obsMarketManipulation : Observation where
  id := "eu.mica.title6.market-manipulation"
  kind := .ambiguity
  provision := Celex32023R1114.art91_2
  sha256 := "271f2684178b01706d54eb08b2b708229f13b4578e697736c5f4e826ac5197c6"
  quote := "market manipulation shall comprise any of the following activities"
  interpretation := "Whether the conduct is one of the activities in Art 91(2)-(3) is the input `manipulativeBehaviour`. The model does not reconstruct the limbs: they describe behaviour with an evaluative element (false or misleading signals, an abnormal or artificial level, legitimate reasons)."
  alternatives := [
    { reading := "Encode each limb of (91)(2) and (91)(3) as a separate condition."
      rejectedBecause := "Each limb turns on evaluative terms (false or misleading signals; abnormal or artificial level) that the text leaves to be judged; the model records the judgment as an input." }]
  effect := "Fact `manipulativeBehaviour`."
  affects := [``manipulativeBehaviour, ``marketManipulationRule]

@[observation] def obsLegitimateReasons : Observation where
  id := "eu.mica.title6.legitimate-reasons"
  kind := .carveOut
  provision := Celex32023R1114.art91_2_a
  sha256 := "ebd689722cc041def00552eb62fa37eaa6f1e13a72bf782ca4f69e0638de4080"
  quote := "unless carried out for legitimate reasons"
  interpretation := "The \"unless carried out for legitimate reasons\" qualifies the behaviour in (91)(2)(a): the same behaviour is not manipulation when carried out for legitimate reasons. It is absorbed into the `manipulativeBehaviour` input rather than modelled as an exception, because the limb cannot be stated without it."
  alternatives := [
    { reading := "Model \"legitimate reasons\" as an exception on the manipulation rule."
      rejectedBecause := "The carve-out attaches to one limb of the definition, not to the prohibition of Art 91(1): a person who qualifies for it has not engaged in market manipulation at all." }]
  effect := "Fact `manipulativeBehaviour` is stated on the whole definition, including this qualification."
  affects := [``manipulativeBehaviour]

@[observation] def obsManipulationPresumed : Observation where
  id := "eu.mica.title6.manipulation-forms"
  kind := .crossReference
  provision := Celex32023R1114.art91_3
  sha256 := "63a80f15c75fed98b6d993f0d256861c3b13f95aea46886487c0835001f4a9a8"
  quote := "The following behaviour shall, inter alia, be considered market manipulation"
  interpretation := "(91)(3) lists behaviour that is considered market manipulation \"inter alia\": the list is not exhaustive. An input fact for the overall judgment captures all limbs, listed or not."
  alternatives := [
    { reading := "Treat only the listed behaviour as market manipulation."
      rejectedBecause := "The text says \"inter alia\"." }]
  effect := "Fact `manipulativeBehaviour`."
  affects := [``manipulativeBehaviour, ``marketManipulationRule]

@[observation] def obsProfessionalArranger : Observation where
  id := "eu.mica.title6.professional-arranger"
  kind := .definitionDependency
  provision := Celex32023R1114.art92_1
  sha256 := "1adff10ddb456727a13dae89b740c8e207a6c2bad25a661bfd9b0e58dda7a362"
  quote := "Any person professionally arranging or executing transactions in crypto-assets shall have in place effective arrangements, systems and procedures to prevent and detect market abuse."
  interpretation := "Who professionally arranges or executes transactions is the input `professionalArranger`. The model does not define \"professionally\"; the obligations of (92)(1) apply when it is true."
  alternatives := [
    { reading := "Define the persons by reference to authorisation as a CASP."
      rejectedBecause := "(92)(1) does not limit the duty to authorised CASPs; it covers any person professionally arranging or executing transactions." }]
  effect := "Facts `professionalArranger`, `preventionArrangements`."
  affects := [``professionalArranger, ``preventionArrangements, ``arrangementsRule]

@[observation] def obsReportSuspicion : Observation where
  id := "eu.mica.title6.report-suspicion"
  kind := .scope
  provision := Celex32023R1114.art92_1
  sha256 := "1adff10ddb456727a13dae89b740c8e207a6c2bad25a661bfd9b0e58dda7a362"
  quote := "shall without delay report to the competent authority of that Member State any reasonable suspicion regarding an order or transaction"
  interpretation := "Whether there is a reasonable suspicion and whether it was reported without delay are inputs `hasSuspicion` and `reportsSuspicion`. The model does not judge delay or the Member State of notification."
  alternatives := [
    { reading := "Model the report as required whenever any suspicion exists, not only reasonable suspicion."
      rejectedBecause := "The text requires a report of a reasonable suspicion." }]
  effect := "Facts `hasSuspicion`, `reportsSuspicion`; `reportRule.violated` = suspicion and no report."
  affects := [``hasSuspicion, ``reportsSuspicion, ``reportRule]

@[observation] def obsTechnicalStandards : Observation where
  id := "eu.mica.title6.esma-standards"
  kind := .crossReference
  provision := Celex32023R1114.art92_2
  sha256 := "3ad786d5d0fdef0bcb1621258c481e708594433fd444150f3947e9373109a2c9"
  quote := "ESMA shall develop draft regulatory technical standards to further specify"
  interpretation := "(92)(2) and (92)(3) require ESMA to draft regulatory technical standards and guidelines. They impose no duty on a firm, so the model does not encode them."
  alternatives := [
    { reading := "Encode the RTS as a further rule."
      rejectedBecause := "The provisions are directed at ESMA, not at the persons subject to Article 92." }]
  effect := "Scope only."
  affects := [``rules]

def observations : List Observation := [
  obsInsiderDealing, obsAttemptAndThirdParties, obsRecommendation, obsKnowledge, obsKnowledgeScope,
  obsPersonsCovered,
  obsLegalPersons, obsMarketManipulation, obsLegitimateReasons, obsManipulationPresumed,
  obsProfessionalArranger, obsReportSuspicion, obsTechnicalStandards]

/-! ## Provenance theorems -/

theorem citations_pinned : allPinned citations = true := by decide

theorem rules_cite_only_pinned :
    citesOnly citations (rules.flatMap (fun r => r.cites ++ r.exceptions.flatMap (·.cites))) = true := by
  decide

theorem observations_ok :
    observations.all Observation.ok = true ∧
      citesOnly citations (observations.map (·.provision.id)) = true := by
  decide +kernel

/-! ## Semantic theorems -/

theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

/-- A person with no prohibited conduct satisfies Title VI whatever obligations apply. -/
theorem clean_person_compliant :
    pack.verdict (Env.ofLists [(0, false), (1, false), (2, false), (3, false), (4, false),
      (5, false), (6, false), (7, false)] [] []) = .compliant := by decide

/-- Using inside information violates the insider dealing rule. -/
theorem use_inside_info_violation :
    pack.verdict (Env.ofLists [(0, true), (1, true), (2, false), (3, false), (4, false),
      (5, false), (6, false), (7, false)] [] []) = .violation := by decide

/-- A professional arranger without the arrangements and procedures violates (92)(1). -/
theorem arranger_without_arrangements_violation :
    pack.verdict (Env.ofLists [(0, false), (1, false), (2, false), (3, false), (4, true),
      (5, false), (6, false), (7, false)] [] []) = .violation := by decide

/-- Suspicion unreported violates (92)(1); reported, it does not. -/
theorem suspicion_reported_compliant :
    pack.verdict (Env.ofLists [(0, false), (1, false), (2, false), (3, false), (4, true),
      (5, true), (6, true), (7, true)] [] []) = .compliant := by decide

theorem compliant_stable {ρ ρ' : Env} (h : ρ'.Refines ρ) (hc : pack.verdict ρ = .compliant) :
    pack.verdict ρ' = .compliant :=
  compliant_refine h hc

end Lexcore.EU.MiCA.TitleVI
