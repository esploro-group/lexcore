import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.Ecfr.CFR17_240_15c3_5

/-!
# US: 17 CFR 240.15c3-5 (SEC Rule 15c3-5, market access risk controls)

Source: `corpus/ecfr/17-CFR-240.15c3-5.jsonl` (eCFR, as of 2016-12-31), public domain. Every
provision used is a generated, pinned `Lexcore.Corpus.Ecfr.CFR17_240_15c3_5` definition;
`citations` pins their hashes.

## What is formalised

The risk management controls a broker or dealer with market access must have, as one rule per
requirement in paragraphs (b) to (e): the risk control system, the financial controls of (c)(1),
the regulatory controls of (c)(2), direct and exclusive control (d), the review system (e) and
the annual CEO certification (e)(2). The carve-outs of (b) (protected-quotation routing) and
(d)(1) (allocation to a customer broker-dealer) and the Commission's exemption power in (f) are
encoded as exceptions.

## What is not formalised (inputs)

Whether a particular control meets each design requirement is a fact: "appropriate pre-set
credit or capital thresholds", "appropriate price or size parameters", "regulatory requirements"
and "reasonably designed" are read as inputs, not reconstructed. The books-and-records
requirements ((b), 17a-4(e)(7); (e)(2), 17a-4(b)) are not modelled. The definitions of "market
access" and "regulatory requirements" in (a) are cited and described, not expanded.

No legal review: this is a reading of the text, recorded with its observations.
-/

-- Legacy documentation backlog; new modules remain checked by the global missingDocs linter.
set_option linter.missingDocs false

namespace Lexcore.US.CFR17.Rule15c3_5

open Lexcore
open Lexcore.Corpus.Ecfr

/-! ## Pinned citations -/

@[citations] def citations : List Pin := [
  pin CFR17_240_15c3_5.s240_15c3_5_a_1 "47051088c7d6194f5a2a208a6d4fe852ea494b7ad23676965e947a0fe4e9e5e8",
  pin CFR17_240_15c3_5.s240_15c3_5_a_1_i "578edf0d2ca39d4c19be21d7650a2ae07a0ed32abba8e4eac88c7460f8dd6dea",
  pin CFR17_240_15c3_5.s240_15c3_5_a_2 "00899a1e2c064360eaef4fce77edf2ac428f155a5bda8f5d4b8f82aa3cb74766",
  pin CFR17_240_15c3_5.s240_15c3_5_b "f0127b849ba6724040d168a33b4c791554c2167e539dc35bd7ee5e1cd9062b63",
  pin CFR17_240_15c3_5.s240_15c3_5_c "cc4e990a510409d958e2c6015f8e3d77a9d71766cbabd7ed36524bd3f1457ffc",
  pin CFR17_240_15c3_5.s240_15c3_5_c_1 "ee7c563977c0fb47c0af672d6af9c62d088b1a36253f189bb84582b160bfde84",
  pin CFR17_240_15c3_5.s240_15c3_5_c_1_i "3f169a9155b8a45944509c898a3c54d7e4fb3e884bda1071b866db3e971172f2",
  pin CFR17_240_15c3_5.s240_15c3_5_c_1_ii "dd4f3592a0d4f6874f52d4fb4d638512ad461289c57167287437d9c094e89bb2",
  pin CFR17_240_15c3_5.s240_15c3_5_c_2 "6e0a36a8f9ea95ba3710efae198d5ce0336d5ed8d06ae4fd17fb09f1de323e92",
  pin CFR17_240_15c3_5.s240_15c3_5_c_2_i "9c5884e6d79c4cf5e99b29ede697315473d566bad62ca6fc604fdcc1caea5ce5",
  pin CFR17_240_15c3_5.s240_15c3_5_c_2_ii "052fb532c7b8a93ceb5e741b5fc6cccec737d3b3087bb49e1e71f9dbfa34c8f7",
  pin CFR17_240_15c3_5.s240_15c3_5_c_2_iii "b1b9353aead0608f6a2b47dc35e9bfc0361febbaa79287a42b97fc27235143a1",
  pin CFR17_240_15c3_5.s240_15c3_5_c_2_iv "f307ff0eb24b9debd24759b981f1a1a92bfc3a22c08dd541a567f354112f2f1f",
  pin CFR17_240_15c3_5.s240_15c3_5_d "c5cbe77c892f926a4701c528f0fd5fb922d65b5d647704a73cb548635d864664",
  pin CFR17_240_15c3_5.s240_15c3_5_d_1 "d3cde38403f15e3b90e3a97cb93fc4e2bef96f149e7690cef3323587c9edc8d0",
  pin CFR17_240_15c3_5.s240_15c3_5_d_2 "29f44da919afa6255456b091601a600f331fa738961bfa341e931bfa93ce0d4b",
  pin CFR17_240_15c3_5.s240_15c3_5_e "9e80af507999d33e74bc3efa9b5ddc37068257d1fbbfa84e7e3d41a0fb2e7ad6",
  pin CFR17_240_15c3_5.s240_15c3_5_e_2 "ff865ca5251bbaba9058a08207f01998fb6d399ae7d050fa184075cb771a8f26",
  pin CFR17_240_15c3_5.s240_15c3_5_f "069410bf059eded7ff3bb7752cdea5b81a05832dd7b118b00267e5b341ec19c2"
]

