import Lexcore.Theorems
import Lexcore.Observation
import Lexcore.Corpus.Eurlex.Celex32014L0065

/-!
# EU: MiFID II (Directive 2014/65/EU), Article 16(7): recording of telephone conversations and electronic communications

Source: `corpus/eurlex/32014L0065.jsonl` (EUR-Lex via Cellar, consolidated version
02014L0065-20260606, reuse under Commission Decision 2011/833/EU). Every provision used below is a
generated, pinned `Lexcore.Corpus.Eurlex.Celex32014L0065` definition; `citations` pins their
hashes. The consolidated text is documentation; the Official Journal text is authentic.

## What is formalised

Article 16(7) as one rule per duty:

| rule | duty |
|---|---|
| `eu.mifid2.art16.7.recording` | record telephone conversations and electronic communications about own-account transactions and client order services, including those intended to result in one |
| `eu.mifid2.art16.7.notification` | notify new and existing clients that such telephone communications will be recorded |
| `eu.mifid2.art16.7.telephone-service` | do not provide investment services by telephone, relating to client orders, to a client not notified in advance |
| `eu.mifid2.art16.7.durable-medium` | an order placed through another channel must be made in a durable medium |
| `eu.mifid2.art16.7.private-equipment` | take all reasonable steps to prevent relevant conversations on privately-owned equipment the firm cannot record or copy |
| `eu.mifid2.art16.7.retention` | keep records five years, up to seven where the competent authority requests it, and suspend deletion while the record is needed |
| `eu.mifid2.art16.7.client-access` | provide the records to the client involved on request |

## What is not formalised (inputs)

* The definitions of investment firm (Art 4(1)(1)), investment services and activities
  (Art 4(1)(2)) and durable medium (Art 4(1)(62)): input facts.
* Delegated Regulation (EU) 2017/565 Art 76 and the national transpositions: not formalised.
* When the retention period starts: not modelled; `retentionMonthsKept` is the period kept.
* The hold: this paragraph states no hold of its own; `recordNeeded` and `deletionSuspended` are
  inputs for a retention obligation from another rule.

## Theorems

* `compliant_has_known_basis`, `nothing_known_escalates`, `compliant_stable`: fail closed.
* `recording_reasonable_steps`: a firm that took all reasonable steps does not fire the recording
  rule, whatever it recorded.
* `retention_thresholds`: 60 months is enough and 59 is not; with the authority's request 84 is
  enough and 83 is not.
* `citations_pinned`, `rules_cite_only_pinned`, `observations_ok`: provenance.

No legal review: this is a reading of the text, recorded with its observations.
-/

namespace Lexcore.EU.MiFID2.Art16_7

open Lexcore
open Lexcore.Corpus.Eurlex

/-! ## Pinned citations -/

/-- Every provision this module rests on, with the hash read when it was written. -/
@[citations] def citations : List Pin := [
  pin Celex32014L0065.art4_1_1 "199696ea8bb06bbfdb45f746f84fbac812728660b5497e61f5d0a1f285d3b9bd",
  pin Celex32014L0065.art4_1_2 "d9f2136d3010eefb46993080ce102f836fd0d325dc3d0aa2cc52b98a2369456f",
  pin Celex32014L0065.art4_1_62 "92277479942b7ea8ce80f03b12e826b1bd46acd9ec30c0972e141a6bd0975961",
  pin Celex32014L0065.art16_7 "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
]

/-! ## Facts

Every fact is three-valued (unknown when absent) and has no default. Indices are global across
the kinds, in declaration order. -/

