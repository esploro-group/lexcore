import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.Eurlex.Celex32014L0065

/-!
# EU: MiFID II (Directive 2014/65/EU), Article 16(7): recording and retention

Source: `corpus/eurlex/32014L0065.jsonl` (EUR-Lex via Cellar, consolidated version
02014L0065-20260606, as of 2026-06-06, reuse under Commission Decision 2011/833/EU).
Every provision used below is a generated, pinned
`Lexcore.Corpus.Eurlex.Celex32014L0065` definition; `citations` pins its hash. The
consolidated text is documentation; the Official Journal text is authentic.

## What is formalised

One communication or order under Article 16(7). The pack separates the paragraph into seven
rules: recording of in-scope telephone and electronic communications; notification to new and
existing clients; the prohibition on providing telephone investment services to unnotified
clients for client order services; preventing unrecordable private-equipment use; the
durable-medium requirement for orders through other channels; providing records to the client
on request; and retention for five years, extendable to seven years on a competent authority
request, with deletion suspended while a record is needed.

| rule | text |
|---|---|
| `eu.mifid2.art16_7.recording` | records shall include the recording, and reasonable steps shall be taken on firm or permitted equipment |
| `eu.mifid2.art16_7.notification` | notify new and existing clients that relevant telephone communications will be recorded |
| `eu.mifid2.art16_7.telephone_service` | no telephone client-order service to a client not notified in advance |
| `eu.mifid2.art16_7.private_equipment` | take all reasonable steps to prevent unrecordable private-equipment use |
| `eu.mifid2.art16_7.durable_medium` | orders through other channels must be in a durable medium |
| `eu.mifid2.art16_7.record_access` | provide the records to the client involved on request |
| `eu.mifid2.art16_7.retention` | keep records for five years, extend to seven on request, and suspend deletion on hold |

The pack is in scope for an investment firm and either an in-scope telephone or electronic
communication or an order through another channel for a client order service. A rule *fires*
when the named duty is not met: `compliant` means no duty failed on the known facts,
`violation` means at least one failed, and `escalate` means at least one depends on an unknown
fact.

## Evaluator

`scripts/EvalMiFID2Art16_7.lean` reads a flat JSON object of the facts below and prints the
verdict and each rule's result. It is documented in `docs/integrations/mifid2-art16-7.md`.

## What is not formalised (inputs)

The authorisation status behind `investmentFirm`; whether a channel is a telephone conversation
or an electronic communication; whether an activity is an own-account transaction or a client
order service; whether a communication was intended to result in one; whether equipment was
provided or its use accepted or permitted; what counts as all reasonable steps; whether a
communication is in a durable medium; whether private equipment is unrecordable or copyable;
and the competent authority's request. Each is an input fact.

The national transposition of the Directive and Commission Delegated Regulation (EU) 2017/565,
Article 76, are not pinned in this module and are not encoded. The model reads only the pinned
Article 16(7). The hold fact is included because the issue asks for it; Article 16(7) states the
minimum retention-period language but does not itself use the word hold.

## Theorems

* `nothing_known_escalates`, `compliant_stable`, `compliant_needs_base_retention`: fail closed
  and stability.
* `exCompliant_compliant`, `exViolation_violation`, `exEscalate_escalate`: the three verdicts
  are reachable, including a partial-facts escalation.
* `citations_pinned`, `rules_cite_only_pinned`, `observations_ok`: provenance.

No legal review: this is a reading of the text, recorded with its observations.
-/

namespace Lexcore.EU.MiFID2.Art16_7

open Lexcore
open Lexcore.Corpus.Eurlex

/-! ## Pinned citations -/

/-- Article 16(7) of Directive 2014/65/EU, the only provision this module cites. -/
@[citations] def citations : List Pin := [
  pin Celex32014L0065.art16_7 "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
]

/-! ## Facts -/

