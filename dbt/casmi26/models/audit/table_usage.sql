-- Which declared source tables each exposure reads: generated from the dbt graph (exposures.yml), queryable in DuckDB.
{% set rows = [] %}
{% if execute %}
  {% for e in graph.exposures.values() %}
    {% for n in e.depends_on.nodes %}
      {% do rows.append("select '" ~ e.name ~ "' as exposure, '" ~ e.type ~ "' as exposure_type, '" ~ n ~ "' as depends_on") %}
    {% endfor %}
  {% endfor %}
{% endif %}
{% if rows %}{{ rows | join(' union all ') }}{% else %}select null::varchar as exposure, null::varchar as exposure_type, null::varchar as depends_on where false{% endif %}
