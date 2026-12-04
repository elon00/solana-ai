import LeanVerify.Transitions
namespace LeanVerify
def pqcTaskVerifiedSound (t : SolanaAgentTaskState) : Prop :=
  verifyTaskProof t = true -> (t.hasPqcSignature = true /\ t.signatureValid = true)
end LeanVerify