/-! ## Facts -/

/-- The firm is a broker or dealer with market access, or provides a customer or another person
access to an exchange or alternative trading system through its market participant identifier or
otherwise ((b); (a)(1)). -/
def bdMarketAccess : Nat := 0
/-- The firm routes orders on behalf of an exchange or alternative trading system to reach other
trading centers with protected quotations in compliance with Rule 611 of Regulation NMS or an NMS
plan for listed options ((b)). -/
def qualifiesRouting : Nat := 1
/-- The firm has established, documented and maintained a system of risk management controls and
supervisory procedures reasonably designed to manage the financial, regulatory and other risks of
the activity ((b)). -/
def riskControlSystem : Nat := 2
/-- The controls are reasonably designed to systematically limit the firm's financial exposure
from market access ((c)(1)). -/
def limitsFinancialExposure : Nat := 3
/-- The controls reject orders that exceed pre-set credit or capital thresholds ((c)(1)(i)). -/
def creditCapitalControls : Nat := 4
/-- The controls reject erroneous orders including duplicative orders ((c)(1)(ii)). -/
def erroneousOrderControls : Nat := 5
/-- The controls are reasonably designed to ensure compliance with all regulatory requirements
((c)(2)). -/
def regulatoryCompliance : Nat := 6
/-- The controls prevent entry of orders that fail a pre-order regulatory check ((c)(2)(i)). -/
def preOrderCompliance : Nat := 7
/-- The controls prevent orders for securities the person is restricted from trading ((c)(2)(ii)). -/
def restrictedSecurityControls : Nat := 8
/-- Access is restricted to pre-approved and authorized persons and accounts ((c)(2)(iii)). -/
def authorizedAccessOnly : Nat := 9
/-- Surveillance personnel receive immediate post-trade execution reports ((c)(2)(iv)). -/
def postTradeReports : Nat := 10
/-- The (c)(1) financial controls and procedures are under the direct and exclusive control of
the firm ((d)). -/
def directExclusiveControlFinancial : Nat := 11
/-- The (c)(2) regulatory controls and procedures are under the direct and exclusive control of
the firm ((d)); (d)(1) permits allocating control of these to a customer broker-dealer. -/
def directExclusiveControlRegulatory : Nat := 17
/-- The firm allocated control over specific (c)(2) controls to a customer that is a registered
broker or dealer, by written contract and after a thorough due diligence review ((d)(1)). -/
def allocatedByContract : Nat := 12
/-- The firm has a reasonable basis for determining that the customer has better access than the
firm to the ultimate customer and its trading information ((d)(1)). -/
def allocationReasonableBasis : Nat := 13
/-- The firm maintains a system for regularly reviewing the effectiveness of the controls ((e)). -/
def reviewSystem : Nat := 14
/-- The Chief Executive Officer certified annually that the controls comply and that the review
was conducted ((e)(2)). -/
def ceoCertified : Nat := 15
/-- The Commission has, by order, exempted the firm from this section ((f)). -/
def commissionExempt : Nat := 16