/-- The party is an investment firm (Article 16(7), opening words). -/
def investmentFirm : Nat := 0
/-- The communication is a telephone conversation (first sentence). -/
def telephoneCommunication : Nat := 1
/-- The communication is an electronic communication (first sentence). -/
def electronicCommunication : Nat := 2
/-- The communication relates to a transaction concluded when dealing on own account (first
sentence). -/
def ownAccountTransaction : Nat := 3
/-- The communication relates to the provision of client order services for the reception,
transmission and execution of client orders (first sentence). -/
def clientOrderService : Nat := 4
/-- The communication was intended to result in an own-account transaction or a client order
service, whether or not it did (second sentence). -/
def intendedCoveredBusiness : Nat := 5
/-- The communication was made with, sent from or received by equipment provided by the firm to
an employee or contractor, or whose use by an employee or contractor was accepted or permitted
by the firm (third sentence). -/
def firmEquipment : Nat := 6
/-- The firm's records include the recording of the communication (first sentence). -/
def communicationRecorded : Nat := 7
/-- The firm took all reasonable steps to record the communication (third sentence). -/
def allReasonableStepsToRecord : Nat := 8
/-- The communication is with a new or existing client of the firm (notification and telephone
service sentences). -/
def client : Nat := 9
/-- The client has been notified in advance, including by a notice given once before the
provision of investment services, that the relevant telephone communications will be recorded
(notification and telephone service sentences). -/
def clientNotified : Nat := 10
/-- An employee or contractor made, sent or received a relevant communication on privately-owned
equipment the firm is unable to record or copy (private-equipment sentence). -/
def privateEquipmentUnrecordable : Nat := 11
/-- The firm took all reasonable steps to prevent the relevant private-equipment use (private-
equipment sentence). -/
def allReasonableStepsToPreventPrivateEquipment : Nat := 12
/-- The client order was placed through a channel other than telephone (orders-through-other-
channels sentence). -/
def otherChannelOrder : Nat := 13
/-- The order communication is in a durable medium, including mails, faxes, emails, documentation
of client orders made at meetings, or written minutes or notes of a relevant face-to-face
conversation (orders-through-other-channels and face-to-face sentences). -/
def durableMedium : Nat := 14
/-- The client involved has requested the records kept under the paragraph (records sentence). -/
def clientRequestedRecords : Nat := 15
/-- The firm has provided the records kept under the paragraph to the client on request (records
sentence). -/
def recordsProvided : Nat := 16
/-- The base period for which records are kept, in whole years (records sentence). -/
def retentionYears : Nat := 17
/-- The longest period to which the firm can extend retention when the competent authority asks,
in whole years (records sentence). -/
def extensionYears : Nat := 18
/-- Deletion is suspended while the record is needed, for example under a hold (issue-specific
operational fact; the retention sentence does not use the word hold). -/
def holdSuspendsDeletion : Nat := 19

/-- The fact schema, in index order. -/
def facts : List FactDecl := [
  ⟨"firm.investment_firm", .bool⟩,
  ⟨"communication.telephone", .bool⟩,
  ⟨"communication.electronic", .bool⟩,
  ⟨"business.own_account_transaction", .bool⟩,
  ⟨"business.client_order_service", .bool⟩,
  ⟨"business.intended_covered_business", .bool⟩,
  ⟨"equipment.firm_provided_or_permitted", .bool⟩,
  ⟨"recording.communication_recorded", .bool⟩,
  ⟨"recording.all_reasonable_steps", .bool⟩,
  ⟨"client.is_client", .bool⟩,
  ⟨"client.notified", .bool⟩,
  ⟨"private_equipment.unrecordable_use", .bool⟩,
  ⟨"private_equipment.all_reasonable_steps_to_prevent", .bool⟩,
  ⟨"order.other_channel", .bool⟩,
  ⟨"order.durable_medium", .bool⟩,
  ⟨"records.client_requested", .bool⟩,
  ⟨"records.provided", .bool⟩,
  ⟨"retention.base_years", .int⟩,
  ⟨"retention.extension_years", .int⟩,
  ⟨"retention.hold_suspends_deletion", .bool⟩
]

/-- A boolean fact is true. -/
def holds (f : Nat) : Cond := .bool f true

/-- The communication is by telephone or electronic means. -/
def telephoneOrElectronic : Cond :=
  .any [holds telephoneCommunication, holds electronicCommunication]

/-- The communication relates to own-account transactions, client order services, or intended
covered business. -/
def coveredBusiness : Cond :=
  .any [holds ownAccountTransaction, holds clientOrderService, holds intendedCoveredBusiness]

/-- The pack is in scope for an investment firm and an in-scope telephone or electronic
communication, or for an order through another channel for a client order service. -/
def scope : Cond :=
  .all [holds investmentFirm, .any [
    .all [telephoneOrElectronic, coveredBusiness],
    .all [holds otherChannelOrder, holds clientOrderService]
  ]]

/-- Every rule applies whenever the pack's scope does. -/
def always : Cond := .all []

/-! ## Rules -/

