-- T6 predictions (rankings) of Safe v3: top-25 export, one row per (query, rank).
select s.molecule_id as query_id, u.rank, u.smiles
from {{ source('safe_v3_output', 'submission') }} s,
     lateral (select generate_subscripts(string_split(s.smiles, ';'), 1) as rank, unnest(string_split(s.smiles, ';')) as smiles) u