def facts : List FactDecl := [
  ⟨"firm.bd_with_market_access", .bool⟩, ⟨"firm.routes_for_protected_quotations", .bool⟩,
  ⟨"firm.risk_control_system", .bool⟩, ⟨"controls.limit_financial_exposure", .bool⟩,
  ⟨"controls.credit_capital_thresholds", .bool⟩, ⟨"controls.reject_erroneous_orders", .bool⟩,
  ⟨"controls.regulatory_compliance", .bool⟩, ⟨"controls.pre_order_compliance", .bool⟩,
  ⟨"controls.restricted_securities", .bool⟩, ⟨"controls.authorized_access_only", .bool⟩,
  ⟨"controls.post_trade_reports", .bool⟩, ⟨"controls.direct_exclusive_control", .bool⟩,
  ⟨"allocation.written_contract", .bool⟩, ⟨"allocation.reasonable_basis", .bool⟩,
  ⟨"firm.review_system", .bool⟩, ⟨"firm.ceo_certification", .bool⟩,
  ⟨"firm.commission_exemption", .bool⟩,
  ⟨"controls.direct_exclusive_control_regulatory", .bool⟩]

def holds (f : Nat) : Cond := .bool f true
def notHolds (f : Nat) : Cond := .not (.bool f true)

/-- (b): the protected-quotation routing carve-out, which does not extend to (c)(1)(ii). -/
def routingCarveOut : Exception where
  id := "us.15c3-5.b.routing"
  status := .encoded
  «when» := some (holds qualifiesRouting)
  cites := [CFR17_240_15c3_5.s240_15c3_5_b.id]

/-- (f): the Commission's order exempting a broker or dealer. -/
def commissionOrder : Exception where
  id := "us.15c3-5.f.commission-order"
  status := .encoded
  «when» := some (holds commissionExempt)
  cites := [CFR17_240_15c3_5.s240_15c3_5_f.id]

/-- (d)(1): control over specific (c)(2) controls allocated to a customer broker-dealer. -/
def allocation : Exception where
  id := "us.15c3-5.d.1.allocation"
  status := .encoded
  «when» := some (.all [holds allocatedByContract, holds allocationReasonableBasis])
  cites := [CFR17_240_15c3_5.s240_15c3_5_d_1.id]

def riskControlSystemRule : Rule where
  id := "us.15c3-5.b.risk_control_system"
  title := "Establish, document and maintain a system of risk management controls and supervisory procedures"
  cites := [CFR17_240_15c3_5.s240_15c3_5_b.id]
  status := .draft
  applies := holds bdMarketAccess
  violated := notHolds riskControlSystem
  exceptions := [routingCarveOut, commissionOrder]

def financialExposureRule : Rule where
  id := "us.15c3-5.c.1.financial_exposure"
  title := "Controls reasonably designed to systematically limit the financial exposure of market access"
  cites := [CFR17_240_15c3_5.s240_15c3_5_c_1.id]
  status := .draft
  applies := holds bdMarketAccess
  violated := notHolds limitsFinancialExposure
  exceptions := [routingCarveOut, commissionOrder]

def creditCapitalRule : Rule where
  id := "us.15c3-5.c.1.i.credit_capital"
  title := "Reject orders that exceed pre-set credit or capital thresholds"
  cites := [CFR17_240_15c3_5.s240_15c3_5_c_1_i.id]
  status := .draft
  applies := holds bdMarketAccess
  violated := notHolds creditCapitalControls
  exceptions := [routingCarveOut, commissionOrder]

def erroneousOrderRule : Rule where
  id := "us.15c3-5.c.1.ii.erroneous_orders"
  title := "Reject erroneous orders that exceed price or size parameters or are duplicative"
  cites := [CFR17_240_15c3_5.s240_15c3_5_c_1_ii.id]
  status := .draft
  applies := holds bdMarketAccess
  violated := notHolds erroneousOrderControls
  -- (b) applies this requirement even to protected-quotation routing: no routingCarveOut here.
  exceptions := [commissionOrder]

def regulatoryComplianceRule : Rule where
  id := "us.15c3-5.c.2.regulatory_compliance"
  title := "Controls reasonably designed to ensure compliance with all regulatory requirements"
  cites := [CFR17_240_15c3_5.s240_15c3_5_c_2.id]
  status := .draft
  applies := holds bdMarketAccess
  violated := notHolds regulatoryCompliance
  exceptions := [routingCarveOut, commissionOrder]