/-- The recording duty: records must include the recording, and on firm-provided or permitted
equipment the firm must take all reasonable steps to record. -/
def recordingRule : Rule where
  id := "eu.mifid2.art16_7.recording"
  title := "Record in-scope telephone conversations and electronic communications"
  cites := [Celex32014L0065.art16_7.id]
  status := .draft
  applies := telephoneOrElectronic
  violated := .any [
    .not (holds communicationRecorded),
    .all [holds firmEquipment, .not (holds allReasonableStepsToRecord)]
  ]
  exceptions := []

/-- The notification duty for new and existing clients. -/
def notificationRule : Rule where
  id := "eu.mifid2.art16_7.notification"
  title := "Notify new and existing clients that relevant telephone communications will be recorded"
  cites := [Celex32014L0065.art16_7.id]
  status := .draft
  applies := .all [
    holds telephoneCommunication,
    holds client,
    coveredBusiness
  ]
  violated := .not (holds clientNotified)
  exceptions := []

/-- The prohibition on providing telephone client-order services to an unnotified client. -/
def telephoneServiceRule : Rule where
  id := "eu.mifid2.art16_7.telephone_service"
  title := "Do not provide telephone client-order services to a client not notified in advance"
  cites := [Celex32014L0065.art16_7.id]
  status := .draft
  applies := .all [holds telephoneCommunication, holds client, holds clientOrderService]
  violated := .not (holds clientNotified)
  exceptions := []

/-- The duty to prevent relevant unrecordable private-equipment use. -/
def privateEquipmentRule : Rule where
  id := "eu.mifid2.art16_7.private_equipment"
  title := "Take all reasonable steps to prevent unrecordable private-equipment communications"
  cites := [Celex32014L0065.art16_7.id]
  status := .draft
  applies := .all [telephoneOrElectronic, holds privateEquipmentUnrecordable]
  violated := .not (holds allReasonableStepsToPreventPrivateEquipment)
  exceptions := []

/-- The durable-medium requirement for orders through channels other than telephone. -/
def durableMediumRule : Rule where
  id := "eu.mifid2.art16_7.durable_medium"
  title := "Record orders through other channels in a durable medium"
  cites := [Celex32014L0065.art16_7.id]
  status := .draft
  applies := holds otherChannelOrder
  violated := .not (holds durableMedium)
  exceptions := []

/-- The duty to provide records to the client involved on request. -/
def recordAccessRule : Rule where
  id := "eu.mifid2.art16_7.record_access"
  title := "Provide records to the client involved on request"
  cites := [Celex32014L0065.art16_7.id]
  status := .draft
  applies := .all [holds client, holds clientRequestedRecords]
  violated := .not (holds recordsProvided)
  exceptions := []

/-- The retention-period, extension-capability and hold-duty rule. -/
def retentionRule : Rule where
  id := "eu.mifid2.art16_7.retention"
  title := "Keep records for five years, extend to seven on request, and suspend deletion on hold"
  cites := [Celex32014L0065.art16_7.id]
  status := .draft
  applies := always
  violated := .any [
    .cmp .lt retentionYears 5,
    .cmp .lt extensionYears 7,
    .not (holds holdSuspendsDeletion)
  ]
  exceptions := []

/-- All seven Article 16(7) rules. -/
def rules : List Rule := [
  recordingRule, notificationRule, telephoneServiceRule, privateEquipmentRule,
  durableMediumRule, recordAccessRule, retentionRule
]

/-- The Article 16(7) pack. -/
def pack : Pack where
  id := "eu-mifid2-art16-7"
  facts := facts
  scope := scope
  requireApproved := false
  rules := rules

/-! ## Observations -/

/-- The unit and scope of the pack. -/
@[observation] def obsScope : Observation where
  id := "eu.mifid2.art16_7.scope"
  kind := .scope
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "Records shall include the recording of telephone conversations or electronic communications relating to, at least, transactions concluded when dealing on own account and the provision of client order services that relate to the reception, transmission and execution of client orders."
  interpretation := "The model assesses one communication or order. Pack scope is an investment firm plus either a telephone or electronic communication relating to own-account transactions or client order services, including intended business, or an order through another channel that is a client order service. The model reads 'records' and 'records kept in accordance with this paragraph' as the records for that communication or order."
  alternatives := [
    { reading := "Assess the firm's recordkeeping system as a whole."
      rejectedBecause := "The paragraph's duties attach to individual communications, orders, requests and retention periods; a system-wide input could not produce the paragraph's required verdicts." }]
  effect := "Pack scope = investment firm AND (in-scope communication OR other-channel client order)."
  affects := [``scope, ``pack, ``investmentFirm, ``telephoneCommunication, ``electronicCommunication, ``otherChannelOrder, ``clientOrderService]