/-- The actor is an investment firm (Art 4(1)(1)). -/
def isInvestmentFirm : Nat := 0
/-- The communication is a telephone conversation or an electronic communication (Art 16(7) first
sentence). -/
def telephoneOrElectronic : Nat := 1
/-- It relates to transactions concluded when dealing on own account, or to client order services
relating to the reception, transmission and execution of client orders (Art 16(7) first
sentence). -/
def relatesToCoveredService : Nat := 2
/-- It is intended to result in such a transaction or service, whether or not it does (Art 16(7)
second sentence). -/
def intendedToResult : Nat := 3
/-- It is made with, sent from or received by equipment provided by the firm to an employee or
contractor, or whose use by an employee or contractor the firm has accepted or permitted
(Art 16(7) third sentence). -/
def firmEquipment : Nat := 4
/-- The firm records the conversation (Art 16(7) first and third sentences). -/
def recorded : Nat := 5
/-- The firm has taken all reasonable steps to record relevant conversations (Art 16(7) third
sentence). -/
def allReasonableStepsToRecord : Nat := 6
/-- The firm has notified its new and existing clients that telephone communications or
conversations that result or may result in transactions will be recorded (Art 16(7) fourth
sentence). -/
def clientsNotified : Nat := 7
/-- The firm provides investment services and activities by telephone (Art 16(7) sixth
sentence). -/
def telephoneServiceProvided : Nat := 8
/-- Those services and activities relate to the reception, transmission and execution of client
orders (Art 16(7) sixth sentence). -/
def serviceRelatesToClientOrders : Nat := 9
/-- The client was notified in advance about the recording of its telephone communications or
conversations (Art 16(7) sixth sentence). -/
def clientNotifiedInAdvance : Nat := 10
/-- An order is placed by a client through a channel other than the telephone (Art 16(7) seventh
sentence). -/
def orderThroughOtherChannel : Nat := 11
/-- That communication is made in a durable medium: mail, fax, email, documentation of a client
order made at a meeting, written minutes or notes (Art 16(7) seventh and eighth sentences). -/
def inDurableMedium : Nat := 12
/-- An employee or contractor makes, sends or receives a relevant telephone conversation or
electronic communication on privately-owned equipment (Art 16(7) tenth sentence). -/
def privateEquipmentUsed : Nat := 13
/-- The firm is able to record or copy conversations on that privately-owned equipment
(Art 16(7) tenth sentence). -/
def ableToRecordOrCopy : Nat := 14
/-- The firm has taken all reasonable steps to prevent the use of that equipment (Art 16(7)
tenth sentence). -/
def allReasonableStepsToPrevent : Nat := 15
/-- The client involved has requested the records (Art 16(7) eleventh sentence). -/
def recordRequestedByClient : Nat := 16
/-- The firm provides the records to the client on request (Art 16(7) eleventh sentence). -/
def recordsProvidedOnRequest : Nat := 17
/-- The competent authority has requested retention beyond five years (Art 16(7) eleventh
sentence). -/
def authorityRequestedExtension : Nat := 18
/-- The record is needed, for example under a hold (an input: this paragraph states no hold of
its own). -/
def recordNeeded : Nat := 19
/-- Deletion of the record is suspended while it is needed (an input, as for `recordNeeded`). -/
def deletionSuspended : Nat := 20
/-- The period for which the records are kept, in months (Art 16(7) eleventh sentence). -/
def retentionMonthsKept : Nat := 21

/-- Every fact of the model, in index order; the docstring of each fact says what it counts as. -/
def facts : List FactDecl := [
  ⟨"firm.is_investment_firm", .bool⟩,
  ⟨"communication.is_telephone_or_electronic", .bool⟩,
  ⟨"communication.relates_to_covered_service", .bool⟩,
  ⟨"communication.intended_to_result", .bool⟩,
  ⟨"communication.on_firm_equipment", .bool⟩,
  ⟨"communication.recorded", .bool⟩,
  ⟨"firm.all_reasonable_steps_to_record", .bool⟩,
  ⟨"firm.clients_notified", .bool⟩,
  ⟨"firm.telephone_service_provided", .bool⟩,
  ⟨"service.relates_to_client_orders", .bool⟩,
  ⟨"client.notified_in_advance", .bool⟩,
  ⟨"order.through_other_channel", .bool⟩,
  ⟨"communication.in_durable_medium", .bool⟩,
  ⟨"communication.on_private_equipment", .bool⟩,
  ⟨"firm.able_to_record_or_copy_private_equipment", .bool⟩,
  ⟨"firm.all_reasonable_steps_to_prevent", .bool⟩,
  ⟨"client.requested_records", .bool⟩,
  ⟨"firm.provided_records_on_request", .bool⟩,
  ⟨"authority.requested_extension", .bool⟩,
  ⟨"record.needed", .bool⟩,
  ⟨"record.deletion_suspended", .bool⟩,
  ⟨"record.retention_months_kept", .int⟩]

/-- `f` is true. -/
def holds (f : Nat) : Cond := .bool f true

/-- `f` is false. -/
def fails (f : Nat) : Cond := .bool f false

/-! ## The model -/

/-- In scope of the recording duty: a telephone or electronic communication relating to an
own-account transaction or a client order service, or one intended to result in one (Art 16(7)
first and second sentences). -/
def inScope : Cond := .all [
  holds telephoneOrElectronic,
  .any [holds relatesToCoveredService, holds intendedToResult]]

