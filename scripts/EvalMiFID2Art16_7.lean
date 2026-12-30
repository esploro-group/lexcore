import Lean.Data.Json
import Lexcore.EU.MiFID2.Art16_7

/-! Evaluate a flat JSON facts file against `Lexcore.EU.MiFID2.Art16_7.pack`.

Run from the repository root:

    lake env lean --run scripts/EvalMiFID2Art16_7.lean facts.json
    lake env lean --run scripts/EvalMiFID2Art16_7.lean --json facts.json

Missing or null facts are left unknown, so the pack escalates unless another binding rule
already fires. Unknown keys and wrong value types are input errors.
-/

open Lexcore
open Lexcore.EU.MiFID2.Art16_7

/-- Human-readable name of a three-valued evaluation result. -/
def triTag : Tri → String
  | .yes => "yes"
  | .no => "no"
  | .unknown => "unknown"

/-- Process exit code for a verdict. -/
def verdictCode : Verdict → UInt32
  | .compliant => 0
  | .notApplicable => 0
  | .violation => 1
  | .escalate => 3

/-- Parse the command line. -/
def parseArgs : List String → Except String (Bool × String)
  | ["--json", path] => .ok (true, path)
  | [path] => .ok (false, path)
  | _ => .error "usage: lake env lean --run scripts/EvalMiFID2Art16_7.lean [--json] <facts.json>"

/-- Parse a flat JSON object of facts. An absent or null fact stays unknown. -/
def parseFacts (j : Lean.Json) (fs : List FactDecl) : Except String (Env × List String) := do
  let kvs ← j.getObj?
  let unknown := kvs.foldl (init := []) fun acc k _ =>
    if fs.any (fun f => f.name == k) then acc else k :: acc
  if !unknown.isEmpty then
    throw s!"unknown fact key(s): {unknown}"
  let mut bools : List (Nat × Bool) := []
  let mut ints : List (Nat × Int) := []
  let mut missing : List String := []
  let mut index := 0
  for f in fs do
    match kvs.get? f.name with
    | none => missing := f.name :: missing
    | some v =>
      if v.isNull then
        missing := f.name :: missing
      else
        match f.ty with
        | .bool =>
          match v.getBool? with
          | .ok b => bools := (index, b) :: bools
          | .error msg => throw s!"{f.name}: {msg}"
        | .int =>
          match v.getInt? with
          | .ok n => ints := (index, n) :: ints
          | .error msg => throw s!"{f.name}: {msg}"
        | .enum _ => throw s!"{f.name}: enum facts are not supported by this evaluator"
    index := index + 1
  return (Env.ofLists bools.reverse [] ints.reverse, missing.reverse)

/-- Read, parse and evaluate one facts file. -/
def evaluate (jsonOut : Bool) (path : String) : IO UInt32 := do
  let textResult : Except String String ← try
      pure (.ok (← IO.FS.readFile path))
    catch e =>
      pure (.error e.toString)
  let text ← match textResult with
    | .ok text => pure text
    | .error msg =>
      IO.eprintln s!"cannot read {path}: {msg}"
      return 2
  let text := if text.startsWith "\uFEFF" then (text.drop 1).toString else text
  let json ← match Lean.Json.parse text with
    | .ok json => pure json
    | .error msg =>
      IO.eprintln s!"cannot parse {path}: {msg}"
      return 2
  let (env, missing) ← match parseFacts json pack.facts with
    | .ok result => pure result
    | .error msg =>
      IO.eprintln s!"invalid facts in {path}: {msg}"
      return 2
  let verdict := pack.verdict env
  if jsonOut then
    let rulesJson := pack.rules.map fun r =>
      Lean.Json.mkObj [
        ("id", Lean.Json.str r.id),
        ("fires", Lean.Json.str (triTag (r.fires env)))
      ]
    let out := Lean.Json.mkObj [
      ("pack", Lean.Json.str pack.id),
      ("verdict", Lean.Json.str verdict.tag),
      ("rules", Lean.Json.arr rulesJson.toArray),
      ("unknown_facts", Lean.Json.arr (missing.toArray.map Lean.Json.str))
    ]
    IO.println (Lean.Json.pretty out)
  else
    IO.println s!"pack: {pack.id}"
    IO.println s!"verdict: {verdict.tag}"
    for r in pack.rules do
      IO.println s!"rule {r.id}: {triTag (r.fires env)}"
    if !missing.isEmpty then
      IO.println "unknown facts (absent or null):"
      for name in missing do
        IO.println s!"  {name}"
  pure (verdictCode verdict)

/-- Command entry point. -/
def main (args : List String) : IO UInt32 := do
  match parseArgs args with
  | .ok (jsonOut, path) => evaluate jsonOut path
  | .error msg =>
    IO.eprintln msg
    pure 2
