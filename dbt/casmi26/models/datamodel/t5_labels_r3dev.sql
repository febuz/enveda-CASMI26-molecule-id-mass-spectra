-- T5 labels for the frozen R3DEV replay frame (train/dev only; never test).
select l.molecule_id as query_id, l.cand_key as metric_key, l.label, l.rank_e5, l.rank_e0, v.cls, v.fold, v.truth_in_pool
from {{ source('finalist_replay', 'replay_labels') }} l
left join {{ source('finalist_replay', 'replay_views') }} v on v._group = l.molecule_id
where l.label = 1