def preOrderRule : Rule where
  id := "us.15c3-5.c.2.i.pre_order_compliance"
  title := "Prevent entry of orders unless all pre-order regulatory requirements are met"
  cites := [CFR17_240_15c3_5.s240_15c3_5_c_2_i.id]
  status := .draft
  applies := holds bdMarketAccess
  violated := notHolds preOrderCompliance
  exceptions := [routingCarveOut, commissionOrder]

def restrictedSecurityRule : Rule where
  id := "us.15c3-5.c.2.ii.restricted_securities"
  title := "Prevent orders for securities the person is restricted from trading"
  cites := [CFR17_240_15c3_5.s240_15c3_5_c_2_ii.id]
  status := .draft
  applies := holds bdMarketAccess
  violated := notHolds restrictedSecurityControls
  exceptions := [routingCarveOut, commissionOrder]

def authorizedAccessRule : Rule where
  id := "us.15c3-5.c.2.iii.authorized_access"
  title := "Restrict access to pre-approved and authorized persons and accounts"
  cites := [CFR17_240_15c3_5.s240_15c3_5_c_2_iii.id]
  status := .draft
  applies := holds bdMarketAccess
  violated := notHolds authorizedAccessOnly
  exceptions := [routingCarveOut, commissionOrder]

def postTradeReportsRule : Rule where
  id := "us.15c3-5.c.2.iv.post_trade_reports"
  title := "Assure surveillance personnel receive immediate post-trade execution reports"
  cites := [CFR17_240_15c3_5.s240_15c3_5_c_2_iv.id]
  status := .draft
  applies := holds bdMarketAccess
  violated := notHolds postTradeReports
  exceptions := [routingCarveOut, commissionOrder]

def directControlFinancialRule : Rule where
  id := "us.15c3-5.d.direct_control_financial"
  title := "The (c)(1) financial controls are under the direct and exclusive control of the broker or dealer"
  cites := [CFR17_240_15c3_5.s240_15c3_5_d.id, CFR17_240_15c3_5.s240_15c3_5_d_2.id]
  status := .draft
  applies := holds bdMarketAccess
  violated := notHolds directExclusiveControlFinancial
  -- (d)(1) only lets a firm allocate control of (c)(2) controls: no `allocation` exception here.
  exceptions := [routingCarveOut, commissionOrder]

def directControlRegulatoryRule : Rule where
  id := "us.15c3-5.d.direct_control_regulatory"
  title := "The (c)(2) regulatory controls are under the direct and exclusive control of the broker or dealer"
  cites := [CFR17_240_15c3_5.s240_15c3_5_d.id, CFR17_240_15c3_5.s240_15c3_5_d_2.id]
  status := .draft
  applies := holds bdMarketAccess
  violated := notHolds directExclusiveControlRegulatory
  exceptions := [allocation, routingCarveOut, commissionOrder]

def reviewSystemRule : Rule where
  id := "us.15c3-5.e.review"
  title := "Maintain a system for regularly reviewing the effectiveness of the controls"
  cites := [CFR17_240_15c3_5.s240_15c3_5_e.id]
  status := .draft
  applies := holds bdMarketAccess
  violated := notHolds reviewSystem
  exceptions := [routingCarveOut, commissionOrder]

def ceoCertificationRule : Rule where
  id := "us.15c3-5.e.2.ceo_certification"
  title := "The CEO certifies annually that the controls comply and the review was conducted"
  cites := [CFR17_240_15c3_5.s240_15c3_5_e_2.id]
  status := .draft
  applies := holds bdMarketAccess
  violated := notHolds ceoCertified
  exceptions := [routingCarveOut, commissionOrder]

def rules : List Rule := [
  riskControlSystemRule, financialExposureRule, creditCapitalRule, erroneousOrderRule,
  regulatoryComplianceRule, preOrderRule, restrictedSecurityRule, authorizedAccessRule,
  postTradeReportsRule, directControlFinancialRule, directControlRegulatoryRule,
  reviewSystemRule, ceoCertificationRule]

def pack : Pack where
  id := "us-15c3-5"
  facts := facts
  requireApproved := false
  rules := rules

/-! ## Observations -/

