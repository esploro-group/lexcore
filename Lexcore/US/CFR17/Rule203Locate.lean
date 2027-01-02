import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.Ecfr.CFR17_242_203

/-!
# US: 17 CFR 242.203(b)(1), the locate requirement

Source: `corpus/ecfr/17-CFR-242.203.jsonl` (eCFR section version 2016-12-31, public domain).
This draft is a formal reading of the pinned text and has had no legal review.

The unit is a broker or dealer's acceptance of another person's equity short sale order, or
execution of one own-account equity short sale. Inside scope, the model requires both a known
locate basis under (i) or (ii) and known documentation under (iii) at the time of the action.

Applicability of (b)(2) and any Commission exemption under (d) are explicit inputs. A known
applicable exemption puts the action outside this narrow model; uncertainty can escalate.
This model leaves the separate obligations in (a), (b)(2)(ii) and (b)(3), including any
heightened borrow requirements, to other checks. The verdict concerns only (b)(1).
The draft pack permits verdicts for examples and proof. It is not a trading approval or legal advice.

The theorems check source pins, show that either applicable exemption excludes the action,
require known scope and a known locate basis and documentation for a compliant verdict,
and show that an entirely unknown input escalates.
-/

namespace Lexcore.US.CFR17.Rule203Locate

open Lexcore
open Lexcore.Corpus.Ecfr.CFR17_242_203

/-! ## Pinned citations -/

/-- Source pins used by the locate model and its observations. -/
@[citations] def citations : List Pin := [
  pin s242_203_b_1 "bbb7fc627ff0cf66c6679c40145d0acc10eeb4a1a64053e9fe4875e9027ca799",
  pin s242_203_b_1_i "da9c9ef6fdd7ddd1542801da8c548b446075d1d67e16b1c7cbf62039f928f83e",
  pin s242_203_b_1_ii "882d6bf3440f17cab3db8886805dfc5475fbcfe52263198b478e506a98598cf2",
  pin s242_203_b_1_iii "4bfde7e887e9bad9bbf3fd313e6fc576b3d4066f8a1a8c67bec6a67aef025f23",
  pin s242_203_b_2 "860589161883181745ec08eefeca11a965c239954a733456b832a021a3267d6d",
  pin s242_203_d "bcacefbabbd73e1579799fe4a6f9222d3c6ec31cd5a90ffd4d66492822dcbbbf",
  pin s242_203_b_3 "0779a987159b0e7b11fbd17c75430a4221ce5ea31849d69df6d099a54c6caf00"
]

/-! ## Facts and rule -/

/-- A broker or dealer accepts another person's equity short sale order or effects an
own-account equity short sale, as in (b)(1). -/
def coveredAction : Nat := 0
/-- A (b)(2) exception to (b)(1) applies to this action. -/
def paragraphException : Nat := 1
/-- A Commission exemption under (d) covers this action under its applicable terms. -/
def commissionExemption : Nat := 2
/-- Before the action, the broker or dealer borrowed the security or entered a bona-fide
arrangement to borrow it, as in (b)(1)(i). -/
def borrowedOrArranged : Nat := 3
/-- Before the action, there were reasonable grounds to believe the security could be
borrowed for delivery when due, as in (b)(1)(ii). -/
def reasonableGrounds : Nat := 4
/-- Compliance with (b)(1) was documented by the time of the action, as in (b)(1)(iii). -/
def documented : Nat := 5

/-- Input declarations for the locate model, ordered by fact index. -/
def facts : List FactDecl := [
  ⟨"action.covered_equity_short_sale", .bool⟩,
  ⟨"locate.paragraph_b2_exception_applies", .bool⟩,
  ⟨"locate.commission_exemption_applies", .bool⟩,
  ⟨"locate.borrowed_or_arranged", .bool⟩,
  ⟨"locate.reasonable_grounds_for_due_date", .bool⟩,
  ⟨"locate.compliance_documented", .bool⟩]

/-- Applicability condition requiring a covered action and both carve-outs to be absent. -/
def scope : Cond := .all [
  .bool coveredAction true, .bool paragraphException false, .bool commissionExemption false]