/-- The recording duty infringed (Art 16(7) first to third sentences): an in-scope communication
on firm equipment that is not recorded and for which the firm did not take all reasonable
steps. -/
def recordingBreach : Cond := .all [
  inScope, holds firmEquipment, fails recorded, fails allReasonableStepsToRecord]

/-- The notification duty infringed (Art 16(7) fourth and fifth sentences). -/
def notificationBreach : Cond := fails clientsNotified

/-- Telephone services relating to client orders provided to a client not notified in advance
(Art 16(7) sixth sentence). -/
def telephoneServiceBreach : Cond := .all [
  holds telephoneServiceProvided, holds serviceRelatesToClientOrders, fails clientNotifiedInAdvance]

/-- An order through another channel that is not made in a durable medium (Art 16(7) seventh
sentence). -/
def durableMediumBreach : Cond := .all [holds orderThroughOtherChannel, fails inDurableMedium]

/-- A relevant conversation on privately-owned equipment the firm cannot record or copy, where it
took no reasonable steps to prevent it (Art 16(7) tenth sentence). -/
def privateEquipmentBreach : Cond := .all [
  holds privateEquipmentUsed, fails ableToRecordOrCopy, fails allReasonableStepsToPrevent]

/-- Retention breached (Art 16(7) eleventh sentence): fewer than 60 months kept; fewer than 84
when the competent authority requested longer; or a record that is needed was not protected by a
suspended deletion. -/
def retentionBreach : Cond := .any [
  .cmp .lt retentionMonthsKept 60,
  .all [holds authorityRequestedExtension, .cmp .lt retentionMonthsKept 84],
  .all [holds recordNeeded, fails deletionSuspended]]

/-- The client asked for the records and the firm did not provide them (Art 16(7) eleventh
sentence). -/
def clientAccessBreach : Cond := .all [
  holds recordRequestedByClient, fails recordsProvidedOnRequest]

/-- The recording duty (Art 16(7) first to third sentences). -/
def recording : Rule where
  id := "eu.mifid2.art16.7.recording"
  title := "Record telephone conversations and electronic communications on firm equipment"
  cites := [Celex32014L0065.art16_7.id]
  status := .draft
  applies := holds isInvestmentFirm
  violated := recordingBreach

/-- The notification duty (Art 16(7) fourth and fifth sentences). -/
def notification : Rule where
  id := "eu.mifid2.art16.7.notification"
  title := "Notify new and existing clients that telephone communications will be recorded"
  cites := [Celex32014L0065.art16_7.id]
  status := .draft
  applies := holds isInvestmentFirm
  violated := notificationBreach

/-- The ban on telephone services relating to client orders to a client not notified in advance (Art 16(7) sixth sentence). -/
def telephoneService : Rule where
  id := "eu.mifid2.art16.7.telephone-service"
  title := "No telephone services relating to client orders to a client not notified in advance"
  cites := [Celex32014L0065.art16_7.id]
  status := .draft
  applies := holds isInvestmentFirm
  violated := telephoneServiceBreach

/-- Orders through other channels must be made in a durable medium (Art 16(7) seventh to ninth sentences). -/
def durableMedium : Rule where
  id := "eu.mifid2.art16.7.durable-medium"
  title := "An order through another channel must be made in a durable medium"
  cites := [Celex32014L0065.art16_7.id]
  status := .draft
  applies := holds isInvestmentFirm
  violated := durableMediumBreach

/-- The private-equipment duty (Art 16(7) tenth sentence). -/
def privateEquipment : Rule where
  id := "eu.mifid2.art16.7.private-equipment"
  title := "Take all reasonable steps to prevent relevant conversations on privately-owned equipment"
  cites := [Celex32014L0065.art16_7.id]
  status := .draft
  applies := holds isInvestmentFirm
  violated := privateEquipmentBreach

/-- Retention for five years, up to seven on the authority's request, and a hold while the record is needed (Art 16(7) eleventh sentence). -/
def retention : Rule where
  id := "eu.mifid2.art16.7.retention"
  title := "Keep records five years, up to seven on the authority's request, and hold while needed"
  cites := [Celex32014L0065.art16_7.id]
  status := .draft
  applies := holds isInvestmentFirm
  violated := retentionBreach

/-- The records are provided to the client involved on request (Art 16(7) eleventh sentence). -/
def clientAccess : Rule where
  id := "eu.mifid2.art16.7.client-access"
  title := "Provide the records to the client involved on request"
  cites := [Celex32014L0065.art16_7.id]
  status := .draft
  applies := holds isInvestmentFirm
  violated := clientAccessBreach

