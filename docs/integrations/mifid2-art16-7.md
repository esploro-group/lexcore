# MiFID II Article 16(7): facts-file evaluator

`Lexcore/EU/MiFID2/Art16_7.lean` formalises the recording, notification, telephone-service,
durable-medium, client-access and retention duties in Article 16(7) of Directive 2014/65/EU. The
pack can be run against a JSON facts file without constructing a Lean `Env` by hand.

This is a reading of the pinned Article 16(7) text, with every interpretive choice recorded as an
observation in the module. It is not legal advice and has not had legal review. National
transposition and Commission Delegated Regulation (EU) 2017/565, Article 76, are not encoded; the
module reads only the pinned provision.

## Run it

From the repository root, after `lake build`:

```bash
uv run lexcore eval Lexcore.EU.MiFID2.Art16_7 --facts docs/integrations/mifid2-art16-7.example.json
```

`lexcore eval` prints the JSON report; add `--text` for the rule-by-rule form below. The
per-module script is a thin wrapper over the same evaluator:
`lake env lean --run scripts/EvalMiFID2Art16_7.lean [--json|--text] <facts.json>`. The general
command is described in [facts-eval.md](facts-eval.md).

The text form:

```text
pack: eu-mifid2-art16-7
verdict: compliant
rule eu.mifid2.art16_7.recording: no
rule eu.mifid2.art16_7.notification: no
rule eu.mifid2.art16_7.telephone_service: no
rule eu.mifid2.art16_7.private_equipment: no
rule eu.mifid2.art16_7.durable_medium: no
rule eu.mifid2.art16_7.record_access: no
rule eu.mifid2.art16_7.retention: no
```

Exit codes:

| code | meaning |
|---|---|
| `0` | `compliant`, or `not_applicable` because the pack's scope is false |
| `1` | `violation`: a rule fires on the known facts |
| `2` | usage error, unreadable file, invalid JSON, an unknown fact key, or a wrong value type |
| `3` | `escalate`: at least one rule needs a fact that is unknown |

A missing fact, or a fact whose value is `null`, is unknown. The evaluator prints every unknown
fact after the verdict. A known violation still gives `violation` even if another fact is unknown.
Unknown keys are rejected rather than silently ignored. The run needs the Lean toolchain but
makes no network calls.

The JSON output has the shape:

```json
{
  "pack": "eu-mifid2-art16-7",
  "verdict": "compliant",
  "rules": [{"id": "eu.mifid2.art16_7.recording", "fires": "no"}],
  "unknown_facts": []
}
```

`rules` contains all seven rules and their `Tri` values (`yes`, `no`, `unknown`). `unknown_facts`
contains schema names that were absent or `null`. Missing facts are not filled with defaults.

## Facts file

The file is one JSON object mapping fact names to booleans or integers:

```json
{
  "firm.investment_firm": true,
  "communication.telephone": true,
  "communication.electronic": false,
  "business.own_account_transaction": false,
  "business.client_order_service": true,
  "business.intended_covered_business": false,
  "equipment.firm_provided_or_permitted": true,
  "recording.communication_recorded": true,
  "recording.all_reasonable_steps": true,
  "client.is_client": true,
  "client.notified": true,
  "private_equipment.unrecordable_use": false,
  "private_equipment.all_reasonable_steps_to_prevent": true,
  "order.other_channel": false,
  "order.durable_medium": false,
  "records.client_requested": false,
  "records.provided": true,
  "retention.base_years": 5,
  "retention.extension_years": 7,
  "retention.hold_suspends_deletion": true
}
```

The complete example is
[`mifid2-art16-7.example.json`](mifid2-art16-7.example.json). The same fact sets are the Lean
worked examples `exCompliant`, `exViolation` and `exEscalate` in the module: changing
`retention.base_years` to `3` gives `violation` and exit `1`; removing it gives `escalate` and
exit `3`.

| fact | type | meaning |
|---|---|---|
| `firm.investment_firm` | bool | the party is an investment firm |
| `communication.telephone` | bool | the communication is a telephone conversation |
| `communication.electronic` | bool | the communication is an electronic communication |
| `business.own_account_transaction` | bool | it relates to a transaction concluded when dealing on own account |
| `business.client_order_service` | bool | it relates to client order services for reception, transmission and execution of client orders |
| `business.intended_covered_business` | bool | it was intended to result in own-account business or a client order service |
| `equipment.firm_provided_or_permitted` | bool | it used equipment the firm provided, or whose use by an employee or contractor it accepted or permitted |
| `recording.communication_recorded` | bool | the firm's records include the recording |
| `recording.all_reasonable_steps` | bool | the firm took all reasonable steps to record |
| `client.is_client` | bool | it is with a new or existing client |
| `client.notified` | bool | the client was notified in advance that relevant telephone communications will be recorded |
| `private_equipment.unrecordable_use` | bool | an employee or contractor used privately-owned equipment the firm cannot record or copy |
| `private_equipment.all_reasonable_steps_to_prevent` | bool | the firm took all reasonable steps to prevent that use |
| `order.other_channel` | bool | the client order was placed through a channel other than telephone |
| `order.durable_medium` | bool | that order communication is in a durable medium |
| `records.client_requested` | bool | the client involved requested the records |
| `records.provided` | bool | the firm provided the records on request |
| `retention.base_years` | int | the base period for which records are kept, in years |
| `retention.extension_years` | int | the longest period to which the firm can extend on the competent authority's request, in years |
| `retention.hold_suspends_deletion` | bool | deletion is suspended while the record is needed |

`retention.hold_suspends_deletion` is required by the issue behind this model. Article 16(7)
states the five-year and seven-year periods but does not itself use the word hold; the module's
`obsHold` records that the fact is an operational preservation input, not a separate statutory
retention period.

The module and its observations are the authority for the conditions and citations. This page
only describes how to call the evaluator and what its output means.
