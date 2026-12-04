import LeanVerify.State
namespace LeanVerify
def dispatchInstruction (ixData : List Nat) : SolanaProgramOutcome :=
  match ixData with
  | [] => SolanaProgramOutcome.invalidInstructionData
  | 0 :: _ => SolanaProgramOutcome.createdMint
  | 1 :: _ => SolanaProgramOutcome.mintedToAgent saicMintBaseUnits
  | _ :: _ => SolanaProgramOutcome.invalidInstruction

def verifyTaskProof (t : SolanaAgentTaskState) : Bool :=
  if !t.hasPqcSignature then false
  else t.signatureValid
end LeanVerify
