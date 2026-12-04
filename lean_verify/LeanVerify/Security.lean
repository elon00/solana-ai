import LeanVerify.Invariants
namespace LeanVerify
theorem solana_ai_fail_closed_no_signature (t : SolanaAgentTaskState)
    (hNoSig : t.hasPqcSignature = false) :
    verifyTaskProof t = false := by
  simp [verifyTaskProof, hNoSig]

theorem solana_empty_ix_rejected :
    dispatchInstruction [] = SolanaProgramOutcome.invalidInstructionData := by
  rfl

theorem solana_unknown_tag_rejected (tag : Nat) (rest : List Nat) (hGe : tag >= 2) :
    dispatchInstruction (tag :: rest) = SolanaProgramOutcome.invalidInstruction := by
  unfold dispatchInstruction
  match tag with
  | 0 => omega
  | 1 => omega
  | _ + 2 => rfl
end LeanVerify
