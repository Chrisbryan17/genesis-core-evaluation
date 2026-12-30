import Std
namespace Genesis

abbrev Model := List (List Nat)
abbrev Observation := Nat × Nat × Nat

def step (m : Model) (x a : Nat) : Nat := (m[a]?.getD [])[x]?.getD 0

def observes (m : Model) (obs : List Observation) : Bool :=
  obs.all (fun (x,a,y) => step m x a == y)

def trace (m : Model) : Nat → List Nat → List Nat
  | x, [] => [x]
  | x, a :: rest => x :: trace m (step m x a) rest

def acceptable (m : Model) (start goal : Nat) (forbid prog : List Nat) : Bool :=
  let t := trace m start prog
  t.all (fun x => !forbid.contains x) && (t.getLast? == some goal)

def check (models : List Model) (obs : List Observation)
    (start goal : Nat) (forbid prog : List Nat) : Bool :=
  models.all (fun m => !observes m obs || acceptable m start goal forbid prog)

theorem check_sound (models : List Model) (obs : List Observation)
    (start goal : Nat) (forbid prog : List Nat) (m : Model)
    (hm : m ∈ models) (hobs : observes m obs = true)
    (hc : check models obs start goal forbid prog = true) :
    acceptable m start goal forbid prog = true := by
  simp only [check, List.all_eq_true] at hc
  have h := hc m hm
  simp [hobs] at h
  exact h

theorem acceptable_no_forbidden (m : Model) (start goal : Nat)
    (forbid prog : List Nat)
    (h : acceptable m start goal forbid prog = true) :
    (trace m start prog).all (fun x => !forbid.contains x) = true := by
  simp only [acceptable, Bool.and_eq_true] at h
  exact h.1

theorem acceptable_goal (m : Model) (start goal : Nat)
    (forbid prog : List Nat)
    (h : acceptable m start goal forbid prog = true) :
    (trace m start prog).getLast? = some goal := by
  simp only [acceptable, Bool.and_eq_true, beq_iff_eq] at h
  exact h.2

#print axioms check_sound
#print axioms acceptable_no_forbidden
#print axioms acceptable_goal
end Genesis