/-- The defined term "investment firm" is an input. -/
@[observation] def obsInvestmentFirm : Observation where
  id := "eu.mifid2.art16_7.investment-firm"
  kind := .definitionDependency
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "For those purposes, an investment firm shall take all reasonable steps to record relevant telephone conversations and electronic communications"
  interpretation := "'Investment firm' is a defined term of the Directive, not defined in Article 16(7). Whether the party is an investment firm is the input fact `investmentFirm`; the model does not decide authorisation status."
  alternatives := []
  effect := "`investmentFirm` gates the pack scope."
  affects := [``investmentFirm, ``scope]

/-- Telephone and electronic channels are input facts; a communication can be both. -/
@[observation] def obsCommunicationTypes : Observation where
  id := "eu.mifid2.art16_7.communication-types"
  kind := .definitionDependency
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "telephone conversations or electronic communications"
  interpretation := "The model takes two booleans and does not classify channels such as email, chat or a recorded line; that classification is an input. A communication may be both (for example an email order), in which case both applicable branches are checked."
  alternatives := []
  effect := "`telephoneCommunication`, `electronicCommunication`, `telephoneOrElectronic`."
  affects := [``telephoneCommunication, ``electronicCommunication, ``telephoneOrElectronic]

/-- Client status is an input; new and existing clients are both `client`. -/
@[observation] def obsClient : Observation where
  id := "eu.mifid2.art16_7.client"
  kind := .definitionDependency
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "between the investment firm and its clients"
  interpretation := "Client status is a defined term of the Directive; the model takes `client` as an input and does not classify the counterparty. The same fact covers new and existing clients, because the paragraph treats both alike."
  alternatives := []
  effect := "`client` gates the notification, telephone-service and record-access rules."
  affects := [``client, ``clientRequestedRecords, ``notificationRule, ``telephoneServiceRule]

/-- Own-account transactions and client order services are defined business categories. -/
@[observation] def obsBusinessScope : Observation where
  id := "eu.mifid2.art16_7.business-scope"
  kind := .definitionDependency
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "transactions concluded when dealing on own account and the provision of client order services that relate to the reception, transmission and execution of client orders"
  interpretation := "The defined business categories are input booleans. The model checks one communication and does not determine whether an instrument or activity falls into either category."
  alternatives := []
  effect := "`ownAccountTransaction`, `clientOrderService`, `coveredBusiness`."
  affects := [``ownAccountTransaction, ``clientOrderService, ``coveredBusiness]

/-- "At least" leaves room for additional national categories. -/
@[observation] def obsAtLeast : Observation where
  id := "eu.mifid2.art16_7.at-least"
  kind := .scope
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "relating to, at least, transactions concluded when dealing on own account"
  interpretation := "'At least' sets a minimum EU scope. Member States may add categories; the model covers only the two categories named and the intended-business extension."
  alternatives := []
  effect := "Only `ownAccountTransaction` and `clientOrderService` are the named categories."
  affects := [``ownAccountTransaction, ``clientOrderService, ``coveredBusiness]

/-- Intended communications are included even if the business does not result. -/
@[observation] def obsIntendedBusiness : Observation where
  id := "eu.mifid2.art16_7.intended-business"
  kind := .scope
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "Such telephone conversations and electronic communications shall also include those that are intended to result in transactions concluded when dealing on own account or in the provision of client order services that relate to the reception, transmission and execution of client orders, even if those conversations or communications do not result in the conclusion of such transactions or in the provision of client order services."
  interpretation := "The second sentence brings intended transactions and services into the recording obligation even if they do not result. The fact `intendedCoveredBusiness` is true only when the conversation or communication was intended to result in one of those outcomes."
  alternatives := [
    { reading := "Limit the recording duty to concluded transactions and services."
      rejectedBecause := "The second sentence expressly includes intended ones even if they do not result in the transaction or service." }]
  effect := "`intendedCoveredBusiness` extends `coveredBusiness` and the notification rule."
  affects := [``intendedCoveredBusiness, ``coveredBusiness, ``scope, ``notificationRule]

