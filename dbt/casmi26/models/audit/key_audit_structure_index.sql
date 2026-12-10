-- DATAMODEL_V1 §7 item 1 (key audit): how often the layer's ik14 (ik14_std) differs from the metric key, per mass band.
select mass_band, count(*) as rows, count(*) filter (where status = 'ok') as ok,
       count(*) filter (where status = 'ok' and metric_key <> ik14_std) as metric_ne_std,
       round(100.0 * count(*) filter (where status = 'ok' and metric_key <> ik14_std) / nullif(count(*) filter (where status = 'ok'), 0), 3) as pct_metric_ne_std
from {{ source('structure_index', 'structure_index') }}
group by mass_band order by mass_band
