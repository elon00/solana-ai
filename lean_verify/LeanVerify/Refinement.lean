import LeanVerify.Correctness
namespace LeanVerify
example : saicMintBaseUnits = 100000000000 := by decide
example : dispatchInstruction [0] = SolanaProgramOutcome.createdMint := by decide
example : dispatchInstruction [2] = SolanaProgramOutcome.invalidInstruction := by decide
example : verifyTaskProof { hasPqcSignature := false, signatureValid := true, agentLamports := 0 } = false := by decide
end LeanVerify