/-- Alternative borrow or reasonable-grounds inputs establishing a locate basis. -/
def locateBasis : Cond := .any [.bool borrowedOrArranged true, .bool reasonableGrounds true]

/-- A qualifying locate basis together with documented compliance. -/
def locateSatisfied : Cond := .all [locateBasis, .bool documented true]

/-- Draft rule evaluating whether the locate and documentation conditions hold. -/
def locateRequirement : Rule where
  id := "us.203.b1.locate"
  title := "Equity short sale without a documented locate basis"
  cites := [s242_203_b_1.id, s242_203_b_1_i.id, s242_203_b_1_ii.id, s242_203_b_1_iii.id]
  status := .draft
  applies := .all []
  violated := .not locateSatisfied

/-- Draft evaluation pack for the scoped locate requirement. -/
def pack : Pack where
  id := "us-rule-203-locate"
  facts := facts
  scope := scope
  requireApproved := false
  rules := [locateRequirement]

/-! ## Observations -/

/-- Records the interpretation of the covered action input. -/
@[observation] def obsScope : Observation where
  id := "us.cfr17.rule203.covered-action"
  kind := .scope
  provision := s242_203_b_1
  sha256 := "bbb7fc627ff0cf66c6679c40145d0acc10eeb4a1a64053e9fe4875e9027ca799"
  quote := "accept a short sale order in an equity security from another person"
  interpretation := "The input describes one action. It is true when a broker or dealer accepts another person's equity short sale order or effects its own equity short sale."
  alternatives := [
    { reading := "Cover every short sale without regard to actor, action or instrument."
      rejectedBecause := "The sentence names a broker or dealer and separates order acceptance from own-account execution, both in equity securities." }]
  effect := "The known action is required for applicability."
  affects := [``scope, ``coveredAction]

/-- Records how the alternative locate bases combine with documentation. -/
@[observation] def obsLocate : Observation where
  id := "us.cfr17.rule203.locate-and-record"
  kind := .carveOut
  provision := s242_203_b_1
  sha256 := "bbb7fc627ff0cf66c6679c40145d0acc10eeb4a1a64053e9fe4875e9027ca799"
  quote := "unless the broker or dealer has"
  interpretation := "The two locate bases are alternatives and documentation is required under either. The wording places both before the action."
  alternatives := [
    { reading := "Treat documentation as a third alternative or allow it after the action."
      rejectedBecause := "Item (i) ends in or, item (ii) ends in and, and the lead-in makes the facts prerequisites." }]
  effect := "The rule fires when the conjunction of a locate basis and documentation is false."
  affects := [``locateSatisfied, ``locateRequirement]

/-- Records the evidence requirement for a borrow or bona-fide arrangement. -/
@[observation] def obsBorrow : Observation where
  id := "us.cfr17.rule203.borrow-or-arrange"
  kind := .ambiguity
  provision := s242_203_b_1_i
  sha256 := "da9c9ef6fdd7ddd1542801da8c548b446075d1d67e16b1c7cbf62039f928f83e"
  quote := "entered into a bona-fide arrangement to borrow the security"
  interpretation := "One fact represents an actual borrow or an arrangement assessed as bona fide on the evidence."
  alternatives := [
    { reading := "Treat any planned borrow as a qualifying arrangement."
      rejectedBecause := "The text qualifies arrangement with bona-fide and requires that it has been entered into." }]
  effect := "A known qualifying borrow or arrangement establishes the first locate basis."
  affects := [``borrowedOrArranged, ``locateBasis]

/-- Records the interpretation of reasonable grounds and delivery timing. -/
@[observation] def obsGrounds : Observation where
  id := "us.cfr17.rule203.reasonable-grounds"
  kind := .ambiguity
  provision := s242_203_b_1_ii
  sha256 := "882d6bf3440f17cab3db8886805dfc5475fbcfe52263198b478e506a98598cf2"
  quote := "so that it can be delivered on the date delivery is due"
  interpretation := "Reasonableness and delivery by the due date are assessed together as an evidence-backed input."
  alternatives := [
    { reading := "Count any expectation that the security can eventually be borrowed."
      rejectedBecause := "The text calls for reasonable grounds and expressly ties borrowability to the delivery due date." }]
  effect := "A known qualifying assessment establishes the second locate basis."
  affects := [``reasonableGrounds, ``locateBasis]

