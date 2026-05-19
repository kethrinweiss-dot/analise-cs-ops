"""
Seazone CS Ops — Todas as queries SQL do dashboard.
Cada função recebe `code` (ex: 'SCO0014') e retorna o SQL parametrizado.
"""

def sql_listing_info(code: str, db_sapron: str, db_input: str) -> dict:
    """Informações básicas do imóvel + grupos."""
    return {
        "listing_status": f"""
            SELECT internal_property_id, code, status, activation_date, churn, churn_date
            FROM "{db_sapron}".listing_status
            WHERE code = '{code}'
            LIMIT 1
        """,
        "setup_groups": f"""
            SELECT group_name, group_type
            FROM "{db_input}".setup_groups
            WHERE state = 'current' AND id_seazone = '{code}'
        """,
        "listing_otas": f"""
            SELECT *
            FROM "{db_sapron}".listing_otas
            WHERE listing = '{code}'
            LIMIT 10
        """,
    }


def sql_special_prices(code: str, db_input: str) -> str:
    return f"""
        SELECT price_type, value, start_date, end_date, priority, note
        FROM "{db_input}".special_prices
        WHERE state = 'current' AND id_seazone = '{code}'
        ORDER BY price_type, start_date
    """


def sql_revenue_13m(code: str, db_revenue: str, db_competitors: str) -> str:
    """
    Faturamento, ocupação e preço médio mensal — imóvel vs média de concorrentes.
    Retorna os últimos 13 meses fechados.
    Markup Stays→Airbnb aplicado ao preço Seazone para comparabilidade.
    """
    return f"""
    WITH seazone_rev AS (
        SELECT
            date_trunc('month', dr.date)                              AS mes,
            SUM(dr.reservation_avg_full_price
                - dr.reservation_avg_cleaning_fee)                    AS fat_bruto,
            SUM(dr.reservation_avg_net_price)                         AS fat_liquido,
            COUNT(DISTINCT CASE WHEN dr.occupied = true
                               THEN dr.date END) * 100.0
                / NULLIF(COUNT(DISTINCT CASE
                               WHEN dr.blocked = false THEN dr.date END), 0)
                                                                      AS occ_pct,
            AVG(CASE WHEN dr.blocked = false THEN
                    CAST(dr.price AS double)
                    * CASE
                        WHEN dr.timestamp < TIMESTAMP '2025-10-22' THEN 1.10
                        WHEN dr.timestamp < TIMESTAMP '2025-12-19' THEN 1.17
                        ELSE 1.19
                      END
                END)                                                  AS avg_price_airbnb,
            SUM(CASE WHEN dr.blocked = true THEN 1 ELSE 0 END)       AS dias_bloq
        FROM "{db_revenue}".daily_revenue_sapron_active dr
        WHERE dr.listing = '{code}'
        GROUP BY date_trunc('month', dr.date)
    ),
    comp_monthly AS (
        SELECT
            cp.airbnb_listing_id,
            date_trunc('month', drc.date)                             AS mes,
            SUM(drc.day_fat_after_discount)                           AS fat,
            COUNT(DISTINCT CASE WHEN drc.occupied = 'true'
                               THEN drc.date END) * 100.0
                / NULLIF(COUNT(DISTINCT CASE
                               WHEN drc.blocked = 'false' THEN drc.date END), 0)
                                                                      AS occ_pct,
            AVG(CASE WHEN drc.blocked = 'false' THEN drc.price END)  AS avg_price
        FROM "{db_competitors}".competitors_plus cp
        JOIN "{db_competitors}".daily_revenue_competitors drc
          ON cp.airbnb_listing_id = drc.airbnb_listing_id
        WHERE cp.state = 'current' AND cp.listing = '{code}'
          AND drc.occupied = 'true'
        GROUP BY cp.airbnb_listing_id, date_trunc('month', drc.date)
    ),
    comp_avg AS (
        SELECT
            mes,
            AVG(fat)       AS fat_comp,
            AVG(occ_pct)   AS occ_comp,
            AVG(avg_price) AS price_comp,
            COUNT(DISTINCT airbnb_listing_id) AS n_comp
        FROM comp_monthly
        GROUP BY mes
    )
    SELECT
        sr.mes,
        ROUND(sr.fat_liquido, 0)       AS fat_imovel,
        ROUND(ca.fat_comp, 0)          AS fat_concorrentes,
        ROUND(sr.occ_pct, 1)           AS occ_imovel,
        ROUND(ca.occ_comp, 1)          AS occ_concorrentes,
        ROUND(sr.avg_price_airbnb, 0)  AS preco_imovel,
        ROUND(ca.price_comp, 0)        AS preco_concorrentes,
        COALESCE(sr.dias_bloq, 0)      AS dias_bloqueados,
        ca.n_comp                      AS n_concorrentes
    FROM seazone_rev sr
    LEFT JOIN comp_avg ca USING (mes)
    WHERE sr.mes >= DATE_TRUNC('month', DATE_ADD('month', -13, CURRENT_DATE))
      AND sr.mes <  DATE_TRUNC('month', CURRENT_DATE)
    ORDER BY sr.mes
    """


def sql_future_prices(code: str, db_pricing: str, days: int = 60) -> str:
    """Preços ofertados para os próximos N dias."""
    return f"""
        SELECT date, price, min_stay, origin
        FROM "{db_pricing}".last_offered_price
        WHERE id_seazone = '{code}'
          AND date >= CURRENT_DATE
          AND date < DATE_ADD('day', {days}, CURRENT_DATE)
        ORDER BY date, min_stay
    """


def sql_meta_performance(code: str) -> str:
    """Performance vs meta (GCP BigQuery — dataset meta)."""
    return f"""
        WITH latest AS (
            SELECT *
            FROM `meta.output_monthly`
            WHERE listing = '{code}'
            QUALIFY MAX(timestamp) OVER (PARTITION BY year_month) = timestamp
        )
        SELECT
            year_month,
            nights_revenue,
            nights_revenue_goal,
            nights_occupied,
            nights_available,
            meta_result,
            adr,
            occupancy_rate
        FROM latest
        ORDER BY year_month DESC
        LIMIT 13
    """


def sql_system_price(code: str) -> str:
    """Preço de sistema e níveis de agressividade (GCP BigQuery — dataset system_price)."""
    return f"""
        SELECT id_seazone, date, system_price, aggressive, standard, moderate
        FROM `system_price.aggressiveness_prices_and_levels_by_id_seazone`
        WHERE id_seazone = '{code}'
          AND date >= CURRENT_DATE
        ORDER BY date
        LIMIT 60
    """