/-- Firm-provided or permitted equipment is one input fact. -/
@[observation] def obsEquipment : Observation where
  id := "eu.mifid2.art16_7.firm-equipment"
  kind := .definitionDependency
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "made with, sent from or received by equipment provided by the investment firm to an employee or contractor or the use of which by an employee or contractor has been accepted or permitted by the investment firm"
  interpretation := "The model uses one fact for the whole equipment condition. It is true when the relevant communication is made with, sent from or received by equipment the firm provided to an employee or contractor, or whose use by one was accepted or permitted. The reasonable-steps duty is assessed when that condition holds; the first-sentence recording requirement applies to in-scope telephone and electronic communications."
  alternatives := []
  effect := "`firmEquipment` triggers the reasonable-steps limb of `recordingRule`."
  affects := [``firmEquipment, ``allReasonableStepsToRecord, ``recordingRule]

/-- The recording result and reasonable steps are separate limbs of one duty. -/
@[observation] def obsRecording : Observation where
  id := "eu.mifid2.art16_7.recording"
  kind := .ambiguity
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "Records shall include the recording of telephone conversations or electronic communications"
  interpretation := "The model treats a missing recording as a violation. Where the communication uses firm-provided or permitted equipment, it also treats a failure to take all reasonable steps to record as a violation. The 'all reasonable steps' duty is additional to, not a safe harbour from, the requirement that records include the recording."
  alternatives := [
    { reading := "Treat 'shall take all reasonable steps' as the only operative duty, so an unrecorded communication is compliant if reasonable steps were taken."
      rejectedBecause := "The first sentence says 'Records shall include the recording'; the reasonable-steps sentence explains how the duty is performed and does not read as excusing the absence of the recording." }]
  effect := "`recordingRule`: violated = not `communicationRecorded`, or firm equipment with not `allReasonableStepsToRecord`."
  affects := [``communicationRecorded, ``allReasonableStepsToRecord, ``recordingRule, ``firmEquipment]

/-- What counts as all reasonable steps is an input. -/
@[observation] def obsReasonableSteps : Observation where
  id := "eu.mifid2.art16_7.reasonable-steps"
  kind := .definitionDependency
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "all reasonable steps"
  interpretation := "What counts as all reasonable steps is not defined in Article 16(7). The model takes `allReasonableStepsToRecord` and `allReasonableStepsToPreventPrivateEquipment` as input facts and does not set a standard for reasonableness."
  alternatives := []
  effect := "The two reasonable-steps facts are inputs, not derived from other facts."
  affects := [``allReasonableStepsToRecord, ``allReasonableStepsToPreventPrivateEquipment]

/-- Client notice can be given once before investment services. -/
@[observation] def obsNotification : Observation where
  id := "eu.mifid2.art16_7.notification"
  kind := .temporal
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "An investment firm shall notify new and existing clients that telephone communications or conversations between the investment firm and its clients that result or may result in transactions will be recorded."
  interpretation := "The fact `clientNotified` means the new or existing client has been given the required notice in advance, including a valid notice given once before the provision of investment services. The model does not require notice for each call or each year. Within the pack, the duty is applied to telephone communications with clients concerning covered business: a concluded own-account transaction, a client order service, or intended covered business. The notification sentence says 'transactions' without limiting them to client order services, so a concluded own-account transaction with a client can trigger the duty."
  alternatives := [
    { reading := "Require notice before each telephone conversation."
      rejectedBecause := "The paragraph permits a single notification given before the provision of investment services to new and existing clients." }]
  effect := "`notificationRule` applies to telephone communication with a client and `coveredBusiness`; `clientNotified` is its violation condition."
  affects := [``client, ``clientNotified, ``coveredBusiness, ``ownAccountTransaction, ``notificationRule]

/-- The telephone-service prohibition is separate from the general notification duty. -/
@[observation] def obsTelephoneBan : Observation where
  id := "eu.mifid2.art16_7.telephone-service-ban"
  kind := .scope
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "An investment firm shall not provide, by telephone, investment services and activities to clients who have not been notified in advance about the recording of their telephone communications or conversations, where such investment services and activities relate to the reception, transmission and execution of client orders."
  interpretation := "The prohibition is modelled as a separate rule. It applies where the firm provides investment services or activities by telephone to a client not notified in advance and the services relate to the reception, transmission and execution of client orders. It uses the same `clientNotified` fact as the notification duty; a failure can produce both findings."
  alternatives := [
    { reading := "Treat the prohibition as the same obligation as the general notification duty."
      rejectedBecause := "It is a distinct ban on providing telephone services to an unnotified client, not only a failure to notify." }]
  effect := "`telephoneServiceRule`, applies only to telephone client-order services."
  affects := [``clientNotified, ``telephoneServiceRule, ``clientOrderService, ``client]

