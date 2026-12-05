Fingerprint target representation: mathematical and implementation contract
===========================================================================

Scope and observation
---------------------

V39l/2 corrects the representation used in one learned scoring channel. It does
not change the competition's chemical identity metric. Candidate generation,
metric-key deduplication, canonical structural descriptors and fragment features
retain their existing definitions.

Let s be a candidate's original output SMILES and T(s) its stereochemistry-stripped,
tautomer-canonical feature SMILES. Let F be RDKit 2026.03.3 Morgan radius 2 with
4096 bits and includeChirality=False. The FPNet training producer constructs
labels F(s). The previous Fast-V2 candidate matrix used F(T(s)). Tautomerization
can change atom/bond environments, so F(T(s)) = F(s) is not an invariant.

The corrected contract is C[i,:] = F(s_i). Canonical descriptors D(T(s_i)) and
fragment inputs T(s_i) remain separate. This separation is necessary: replacing
all canonical feature inputs with raw SMILES would also move the trained
rankers' descriptor/fragment representation, which is outside this correction.

Propagation through the score
-----------------------------

For predicted bit probabilities p and candidate row c, probability Tanimoto is

  t(c,p) = (c dot p) / (sum(c) + sum(p) - c dot p + 1e-6).

The existing own Transformer/MLP probability vectors and their combination rules
are unchanged. Both consume the corrected candidate matrix. Let pi be the
smoothed bit prevalence estimated by the existing training-reference procedure.
The existing independent-bit log likelihood ratio is

  L(c,p,pi) = sum_j [ c_j log(p_j/pi_j)
                    + (1-c_j) log((1-p_j)/(1-pi_j)) ].

Its implemented affine form is

  c dot [logit(p) - logit(pi)]
    + sum_j [log(1-p_j) - log(1-pi_j)].

The second term is constant across the candidate set for a fixed query. Existing
candidate-set centering, scaling, clipping and the 0.5 blend are unchanged. This
is not a new likelihood estimator, probability calibration or blend-weight fit.

Parallel implementation
-----------------------

The parent creates paired (feature_smiles, output_smiles) chunks. The worker
parses feature_smiles for its existing ten descriptors and Morgan2048 descriptor
component, and parses output_smiles for Morgan4096 on-bits. String-only worker
calls preserve the previous behavior. Invalid raw inputs yield zero on-bits,
matching the training producer's invalid-input representation.

The worker returns sparse on-bit indices. The parent constructs one temporary
float32 candidate matrix for each query, uses it for probability Tanimoto and
float64 likelihood calculations, then releases the query state. No new persistent
main-process fingerprint cache is introduced.

Evidence and limits
-------------------

A remote Colab CPU regression run on RDKit 2026.03.3 compares the actual old/new
worker functions against the actual training-label producer on ten fixed
chemical fixtures. Three fixtures exercise a tautomer fingerprint change. The
new bits match the training producer exactly; canonical descriptor arrays are
bit-identical; legacy string calls match old results; Tanimoto/CSI matrix
references and invalid-raw behavior pass. These fixtures establish the tested
software contract. Three out of ten is not a population prevalence estimate.

AST comparison shows only full() and candidate_fp_desc_chunk() changed (main()
changes as their enclosing AST); 45 other function/class nodes are identical.
The full Kaggle CPU execution remains a separate validation layer. Neither the
fixtures nor AST equality establish an OOF improvement, an official score gain,
or global parity with the original V33a implementation. The inherited audit
field fast_v2_exact is not evidence of such global parity for this new model.

Exact release binding
---------------------

* Notebook: develuse/casmi26-v39l-v33a-vt-only/2.
* SHA256: 71f669f185b76d878c1445411e73ca404491b155ebfbda706e854af4e0f260cf.
* Driver: 891c0beeb993c8e650605f6da9d66a82a57cc16908f3c432be12a124a30292b4.
* Worker: b7d0a172444512bdde5a4a621f46a7fae13aef33d050f1a8b7db231ac48ed7c8.
* Contracts: reports/v39l_vt_only_20261204/rawfp_contracts.json.
* Structural audit: reports/v39l_vt_only_20261204/ast_scope.json.
