import Std

/-!
Finite comparison discovery for a deliberately narrow DiD contract.
This file checks declared cohort calendars, not the truth of causal assumptions,
observed outcomes, a published estimator's implementation, or inference.
-/
namespace LeanDidPilot

structure Cohort where
  id : String
  adoption : Option Int
  observed : List Int
  deriving Repr, DecidableEq

/-- The no-treatment/no-anticipation path condition; `none` means never treated. -/
def SafeAt (c : Cohort) (s a : Int) : Prop :=
  match c.adoption with
  | none => True
  | some g => s + a < g

instance (c : Cohort) (s a : Int) : Decidable (SafeAt c s a) := by
  unfold SafeAt
  cases c.adoption <;> infer_instance

/-- A supported target uses a strictly anticipation-safe baseline and a post-adoption date. -/
def TargetValid (target : Cohort) (b t a : Int) : Prop :=
  0 ≤ a ∧ b ∈ target.observed ∧ t ∈ target.observed ∧
    match target.adoption with
    | none => False
    | some g => b + a < g ∧ g ≤ t

instance (target : Cohort) (b t a : Int) : Decidable (TargetValid target b t a) := by
  unfold TargetValid
  cases target.adoption <;> infer_instance

/-- Structural eligibility. No parallel-trends claim is contained in this predicate. -/
def Eligible (target control : Cohort) (b t a : Int) : Prop :=
  TargetValid target b t a ∧ target.id ≠ control.id ∧
    b ∈ control.observed ∧ t ∈ control.observed ∧
    SafeAt control b a ∧ SafeAt control t a

instance (target control : Cohort) (b t a : Int) : Decidable (Eligible target control b t a) := by
  unfold Eligible
  infer_instance

def check (target control : Cohort) (b t a : Int) : Bool :=
  decide (Eligible target control b t a)

theorem check_sound (target control : Cohort) (b t a : Int)
    (h : check target control b t a = true) : Eligible target control b t a := by
  exact of_decide_eq_true h

/-- Enumerate every eligible cohort in the supplied finite candidate pool. -/
def discover (target : Cohort) (pool : List Cohort) (b t a : Int) : List Cohort :=
  pool.filter (fun control => check target control b t a)

theorem discover_sound (target control : Cohort) (pool : List Cohort) (b t a : Int)
    (h : control ∈ discover target pool b t a) : Eligible target control b t a := by
  have hc : check target control b t a = true := (List.mem_filter.mp h).2
  exact check_sound target control b t a hc

theorem discover_complete (target control : Cohort) (pool : List Cohort) (b t a : Int)
    (hp : control ∈ pool) (he : Eligible target control b t a) :
    control ∈ discover target pool b t a := by
  apply List.mem_filter.mpr
  exact ⟨hp, decide_eq_true he⟩

/-- In particular, a discovered eventually-treated control has not entered its
declared anticipation window by the target date. -/
theorem discovered_future_adoption (target control : Cohort) (pool : List Cohort)
    (b t a g : Int) (h : control ∈ discover target pool b t a)
    (hg : control.adoption = some g) : t + a < g := by
  have he := discover_sound target control pool b t a h
  have hs : SafeAt control t a := he.2.2.2.2.2
  simpa [SafeAt, hg] using hs

#print axioms check_sound
#print axioms discover_sound
#print axioms discover_complete
#print axioms discovered_future_adoption

end LeanDidPilot