/-- Private-equipment use and prevention of it are input facts. -/
@[observation] def obsPrivateEquipment : Observation where
  id := "eu.mifid2.art16_7.private-equipment"
  kind := .scope
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "An investment firm shall take all reasonable steps to prevent an employee or contractor from making, sending or receiving relevant telephone conversations and electronic communications on privately-owned equipment which the investment firm is unable to record or copy."
  interpretation := "The model requires two facts: relevant private-equipment use that the firm is unable to record or copy, and whether the firm took all reasonable steps to prevent that use. The duty is triggered only by that use; the model does not infer inability to record from the absence of a recording."
  alternatives := []
  effect := "`privateEquipmentRule`: applies on phone/electronic communication and unrecordable private-equipment use."
  affects := [``privateEquipmentUnrecordable, ``allReasonableStepsToPreventPrivateEquipment, ``privateEquipmentRule]

/-- Orders through other channels need a durable medium; emails may also be electronic communications. -/
@[observation] def obsDurableMedium : Observation where
  id := "eu.mifid2.art16_7.durable-medium"
  kind := .ambiguity
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "Orders may be placed by clients through other channels, however such communications must be made in a durable medium such as mails, faxes, emails or documentation of client orders made at meetings."
  interpretation := "The model covers orders placed through channels other than telephone with a separate rule. `otherChannelOrder` covers mail, fax, email and orders at meetings; `durableMedium` covers a durable medium including mails, faxes, emails, documentation of orders made at meetings, and written minutes or notes for face-to-face content. If an email order is also an electronic communication, both the durable-medium rule and the recording rule may apply."
  alternatives := [
    { reading := "Treat email only as an electronic communication, not as an order through another channel."
      rejectedBecause := "The paragraph lists emails among the durable-medium examples and treats orders through other channels separately from telephone, while the first sentence also covers electronic communications. The model allows both sets of facts to be true." }]
  effect := "`durableMediumRule`, `otherChannelOrder`, `durableMedium`, and the other-channel branch of scope."
  affects := [``otherChannelOrder, ``durableMedium, ``durableMediumRule, ``scope]

/-- Face-to-face orders may be recorded by written minutes or notes, not necessarily audio. -/
@[observation] def obsFaceToFace : Observation where
  id := "eu.mifid2.art16_7.face-to-face"
  kind := .scope
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "In particular, the content of relevant face-to-face conversations with a client may be recorded by using written minutes or notes."
  interpretation := "For a relevant face-to-face conversation, `durableMedium` can be satisfied by written minutes or notes. The paragraph says 'may be recorded', so the model does not require an audio recording; it requires a durable medium for an order through that other channel."
  alternatives := []
  effect := "`durableMedium` includes written minutes or notes."
  affects := [``durableMedium, ``durableMediumRule]

/-- Other-channel orders are not relabelled as telephone communications. -/
@[observation] def obsEquivalentOrders : Observation where
  id := "eu.mifid2.art16_7.equivalent-orders"
  kind := .scope
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "Such orders shall be considered equivalent to orders received by telephone."
  interpretation := "The model does not relabel an other-channel order as a telephone communication. The equivalence is implemented by the durable-medium rule for an order through another channel, plus the normal recording rule where the same order is also an electronic communication. The telephone-specific notification and telephone-service prohibition remain keyed to actual telephone communications."
  alternatives := [
    { reading := "Treat other-channel orders as telephone orders for every telephone-specific rule in Article 16(7), including the telephone-service prohibition."
      rejectedBecause := "The prohibition is expressly limited to providing investment services 'by telephone'; an email or meeting order does not become a telephone service merely because its record is treated as equivalent to a telephone order. The equivalence sentence follows the durable-medium recording requirement." }]
  effect := "`durableMediumRule` covers other-channel orders; telephone rules still use `telephoneCommunication`."
  affects := [``otherChannelOrder, ``durableMediumRule, ``telephoneCommunication, ``recordingRule]

/-- Client access to records is modelled for a client request. -/
@[observation] def obsClientAccess : Observation where
  id := "eu.mifid2.art16_7.client-access"
  kind := .scope
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "The records kept in accordance with this paragraph shall be provided to the client involved upon request"
  interpretation := "`clientRequestedRecords` represents a request by the client involved; `recordsProvided` says the firm has provided the records on that request. The rule applies when the client exists and requests the records. The model does not judge the medium or timing of provision."
  alternatives := []
  effect := "`recordAccessRule`."
  affects := [``client, ``clientRequestedRecords, ``recordsProvided, ``recordAccessRule]

