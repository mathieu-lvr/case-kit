-- One annotated SQL file feeds BOTH dashboards:
--   plan A: build_html.py      -> dashboard.html (always works, opens anywhere)
--   plan B: metabase_dashboard.py -> Metabase (only if Metabase is running)
--
-- Format:
--   -- ── Section title ───────────────
--   -- <number> <card title> [scalar | bar | line | table]
--   -- optional description lines (shown under the title)
--   <SQL>;
-- Card kinds: scalar = 1 row 1 column (a headline figure); bar / line = first
-- column is the x axis, next numeric columns are series; table = anything else.
-- Optional tone on scalars: [scalar:alert] renders orange, [scalar:ok] green.

-- ── Vue d'ensemble ──────────────────────────────────────────

-- 1.1 Marques suivies [scalar]
-- Toutes les marques clientes en production.
select count(*) as brands from dim_brand_import_health;

-- 1.2 Marques en alerte [scalar:alert]
-- Au moins un problème sur le dernier import.
select count(*) as brands_in_alert from dim_brand_import_health where alert_type <> 'ok';

-- 1.3 Imports réussis, 7 derniers jours [scalar:ok]
-- Part des imports sans erreur technique.
select round(100.0 * avg(case when status = 'success' then 1 else 0 end), 1) || ' %' as success_rate
from fct_import_runs
where started_at >= (select max(started_at) from fct_import_runs) - interval 7 day;

-- 1.4 Produits avec mesures (médiane) [scalar]
-- Indispensable à la recommandation de taille.
select round(100 * median(measurement_rate)) || ' %' as median_measurement_rate
from dim_brand_import_health;

-- ── Où sont les problèmes ───────────────────────────────────

-- 2.1 Alertes par type [bar]
-- Dernier import de chaque marque.
select alert_type, count(*) as brands
from dim_brand_import_health
where alert_type <> 'ok'
group by 1 order by 2 desc;

-- 2.2 Taux de réussite des imports par jour [line]
-- Une chute soudaine = un problème côté plateforme, pas côté client.
select run_date, round(100.0 * avg(case when status = 'success' then 1 else 0 end), 1) as success_pct
from fct_import_runs
group by 1 order by 1;

-- ── À traiter ce matin ──────────────────────────────────────

-- 3.1 Marques en alerte et action suggérée [table]
-- Triées par gravité : sans import, en échec, puis données dégradées.
select brand_name as marque, platform as plateforme, account_manager as am,
       alert_type as alerte, suggested_action as action
from dim_brand_import_health
where alert_type <> 'ok'
order by case alert_type when 'stale' then 1 when 'failed' then 2 when 'volume_drop' then 3 else 4 end, brand_name;
