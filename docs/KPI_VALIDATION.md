# CDEBite — Business KPI Validation

- **Validation date:** 23 December 2026
- **Warehouse:** CDEBITE_DB, Snowflake

## What is KPI validation?

A **Key Performance Indicator (KPI)** is a number that helps a business measure how well it is doing. For example, the cancellation rate tells CDEBite what percentage of orders were cancelled.

**Validation** means checking that the numbers are calculated correctly.

Our dbt semantic layer defines 15 business metrics from two fact tables: FCT_ORDERS and FCT_APP_SESSIONS. The semantic layer is where we define how important business numbers should be calculated so that different reports can use the same rules.

To check these metrics, we:

1. Took the business rules used to define the 15 metrics.
2. Wrote separate SQL queries using those same rules.
3. Ran the queries directly in Snowflake.
4. Compared the results with the previously recorded metric results (benchmarks), where available.

MetricFlow is the tool that uses our semantic metric definitions to generate queries. The separate SQL queries did not rely on MetricFlow to generate them.

### What the validation proved

- All 15 metrics returned results in Snowflake.
- 12 metrics matched their previously recorded results at the same number of decimal places.
- The other 3 metrics returned SQL results, but their earlier MetricFlow results were not supplied, so we cannot confirm a match yet.

This checks the calculations using the final fact tables. It does not prove that every source record is correct or that every source dataset is complete.

The queries below have no date filter. They use all rows available in the two fact tables at the time of validation, rather than selecting October 2026 specifically.

## 1. Order metrics

These metrics help us understand orders, payments, delivery times and estimated contribution.

| Metric | Snowflake SQL result | Previously recorded benchmark | Comparison |
|---|---:|---:|---|
| total_orders | 15,500 | 15,500 | Match |
| delivered_orders | 12,402 | 12,402 | Match |
| cancelled_orders | 1,098 | 1,098 | Match |
| successful_payments_eur | €1,104,276.18 | €1,104,276.18 | Match |
| average_delivered_order_value | 76.38 | Not available | SQL result recorded |
| average_delivery_minutes | 47.86 min | Not available | SQL result recorded |
| estimated_matched_contribution | -103,387.31 | Not available | SQL result recorded |
| orders_with_contribution | 2,261 | 2,261 | Match |
| cancellation_rate | 7.08% | 7.08% | Match |
| delivery_completion_rate | 80.01% | 80.01% | Match |
| contribution_coverage | 18.23% | 18.23% | Match |

The dataset is interpreted in the business context of euros (EUR). However, only successful_payments_eur explicitly checks that EUR is the only payment currency for the order. Do not assume that every other monetary metric was filtered to EUR. Rates are shown as percentages (for example, 7.08%) instead of decimals (0.0708).

## 2. App funnel metrics

An app funnel shows the stages a customer goes through, from opening the app to completing the modeled steps towards an order.

| Metric | Snowflake SQL result | Previously recorded benchmark | Comparison |
|---|---:|---:|---|
| total_app_sessions | 15,500 | 15,500 | Match |
| app_open_sessions | 15,495 | 15,495 | Match |
| converted_sessions | 15,495 | 15,495 | Match |
| app_conversion_rate | 100.00% | 100.00% | Match |

## 3. What the numbers mean for the business

### Order completion and delivery

**What we found**

- 12,402 out of 15,500 orders were delivered (80.01%).
- 1,098 orders were cancelled (7.08%).
- The remaining 2,000 orders (12.90%, rounded) were in other statuses.
- The average value of a delivered order was 76.38.
- The average time to deliver an order was 47.86 minutes, based on the model's calculation.

**What CDEBite should do**

- Check how long restaurants take to prepare food and how long couriers take to deliver it.
- Compare the two times across restaurants, cities and times of day using the order and restaurant performance models.
- Investigate cancellation reasons where there is reliable information to explain them.

**Important:** We were not given a delivery time target (sometimes called a Service Level Agreement or SLA). We cannot say that 47.86 minutes is too slow just by looking at the average.

### Payments and order contribution

**What we found**

- Successful payments totaled EUR 1,104,276.18. This is money recorded as successfully paid, not necessarily the money CDEBite earned as revenue or profit.
- The total estimated contribution before possible peak-hour courier bonuses was -103,387.31 for 2,261 orders that had usable estimates.
- The average estimated contribution for those orders was about -45.73 per order.
- The contribution metric covers 18.23% of delivered orders (2,261 out of 12,402). The remaining 10,141 delivered orders (81.77%) have no estimate under the current metric.

**What is estimated contribution?**

It is an estimate of the money left from an order after accounting for the income and costs included in our model. It is not actual net profit. Our estimate does not include possible extra courier bonuses during busy periods.

**What CDEBite should do**

- Investigate why so many delivered orders do not have a contribution estimate.
- Improve the matching of courier shifts to orders and check how courier costs are shared between orders.
- Compare the estimated amounts with actual courier pay, restaurant commissions and refunds.
- Always show contribution coverage alongside the estimated contribution, so management knows how much of the business the estimate covers.

**Important:** A negative estimated contribution is a reason to investigate. It does not prove that the whole business is losing money.

### Marketing and the app funnel

**What we found**