@[observation] def obsMarketAccess : Observation where
  id := "us.15c3-5.market-access"
  kind := .definitionDependency
  provision := CFR17_240_15c3_5.s240_15c3_5_a_1_i
  sha256 := "578edf0d2ca39d4c19be21d7650a2ae07a0ed32abba8e4eac88c7460f8dd6dea"
  quote := "Access to trading in securities on an exchange or alternative trading system as a result of being a member or subscriber of the exchange or alternative trading system, respectively"
  interpretation := "Whether the firm has market access, or provides a customer or another person with it, is an input fact `bdMarketAccess`. The definition of market access in (a)(1)(i)-(ii) and of regulatory requirements in (a)(2) are cited, not expanded: the model does not decide who has access."
  alternatives := [
    { reading := "Derive market access from exchange membership and customer agreements."
      rejectedBecause := "(a)(1)(i)-(ii) list the routes (membership, an ATS's operator, or a relationship with a broker-dealer that has access) but whether a given firm falls in one is a fact about the firm and its agreements." }]
  effect := "Fact `bdMarketAccess` (index 0); every rule applies when it is true."
  affects := [``bdMarketAccess, ``rules]

@[observation] def obsRouting : Observation where
  id := "us.15c3-5.b.routing-exclusion"
  kind := .carveOut
  provision := CFR17_240_15c3_5.s240_15c3_5_b
  sha256 := "f0127b849ba6724040d168a33b4c791554c2167e539dc35bd7ee5e1cd9062b63"
  quote := "A broker-dealer that routes orders on behalf of an exchange or alternative trading system for the purpose of accessing other trading centers with protected quotations in compliance with Rule 611 of Regulation NMS (§ 242.611) for NMS stocks, or in compliance with a national market system plan for listed options, shall not be required to comply with this rule with regard to such routing services, except with regard to paragraph (c)(1)(ii) of this section."
  interpretation := "Protected-quotation routing (input `qualifiesRouting`) is an exception to every rule of the section except the erroneous-order control of (c)(1)(ii), which the sentence itself excepts. Encoded as `routingCarveOut` on every rule but `erroneousOrderRule`."
  alternatives := [
    { reading := "Treat the carve-out as exempting the routing services from the whole section."
      rejectedBecause := "The text says \"except with regard to paragraph (c)(1)(ii) of this section\"." }]
  effect := "Exception `routingCarveOut`; it is absent from `erroneousOrderRule` only."
  affects := [``qualifiesRouting, ``routingCarveOut, ``erroneousOrderRule]

@[observation] def obsPreOrder : Observation where
  id := "us.15c3-5.c.2.i.pre-order-compliance"
  kind := .carveOut
  provision := CFR17_240_15c3_5.s240_15c3_5_c_2_i
  sha256 := "9c5884e6d79c4cf5e99b29ede697315473d566bad62ca6fc604fdcc1caea5ce5"
  quote := "Prevent the entry of orders unless there has been compliance with all regulatory requirements that must be satisfied on a pre-order entry basis"
  interpretation := "The \"unless\" is the condition of the control, not an exception to it: the control must prevent entry of an order whenever the pre-order regulatory requirements are not met. Whether the control does so is the input `preOrderCompliance`."
  alternatives := [
    { reading := "Model the unless clause as an exception to a general requirement to prevent order entry."
      rejectedBecause := "(c)(2)(i) states the design of a control (prevent entry unless compliant); the carve-out is the condition the rejection is keyed to." }]
  effect := "Fact `preOrderCompliance`; `preOrderRule` is violated when it is false."
  affects := [``preOrderCompliance, ``preOrderRule]

@[observation] def obsAllocation : Observation where
  id := "us.15c3-5.d.1.allocation"
  kind := .carveOut
  provision := CFR17_240_15c3_5.s240_15c3_5_d_1
  sha256 := "d3cde38403f15e3b90e3a97cb93fc4e2bef96f149e7690cef3323587c9edc8d0"
  quote := "a broker or dealer that is subject to paragraph (b) of this section may reasonably allocate, by written contract, after a thorough due diligence review, control over specific regulatory risk management controls and supervisory procedures described in paragraph (c)(2) of this section to a customer that is a registered broker or dealer"
  interpretation := "Allocation of control over (c)(2) controls to a customer broker-dealer, by written contract after due diligence with a reasonable basis that the customer has better access (inputs `allocatedByContract`, `allocationReasonableBasis`), is an exception to the direct and exclusive control requirement of (d) for the (c)(2) controls only. It does not extend to the (c)(1) controls, which (d)(1) does not name."
  alternatives := [
    { reading := "Make the allocation a separate rule rather than an exception to (d)."
      rejectedBecause := "(d) states the control requirement for every broker-dealer subject to (b); (d)(1) permits a departure from it for specific (c)(2) controls." }]
  effect := "Exception `allocation` on `directControlRegulatoryRule` only; `directControlFinancialRule` has no allocation exception."
  affects := [``allocatedByContract, ``allocationReasonableBasis, ``allocation, ``directControlRegulatoryRule, ``directControlFinancialRule]