/-- The seven rules of the pack, in id order. -/
def rules : List Rule := [
  recording, notification, telephoneService, durableMedium, privateEquipment, retention,
  clientAccess]

/-- The pack: seven draft rules on the facts above, with the citations pinned at the top. -/
def pack : Pack where
  id := "eu-mifid2-art16-7"
  facts := facts
  requireApproved := false
  rules := rules

/-! ## Observations -/

/-- "At least" makes the two named categories a minimum; nothing else is in `inScope`. -/
@[observation] def obsAtLeast : Observation where
  id := "eu.mifid2.art16.7.at-least"
  kind := .scope
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "relating to, at least, transactions concluded when dealing on own account"
  interpretation := "\"At least\" makes the two categories a minimum, not a closed list. The model covers only the two categories it names (own-account transactions, client order services); a conversation relating to another service is not in `inScope` and does not fire the recording rule."
  effect := "`inScope` is the disjunction of the two named categories only."
  affects := [``inScope]

/-- The second sentence brings an intended-to-result conversation into scope even when it results in nothing. -/
@[observation] def obsIntended : Observation where
  id := "eu.mifid2.art16.7.intended-to-result"
  kind := .scope
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "even if those conversations or communications do not result in the conclusion of such transactions"
  interpretation := "The second sentence brings a conversation that is intended to result in a transaction or client order service into scope whether or not anything results. `intendedToResult` is the fact for that intention."
  effect := "`inScope` accepts `intendedToResult` as an alternative to `relatesToCoveredService`."
  affects := [``inScope, ``intendedToResult]

/-- "Relevant" is read as the communications the first two sentences describe. -/
@[observation] def obsRelevant : Observation where
  id := "eu.mifid2.art16.7.relevant-conversations"
  kind := .ambiguity
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "take all reasonable steps to record relevant telephone conversations and electronic communications"
  interpretation := "\"Relevant\" is not defined. Read with \"for those purposes\" in the same sentence, it is the communications the first two sentences describe: `inScope`. The model does not treat every conversation of an employee as relevant."
  alternatives := [
    { reading := "Every telephone conversation or electronic communication an employee has on firm equipment is relevant."
      rejectedBecause := "\"For those purposes\" ties relevance to the recording duty the preceding sentences describe; a private or unrelated call is not a conversation about own-account transactions or client orders." }]
  effect := "The recording rule's breach condition starts from `inScope`, not from equipment alone."
  affects := [``recordingBreach, ``inScope]

/-- "All reasonable steps" is a judgement, carried as a fact; taking them is a defence. -/
@[observation] def obsReasonableSteps : Observation where
  id := "eu.mifid2.art16.7.reasonable-steps"
  kind := .discretion
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "shall take all reasonable steps to record"
  interpretation := "What steps are reasonable is a judgement for the firm and, in review, a court or the authority. The model makes it a fact, `allReasonableStepsToRecord`, and fires the recording rule only when the firm did not take them: a firm that took all reasonable steps is not in breach because a recording failed."
  effect := "`recordingBreach` requires `fails allReasonableStepsToRecord` (`recording_reasonable_steps`)."
  affects := [``allReasonableStepsToRecord, ``recordingBreach]

/-- Equipment provided by the firm, or whose use it accepted or permitted. -/
@[observation] def obsEquipment : Observation where
  id := "eu.mifid2.art16.7.equipment"
  kind := .scope
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "equipment provided by the investment firm to an employee or contractor or the use of which by an employee or contractor has been accepted or permitted by the investment firm"
  interpretation := "The recording duty covers conversations made with, sent from or received by equipment the firm provided, or whose use by an employee or contractor it accepted or permitted. A personal device neither provided nor permitted is outside this sentence; it is the subject of the private-equipment duty."
  effect := "Fact `firmEquipment`; `recordingBreach` requires it."
  affects := [``firmEquipment, ``recordingBreach]

/-- "Investment firm" is defined in Art 4(1)(1) and carried as a fact. -/
@[observation] def obsInvestmentFirm : Observation where
  id := "eu.mifid2.art16.7.investment-firm"
  kind := .definitionDependency
  provision := Celex32014L0065.art4_1_1
  sha256 := "199696ea8bb06bbfdb45f746f84fbac812728660b5497e61f5d0a1f285d3b9bd"
  quote := "whose regular occupation or business is the provision of one or more investment services to third parties"
  interpretation := "\"Investment firm\" is defined in Art 4(1)(1). The definition, including the option for Member States to extend it to undertakings that are not legal persons and the conditions for natural persons, is a fact `isInvestmentFirm`; every rule in this module applies only to an investment firm."
  effect := "Fact `isInvestmentFirm`; every rule's `applies` is `holds isInvestmentFirm`."
  affects := [``isInvestmentFirm]

