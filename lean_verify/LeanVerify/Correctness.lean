import LeanVerify.Security
namespace LeanVerify
theorem solana_mint_amount_exact (rest : List Nat) :
    dispatchInstruction (1 :: rest) = SolanaProgramOutcome.mintedToAgent 100000000000 := by
  rfl

theorem solana_pqc_verify_soundness (t : SolanaAgentTaskState) :
    pqcTaskVerifiedSound t := by
  unfold pqcTaskVerifiedSound verifyTaskProof
  intro hTrue
  split at hTrue
  · contradiction
  · rename_i hSig
    simp only [Bool.not_eq_true'] at hSig
    have hHas : t.hasPqcSignature = true := by cases h : t.hasPqcSignature <;> simp_all
    exact ⟨hHas, hTrue⟩
end LeanVerify