@[observation] def obsAllocationNotRelief : Observation where
  id := "us.15c3-5.d.2.allocation-does-not-relieve"
  kind := .scope
  provision := CFR17_240_15c3_5.s240_15c3_5_d_2
  sha256 := "29f44da919afa6255456b091601a600f331fa738961bfa341e931bfa93ce0d4b"
  quote := "Any allocation of control pursuant to paragraph (d)(1) of this section shall not relieve a broker or dealer that is subject to paragraph (b) of this section from any obligation under this section"
  interpretation := "(d)(2) keeps every other obligation of the firm in place: the allocation is only an exception to the direct control requirement for the (c)(2) controls, not to the (c)(2) control rules themselves, and not to the direct control requirement for the (c)(1) controls."
  effect := "`allocation` appears only on `directControlRegulatoryRule`, not on `directControlFinancialRule` or the (c)(2) control rules."
  affects := [``allocation, ``directControlRegulatoryRule, ``directControlFinancialRule, ``regulatoryComplianceRule]

@[observation] def obsErroneousOrders : Observation where
  id := "us.15c3-5.c.1.ii.erroneous-orders"
  kind := .ambiguity
  provision := CFR17_240_15c3_5.s240_15c3_5_c_1_ii
  sha256 := "dd4f3592a0d4f6874f52d4fb4d638512ad461289c57167287437d9c094e89bb2"
  quote := "erroneous orders, by rejecting orders that exceed appropriate price or size parameters, on an order-by-order basis or over a short period of time, or that indicate duplicative orders"
  interpretation := "\"Appropriate price or size parameters\", \"a short period of time\" and \"duplicative orders\" are left to the firm. The input `erroneousOrderControls` says whether the controls reject such orders; the model does not set the parameters."
  alternatives := [
    { reading := "Fix concrete price or size thresholds in the model."
      rejectedBecause := "The text does not state a number; the thresholds are the firm's to set." }]
  effect := "Fact `erroneousOrderControls`."
  affects := [``erroneousOrderControls, ``erroneousOrderRule]

@[observation] def obsCreditCapital : Observation where
  id := "us.15c3-5.c.1.i.credit-capital"
  kind := .ambiguity
  provision := CFR17_240_15c3_5.s240_15c3_5_c_1_i
  sha256 := "3f169a9155b8a45944509c898a3c54d7e4fb3e884bda1071b866db3e971172f2"
  quote := "Prevent the entry of orders that exceed appropriate pre-set credit or capital thresholds in the aggregate for each customer and the broker or dealer"
  interpretation := "Whether the controls reject orders above the firm's pre-set thresholds is the input `creditCapitalControls`. The thresholds and their aggregation are the firm's; the model does not compute them."
  alternatives := [
    { reading := "Model threshold amounts as facts and compare them to order sizes."
      rejectedBecause := "(c)(1)(i) sets no amount; \"appropriate pre-set\" thresholds are firm policy." }]
  effect := "Fact `creditCapitalControls`."
  affects := [``creditCapitalControls, ``creditCapitalRule]

@[observation] def obsRegulatoryRequirements : Observation where
  id := "us.15c3-5.a.2.regulatory-requirements"
  kind := .definitionDependency
  provision := CFR17_240_15c3_5.s240_15c3_5_a_2
  sha256 := "00899a1e2c064360eaef4fce77edf2ac428f155a5bda8f5d4b8f82aa3cb74766"
  quote := "The term regulatory requirements shall mean all federal securities laws, rules and regulations"
  interpretation := "The \"regulatory requirements\" of (c)(2) are the definitions of (a)(2) (federal securities laws and rules, exchange and SRO rules). The model does not rephrase them: whether controls are reasonably designed to ensure compliance is the input `regulatoryCompliance`."
  alternatives := [
    { reading := "Enumerate the federal securities laws as separate facts."
      rejectedBecause := "(a)(2) is a broadly defined term; the controls' design against it is an input." }]
  effect := "Facts `regulatoryCompliance` and (c)(2)(i)-(iv) controls."
  affects := [``regulatoryCompliance, ``regulatoryComplianceRule]