/-- "Investment services and activities" is defined in Art 4(1)(2) by reference to Annex I; not recodified. -/
@[observation] def obsInvestmentServices : Observation where
  id := "eu.mifid2.art16.7.investment-services"
  kind := .definitionDependency
  provision := Celex32014L0065.art4_1_2
  sha256 := "d9f2136d3010eefb46993080ce102f836fd0d325dc3d0aa2cc52b98a2369456f"
  quote := "any of the services and activities listed in Section A of Annex I relating to any of the instruments listed in Section C of Annex I"
  interpretation := "\"Investment services and activities\" is defined in Art 4(1)(2) by reference to Sections A and C of Annex I. The lists are not recodified; whether the firm provides such a service by telephone, and whether it relates to client orders, are facts."
  effect := "Facts `telephoneServiceProvided`, `serviceRelatesToClientOrders`."
  affects := [``telephoneServiceProvided, ``serviceRelatesToClientOrders]

/-- "Durable medium" is defined in Art 4(1)(62) and carried as a fact. -/
@[observation] def obsDurableMedium : Observation where
  id := "eu.mifid2.art16.7.durable-medium"
  kind := .definitionDependency
  provision := Celex32014L0065.art4_1_62
  sha256 := "92277479942b7ea8ce80f03b12e826b1bd46acd9ec30c0972e141a6bd0975961"
  quote := "means any instrument which:"
  interpretation := "\"Durable medium\" is defined in Art 4(1)(62). Its conditions are an input fact `inDurableMedium`. The examples in Art 16(7) (mails, faxes, emails, documentation of client orders made at meetings) and written minutes or notes of a face-to-face conversation are treated as instances of a durable medium, not as a recording."
  effect := "Fact `inDurableMedium`; `durableMediumBreach`."
  affects := [``inDurableMedium, ``durableMediumBreach]

/-- One notification before services are provided can cover new and existing clients. -/
@[observation] def obsNotification : Observation where
  id := "eu.mifid2.art16.7.notification-once"
  kind := .ambiguity
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "Such a notification may be made once, before the provision of investment services to new and existing clients."
  interpretation := "One notification before services are provided can cover new and existing clients; `clientsNotified` is true when that notification has been given. What form the notification takes is not stated and is left to the fact."
  alternatives := [
    { reading := "Every client must be notified separately each time a service is provided."
      rejectedBecause := "The paragraph says the notification may be made once, before the provision of investment services to new and existing clients." }]
  effect := "Fact `clientsNotified`; `notificationBreach` is `fails clientsNotified`."
  affects := [``clientsNotified, ``notificationBreach]

/-- The ban reaches telephone services relating to client orders only. -/
@[observation] def obsTelephoneService : Observation where
  id := "eu.mifid2.art16.7.telephone-service-scope"
  kind := .scope
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "where such investment services and activities relate to the reception, transmission and execution of client orders"
  interpretation := "The ban on serving an unnotified client by telephone applies only where the investment services and activities relate to the reception, transmission and execution of client orders. Telephone services outside that description may be provided to a client not notified in advance."
  effect := "`telephoneServiceBreach` requires `serviceRelatesToClientOrders`."
  affects := [``telephoneServiceBreach, ``serviceRelatesToClientOrders]

/-- Orders through other channels need a durable medium; face-to-face minutes or notes count. -/
@[observation] def obsOtherChannels : Observation where
  id := "eu.mifid2.art16.7.other-channels"
  kind := .scope
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "Orders may be placed by clients through other channels, however such communications must be made in a durable medium"
  interpretation := "Orders through channels other than the telephone are allowed, but the communication must be made in a durable medium. Written minutes or notes of a face-to-face conversation are a durable medium; so recorded, such orders are treated as equivalent to orders received by telephone. The model checks the durable-medium condition only."
  effect := "`durableMediumBreach` = order through another channel and not in a durable medium."
  affects := [``durableMediumBreach, ``orderThroughOtherChannel, ``inDurableMedium]