/-- Records documentation as an independent evidence input. -/
@[observation] def obsDocumentation : Observation where
  id := "us.cfr17.rule203.documentation"
  kind := .ambiguity
  provision := s242_203_b_1_iii
  sha256 := "4bfde7e887e9bad9bbf3fd313e6fc576b3d4066f8a1a8c67bec6a67aef025f23"
  quote := "Documented compliance with this paragraph (b)(1)."
  interpretation := "The evidence must show documentation of compliance with (b)(1). The model leaves the form and adequacy of the record to the caller."
  alternatives := [
    { reading := "Derive documentation automatically from a qualifying locate."
      rejectedBecause := "Item (iii) separately requires that compliance has been documented." }]
  effect := "Documentation is a separate conjunct."
  affects := [``documented, ``locateSatisfied]

/-- Records exception applicability and the ordering of scope checks. -/
@[observation] def obsParagraphException : Observation where
  id := "us.cfr17.rule203.paragraph-exceptions"
  kind := .carveOut
  provision := s242_203_b_2
  sha256 := "860589161883181745ec08eefeca11a965c239954a733456b832a021a3267d6d"
  quote := "The provisions of paragraph (b)(1) of this section shall not apply to:"
  interpretation := "Applicability of any (b)(2) exception is an external determination, including its conditions. The separate 35-day duty in (ii) is outside scope."
  alternatives := [
    { reading := "Default the four exceptions to absent or treat them as permission under all of Rule 203."
      rejectedBecause := "The lead-in disapplies only (b)(1), while (ii) separately specifies consequences for late delivery." }]
  effect := "Both carve-outs are evaluated as part of scope before the locate rule. A known applicable carve-out excludes the action regardless of the other input. If no fact rules the action out and scope is still unknown, the verdict escalates."
  affects := [``paragraphException, ``scope]

/-- Records the treatment of a Commission exemption input. -/
@[observation] def obsCommission : Observation where
  id := "us.cfr17.rule203.commission-exemption"
  kind := .discretion
  provision := s242_203_d
  sha256 := "bcacefbabbd73e1579799fe4a6f9222d3c6ec31cd5a90ffd4d66492822dcbbbf"
  quote := "either unconditionally or on specified terms and conditions"
  interpretation := "A separate input records whether a granted exemption covers the action and its conditions are met."
  alternatives := [
    { reading := "Treat a pending application or a grant outside its terms as sufficient."
      rejectedBecause := "The Commission may grant an exemption on specified terms, so a grant and its application to the facts matter." }]
  effect := "A known applicable grant excludes the action from this pack."
  affects := [``commissionExemption, ``scope]

/-- Records the exclusion of separate close-out duties from this pack. -/
@[observation] def obsCloseOut : Observation where
  id := "us.cfr17.rule203.separate-close-out"
  kind := .scope
  provision := s242_203_b_3
  sha256 := "0779a987159b0e7b11fbd17c75430a4221ce5ea31849d69df6d099a54c6caf00"
  quote := "the participant shall immediately thereafter close out the fail to deliver position"
  interpretation := "The pack has no verdict on the separate close-out and heightened borrow duties in (b)(3)."
  alternatives := [
    { reading := "Use a passing locate verdict as permission to trade when a close-out restriction applies."
      rejectedBecause := "Paragraph (b)(3) imposes separate requirements tied to delivery failures and threshold securities." }]
  effect := "The verdict addresses only (b)(1)."
  affects := [``pack]

/-- Interpretive observations supporting this draft model. -/
def observations : List Observation := [
  obsScope, obsLocate, obsBorrow, obsGrounds,
  obsDocumentation, obsParagraphException, obsCommission, obsCloseOut]

