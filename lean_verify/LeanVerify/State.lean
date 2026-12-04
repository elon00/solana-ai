import LeanVerify.Types
namespace LeanVerify
structure SolanaAgentTaskState where
  hasPqcSignature : Bool
  signatureValid : Bool
  agentLamports : Nat
  deriving Repr, DecidableEq
end LeanVerify
