import Lean.Data.Json
import Lexcore.Core

/-!
# Evaluating a pack on a JSON facts file

`Lexcore.Eval` is the evaluator every formalisation shares. `lexcore eval <module> --facts f.json`
writes a one-line runner that imports the module, calls `run <module>.pack`, and runs it with
`lake env lean --run`. `scripts/EvalMiFID2Art16_7.lean` is a thin wrapper around `run` too, so
there is one code path.

## Contract

* **Facts file.** One flat JSON object keyed by fact name (the names of `pack.facts`). Unknown keys
  are an input error. A fact absent from the object, or `null`, stays unknown and is listed in
  `unknown_facts`. A UTF-8 byte-order mark is accepted.
* **Output.** One JSON report on stdout:

      {"pack": "…", "verdict": "compliant|violation|escalate|not_applicable",
       "rules": [{"id": "…", "fires": "yes|no|unknown"}], "unknown_facts": ["…"]}

  `--text` prints the rule-by-rule form instead.
* **Exit codes.** `0` compliant or not applicable, `1` violation, `2` input error or usage,
  `3` escalate.
-/

namespace Lexcore.Eval

open Lean

/-- Process exit code for a verdict: `0` compliant or not applicable, `1` violation, `3` escalate. -/
def verdictCode : Verdict → UInt32
  | .compliant => 0
  | .notApplicable => 0
  | .violation => 1
  | .escalate => 3

/-- A three-valued evaluation result as text: `yes`, `no` or `unknown`. -/
def triTag : Tri → String
  | .yes => "yes"
  | .no => "no"
  | .unknown => "unknown"

/-- Parse a flat JSON object of facts for `pack`: unknown keys are rejected, and a fact that is
absent or `null` stays unknown and is returned in `pack.facts` order. -/
def parseFacts (p : Pack) (j : Json) : Except String (Env × List String) := do
  let kvs ← j.getObj?
  let unknown := kvs.foldl (init := []) fun acc k _ =>
    if p.facts.any (fun f => f.name == k) then acc else k :: acc
  if !unknown.isEmpty then
    throw s!"unknown fact key(s): {unknown}"
  let mut bools : List (Nat × Bool) := []
  let mut enums : List (Nat × Nat) := []
  let mut ints : List (Nat × Int) := []
  let mut missing : List String := []
  let mut index := 0
  for f in p.facts do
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
        | .enum card =>
          match v.getNat? with
          | .ok n =>
            if n < card then enums := (index, n) :: enums
            else throw s!"{f.name}: enum value {n} is outside 0..{card - 1}"
          | .error msg => throw s!"{f.name}: {msg}"
    index := index + 1
  return (Env.ofLists bools.reverse enums.reverse ints.reverse, missing.reverse)

/-- The JSON report for `pack` evaluated on `env`: `pack`, `verdict`, per-rule `rules` (id and
`fires`) and `unknown_facts`. -/
def reportJson (p : Pack) (env : Env) (missing : List String) : Json :=
  Json.mkObj [
    ("pack", Json.str p.id),
    ("verdict", Json.str (p.verdict env).tag),
    ("rules", Json.arr (p.rules.toArray.map fun r =>
      Json.mkObj [("id", Json.str r.id), ("fires", Json.str (triTag (r.fires env)))])),
    ("unknown_facts", Json.arr (missing.toArray.map Json.str))]

/-- The rule-by-rule text report for `pack` evaluated on `env`, with the unknown facts last. -/
def reportText (p : Pack) (env : Env) (missing : List String) : String :=
  let lines :=
    [s!"pack: {p.id}", s!"verdict: {(p.verdict env).tag}"] ++
    (p.rules.map fun r => s!"rule {r.id}: {triTag (r.fires env)}") ++
    (if missing.isEmpty then []
     else ["unknown facts (absent or null):"] ++ missing.map fun n => s!"  {n}")
  String.intercalate "\n" lines

/-- Parse an evaluator's arguments: `[--json|--text] <facts.json>`; JSON is the default. -/
def parseArgs : List String → Except String (Bool × String)
  | ["--json", path] => .ok (true, path)
  | ["--text", path] => .ok (false, path)
  | [path] => .ok (true, path)
  | _ => .error "usage: <evaluator> [--json|--text] <facts.json>"

/-- Read, parse and evaluate one facts file against `pack` and print the report. Returns the exit
code: `0` compliant or not applicable, `1` violation, `2` input error, `3` escalate. -/
def run (p : Pack) (args : List String) : IO UInt32 := do
  let (jsonOut, path) ← match parseArgs args with
    | .ok parsed => pure parsed
    | .error msg =>
      IO.eprintln msg
      return 2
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
  let (env, missing) ← match parseFacts p json with
    | .ok result => pure result
    | .error msg =>
      IO.eprintln s!"invalid facts in {path}: {msg}"
      return 2
  let verdict := p.verdict env
  if jsonOut then
    IO.println (Lean.Json.pretty (reportJson p env missing))
  else
    IO.println (reportText p env missing)
  pure (verdictCode verdict)

end Lexcore.Eval