- 15,495 out of 15,500 app sessions were marked as having opened the app.
- 15,495 sessions were marked as having completed the funnel according to the model's rules.
- The conversion rate is 100.00% because the number of converted sessions is divided by the number of sessions that opened the app (15,495 / 15,495).
- Five sessions were not marked as having opened the app.

**What CDEBite should do**

- Find out why five sessions have no app-open flag.
- Check whether the app events happened in the expected order within each session.
- Check whether the dataset includes customers who opened the app but left without completing the funnel.
- Compare first-order and repeat-order promo use to understand how customers use discounts.

**Important:** A 100% conversion rate is unusual. It might be caused by which events are included in the dataset, how the app collects events, or how the funnel is defined. We have not confirmed the cause. The results also do not prove that promotions caused customers to place orders.

### Data reliability

Two issues found earlier in the data must be considered when using the business results.

| Issue | What we found | What it means |
|---|---|---|
| GPS versions | 80,073 raw records; 79,241 distinct pings in the fact table | The additional 832 raw versions are not counted as extra unique GPS readings. |
| Unmatched support tickets | 220 out of 662 support records have order IDs that could not be matched | Keep and flag these tickets. Do not assign their refunds to existing orders without a valid match. |

## 4. Reproduce the validation

Open a SQL worksheet in Snowflake. Use a role that has permission to read the MARTS schema and its tables (SELECT access). Run the two queries below. These are the same queries used on 23 December 2026. They only read data and do not change any tables. If the data has changed since that date, the results may also change.

A few SQL functions used here:

- COUNT counts records or non-NULL values in a column.
- SUM adds values together.
- AVG calculates the average of non-NULL values.
- IFF checks a condition and returns one of two values. We use it to count records that meet a condition.
- CASE lets us include values only when they meet a rule.
- ROUND(..., 2) rounds a value to two decimal places.
- NULLIF(..., 0) returns NULL when the divisor is zero, helping prevent division-by-zero errors.
- Multiplying a fraction by 100 turns it into a percentage.

### Order metrics

```sql
SELECT
    COUNT(order_id) AS total_orders,
    SUM(IFF(is_delivered, 1, 0)) AS delivered_orders,
    SUM(IFF(is_cancelled, 1, 0)) AS cancelled_orders,
    ROUND(SUM(
        CASE
            WHEN currency = 'EUR' AND currency_count = 1
            THEN successful_payment_amount
        END
    ), 2) AS successful_payments_eur,
    ROUND(AVG(
        CASE WHEN is_delivered THEN total_amount END
    ), 2) AS average_delivered_order_value,
    ROUND(AVG(
        CASE WHEN is_delivered THEN total_delivery_minutes END
    ), 2) AS average_delivery_minutes,
    ROUND(SUM(
        estimated_contribution_before_peak_bonus
    ), 2) AS estimated_matched_contribution,
    COUNT(
        estimated_contribution_before_peak_bonus
    ) AS orders_with_contribution,
    ROUND(
        100.0 * SUM(IFF(is_cancelled, 1, 0))
        / NULLIF(COUNT(order_id), 0), 2
    ) AS cancellation_rate_pct,
    ROUND(
        100.0 * SUM(IFF(is_delivered, 1, 0))
        / NULLIF(COUNT(order_id), 0), 2
    ) AS delivery_completion_rate_pct,
    ROUND(
        100.0 * COUNT(estimated_contribution_before_peak_bonus)
        / NULLIF(SUM(IFF(is_delivered, 1, 0)), 0), 2
    ) AS contribution_coverage_pct
FROM CDEBITE_DB.MARTS.FCT_ORDERS;
```

### App metrics

```sql
SELECT
    COUNT(session_id) AS total_app_sessions,
    SUM(IFF(opened_app, 1, 0)) AS app_open_sessions,
    SUM(IFF(completed_funnel, 1, 0)) AS converted_sessions,
    ROUND(
        100.0 * SUM(IFF(completed_funnel, 1, 0))
        / NULLIF(SUM(IFF(opened_app, 1, 0)), 0), 2
    ) AS app_conversion_rate_pct
FROM CDEBITE_DB.MARTS.FCT_APP_SESSIONS;
```

### Finish checking the three remaining metrics

Run all 15 metrics in the configured MetricFlow environment and compare the numbers with Snowflake SQL at the same number of decimal places. Multiply ratios by 100 when comparing them with the percentages shown in this document.

The three metrics that still need their earlier MetricFlow results are:

- average_delivered_order_value
- average_delivery_minutes
- estimated_matched_contribution

Do not mark these three as matches until their MetricFlow results have also been checked.

## 5. Validation summary

| Check | Result |
|---|---|
| Metrics that returned SQL results | 15 out of 15 |
| Metrics that matched available earlier results | 12 out of 12 |
| Metrics still waiting for comparison with earlier MetricFlow results | 3 |

The main limitations are low contribution coverage, the unusually high app conversion rate, unmatched support tickets and repeated GPS versions.

The project helps the business see these numbers and problems. It is important to remember that a correct calculation does not automatically mean that the data used in the calculation is complete or represents every real business activity.

Related documentation: [Data dictionary](DATA_DICTIONARY.md) and [dbt lineage](DBT_LINEAGE.md).