@[observation] def obsAccess : Observation where
  id := "us.15c3-5.c.2.iii.authorized-access"
  kind := .scope
  provision := CFR17_240_15c3_5.s240_15c3_5_c_2_iii
  sha256 := "b1b9353aead0608f6a2b47dc35e9bfc0361febbaa79287a42b97fc27235143a1"
  quote := "Restrict access to trading systems and technology that provide market access to persons and accounts pre-approved and authorized by the broker or dealer"
  interpretation := "Whether access is restricted to pre-approved and authorized persons and accounts is the input `authorizedAccessOnly`."
  alternatives := [
    { reading := "Model each person's authorization as a separate fact."
      rejectedBecause := "The control requirement is about the access restriction as designed; one fact records that." }]
  effect := "Fact `authorizedAccessOnly`."
  affects := [``authorizedAccessOnly, ``authorizedAccessRule]

@[observation] def obsReview : Observation where
  id := "us.15c3-5.e.review"
  kind := .scope
  provision := CFR17_240_15c3_5.s240_15c3_5_e
  sha256 := "9e80af507999d33e74bc3efa9b5ddc37068257d1fbbfa84e7e3d41a0fb2e7ad6"
  quote := "shall establish, document, and maintain a system for regularly reviewing the effectiveness of the risk management controls and supervisory procedures"
  interpretation := "Whether the firm maintains a system for regularly reviewing the controls' effectiveness is the input `reviewSystem`; whether the annual CEO certification was made is `ceoCertified` ((e)(2))."
  alternatives := [
    { reading := "Read the annual certification as part of the review system."
      rejectedBecause := "(e) and (e)(2) are separate requirements; a firm can review without certifying and vice versa." }]
  effect := "Facts `reviewSystem`, `ceoCertified`."
  affects := [``reviewSystem, ``ceoCertified, ``reviewSystemRule, ``ceoCertificationRule]

@[observation] def obsCommissionExemption : Observation where
  id := "us.15c3-5.f.commission-exemption"
  kind := .discretion
  provision := CFR17_240_15c3_5.s240_15c3_5_f
  sha256 := "069410bf059eded7ff3bb7752cdea5b81a05832dd7b118b00267e5b341ec19c2"
  quote := "The Commission, by order, may exempt from the provisions of this section, either unconditionally or on specified terms and conditions, any broker or dealer"
  interpretation := "The Commission's order is a discretion the model cannot exercise: whether an exemption order exists is the input `commissionExempt`. It is an exception to every rule."
  alternatives := [
    { reading := "Evaluate whether the exemption was necessary or appropriate in the public interest."
      rejectedBecause := "That is the Commission's determination ((f)); the model reads whether an order exists." }]
  effect := "Exception `commissionOrder` on every rule; fact `commissionExempt`."
  affects := [``commissionExempt, ``commissionOrder]

@[observation] def obsCommissionCarveOut : Observation where
  id := "us.15c3-5.f.commission-exemption-carveout"
  kind := .carveOut
  provision := CFR17_240_15c3_5.s240_15c3_5_f
  sha256 := "069410bf059eded7ff3bb7752cdea5b81a05832dd7b118b00267e5b341ec19c2"
  quote := "The Commission, by order, may exempt from the provisions of this section, either unconditionally or on specified terms and conditions, any broker or dealer"
  interpretation := "The Commission's exemption order is a carve-out from every provision of the section: the model encodes it as the exception `commissionOrder`, which applies to every rule, on the input `commissionExempt`."
  effect := "Exception `commissionOrder` on every rule; fact `commissionExempt`."
  affects := [``commissionExempt, ``commissionOrder]