/-- The private-equipment duty is to take all reasonable steps to prevent, not an absolute ban. -/
@[observation] def obsPrivateEquipment : Observation where
  id := "eu.mifid2.art16.7.private-equipment"
  kind := .scope
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "shall take all reasonable steps to prevent an employee or contractor from making, sending or receiving relevant telephone conversations and electronic communications on privately-owned equipment which the investment firm is unable to record or copy"
  interpretation := "The duty is to take all reasonable steps to prevent the use of privately-owned equipment the firm cannot record or copy; it is not an absolute ban. Facts: `privateEquipmentUsed`, `ableToRecordOrCopy`, `allReasonableStepsToPrevent`."
  effect := "`privateEquipmentBreach` requires private equipment, inability to record or copy, and no reasonable steps to prevent."
  affects := [``privateEquipmentBreach, ``privateEquipmentUsed, ``ableToRecordOrCopy, ``allReasonableStepsToPrevent]

/-- Five years is the minimum; 84 months is the longest period the authority may require. -/
@[observation] def obsRetention : Observation where
  id := "eu.mifid2.art16.7.retention-period"
  kind := .temporal
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "shall be kept for a period of five years and, where requested by the competent authority, for a period of up to seven years"
  interpretation := "Five years (60 months) is the minimum period records are kept. Where the competent authority requests, the period may be extended up to seven years (84 months); the model reads 84 as the longest period the authority may require and fires when fewer than 84 months are kept after such a request. When the period begins is not modelled."
  effect := "`retentionBreach` compares `retentionMonthsKept` with 60, and with 84 under `authorityRequestedExtension`."
  affects := [``retentionBreach, ``retentionMonthsKept, ``authorityRequestedExtension]

/-- Whether to request a longer period is the competent authority's decision. -/
@[observation] def obsAuthority : Observation where
  id := "eu.mifid2.art16.7.authority-request"
  kind := .discretion
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "where requested by the competent authority"
  interpretation := "Whether, and for how long, the competent authority requests a longer period is its decision. The model takes it as the fact `authorityRequestedExtension`."
  effect := "Fact `authorityRequestedExtension`; used by `retentionBreach`."
  affects := [``authorityRequestedExtension]

/-- Art 16(7) states no hold of its own; the hold facts stand for an obligation from another rule. -/
@[observation] def obsHold : Observation where
  id := "eu.mifid2.art16.7.hold"
  kind := .scope
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "The records kept in accordance with this paragraph shall be provided to the client involved upon request"
  interpretation := "Art 16(7) states no hold of its own. The facts `recordNeeded` and `deletionSuspended` stand for a retention obligation from another rule (a regulator's or a court's): a record that is needed must not be deleted. The model fires when a record is needed and deletion is not suspended."
  effect := "`retentionBreach` includes `recordNeeded` and not `deletionSuspended`."
  affects := [``recordNeeded, ``deletionSuspended, ``retentionBreach]

/-- The client involved gets the records on request. -/
@[observation] def obsClientAccess : Observation where
  id := "eu.mifid2.art16.7.client-access"
  kind := .scope
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "shall be provided to the client involved upon request"
  interpretation := "The records are provided to the client involved when that client asks. Facts `recordRequestedByClient`, `recordsProvidedOnRequest`."
  effect := "`clientAccessBreach`."
  affects := [``clientAccessBreach, ``recordRequestedByClient, ``recordsProvidedOnRequest]

/-- Delegated Regulation (EU) 2017/565 Art 76 and national transpositions are not formalised. -/
@[observation] def obsDelegatedRegulation : Observation where
  id := "eu.mifid2.art16.7.dr-2017-565-art76"
  kind := .crossReference
  provision := Celex32014L0065.art16_7
  sha256 := "45a9b04a79956e5bebd855c8b51506a849d16b0bd5a0f6cf4f6ac6ae004291bc"
  quote := "Records shall include the recording of telephone conversations or electronic communications"
  interpretation := "Delegated Regulation (EU) 2017/565 Art 76 and the national transpositions that give effect to Art 16(7) add detail (the record-keeping arrangements, notification in a durable medium). They are not formalised; the facts of this module stand for what those rules and the authority decide."
  effect := "No condition; the module reads the paragraph's own words only."
  affects := []

/-- Every observation above, in id order. -/
def observations : List Observation := [
  obsAtLeast, obsIntended, obsRelevant, obsReasonableSteps, obsEquipment, obsInvestmentFirm,
  obsInvestmentServices, obsDurableMedium, obsNotification, obsTelephoneService, obsOtherChannels,
  obsPrivateEquipment, obsRetention, obsAuthority, obsHold, obsClientAccess, obsDelegatedRegulation]

/-! ## Provenance theorems -/

theorem citations_pinned : allPinned citations = true := by decide

