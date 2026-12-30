import Lean.Data.Json
import Lexcore.Core

/-!
# Evaluating a pack on a JSON facts file

`envOfJson` builds the `Env` a pack's verdict is computed on from a JSON object keyed by fact
name (the names of `pack.facts`). A fact left out of the object stays unknown. A key that is not
a fact of the pack is an error, as is a value of the wrong JSON type or an enum value outside its
cardinality.

`report` renders the pack's decision — verdict, per-rule findings, blocking rules — as JSON.

`lexcore eval <module> --facts f.json` writes a one-line runner that imports the module, calls
`envOfJson` with that module's `pack`, and runs it through `lake env lean --run`.
-/

namespace Lexcore.Eval

open Lean

/-- Build an `Env` from `pack.facts` and a JSON object keyed by fact name. Missing facts stay
unknown; unknown keys, wrong JSON types and out-of-range enum values are errors. -/
def envOfJson (p : Pack) (j : Json) : Except String Env := do
  let obj ← j.getObj?
  let names := p.facts.map (·.name)
  for (k, _) in obj.toList do
    unless names.contains k do
      throw s!"unknown fact: {k}"
  let mut bs : List (Nat × Bool) := []
  let mut es : List (Nat × Nat) := []
  let mut is : List (Nat × Int) := []
  for (d, i) in p.facts.zipIdx do
    match obj.get? d.name with
    | none => pure ()
    | some v =>
      match d.ty with
      | .bool =>
        let b ← v.getBool?
        bs := (i, b) :: bs
      | .enum card =>
        let n ← v.getNat?
        unless n < card do
          throw s!"{d.name}: enum value {n} is outside 0..{card - 1}"
        es := (i, n) :: es
      | .int =>
        let n ← v.getInt?
        is := (i, n) :: is
  return Env.ofLists bs es is

/-- The pack's decision on `ρ` as JSON: `verdict`, `findings` (rule id and kind), `unapproved`. -/
def report (p : Pack) (ρ : Env) : Json :=
  let d := p.decision ρ
  Json.mkObj [
    ("verdict", Json.str d.verdict.tag),
    ("findings", Json.arr (d.findings.toArray.map fun (r, k) =>
      Json.mkObj [("rule", Json.str r), ("kind", Json.str k.tag)])),
    ("unapproved", Json.arr (d.unapproved.toArray.map Json.str))]

end Lexcore.Eval