@[observation] def obsScope : Observation where
  id := "us.15c3-5.scope"
  kind := .scope
  provision := CFR17_240_15c3_5.s240_15c3_5_c
  sha256 := "cc4e990a510409d958e2c6015f8e3d77a9d71766cbabd7ed36524bd3f1457ffc"
  quote := "The risk management controls and supervisory procedures required by paragraph (b) of this section shall include the following elements:"
  interpretation := "The model records whether each element of (c) is present as an input fact; \"reasonably designed\" and the books-and-records duties in (b) (17a-4(e)(7)) and (e)(2) (17a-4(b)) are not encoded."
  alternatives := [
    { reading := "Model the record-keeping obligations of (b) and (e)(2) as rules."
      rejectedBecause := "They refer to the books-and-records rules of 17a-4, which this module does not formalise." }]
  effect := "Scope note only."
  affects := [``rules, ``pack]

def observations : List Observation := [
  obsMarketAccess, obsRouting, obsPreOrder, obsAllocation, obsAllocationNotRelief, obsErroneousOrders,
  obsCreditCapital, obsRegulatoryRequirements, obsAccess, obsReview, obsCommissionExemption,
  obsCommissionCarveOut, obsScope]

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

/-- A firm with market access and every control in place, no routing carve-out. -/
def envAll : Env :=
  Env.ofLists [(0, true), (1, false), (2, true), (3, true), (4, true), (5, true), (6, true),
    (7, true), (8, true), (9, true), (10, true), (11, true), (12, false), (13, false), (14, true),
    (15, true), (16, false), (17, true)] [] []

/-- A firm with no market access is outside the section whatever its controls. -/
def envNoAccess : Env :=
  Env.ofLists [(0, false)] [] []

theorem no_access_compliant : pack.verdict envNoAccess = .compliant := by decide

theorem all_controls_compliant : pack.verdict envAll = .compliant := by decide

/-- Missing the erroneous-order control is a violation even for a qualifying router: (b)
excepts (c)(1)(ii) from the routing carve-out. -/
theorem routing_does_not_excuse_erroneous_orders :
    pack.verdict (Env.ofLists [(0, true), (1, true), (2, true), (3, true), (4, true), (5, false),
      (6, true), (7, true), (8, true), (9, true), (10, true), (11, true), (12, false),
      (13, false), (14, true), (15, true), (16, false), (17, true)] [] []) = .violation := by decide

/-- A qualifying router without the (b) risk control system is still compliant: the routing
carve-out covers (b). -/
theorem routing_excuses_risk_control_system :
    pack.verdict (Env.ofLists [(0, true), (1, true), (2, false), (3, true), (4, true), (5, true),
      (6, true), (7, true), (8, true), (9, true), (10, true), (11, true), (12, false),
      (13, false), (14, true), (15, true), (16, false), (17, true)] [] []) = .compliant := by decide

/-- The Commission's order exempts the firm from every rule. -/
theorem commission_order_exempts :
    pack.verdict (Env.ofLists [(0, true), (16, true)] [] []) = .compliant := by decide

/-- (d)(1) lets a firm allocate control of the (c)(2) controls to a customer broker-dealer; it
does not reach the (c)(1) controls. An allocation that leaves a (c)(1) control outside the
firm's direct and exclusive control is still a violation. -/
theorem allocation_does_not_excuse_c1 :
    pack.verdict (Env.ofLists [(0, true), (1, false), (2, true), (3, true), (4, true), (5, true),
      (6, true), (7, true), (8, true), (9, true), (10, true), (11, false), (12, true),
      (13, true), (14, true), (15, true), (16, false), (17, true)] [] []) = .violation := by
  decide

/-- The same allocation is an exception for the (c)(2) controls, so with the (c)(1) controls in
the firm's direct and exclusive control it is compliant. -/
theorem allocation_excuses_c2 :
    pack.verdict (Env.ofLists [(0, true), (1, false), (2, true), (3, true), (4, true), (5, true),
      (6, true), (7, true), (8, true), (9, true), (10, true), (11, true), (12, true),
      (13, true), (14, true), (15, true), (16, false), (17, false)] [] []) = .compliant := by
  decide

theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

theorem compliant_stable {ρ ρ' : Env} (h : ρ'.Refines ρ) (hc : pack.verdict ρ = .compliant) :
    pack.verdict ρ' = .compliant :=
  compliant_refine h hc

end Lexcore.US.CFR17.Rule15c3_5