theorem rules_cite_only_pinned :
    citesOnly citations (rules.flatMap fun r => r.cites ++ r.exceptions.flatMap (·.cites)) = true := by
  decide

theorem observations_ok :
    observations.all Observation.ok = true ∧
      citesOnly citations (observations.map (·.provision.id)) = true := by
  decide +kernel

/-! ## Semantic theorems -/

/-- With nothing known, the model escalates. -/
theorem nothing_known_escalates : pack.verdict Env.empty = .escalate := by decide

/-- **Fail closed, monotone.** Learning more facts never turns `compliant` into anything else. -/
theorem compliant_stable {ρ ρ' : Env} (h : ρ'.Refines ρ) (hc : pack.verdict ρ = .compliant) :
    pack.verdict ρ' = .compliant :=
  compliant_refine h hc

theorem eval_holds_no {ρ : Env} {f : Nat} : eval ρ (holds f) = .no ↔ ρ.bool f = some false := by
  simp only [holds, eval]
  cases h : ρ.bool f with
  | none => simp [atom]
  | some b => cases b <;> simp [atom, Tri.ofBool]

/-- If a conjunct of a conjunction list is `no`, so is the list. -/
theorem evalAll_no_of_mem {ρ : Env} {c : Cond} {cs : List Cond}
    (hc : c ∈ cs) (h : eval ρ c = .no) : evalAll ρ cs = .no := by
  induction cs with
  | nil => cases hc
  | cons d ds ih =>
    cases hc with
    | head =>
      show Tri.and (eval ρ c) (evalAll ρ ds) = .no
      rw [h]
      rfl
    | tail _ hmem =>
      have hds : evalAll ρ ds = .no := ih hmem
      show Tri.and (eval ρ d) (evalAll ρ ds) = .no
      rw [hds, Tri.and_eq_no]
      exact Or.inr rfl

/-- `a.and .yes = a`. -/
theorem and_yes (a : Tri) : a.and .yes = a := by cases a <;> rfl

/-- A rule with no exceptions fires `no` exactly when its `applies` or its `violated` is `no`. -/
theorem fires_no_iff (ρ : Env) (r : Rule) (h : r.exceptions = []) :
    r.fires ρ = .no ↔ eval ρ r.applies = .no ∨ eval ρ r.violated = .no := by
  unfold Rule.fires
  rw [h]
  simp only [anyExc, Tri.not]
  rw [and_yes]
  exact Tri.and_eq_no

/-- **A firm that took all reasonable steps does not fire the recording rule**, whatever it
recorded. -/
theorem recording_reasonable_steps (ρ : Env)
    (h : ρ.bool allReasonableStepsToRecord = some true) : recording.fires ρ = .no := by
  have hc : eval ρ (fails allReasonableStepsToRecord) = .no := by
    simp only [fails, eval, atom, h, Tri.ofBool]
    rfl
  have hv : eval ρ recordingBreach = .no := by
    unfold recordingBreach
    have h1 :
        (eval ρ (fails recorded)).and (eval ρ (fails allReasonableStepsToRecord)) = .no := by
      rw [hc]
      exact Tri.and_eq_no.2 (Or.inr rfl)
    have h2 : (eval ρ (holds firmEquipment)).and
        ((eval ρ (fails recorded)).and (eval ρ (fails allReasonableStepsToRecord))) = .no := by
      rw [h1]
      exact Tri.and_eq_no.2 (Or.inr rfl)
    have h3 : (eval ρ inScope).and ((eval ρ (holds firmEquipment)).and
        ((eval ρ (fails recorded)).and
          (eval ρ (fails allReasonableStepsToRecord)))) = .no := by
      rw [h2]
      exact Tri.and_eq_no.2 (Or.inr rfl)
    change evalAll ρ [inScope, holds firmEquipment, fails recorded,
      fails allReasonableStepsToRecord] = .no
    simp only [evalAll, and_yes]
    exact h3
  have hx : anyExc ρ recording.exceptions = .no := by
    change anyExc ρ [] = .no
    rfl
  unfold Rule.fires
  rw [hx]
  show Tri.and (Tri.and (eval ρ recording.applies) (eval ρ recording.violated)) Tri.yes = .no
  rw [and_yes, Tri.and_eq_no]
  exact Or.inr hv