/-- The base retention period is five years and is a minimum. -/
@[observation] def obsRetentionBase : Observation where
  id := "eu.mifid2.art16_7.retention-base"
  kind := .temporal
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "shall be kept for a period of five years"
  interpretation := "The model takes the base retention period in `retentionYears` and treats fewer than five years as a violation. Keeping longer than five years is not a violation, because the paragraph sets a minimum period."
  alternatives := []
  effect := "`retentionRule` requires `retentionYears` to be known and at least 5."
  affects := [``retentionYears, ``retentionRule]

/-- Extension to seven years depends on a competent authority request. -/
@[observation] def obsRetentionExtension : Observation where
  id := "eu.mifid2.art16_7.retention-extension"
  kind := .discretion
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "where requested by the competent authority, for a period of up to seven years"
  interpretation := "Extension above five years is a competent authority discretion. The model takes `extensionYears`, the longest period to which the firm's retention policy can extend on request, and requires at least seven years. It does not model whether or when the authority makes the request."
  alternatives := [
    { reading := "Treat seven years as the general retention period."
      rejectedBecause := "The text makes seven years conditional on a request by the competent authority; the base period is five years." }]
  effect := "`retentionRule` requires `extensionYears` to be known and at least 7."
  affects := [``extensionYears, ``retentionRule]

/-- The hold fact is an operational input requested by the issue, not separate statutory text. -/
@[observation] def obsHold : Observation where
  id := "eu.mifid2.art16_7.hold"
  kind := .scope
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "The records kept in accordance with this paragraph shall be provided to the client involved upon request and shall be kept for a period of five years and, where requested by the competent authority, for a period of up to seven years."
  interpretation := "Article 16(7) states minimum retention periods but does not mention a hold. The issue asks for a fact for whether deletion is suspended while a record is needed. The model therefore includes `holdSuspendsDeletion` as an additional operational input required by the issue and treats false as a retention violation. It creates no new statutory period; it records that a retention policy must not delete a record when preservation is required."
  alternatives := [
    { reading := "Allow deletion as soon as the five-year period has passed, with no hold input."
      rejectedBecause := "The issue expressly asks for this fact, and a policy that deletes while a record is needed does not meet the paragraph's preservation purpose." }]
  effect := "`retentionRule` also requires `holdSuspendsDeletion` to be true."
  affects := [``holdSuspendsDeletion, ``retentionRule]

/-- National transposition and delegated technical standards are outside this module. -/
@[observation] def obsCrossReferences : Observation where
  id := "eu.mifid2.art16_7.cross-references"
  kind := .crossReference
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "For those purposes, an investment firm shall take all reasonable steps to record relevant telephone conversations and electronic communications"
  interpretation := "Article 16(7) is a directive provision whose national transposition and the detailed rules in Commission Delegated Regulation (EU) 2017/565, Article 76, may supply further requirements. Those instruments are not pinned in this module; the model reads only the pinned Article 16(7) and takes their effects as input facts, not as encoded law. Where national law sets additional categories or longer periods, `atLeast` and the base retention leave that outside the model."
  alternatives := []
  effect := "No additional provisions are pinned; all such effects are inputs."
  affects := [``facts, ``retentionYears, ``extensionYears]

/-- Every observation in this module. -/
def observations : List Observation := [
  obsScope, obsInvestmentFirm, obsCommunicationTypes, obsClient, obsBusinessScope, obsAtLeast,
  obsIntendedBusiness, obsEquipment, obsRecording, obsReasonableSteps, obsNotification,
  obsTelephoneBan, obsPrivateEquipment, obsDurableMedium, obsFaceToFace, obsEquivalentOrders,
  obsClientAccess, obsRetentionBase, obsRetentionExtension, obsHold, obsCrossReferences
]

/-! ## Provenance theorems -/

/-- Every citation is pinned. -/
theorem citations_pinned : allPinned citations = true := by decide

/-- Every condition's citation is one of the pinned citations. -/
theorem rules_cite_only_pinned :
    citesOnly citations (rules.flatMap fun r => r.cites ++ r.exceptions.flatMap (·.cites)) = true := by
  decide

/-- Every observation is well formed and cites a pinned provision. -/
theorem observations_ok :
    observations.all Observation.ok = true ∧
      citesOnly citations (observations.map (·.provision.id)) = true := by
  decide +kernel

/-! ## Semantic theorems -/