/-! ## Provenance and verdicts -/

theorem citations_pinned : allPinned citations = true := by decide

theorem rule_cites_only_pinned : citesOnly citations locateRequirement.cites = true := by decide

theorem observations_ok : observations.all Observation.ok = true := by decide

theorem pack_well_typed : scope.wt pack.schema = true ∧
    locateRequirement.wt pack.schema = true := by decide

theorem paragraph_exception_not_applicable {ρ : Env} (h : ρ.bool paragraphException = some true) :
    pack.verdict ρ = .notApplicable := by
  apply verdict_of_scope_no pack ρ
  change Tri.and (eval ρ (.bool coveredAction true))
    (Tri.and (eval ρ (.bool paragraphException false))
      (Tri.and (eval ρ (.bool commissionExemption false)) .yes)) = .no
  cases eval ρ (.bool coveredAction true) <;>
    simp [eval, atom, h, Tri.ofBool, Tri.and]

theorem commission_exemption_not_applicable {ρ : Env} (h : ρ.bool commissionExemption = some true) :
    pack.verdict ρ = .notApplicable := by
  apply verdict_of_scope_no pack ρ
  change Tri.and (eval ρ (.bool coveredAction true))
    (Tri.and (eval ρ (.bool paragraphException false))
      (Tri.and (eval ρ (.bool commissionExemption false)) .yes)) = .no
  cases eval ρ (.bool coveredAction true) <;>
    cases eval ρ (.bool paragraphException false) <;>
    simp [eval, atom, h, Tri.ofBool, Tri.and]

theorem compliant_needs_scope {ρ : Env} (h : pack.verdict ρ = .compliant) :
    eval ρ scope = .yes :=
  compliant_scope_yes pack ρ h

theorem compliant_needs_locate_and_documentation {ρ : Env}
    (h : pack.verdict ρ = .compliant) :
    eval ρ locateBasis = .yes ∧ eval ρ (.bool documented true) = .yes := by
  have noFinding := compliant_all_rules_no pack ρ h locateRequirement (by simp [pack])
  change Tri.and (Tri.and .yes
    (Tri.and (eval ρ locateBasis) (Tri.and (eval ρ (.bool documented true)) .yes)).not)
    .yes = .no at noFinding
  generalize eval ρ locateBasis = basis at noFinding ⊢
  generalize eval ρ (.bool documented true) = record at noFinding ⊢
  cases basis <;> cases record <;> simp [Tri.and, Tri.not] at noFinding ⊢

theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

/-! ## Worked examples -/

private def ordinaryAction : List (Nat × Bool) :=
  [(coveredAction, true), (paragraphException, false), (commissionExemption, false)]

private def onFacts (fs : List (Nat × Bool)) : Verdict :=
  pack.verdict (Env.ofLists (ordinaryAction ++ fs) [] [])

-- Either known basis can support a documented locate.
example : onFacts [(borrowedOrArranged, true), (documented, true)] = .compliant := by decide
example : onFacts [(reasonableGrounds, true), (documented, true)] = .compliant := by decide
-- A signed-off record cannot establish the locate basis by itself.
example : onFacts [(documented, true)] = .escalate := by decide
example : onFacts [(borrowedOrArranged, false), (reasonableGrounds, false),
    (documented, true)] = .violation := by decide
-- Established grounds still require documentation.
example : onFacts [(reasonableGrounds, true)] = .escalate := by decide
example : onFacts [(reasonableGrounds, true), (documented, false)] = .violation := by decide
-- Unknown exception applicability does not yield a pass.
example : pack.verdict (Env.ofLists [(coveredAction, true), (commissionExemption, false),
    (borrowedOrArranged, true), (documented, true)] [] []) = .escalate := by decide
example : pack.verdict (Env.ofLists [(coveredAction, true), (paragraphException, true)] [] [])
    = .notApplicable := by decide
example : pack.verdict (Env.ofLists [(coveredAction, true), (commissionExemption, true)] [] [])
    = .notApplicable := by decide

end Lexcore.US.CFR17.Rule203Locate