/-- The known facts a `compliant` verdict can rest on: the actor is not an investment firm, or
every rule's breach condition is known to be false. -/
def knownBasis (ρ : Env) : Prop :=
  ρ.bool isInvestmentFirm = some false ∨
    (eval ρ recordingBreach = .no ∧ eval ρ notificationBreach = .no ∧
      eval ρ telephoneServiceBreach = .no ∧ eval ρ durableMediumBreach = .no ∧
      eval ρ privateEquipmentBreach = .no ∧ eval ρ retentionBreach = .no ∧
      eval ρ clientAccessBreach = .no)

/-- **Fail closed.** `compliant` only rests on known facts the text makes decisive: the actor is
not an investment firm, or every breach condition is known not to hold. -/
theorem compliant_has_known_basis (ρ : Env) (h : pack.verdict ρ = .compliant) :
    knownBasis ρ := by
  by_cases hfirm : ρ.bool isInvestmentFirm = some false
  · exact Or.inl hfirm
  · refine Or.inr ⟨?_, ?_, ?_, ?_, ?_, ?_, ?_⟩
    · rcases (fires_no_iff ρ recording rfl).1
        (compliant_all_rules_no pack ρ h recording (by simp [pack, rules])) with ha | hv
      · exact absurd (eval_holds_no.1 ha) hfirm
      · exact hv
    · rcases (fires_no_iff ρ notification rfl).1
        (compliant_all_rules_no pack ρ h notification (by simp [pack, rules])) with ha | hv
      · exact absurd (eval_holds_no.1 ha) hfirm
      · exact hv
    · rcases (fires_no_iff ρ telephoneService rfl).1
        (compliant_all_rules_no pack ρ h telephoneService (by simp [pack, rules])) with ha | hv
      · exact absurd (eval_holds_no.1 ha) hfirm
      · exact hv
    · rcases (fires_no_iff ρ durableMedium rfl).1
        (compliant_all_rules_no pack ρ h durableMedium (by simp [pack, rules])) with ha | hv
      · exact absurd (eval_holds_no.1 ha) hfirm
      · exact hv
    · rcases (fires_no_iff ρ privateEquipment rfl).1
        (compliant_all_rules_no pack ρ h privateEquipment (by simp [pack, rules])) with ha | hv
      · exact absurd (eval_holds_no.1 ha) hfirm
      · exact hv
    · rcases (fires_no_iff ρ retention rfl).1
        (compliant_all_rules_no pack ρ h retention (by simp [pack, rules])) with ha | hv
      · exact absurd (eval_holds_no.1 ha) hfirm
      · exact hv
    · rcases (fires_no_iff ρ clientAccess rfl).1
        (compliant_all_rules_no pack ρ h clientAccess (by simp [pack, rules])) with ha | hv
      · exact absurd (eval_holds_no.1 ha) hfirm
      · exact hv

/-- **The retention thresholds.** 60 months is enough and 59 is not; with the authority's request
84 is enough and 83 is not. -/
theorem retention_thresholds :
    retention.fires (Env.ofLists [(0, true), (18, false), (19, false)] [] [(21, 59)]) = .yes ∧
    retention.fires (Env.ofLists [(0, true), (18, false), (19, false)] [] [(21, 60)]) = .no ∧
    retention.fires (Env.ofLists [(0, true), (18, true), (19, false)] [] [(21, 83)]) = .yes ∧
    retention.fires (Env.ofLists [(0, true), (18, true), (19, false)] [] [(21, 84)]) = .no := by
  decide

/-! ## Worked examples -/

/-- A firm whose facts are all known and compliant: the call is recorded, clients are notified,
orders through other channels are in a durable medium, records are kept 60 months. -/
def compliantEnv : Env :=
  Env.ofLists
    [(0, true), (1, true), (2, true), (3, false), (4, true), (5, true), (6, false), (7, true),
     (8, false), (9, false), (10, true), (11, true), (12, true), (13, false), (14, false),
     (15, false), (16, false), (17, false), (18, false), (19, false), (20, false)]
    [] [(21, 60)]

theorem compliantEnv_compliant : pack.verdict compliantEnv = .compliant := by decide

/-- A firm that did not record an in-scope conversation on its equipment and took no reasonable
steps: `violation`. -/
def violationEnv : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (4, true), (5, false), (6, false)]
    [] [(21, 60)]

theorem violationEnv_violation : pack.verdict violationEnv = .violation := by decide

/-- Partial facts: an in-scope conversation on firm equipment, recording unknown → `escalate`. -/
def partialEnv : Env :=
  Env.ofLists [(0, true), (1, true), (2, true), (4, true)] [] []

theorem partialEnv_escalate : pack.verdict partialEnv = .escalate := by decide

end Lexcore.EU.MiFID2.Art16_7
