namespace LeanVerify
def saicDecimals : Nat := 9
def saicMintBaseUnits : Nat := 100 * (10 ^ saicDecimals)

inductive SolanaProgramOutcome where
  | createdMint
  | mintedToAgent (amount : Nat)
  | invalidInstructionData
  | invalidInstruction
  deriving Repr, DecidableEq
end LeanVerify
