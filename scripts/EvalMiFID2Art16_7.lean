import Lexcore.Eval
import Lexcore.EU.MiFID2.Art16_7

/-! Evaluate a flat JSON facts file against `Lexcore.EU.MiFID2.Art16_7.pack`.

Thin wrapper around `Lexcore.Eval.run` — the same code path as `lexcore eval`. The facts file,
the JSON report, `--text` and the exit codes are described in
`docs/integrations/mifid2-art16-7.md`.

    lake env lean --run scripts/EvalMiFID2Art16_7.lean facts.json
    lake env lean --run scripts/EvalMiFID2Art16_7.lean --text facts.json
-/

/-- Evaluate a JSON facts file against the MiFID II Article 16(7) pack. -/
def main (args : List String) : IO UInt32 :=
  Lexcore.Eval.run Lexcore.EU.MiFID2.Art16_7.pack args
