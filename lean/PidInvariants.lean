-- Structural model and invariants for P&ID diagrams.
-- Self-contained: no Mathlib, no external dependencies.
namespace Pid

inductive Kind where
  | sensor
  | controller
  | valve
  | pump
  | pipe
  | other
  deriving DecidableEq, Repr

def Kind.ofString : String → Kind
  | "sensor" => .sensor
  | "controller" => .controller
  | "valve" => .valve
  | "pump" => .pump
  | "pipe" => .pipe
  | _ => .other

structure Node where
  tag : String
  kind : Kind
  deriving DecidableEq, Repr

structure Edge where
  src : String
  dst : String
  deriving DecidableEq, Repr

structure Diagram where
  nodes : List Node
  edges : List Edge
  deriving Repr

/-- All tags declared in the diagram. -/
def tags (d : Diagram) : List String := d.nodes.map Node.tag

/-- No tag is declared twice. -/
def uniqueTags (d : Diagram) : Bool :=
  let t := tags d
  t.eraseDups.length == t.length

/-- The tag is declared as a node. -/
def hasNode (d : Diagram) (tag : String) : Bool :=
  d.nodes.any (fun n => n.tag == tag)

/-- Every edge endpoint refers to a declared node. -/
def endpointsExist (d : Diagram) : Bool :=
  d.edges.all (fun e => hasNode d e.src && hasNode d e.dst)

/-- No edge connects a node to itself. -/
def noSelfLoop (d : Diagram) : Bool :=
  d.edges.all (fun e => e.src != e.dst)

/-- The full structural check. -/
def check (d : Diagram) : Bool :=
  uniqueTags d && endpointsExist d && noSelfLoop d

theorem unique_of_check {d : Diagram} (h : check d = true) : uniqueTags d = true := by
  cases hu : uniqueTags d <;> cases he : endpointsExist d <;> cases hs : noSelfLoop d <;>
    simp [check, hu, he, hs] at h ⊢

theorem endpoints_of_check {d : Diagram} (h : check d = true) : endpointsExist d = true := by
  cases hu : uniqueTags d <;> cases he : endpointsExist d <;> cases hs : noSelfLoop d <;>
    simp [check, hu, he, hs] at h ⊢

theorem no_self_loop_of_check {d : Diagram} (h : check d = true) : noSelfLoop d = true := by
  cases hu : uniqueTags d <;> cases he : endpointsExist d <;> cases hs : noSelfLoop d <;>
    simp [check, hu, he, hs] at h ⊢

/-- A checked diagram has no duplicate tags, no dangling endpoints and no self-loops. -/
theorem check_sound {d : Diagram} (h : check d = true) :
    uniqueTags d = true ∧ endpointsExist d = true ∧ noSelfLoop d = true :=
  ⟨unique_of_check h, endpoints_of_check h, no_self_loop_of_check h⟩

end Pid
