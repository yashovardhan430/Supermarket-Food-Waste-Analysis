-- The reporting date is the latest input day. INR transaction values rounded per row.
CREATE VIEW flows AS
SELECT *, expired+damaged AS wasted, round((expired+damaged)*cost,2) AS loss,
 round(sold*price-discounted*price*discount_pct/100.0,2) AS revenue,
 round(discounted*price*discount_pct/100.0,2) AS markdown,
 received+CASE WHEN day=(SELECT min(day) FROM inventory) THEN opening ELSE 0 END AS supply
FROM inventory;
CREATE VIEW daily AS
SELECT day,store,product,category,sum(sold) sold,sum(supply) supply,sum(expired) expired,
 sum(damaged) damaged,sum(wasted) wasted,round(sum(loss),2) loss,round(sum(revenue),2) revenue,
 round(sum(markdown),2) markdown,round(sum(revenue-sold*cost-loss),2) contribution,
 sum(closing) closing,CASE WHEN sum(closing)=0 THEN 1 ELSE 0 END AS empty_day,
 round(sum(closing*cost),2) stock_cost
FROM flows GROUP BY day,store,product,category;
CREATE VIEW alerts AS
SELECT store,product,category,batch,supplier,expiry,days_left,closing,round(closing*cost,2) exposure,
 CASE WHEN days_left<=0 THEN 'Hold' WHEN days_left=1 THEN 'Urgent' WHEN days_left<=3 THEN 'Review' ELSE 'Later' END AS priority,
 row_number() OVER(PARTITION BY store,product ORDER BY expiry,batch) AS expiry_rank
FROM flows WHERE day=(SELECT max(day) FROM flows) AND closing>0;
CREATE VIEW ordered_days AS
SELECT *,row_number() OVER(PARTITION BY store,product ORDER BY day DESC) AS recency,
 sum(sold) OVER(PARTITION BY store,product ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS rolling_sold
FROM daily;
CREATE VIEW replenishment AS
WITH x AS (
 SELECT store,product,category,count(*) observed_days,round(avg(sold),2) mean_sales,
 sum(empty_day) empty_days, max(CASE WHEN recency=1 THEN closing END) on_hand,
 max(CASE WHEN recency=1 THEN day END) last_seen FROM ordered_days WHERE recency<=7 GROUP BY store,product,category
), y AS (SELECT store,product,sum(closing) risky FROM alerts WHERE days_left<=1 GROUP BY store,product)
SELECT x.*,coalesce(risky,0) AS risky,
 CASE WHEN mean_sales*2>on_hand THEN round(mean_sales*2-on_hand,0) ELSE 0 END AS suggested
FROM x LEFT JOIN y USING(store,product) WHERE last_seen=(SELECT max(day) FROM daily);
CREATE VIEW suppliers AS
SELECT store,supplier,category,sum(supply) supply,sum(sold) sold,sum(wasted) wasted,round(sum(loss),2) loss
FROM flows WHERE supplier<>'None' GROUP BY store,supplier,category;
CREATE VIEW product_summary AS
WITH a AS (SELECT product,category,sum(supply) supply,sum(sold) sold,sum(wasted) wasted,
 round(sum(loss),2) loss,round(sum(revenue),2) revenue,round(sum(contribution),2) contribution FROM daily GROUP BY product,category),
 b AS (SELECT *, (sum(revenue) OVER(ORDER BY revenue DESC,product ROWS UNBOUNDED PRECEDING)-revenue)*1.0/nullif(sum(revenue) OVER(),0) AS prior_share FROM a)
SELECT *,CASE WHEN prior_share IS NULL THEN 'Unrated' WHEN prior_share<0.8 THEN 'A' WHEN prior_share<0.95 THEN 'B' ELSE 'C' END abc FROM b;
CREATE VIEW branches AS SELECT store, sum(supply) supply,sum(wasted) wasted,round(sum(loss),2) loss,round(sum(revenue),2) revenue,
 sum(empty_day) empty_days,count(*) observed_days FROM daily GROUP BY store;
