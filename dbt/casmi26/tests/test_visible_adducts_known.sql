-- Every visible-test adduct must be in the single adduct table (DATAMODEL_V1 §3 T3: an unknown adduct is an error).
select * from {{ ref('t3_query_hypotheses') }} where split = 'test_runtime_fixture' and adduct_unknown
