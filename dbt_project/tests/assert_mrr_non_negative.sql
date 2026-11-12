-- Singular test: fails (returns rows) if any MRR figure is negative.
select *
from {{ ref('mart_mrr') }}
where mrr < 0