/-- A rule that always applies with no exceptions does not fire only if its violated condition
does not hold. -/
theorem violated_no_of_fires_no {ρ : Env} {r : Rule} (ha : r.applies = always)
    (he : r.exceptions = []) (h : r.fires ρ = .no) : eval ρ r.violated = .no := by
  unfold Rule.fires at h
  rw [ha, he] at h
  simp only [always, eval, evalAll, anyExc, Tri.not] at h
  cases hv : eval ρ r.violated <;> simp_all [Tri.and]

/-- **Fail closed: retention.** `compliant` needs a known base retention period of at least five
years. -/
theorem compliant_needs_base_retention (ρ : Env) (h : pack.verdict ρ = .compliant) :
    ∃ r, ρ.int retentionYears = some r ∧ 5 ≤ r := by
  have hf : retentionRule.fires ρ = .no :=
    compliant_all_rules_no pack ρ h retentionRule (by
      change retentionRule ∈ rules
      unfold rules
      repeat rw [List.mem_cons]
      simp)
  have hv : eval ρ retentionRule.violated = .no :=
    violated_no_of_fires_no (r := retentionRule) rfl rfl hf
  simp only [retentionRule, eval, evalAny] at hv
  have hbase : eval ρ (.cmp .lt retentionYears 5) = .no := (Tri.or_eq_no.1 hv).1
  simp only [eval, atom, CmpOp.test] at hbase
  cases hr : ρ.int retentionYears with
  | none => simp [hr] at hbase
  | some r =>
    refine ⟨r, rfl, ?_⟩
    simp only [hr, Tri.ofBool] at hbase
    by_cases hlt : r < 5
    · simp [hlt] at hbase
    · exact Int.not_lt.1 hlt

/-- With nothing known, the pack escalates. -/
theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

/-- A compliant verdict survives refinement by more known facts. -/
theorem compliant_stable {ρ ρ' : Env} (h : ρ'.Refines ρ) (hc : pack.verdict ρ = .compliant) :
    pack.verdict ρ' = .compliant :=
  compliant_refine h hc

/-! ## Worked examples -/

/-- A notified client, a recorded telephone client order on firm equipment, a durable medium
where needed, records provided on request, five years' base retention, seven years' extension
capability and deletion suspended on hold: `compliant`. -/
def exCompliant : Env :=
  Env.ofLists [
    (0, true), (1, true), (2, false), (3, false), (4, true), (5, false), (6, true),
    (7, true), (8, true), (9, true), (10, true), (11, false), (12, true),
    (13, false), (14, false), (15, false), (16, true), (19, true)
  ] [] [(17, 5), (18, 7)]

/-- The same facts but with only three years of base retention: `violation`. -/
def exViolation : Env :=
  Env.ofLists [
    (0, true), (1, true), (2, false), (3, false), (4, true), (5, false), (6, true),
    (7, true), (8, true), (9, true), (10, true), (11, false), (12, true),
    (13, false), (14, false), (15, false), (16, true), (19, true)
  ] [] [(17, 3), (18, 7)]

/-- The compliant facts but with the base retention period missing: `escalate`. -/
def exEscalate : Env :=
  Env.ofLists [
    (0, true), (1, true), (2, false), (3, false), (4, true), (5, false), (6, true),
    (7, true), (8, true), (9, true), (10, true), (11, false), (12, true),
    (13, false), (14, false), (15, false), (16, true), (19, true)
  ] [] [(18, 7)]

/-- A concluded own-account transaction with an unnotified client: `violation`. -/
def exOwnAccountUnnotified : Env :=
  Env.ofLists [
    (0, true), (1, true), (2, false), (3, true), (4, false), (5, false), (6, true),
    (7, true), (8, true), (9, true), (10, false), (11, false), (12, true),
    (13, false), (14, false), (15, false), (16, true), (19, true)
  ] [] [(17, 5), (18, 7)]

/-- The compliant example reaches `compliant`. -/
theorem exCompliant_compliant : pack.verdict exCompliant = .compliant := by decide

/-- The short-retention example reaches `violation`. -/
theorem exViolation_violation : pack.verdict exViolation = .violation := by decide

/-- The missing-retention example reaches `escalate`. -/
theorem exEscalate_escalate : pack.verdict exEscalate = .escalate := by decide

/-- An unnotified client on a concluded own-account transaction triggers notification. -/
theorem exOwnAccountUnnotified_violation :
    pack.verdict exOwnAccountUnnotified = .violation := by decide

end Lexcore.EU.MiFID2.Art16_7
